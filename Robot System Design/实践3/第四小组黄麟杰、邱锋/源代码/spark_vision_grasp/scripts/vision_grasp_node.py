#!/usr/bin/env python3
import math
import json
import sys
import threading
import time
from collections import deque

import cv2
import actionlib
import message_filters
import moveit_commander
from moveit_msgs.msg import DisplayTrajectory
import numpy as np
import rospy
import tf2_geometry_msgs
import tf2_ros
from cv_bridge import CvBridge, CvBridgeError
from geometry_msgs.msg import PointStamped, Pose
from actionlib_msgs.msg import GoalStatus
from common.msg import TurnBodyDegreeAction, TurnBodyDegreeGoal
from sensor_msgs.msg import CameraInfo, Image
from sdk_sagittarius_arm.srv import ServoRtInfo, ServoRtInfoRequest
from std_msgs.msg import String
from std_srvs.srv import Trigger, TriggerResponse

from spark_vision_grasp.task import (
    COLORS,
    POSITIONS,
    pair_orders,
    parse_order,
    parse_vector,
    parse_workspace,
    point_in_base_after_rotation,
)
from spark_vision_grasp.depth import (
    deproject_pixel,
    sample_depth_in_contour,
    sample_depth_m,
)
from spark_vision_grasp.vision import find_color_contours


class VisionGraspNode:
    def __init__(self):
        self.vision_only = rospy.get_param('~vision_only', False)
        self.depth_position_only = rospy.get_param(
            '~depth_position_only', False)
        self.single_grasp_test = rospy.get_param(
            '~single_grasp_test', False)
        if sum((self.vision_only, self.depth_position_only,
                self.single_grasp_test)) > 1:
            raise ValueError(
                'vision_only, depth_position_only and single_grasp_test '
                'are mutually exclusive')
        self.base_frame = rospy.get_param(
            '~base_frame', 'sgr532/base_link')
        self.placement_fixed_frame = rospy.get_param(
            '~placement_fixed_frame', 'odom')
        self.rotate_base_for_placement = rospy.get_param(
            '~rotate_base_for_placement', True)
        self.turn_action_name = rospy.get_param(
            '~turn_action_name', '/turn_body')
        self.base_turn_degrees = self._required_positive_or_finite(
            rospy.get_param('~base_turn_degrees', -90.0),
            'base_turn_degrees')
        if self.base_turn_degrees == 0 or abs(self.base_turn_degrees) > 180:
            raise ValueError(
                'base_turn_degrees must be nonzero and no more than 180 degrees')
        self.base_turn_speed = self._positive_param(
            '~base_turn_speed_rad_s', 0.25)
        self.base_turn_timeout = self._positive_param(
            '~base_turn_timeout_s', 30.0)
        self.turn_action_wait = self._positive_param(
            '~turn_action_wait_s', 10.0)
        # Constant-velocity mode is more repeatable on this robot than the
        # built-in PID (which is tuned for another platform). Overshoot is
        # expected but tolerable: the downstream placement/grasp code always
        # transforms fixed odom-frame drop zones back through the *live*
        # odom→base TF, so any residual base-yaw error is compensated for
        # automatically. We therefore do NOT issue compensatory micro-turns
        # (they use the same imperfect controller and only make things
        # worse). We keep a TF-based verification pass and a hard safety
        # stop, though: anything above ``base_yaw_compensation_max_deg``
        # means the odom TF tree is corrupted and we must abort.
        self.base_turn_settle_time = self._positive_param(
            '~base_turn_settle_time_s', 0.5)
        self.base_yaw_compensation_max_deg = self._positive_param(
            '~base_yaw_compensation_max_deg', 25.0)
        self.initial_base_yaw_deg = None
        self.target_accumulated_yaw_deg = 0.0
        self.fixed_drop_zones = None
        self.base_requires_manual_recovery = False
        if not self.vision_only and not self.depth_position_only:
            if self.single_grasp_test:
                self.test_color = rospy.get_param('~test_color', '')
                if self.test_color not in COLORS:
                    raise ValueError(
                        'test_color must be one of {}'.format(', '.join(COLORS)))
                test_position = str(rospy.get_param('~test_position', '1'))
                if test_position.startswith('pos'):
                    test_position = test_position[3:]
                if test_position not in POSITIONS:
                    raise ValueError(
                        'test_position must be 1, 2, 3 or pos1, pos2, pos3')
                self.test_position = test_position
            else:
                self.color_order = parse_order(
                    rospy.get_param('~color_order', ''), COLORS, 'color_order')
                self.place_order = parse_order(
                    rospy.get_param('~place_order', ''), POSITIONS, 'place_order')
            self.workspace_min, self.workspace_max = parse_workspace(
                rospy.get_param('~workspace_bounds', None))
            self.drop_zones = self._load_drop_zones(
                rospy.get_param('~drop_zones', None))
            self.grasp_orientation = self._load_orientation(
                rospy.get_param('~grasp_orientation_xyzw', None))
            self.place_orientation = self._load_orientation(
                rospy.get_param(
                    '~place_orientation_xyzw',
                    rospy.get_param('~grasp_orientation_xyzw', None)),
                'place_orientation_xyzw')
            self.grasp_z_offset = self._required_positive_or_finite(
                rospy.get_param('~grasp_z_offset_m', None), 'grasp_z_offset_m')
            self.grasp_x_offset = float(
                rospy.get_param('~grasp_x_offset_m', 0.0))
            self.grasp_y_offset = float(
                rospy.get_param('~grasp_y_offset_m', 0.0))
            self.place_z_offset = self._required_positive_or_finite(
                rospy.get_param('~place_z_offset_m', None), 'place_z_offset_m')
            self.cube_height = self._positive_param(
                '~cube_height_m', 0.04)

        self.depth_trim_fraction = self._trim_fraction_param(
            '~depth_trim_fraction', 0.15)

        self.pregrasp_height = self._positive_param('~pregrasp_height_m', 0.10)
        self.lift_height = self._positive_param('~lift_height_m', 0.12)
        self.target_wait_timeout = self._positive_param(
            '~target_wait_timeout_s', 20.0)
        self.place_verify_tolerance = self._positive_param(
            '~place_verify_tolerance_m', 0.06)
        self.verify_placement_visually = rospy.get_param(
            '~verify_placement_visually', False)
        self.home_pose_name = rospy.get_param('~home_pose_name', 'home')
        self.initial_pose_name = rospy.get_param('~initial_pose_name', 'sleep')
        self.initial_state_tolerance = self._positive_param(
            '~initial_state_tolerance_rad', 0.15)
        self.observation_pose_name = rospy.get_param(
            '~observation_pose_name', 'sleep')
        self.velocity_scaling = self._scaling_param('~velocity_scaling', 0.30)
        self.acceleration_scaling = self._scaling_param(
            '~acceleration_scaling', 0.25)
        self.gripper_velocity_scaling = self._scaling_param(
            '~gripper_velocity_scaling', self.velocity_scaling)
        self.gripper_acceleration_scaling = self._scaling_param(
            '~gripper_acceleration_scaling', self.acceleration_scaling)
        self.arm_planner_id = rospy.get_param(
            '~arm_planner_id', 'RRTConnectkConfigDefault')
        self.arm_planning_time = self._positive_param(
            '~arm_planning_time_s', 2.0)
        self.allow_replanning = bool(
            rospy.get_param('~allow_replanning', True))
        self.depth_min = self._positive_param('~depth_min_m', 0.12)
        self.depth_max = self._positive_param('~depth_max_m', 1.50)
        if self.depth_min >= self.depth_max:
            raise ValueError('depth_min_m must be below depth_max_m')
        self.memorize_grasp_coords = rospy.get_param(
            '~memorize_grasp_coords', True)
        self.memorized_grasp_base = {}
        self.depth_sample_radius_px = int(
            rospy.get_param('~depth_sample_radius_px', 2))
        if self.depth_sample_radius_px < 0:
            raise ValueError('depth_sample_radius_px must not be negative')
        self.min_depth_samples = int(rospy.get_param('~min_depth_samples', 1))
        if self.min_depth_samples < 1:
            raise ValueError('min_depth_samples must be at least 1')
        self.stable_frames = int(rospy.get_param('~stable_frames', 4))
        if self.stable_frames < 2:
            raise ValueError('stable_frames must be at least 2')
        self.pixel_tolerance = self._positive_param(
            '~stable_pixel_tolerance', 12.0)
        self.depth_tolerance = self._positive_param(
            '~stable_depth_tolerance_m', 0.025)
        self.min_contour_area = self._positive_param('~min_contour_area', 500.0)
        self.grasp_check_threshold = int(
            rospy.get_param('~grasp_check_threshold', 24))
        self.servo_id = int(rospy.get_param('~gripper_servo_id', 7))
        self.grasp_check_service = rospy.get_param(
            '~grasp_check_service', 'get_servo_info')

        self.hsv_ranges = self._load_hsv_ranges(
            rospy.get_param('~hsv_ranges', None))
        self.bridge = CvBridge()
        self.lock = threading.Lock()
        self.camera_info = None
        self.history = {
            color: deque(maxlen=self.stable_frames) for color in COLORS
        }
        self.last_target_issues = {
            color: 'no camera frame processed yet' for color in COLORS
        }
        self.state_pub = rospy.Publisher('~state', String, queue_size=1, latch=True)
        self.test_step_pub = rospy.Publisher(
            '~test_step', String, queue_size=1, latch=True)
        self.test_confirmation_event = threading.Event()
        self.test_confirmation_lock = threading.Lock()
        self.test_confirmation_pending = False
        if self.single_grasp_test:
            self.test_confirmation_service = rospy.Service(
                '~confirm_step', Trigger, self._confirm_test_step)
        self.debug_pub = rospy.Publisher('~debug_image', Image, queue_size=1)
        self.mask_pub = rospy.Publisher('~mask_image', Image, queue_size=1)
        self.detections_pub = rospy.Publisher(
            '~detections', String, queue_size=1)
        self.state = 'STARTING'

        image_topic = rospy.get_param('~image_topic', '/camera/color/image_raw')
        if self.vision_only:
            self.image_sub = rospy.Subscriber(
                image_topic, Image, self._color_only_callback, queue_size=1)
            self.state = 'VISION_ONLY'
            return

        self.tf_buffer = tf2_ros.Buffer(cache_time=rospy.Duration(10.0))
        self.tf_listener = tf2_ros.TransformListener(self.tf_buffer)
        self.info_sub = rospy.Subscriber(
            rospy.get_param('~camera_info_topic', '/camera/color/camera_info'),
            CameraInfo, self._camera_info_callback, queue_size=1)
        depth_topic = rospy.get_param(
            '~depth_topic', '/camera/aligned_depth_to_color/image_raw')
        color_sub = message_filters.Subscriber(image_topic, Image)
        depth_sub = message_filters.Subscriber(depth_topic, Image)
        self.image_sync = message_filters.ApproximateTimeSynchronizer(
            [color_sub, depth_sub], queue_size=5, slop=0.08)
        self.image_sync.registerCallback(self._image_callback)

        if self.depth_position_only:
            self.state = 'DEPTH_POSITION_ONLY'
            return

        if self.rotate_base_for_placement:
            if self.placement_fixed_frame == self.base_frame:
                raise ValueError(
                    'placement_fixed_frame must be fixed in the world, not base_frame')
            self.turn_client = actionlib.SimpleActionClient(
                self.turn_action_name, TurnBodyDegreeAction)
            if not self.turn_client.wait_for_server(
                    rospy.Duration(self.turn_action_wait)):
                raise RuntimeError(
                    'base turn action server {} is unavailable'.format(
                        self.turn_action_name))

        moveit_commander.roscpp_initialize(sys.argv)
        self.arm = moveit_commander.MoveGroupCommander(
            rospy.get_param('~arm_group', 'sagittarius_arm'))
        self.gripper = moveit_commander.MoveGroupCommander(
            rospy.get_param('~gripper_group', 'sagittarius_gripper'))
        arm_named_targets = self.arm.get_named_targets()
        for pose_name in (
                self.home_pose_name, self.initial_pose_name,
                self.observation_pose_name):
            if pose_name not in arm_named_targets:
                raise ValueError(
                    'arm named pose {!r} is missing from the SRDF'.format(
                        pose_name))
        gripper_named_targets = self.gripper.get_named_targets()
        for target_name in ('open', 'close'):
            if target_name not in gripper_named_targets:
                raise ValueError(
                    'gripper named target {!r} is missing from the SRDF'.format(
                        target_name))
        self.arm.set_pose_reference_frame(self.base_frame)
        self.arm.set_planner_id(self.arm_planner_id)
        self.arm.set_planning_time(self.arm_planning_time)
        self.arm.allow_replanning(self.allow_replanning)
        self.arm.set_max_velocity_scaling_factor(self.velocity_scaling)
        self.arm.set_max_acceleration_scaling_factor(self.acceleration_scaling)
        self.gripper.set_max_velocity_scaling_factor(
            self.gripper_velocity_scaling)
        self.gripper.set_max_acceleration_scaling_factor(
            self.gripper_acceleration_scaling)
        self.end_effector_link = rospy.get_param(
            '~end_effector_link', 'sgr532/link_grasping_frame')
        if self.end_effector_link:
            self.arm.set_end_effector_link(self.end_effector_link)
        if self.single_grasp_test:
            self.display_trajectory_pub = rospy.Publisher(
                rospy.get_param(
                    '~display_trajectory_topic',
                    'move_group/display_planned_path'),
                DisplayTrajectory, queue_size=1, latch=True)

        rospy.wait_for_service(self.grasp_check_service, timeout=10.0)
        self.grasp_check = rospy.ServiceProxy(
            self.grasp_check_service, ServoRtInfo)
        self.grasp_check_request = ServoRtInfoRequest(servo_id=self.servo_id)
        self._validate_motion_targets()
        if self.single_grasp_test:
            rospy.loginfo(
                'Validated supervised single-cube task: color=%s place=pos%s',
                self.test_color, self.test_position)
        else:
            rospy.loginfo(
                'Validated random task: colors=%s places=%s',
                ' -> '.join(self.color_order), ' -> '.join(self.place_order))

    @staticmethod
    def _required_positive_or_finite(value, label):
        if value is None:
            raise ValueError('{} must be calibrated before running'.format(label))
        if isinstance(value, str) and value.strip().upper() == 'UNCONFIGURED':
            raise ValueError(
                '{} must be calibrated before running (replace UNCONFIGURED)'.format(label))
        try:
            number = float(value)
        except (TypeError, ValueError):
            raise ValueError('{} must be a finite number'.format(label))
        if not math.isfinite(number):
            raise ValueError('{} must be a finite number'.format(label))
        return number

    @classmethod
    def _positive_param(cls, name, default):
        value = cls._required_positive_or_finite(
            rospy.get_param(name, default), name.lstrip('~'))
        if value <= 0:
            raise ValueError('{} must be greater than zero'.format(name.lstrip('~')))
        return value

    @classmethod
    def _scaling_param(cls, name, default):
        value = cls._positive_param(name, default)
        if value > 1:
            raise ValueError('{} must be at most 1'.format(name.lstrip('~')))
        return value

    @classmethod
    def _trim_fraction_param(cls, name, default):
        raw = rospy.get_param(name, default)
        try:
            value = float(raw)
        except (TypeError, ValueError):
            raise ValueError('{} must be a finite number'.format(name.lstrip('~')))
        if not 0.0 <= value < 0.5:
            raise ValueError(
                '{} must be in [0, 0.5)'.format(name.lstrip('~')))
        return value

    @staticmethod
    def _load_drop_zones(value):
        if not isinstance(value, dict):
            raise ValueError('drop_zones must define calibrated XYZ points for 1, 2, 3')
        zones = {}
        for position in POSITIONS:
            if position not in value:
                raise ValueError('drop_zones is missing position {}'.format(position))
            zones[position] = parse_vector(
                value[position], 'drop_zones.{}'.format(position))
        return zones

    @staticmethod
    def _load_orientation(value, label='grasp_orientation_xyzw'):
        if not isinstance(value, (list, tuple)) or len(value) != 4:
            raise ValueError('{} must be a calibrated quaternion'.format(label))
        if any(isinstance(component, str) and
               component.strip().upper() == 'UNCONFIGURED'
               for component in value):
            raise ValueError(
                '{} must be calibrated before running'.format(label))
        try:
            orientation = tuple(float(component) for component in value)
        except (TypeError, ValueError):
            raise ValueError(
                '{} must be a calibrated quaternion'.format(label))
        if any(not math.isfinite(component) for component in orientation):
            raise ValueError(
                '{} must contain finite values'.format(label))
        norm = math.sqrt(sum(component * component for component in orientation))
        if norm < 1e-6:
            raise ValueError(
                '{} must not be a zero quaternion'.format(label))
        return tuple(component / norm for component in orientation)

    @staticmethod
    def _load_hsv_ranges(value):
        if not isinstance(value, dict):
            raise ValueError('hsv_ranges must define HSV lower and upper bounds')
        parsed = {}
        for color in COLORS:
            ranges = value.get(color)
            if not isinstance(ranges, list) or not ranges:
                raise ValueError('hsv_ranges.{} must contain at least one range'.format(color))
            parsed[color] = []
            for bounds in ranges:
                if not isinstance(bounds, (list, tuple)) or len(bounds) != 2:
                    raise ValueError('each HSV range must contain lower and upper bounds')
                lower = parse_vector(bounds[0], 'HSV lower bound')
                upper = parse_vector(bounds[1], 'HSV upper bound')
                if any(component < 0 for component in lower + upper):
                    raise ValueError('HSV bounds cannot be negative')
                if lower[0] > 180 or upper[0] > 180 or any(
                        component > 255 for component in lower[1:] + upper[1:]):
                    raise ValueError('HSV bounds exceed OpenCV 8-bit HSV limits')
                if any(low > high for low, high in zip(lower, upper)):
                    raise ValueError('HSV lower bounds must not exceed upper bounds')
                parsed[color].append((
                    np.asarray(lower, dtype=np.uint8),
                    np.asarray(upper, dtype=np.uint8)))
        return parsed

    def _inside_workspace(self, point):
        return all(low <= coordinate <= high for coordinate, low, high in zip(
            point, self.workspace_min, self.workspace_max))

    def _validate_motion_targets(self):
        for position, point in self.drop_zones.items():
            place_contact = (point[0], point[1], point[2] + self.place_z_offset)
            if self.rotate_base_for_placement:
                place_contact = self._point_after_base_rotation(
                    place_contact, self.base_turn_degrees)
            place_approach = (place_contact[0], place_contact[1],
                              place_contact[2] + self.pregrasp_height)
            place_retreat = (place_contact[0], place_contact[1],
                             place_contact[2] + self.lift_height)
            if (not self._inside_workspace(place_contact) or
                    not self._inside_workspace(place_approach) or
                    not self._inside_workspace(place_retreat)):
                raise ValueError(
                    'drop zone {} after the configured base turn, or its '
                    'approach/retreat, is outside workspace_bounds: {}'.format(
                        position, place_contact))

    @staticmethod
    def _point_after_base_rotation(point, degrees):
        return point_in_base_after_rotation(point, degrees)

    def _set_state(self, state, message=None):
        self.state = state
        self.state_pub.publish(String(data=state))
        if message:
            rospy.loginfo('[%s] %s', state, message)

    def _confirm_test_step(self, _request):
        with self.test_confirmation_lock:
            if not self.test_confirmation_pending:
                return TriggerResponse(
                    success=False,
                    message='No test step is currently waiting for confirmation')
            self.test_confirmation_pending = False
            self.test_confirmation_event.set()
        return TriggerResponse(success=True, message='Step confirmation accepted')

    def _wait_for_test_confirmation(self, description):
        if not self.single_grasp_test:
            return
        with self.test_confirmation_lock:
            self.test_confirmation_event.clear()
            self.test_confirmation_pending = True
        prompt = (
            'Review the planned step, ensure the workspace is clear, then call '
            '/sgr532/vision_grasp_node/confirm_step to execute: {}'.format(
                description))
        self.test_step_pub.publish(String(data=prompt))
        rospy.logwarn('%s', prompt)
        timeout = self._positive_param('~test_confirmation_timeout_s', 60.0)
        if not self.test_confirmation_event.wait(timeout):
            with self.test_confirmation_lock:
                self.test_confirmation_pending = False
            raise RuntimeError(
                'operator did not confirm test step within {:.1f}s: {}'.format(
                    timeout, description))

    def _camera_info_callback(self, message):
        if (len(message.K) != 9 or
                any(not math.isfinite(value) for value in message.K) or
                any(not math.isfinite(value) for value in message.D) or
                message.K[0] <= 0 or message.K[4] <= 0 or
                not message.header.frame_id):
            rospy.logwarn_throttle(5.0, 'Ignoring invalid D435 camera calibration info')
            return
        if message.distortion_model not in ('', 'plumb_bob', 'rational_polynomial'):
            rospy.logwarn_throttle(
                5.0, 'Unsupported CameraInfo distortion model: %s',
                message.distortion_model)
            return
        if message.D and len(message.D) not in (4, 5, 8, 12, 14):
            rospy.logwarn_throttle(
                5.0, 'Unsupported CameraInfo distortion coefficient count: %d',
                len(message.D))
            return
        with self.lock:
            self.camera_info = message

    def _color_only_callback(self, color_message):
        try:
            color_image = self.bridge.imgmsg_to_cv2(color_message, 'bgr8')
        except CvBridgeError as error:
            rospy.logwarn_throttle(5.0, 'Skipping invalid color frame: %s', error)
            return
        self._process_color_image(color_message, color_image, None)

    def _image_callback(self, color_message, depth_message):
        try:
            color_image = self.bridge.imgmsg_to_cv2(color_message, 'bgr8')
            if depth_message.encoding == '16UC1':
                depth_image = self.bridge.imgmsg_to_cv2(depth_message, '16UC1')
                depth_image = depth_image.astype(np.float32) * 0.001
            elif depth_message.encoding == '32FC1':
                depth_image = self.bridge.imgmsg_to_cv2(depth_message, '32FC1')
            else:
                raise ValueError('unsupported aligned depth encoding: {}'.format(
                    depth_message.encoding))
        except (CvBridgeError, ValueError) as error:
            rospy.logwarn_throttle(5.0, 'Skipping invalid D435 frame: %s', error)
            with self.lock:
                for samples in self.history.values():
                    samples.clear()
            return
        self._process_color_image(color_message, color_image, depth_image)

    def _process_color_image(self, color_message, color_image, depth_image):
        if (depth_image is not None and
                color_image.shape[:2] != depth_image.shape[:2]):
            rospy.logwarn_throttle(
                5.0, 'Color and aligned-depth image dimensions differ')
            with self.lock:
                for samples in self.history.values():
                    samples.clear()
            return
        if color_image.ndim != 3 or color_image.shape[2] != 3:
            rospy.logwarn_throttle(5.0, 'D435 color image has unexpected dimensions')
            with self.lock:
                for samples in self.history.values():
                    samples.clear()
            return
        if depth_image is not None and depth_image.ndim != 2:
            rospy.logwarn_throttle(5.0, 'D435 depth image has unexpected dimensions')
            with self.lock:
                for samples in self.history.values():
                    samples.clear()
            return

        hsv = cv2.cvtColor(color_image, cv2.COLOR_BGR2HSV)
        annotated = color_image.copy()
        mask_preview = np.zeros_like(color_image)
        found = {}
        regions = find_color_contours(
            hsv, self.hsv_ranges, self.min_contour_area)
        color_bgr = {
            'red': (0, 0, 255),
            'blue': (255, 0, 0),
            'green': (0, 255, 0),
        }
        output_detections = []
        frame_issues = {
            color: 'target color not detected in latest image'
            for color in COLORS
        }
        for detection in regions:
            color = detection['color']
            pixel_x, pixel_y = detection['u'], detection['v']
            contour = detection['contour']
            color_value = color_bgr.get(color, (255, 255, 255))
            cv2.drawContours(annotated, [contour], -1, color_value, 2)
            cv2.drawContours(mask_preview, [contour], -1, color_value, thickness=-1)
            cv2.circle(annotated, (pixel_x, pixel_y), 4, (255, 255, 255), -1)
            cv2.putText(
                annotated, '{} ({},{}) A={:.0f}'.format(
                    color, pixel_x, pixel_y, detection['area_px']),
                (pixel_x + 8, pixel_y - 8), cv2.FONT_HERSHEY_SIMPLEX,
                0.45, color_value, 1)
            output_detections.append({
                'color': color,
                'u': pixel_x,
                'v': pixel_y,
                'area_px': detection['area_px'],
                'depth_valid': False,
            })

        with self.lock:
            camera_info = self.camera_info
        calibration_matches = (
            depth_image is not None and camera_info is not None and
            camera_info.width == color_image.shape[1] and
            camera_info.height == color_image.shape[0])
        if depth_image is None:
            rospy.logwarn_throttle(5.0, 'Depth disabled; publishing 2D detections only')
        elif camera_info is None:
            rospy.logwarn_throttle(5.0, 'Waiting for D435 camera_info; 2D detections remain available')
        elif not calibration_matches:
            rospy.logwarn_throttle(
                5.0, 'D435 camera_info resolution does not match color image; 2D detections remain available')
        if not calibration_matches:
            error = ('depth_not_subscribed' if depth_image is None else
                     'camera_info_unavailable_or_resolution_mismatch')
            for output in output_detections:
                output['depth_error'] = error
                frame_issues[output['color']] = error

        if calibration_matches:
            # For manipulation, retain the largest valid-depth candidate of
            # each color. Keep 3D coordinates in the camera optical frame;
            # TF conversion to the arm frame remains a separate operation.
            for detection, output in zip(regions, output_detections):
                color = detection['color']
                # Use the bounding-box center (float) rather than the integer
                # contour-moment center so pixel precision is kept during
                # deprojection. Bounding-box centres are also more stable for
                # cubes whose contour has been slightly eroded by HSV
                # thresholding.
                bbox_u = detection['bbox_center_u']
                bbox_v = detection['bbox_center_v']
                contour = detection['contour']
                try:
                    # Sample depth across the entire visible contour face
                    # rather than a tiny window at one pixel. Trimming the
                    # most extreme 15% per side rejects reflective D435
                    # outliers without biasing the true cube surface depth.
                    depth_m = sample_depth_in_contour(
                        depth_image, contour,
                        min_depth_m=self.depth_min,
                        max_depth_m=self.depth_max,
                        min_samples=self.min_depth_samples * 5,
                        trim_fraction=self.depth_trim_fraction)
                    x, y, z = deproject_pixel(
                        bbox_u, bbox_v, depth_m, camera_info.K,
                        camera_info.D)
                except ValueError as error:
                    output['depth_error'] = str(error)
                    if (frame_issues[color] and
                            frame_issues[color].startswith(
                                'target color not detected')):
                        frame_issues[color] = str(error)
                    continue
                output['depth_valid'] = True
                frame_issues[color] = None
                output['depth_m'] = depth_m
                output['camera_frame_id'] = camera_info.header.frame_id
                output['xyz_camera_m'] = {'x': x, 'y': y, 'z': z}
                try:
                    base_x, base_y, base_z = self._transform_camera_point(
                        camera_info.header.frame_id, (x, y, z),
                        stamp=color_message.header.stamp)
                    output['base_frame_id'] = self.base_frame
                    output['xyz_base_m'] = {
                        'x': base_x, 'y': base_y, 'z': base_z}
                except (tf2_ros.TransformException, RuntimeError) as error:
                    output['tf_error'] = str(error)
                cv2.putText(
                    annotated, 'XYZ=({:.2f},{:.2f},{:.2f})'.format(x, y, z),
                    (detection['u'] + 8, detection['v'] + 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, color_value, 1)
                point = (x, y, z)
                candidate = (
                    detection['area_px'], bbox_u, bbox_v, depth_m, point)
                if color not in found or candidate[0] > found[color][0]:
                    found[color] = candidate

        with self.lock:
            self.last_target_issues = frame_issues
            for color, samples in self.history.items():
                if color in found:
                    _, bbox_u, bbox_v, depth_m, point = found[color]
                    samples.append((bbox_u, bbox_v, depth_m, point))
                else:
                    samples.clear()

        try:
            detection_message = String(data=json.dumps({
                'stamp': color_message.header.stamp.to_sec(),
                'frame_id': color_message.header.frame_id,
                'objects': output_detections,
            }, sort_keys=True))
            self.detections_pub.publish(detection_message)
            if depth_image is not None:
                valid_detections = [
                    detection for detection in output_detections
                    if detection['depth_valid']]
                if valid_detections:
                    rospy.loginfo_throttle(
                        1.0, 'Camera-frame XYZ (meters): %s',
                        json.dumps(valid_detections, sort_keys=True))
                base_detections = [
                    detection for detection in valid_detections
                    if 'xyz_base_m' in detection]
                if base_detections:
                    rospy.loginfo_throttle(
                        1.0, 'Base-frame XYZ in %s (meters): %s',
                        self.base_frame,
                        json.dumps(base_detections, sort_keys=True))
                tf_errors = [
                    '{}: {}'.format(detection['color'], detection['tf_error'])
                    for detection in valid_detections
                    if 'tf_error' in detection]
                if tf_errors:
                    rospy.logwarn_throttle(
                        2.0, 'Could not transform detections to %s: %s',
                        self.base_frame, '; '.join(tf_errors))
                invalid_colors = [
                    detection['color'] for detection in output_detections
                    if not detection['depth_valid']]
                if invalid_colors:
                    rospy.logwarn_throttle(
                        2.0, 'No valid depth for detected targets: %s',
                        ', '.join(invalid_colors))
            debug_message = self.bridge.cv2_to_imgmsg(annotated, encoding='bgr8')
            debug_message.header = color_message.header
            self.debug_pub.publish(debug_message)
            mask_message = self.bridge.cv2_to_imgmsg(mask_preview, encoding='bgr8')
            mask_message.header = color_message.header
            self.mask_pub.publish(mask_message)
        except CvBridgeError as error:
            rospy.logwarn_throttle(5.0, 'Could not publish debug image: %s', error)

    def _stable_camera_point(self, color):
        with self.lock:
            samples = list(self.history[color])
            camera_info = self.camera_info
        if len(samples) < self.stable_frames:
            return None
        pixels = [(sample[0], sample[1]) for sample in samples]
        depths = [sample[2] for sample in samples]
        if max(math.hypot(x - pixels[0][0], y - pixels[0][1])
               for x, y in pixels) > self.pixel_tolerance:
            return None
        if max(depths) - min(depths) > self.depth_tolerance:
            return None
        xyz = tuple(
            float(np.mean([sample[3][axis] for sample in samples]))
            for axis in range(3))
        return camera_info.header.frame_id, xyz

    def _wait_for_target(self, color):
        rospy.loginfo('Waiting for a stable %s cube detection', color)
        deadline = time.monotonic() + self.target_wait_timeout
        rate = rospy.Rate(20)
        while not rospy.is_shutdown() and time.monotonic() < deadline:
            target = self._stable_camera_point(color)
            if target is not None:
                return target
            rate.sleep()
        if rospy.is_shutdown():
            raise RuntimeError('ROS shutdown while waiting for {}'.format(color))
        with self.lock:
            last_issue = self.last_target_issues[color]
        if last_issue and not last_issue.startswith('target color not detected'):
            raise RuntimeError(
                'no usable {} target within {:.1f}s; last depth/localization '
                'issue: {}'.format(
                    color, self.target_wait_timeout, last_issue))
        raise RuntimeError(
            'no stable {} cube detected within {:.1f}s; last image: {}'.format(
                color, self.target_wait_timeout, last_issue))

    def _transform_to_base(self, frame_id, xyz):
        # ``xyz`` from the depth pipeline is a point on the cube's visible
        # TOP face (depth measures how far that surface is from the camera).
        # We want to grasp the cube's geometric centre, which is a
        # cube_height/2 step DOWN from the top face along the base Z axis.
        # In the ROS base_link frame Z points upwards, so subtracting
        # cube_height/2 lowers the grasp point by half the cube thickness.
        transformed = self._transform_camera_point(frame_id, xyz)
        z_grasp = transformed[2] - self.cube_height / 2.0 + self.grasp_z_offset
        result = (
            transformed[0] + self.grasp_x_offset,
            transformed[1] + self.grasp_y_offset,
            z_grasp)
        if not self._inside_workspace(result):
            raise RuntimeError(
                'transformed grasp target is outside workspace_bounds: {}'.format(result))
        approach = (result[0], result[1], result[2] + self.pregrasp_height)
        lift = (result[0], result[1], result[2] + self.lift_height)
        if not self._inside_workspace(approach) or not self._inside_workspace(lift):
            raise RuntimeError('grasp approach or lift exceeds workspace_bounds')
        return result

    def _transform_point(self, source_frame, target_frame, xyz, stamp=None):
        if not source_frame:
            raise RuntimeError('point has no source frame id')
        point = PointStamped()
        point.header.frame_id = source_frame
        point.header.stamp = stamp if stamp is not None else rospy.Time(0)
        point.point.x, point.point.y, point.point.z = xyz
        transformed = self.tf_buffer.transform(
            point, target_frame, rospy.Duration(2.0))
        result = (transformed.point.x, transformed.point.y, transformed.point.z)
        if not all(math.isfinite(coordinate) for coordinate in result):
            raise RuntimeError('TF produced a non-finite target coordinate')
        return result

    def _transform_camera_point(self, frame_id, xyz, stamp=None,
                                target_frame=None):
        if not frame_id:
            raise RuntimeError('camera calibration has no optical frame id')
        return self._transform_point(
            frame_id, target_frame or self.base_frame, xyz, stamp)

    def _capture_fixed_drop_zones(self):
        self.fixed_drop_zones = {
            position: self._transform_point(
                self.base_frame, self.placement_fixed_frame, point)
            for position, point in self.drop_zones.items()
        }
        rospy.loginfo(
            'Captured numbered placement zones in fixed frame %s: %s',
            self.placement_fixed_frame, self.fixed_drop_zones)

    def _drop_zone_in_current_base(self, position):
        if self.fixed_drop_zones is None:
            raise RuntimeError(
                'placement zones were not captured in the fixed frame')
        return self._transform_point(
            self.placement_fixed_frame, self.base_frame,
            self.fixed_drop_zones[position])

    def _verify_placement(self, color, position):
        self._clear_target_history(color)
        camera_frame, camera_point = self._wait_for_target(color)
        observed = self._transform_camera_point(
            camera_frame, camera_point,
            target_frame=self.placement_fixed_frame)
        if self.fixed_drop_zones is None:
            raise RuntimeError(
                'placement zones were not captured in the fixed frame')
        expected = self.fixed_drop_zones[position]
        error = math.hypot(observed[0] - expected[0], observed[1] - expected[1])
        if error > self.place_verify_tolerance:
            raise RuntimeError(
                '{} cube observed {:.3f}m from zone {}'.format(
                    color, error, position))
        rospy.loginfo(
            '%s cube verified in pos%s (%.3fm XY error)',
            color, position, error)

    def _pose(self, xyz, orientation=None):
        pose = Pose()
        pose.position.x, pose.position.y, pose.position.z = xyz
        orientation = orientation or self.grasp_orientation
        (pose.orientation.x, pose.orientation.y,
         pose.orientation.z, pose.orientation.w) = orientation
        return pose

    def _move_to(self, xyz, state, label, orientation=None):
        if not self._inside_workspace(xyz):
            raise RuntimeError('{} is outside workspace_bounds: {}'.format(label, xyz))
        rospy.loginfo('[%s] %s: %s', state, label, xyz)
        self.arm.set_start_state_to_current_state()
        self.arm.set_pose_target(
            self._pose(xyz, orientation), self.end_effector_link)
        try:
            if self.single_grasp_test:
                planned, trajectory = self._plan_test_motion(
                    self.arm, '{} to {}'.format(state, label))
                self._wait_for_test_confirmation(
                    '{}; trajectory planned successfully'.format(label))
                success = self.arm.execute(trajectory, wait=True)
            else:
                success = self.arm.go(wait=True)
        finally:
            self.arm.stop()
            self.arm.clear_pose_targets()
        if not success:
            raise RuntimeError('MoveIt! failed to reach {}'.format(label))

    def _plan_test_motion(self, group, label):
        result = group.plan()
        if not isinstance(result, tuple) or len(result) < 2:
            raise RuntimeError(
                'unexpected MoveIt! plan result while planning {}'.format(label))
        planned, trajectory = result[0], result[1]
        joint_points = getattr(
            getattr(trajectory, 'joint_trajectory', None), 'points', [])
        multi_dof_points = getattr(
            getattr(trajectory, 'multi_dof_joint_trajectory', None),
            'points', [])
        if not planned or not (joint_points or multi_dof_points):
            raise RuntimeError('MoveIt! could not plan {}'.format(label))
        display = DisplayTrajectory()
        display.trajectory_start = self.arm.get_current_state()
        display.trajectory.append(trajectory)
        self.display_trajectory_pub.publish(display)
        return planned, trajectory

    def _move_named_arm_pose(self, pose_name, label):
        rospy.loginfo('Moving arm to %s pose %r', label, pose_name)
        self.arm.set_start_state_to_current_state()
        self.arm.set_named_target(pose_name)
        try:
            if self.single_grasp_test:
                _, trajectory = self._plan_test_motion(
                    self.arm, '{} pose {!r}'.format(label, pose_name))
                self._wait_for_test_confirmation(
                    '{} pose {!r}'.format(label, pose_name))
                success = self.arm.execute(trajectory, wait=True)
            else:
                success = self.arm.go(wait=True)
        finally:
            self.arm.stop()
            self.arm.clear_pose_targets()
        if not success:
            raise RuntimeError(
                'MoveIt! failed to reach {} pose {!r}'.format(label, pose_name))

    @staticmethod
    def _verify_named_joint_state(group, target_name, tolerance, label):
        target = group.get_named_target_values(target_name)
        joints = group.get_active_joints()
        current = group.get_current_joint_values()
        if len(joints) != len(current):
            raise RuntimeError(
                'cannot verify {}: current joint state length does not match '
                'the MoveIt! group'.format(label))
        deviations = []
        for joint, actual in zip(joints, current):
            if joint not in target:
                raise RuntimeError(
                    'cannot verify {}: named target {!r} has no value for '
                    'joint {}'.format(label, target_name, joint))
            difference = abs(float(actual) - float(target[joint]))
            deviations.append((joint, difference))
        outside_tolerance = [
            '{}={:.3f}rad'.format(joint, difference)
            for joint, difference in deviations if difference > tolerance
        ]
        if outside_tolerance:
            raise RuntimeError(
                'expected initial {} state {!r} (tolerance {:.3f}rad); '
                'joint deviations: {}'.format(
                    label, target_name, tolerance,
                    ', '.join(outside_tolerance)))

    def _verify_initial_configuration(self):
        self._verify_named_joint_state(
            self.arm, self.initial_pose_name, self.initial_state_tolerance,
            'arm')
        self._verify_named_joint_state(
            self.gripper, 'open', self.initial_state_tolerance,
            'open gripper')
        rospy.loginfo(
            'Verified initial configuration: arm=%s, gripper=open',
            self.initial_pose_name)

    def _move_to_observation_pose(self):
        if (self.state == 'WAITING_FOR_TASK' and
                self.observation_pose_name == self.initial_pose_name):
            rospy.loginfo(
                'Already at verified observation pose %r; keeping the arm '
                'stationary for initial vision detection',
                self.observation_pose_name)
            return
        self._move_named_arm_pose(
            self.observation_pose_name, 'observation/safe')

    @staticmethod
    def _normalize_angle_deg(angle):
        while angle > 180.0:
            angle -= 360.0
        while angle < -180.0:
            angle += 360.0
        return angle

    def _get_base_yaw_deg(self):
        transform = self.tf_buffer.lookup_transform(
            self.placement_fixed_frame, self.base_frame, rospy.Time(0),
            rospy.Duration(2.0))
        quaternion = transform.transform.rotation
        import tf.transformations as _tf_trans
        yaw = _tf_trans.euler_from_quaternion([
            quaternion.x, quaternion.y, quaternion.z, quaternion.w])[2]
        return math.degrees(yaw)

    def _record_initial_base_yaw(self):
        if self.initial_base_yaw_deg is None:
            self.initial_base_yaw_deg = self._get_base_yaw_deg()
            self.target_accumulated_yaw_deg = 0.0
            rospy.loginfo(
                'Recorded initial base yaw (odom→base): %.2f degrees',
                self.initial_base_yaw_deg)

    def _execute_base_turn_action(self, degrees, label):
        goal = TurnBodyDegreeGoal()
        goal.source = 'spark_vision_grasp'
        goal.is_const_vel = True
        goal.goal_degree = degrees
        goal.const_rot_vel = self.base_turn_speed
        goal.name = 'spark_vision_grasp'
        rospy.loginfo('Base rotation %s: %.1f degrees (const vel)', label, degrees)
        self._wait_for_test_confirmation(
            'rotate base {} by {:.1f} degrees'.format(label, degrees))
        self.turn_client.send_goal(goal)
        if not self.turn_client.wait_for_result(
                rospy.Duration(self.base_turn_timeout)):
            self.turn_client.cancel_goal()
            self.turn_client.wait_for_result(rospy.Duration(2.0))
            raise RuntimeError(
                'base rotation {} timed out after {:.1f}s'.format(
                    label, self.base_turn_timeout))
        state = self.turn_client.get_state()
        if state != GoalStatus.SUCCEEDED:
            raise RuntimeError(
                'base rotation {} failed (action state {})'.format(label, state))

    def _rotate_base(self, degrees, label):
        if not self.rotate_base_for_placement:
            return
        self._record_initial_base_yaw()
        if not self.turn_client.wait_for_server(
                rospy.Duration(self.turn_action_wait)):
            raise RuntimeError(
                'base turn action server {} disappeared before {}'.format(
                    self.turn_action_name, label))

        self.base_requires_manual_recovery = True
        self.target_accumulated_yaw_deg += degrees

        self._execute_base_turn_action(degrees, label)
        rospy.sleep(self.base_turn_settle_time)

        actual_yaw_deg = self._get_base_yaw_deg()
        expected_yaw_deg = self._normalize_angle_deg(
            self.initial_base_yaw_deg + self.target_accumulated_yaw_deg)
        error_deg = self._normalize_angle_deg(
            actual_yaw_deg - expected_yaw_deg)

        rospy.logwarn(
            'Base rotation result [%s]: commanded=%+.1f°, '
            'accumulated_target=%+.1f°, actual_yaw=%.2f°, '
            'expected_yaw=%.2f°, error=%+.2f°',
            label, degrees, self.target_accumulated_yaw_deg,
            actual_yaw_deg, expected_yaw_deg, error_deg)

        # Hard safety stop only for wildly wrong rotations. Constant-velocity
        # mode always has some inertia overshoot (typically 5-15°), but as
        # long as the odom TF tree is intact the downstream placement code
        # (``_drop_zone_in_current_base``) transforms *live* odom-fixed
        # drop-zone coordinates back through the latest odom→base TF, which
        # includes the overshoot automatically. Only an error far above the
        # expected overshoot range means something is genuinely broken (e.g.
        # odom reset, robot picked up, ...).
        if abs(error_deg) > self.base_yaw_compensation_max_deg:
            raise RuntimeError(
                'base rotation {} error {:.1f}° exceeds the hard safety '
                'threshold {:.1f}°; stopping immediately because the odom/TF '
                'tree is likely corrupted'.format(
                    label, error_deg,
                    self.base_yaw_compensation_max_deg))

        if self.target_accumulated_yaw_deg == 0.0:
            self.base_requires_manual_recovery = False

    def _parallel_arm_and_base(self, arm_motion_fn, base_turn_degrees,
                                base_label):
        arm_error = None
        base_error = None

        def _run_arm():
            nonlocal arm_error
            try:
                arm_motion_fn()
            except Exception as exc:
                arm_error = str(exc)

        def _run_base():
            nonlocal base_error
            try:
                self._rotate_base(base_turn_degrees, base_label)
            except Exception as exc:
                base_error = str(exc)

        t_arm = threading.Thread(target=_run_arm, name='arm-parallel')
        t_base = threading.Thread(target=_run_base, name='base-parallel')
        t_arm.start()
        t_base.start()
        t_arm.join()
        t_base.join()

        if arm_error is None and base_error is None:
            return

        if base_error is None and arm_error is not None:
            rospy.logwarn(
                'Parallel arm + base: arm failed (%s) but base turn '
                'succeeded; retrying arm serially after the base has settled',
                arm_error)
            try:
                arm_motion_fn()
            except Exception as exc:
                raise RuntimeError(
                    'parallel arm failed ({}) and serial retry also '
                    'failed: {}'.format(arm_error, exc))
            rospy.logwarn('Serial arm retry after parallel fallback succeeded')
            return

        if arm_error is None and base_error is not None:
            raise RuntimeError(
                'parallel arm + base: base turn failed: {}'.format(base_error))

        raise RuntimeError(
            'parallel arm + base: both failed; arm={}; base={}'.format(
                arm_error, base_error))

    def _gripper_move(self, target_name, label):
        self.gripper.set_named_target(target_name)
        try:
            if self.single_grasp_test:
                _, trajectory = self._plan_test_motion(
                    self.gripper, 'gripper {}'.format(label))
                self._wait_for_test_confirmation(
                    'gripper {}'.format(label))
                success = self.gripper.execute(trajectory, wait=True)
            else:
                success = self.gripper.go(wait=True)
        finally:
            self.gripper.stop()
        if not success:
            raise RuntimeError('gripper failed to {}'.format(label))

    def _verify_grasp(self):
        response = self.grasp_check(self.grasp_check_request)
        if abs(response.payload) < self.grasp_check_threshold:
            raise RuntimeError('gripper sensor indicates that the cube was not grasped')

    def _clear_target_history(self, color):
        with self.lock:
            self.history[color].clear()

    def _pick_and_place(self, color, position):
        if (self.memorize_grasp_coords and
                color in self.memorized_grasp_base):
            grasp = self.memorized_grasp_base[color]
            self._set_state(
                'RECALL_TARGET',
                'using memorised base-frame coordinates for {} at {}'.format(
                    color, grasp))
        else:
            self._set_state(
                'IDENTIFY_TARGET',
                'looking for {} cube assigned to pos{}'.format(color, position))
            camera_frame, camera_point = self._wait_for_target(color)
            self._set_state(
                'GET_VISION_COORDINATES',
                'got stable {} cube coordinates in {}'.format(color, camera_frame))
            grasp = self._transform_to_base(camera_frame, camera_point)
            if self.memorize_grasp_coords:
                self.memorized_grasp_base[color] = grasp
                rospy.loginfo(
                    'Memorised %s base-frame grasp coordinates: %s '
                    '(subsequent picks of this color will skip vision)',
                    color, grasp)
        self._set_state(
            'PLAN_GRASP',
            'planning approach and grasp for {} at {}'.format(color, grasp))
        self._move_to(
            (grasp[0], grasp[1], grasp[2] + self.pregrasp_height),
            'PREGRASP', '{} pregrasp'.format(color))
        self._set_state('GRASP_AND_LIFT', 'grasping {} cube'.format(color))
        self._move_to(grasp, 'DESCEND', '{} grasp'.format(color))
        self._gripper_move('close', 'close')
        self._verify_grasp()
        self._move_to(
            (grasp[0], grasp[1], grasp[2] + self.lift_height),
            'LIFT', 'lifting {} cube'.format(color))
        self._set_state(
            'TRANSFER_AND_PLACE',
            'turning chassis to place {} in randomized pos{}'.format(
                color, position))
        self._rotate_base(
            self.base_turn_degrees,
            'right toward placement area for {}'.format(color))
        zone = self._drop_zone_in_current_base(position)
        place = (
            zone[0], zone[1], zone[2] + self.place_z_offset)
        self._set_state(
            'TRANSFER_AND_PLACE',
            'moving {} cube to randomized pos{} at current-base {}'.format(
                color, position, place))
        place_approach = (
            place[0], place[1], place[2] + self.pregrasp_height)
        self._move_to(
            place_approach, 'TRANSFER',
            '{} cube to pos{}'.format(color, position),
            self.place_orientation)
        self._move_to(
            place, 'PLACE', 'placing {} in pos{}'.format(color, position),
            self.place_orientation)
        self._set_state(
            'RELEASE_OBJECT', 'opening gripper at pos{}'.format(position))
        self._gripper_move('open', 'open')
        self._clear_target_history(color)
        self._move_to(
            (place[0], place[1], place[2] + self.lift_height),
            'RETREAT', 'retreating from pos{}'.format(position),
            self.place_orientation)
        self._set_state(
            'NEXT_TARGET',
            'returning arm to observation pose AND rotating chassis back '
            'after releasing {}'.format(color))

        def _return_arm_to_observation():
            self._move_to_observation_pose()

        self._parallel_arm_and_base(
            _return_arm_to_observation,
            -self.base_turn_degrees,
            'left back toward the pick area after {}'.format(color))
        if self.verify_placement_visually:
            self._set_state(
                'VERIFY_PLACEMENT',
                'arm is at camera-visible pose and chassis is back; verifying '
                '{} at pos{}'.format(color, position))
            self._verify_placement(color, position)
        else:
            rospy.logwarn(
                'Skipping camera-based placement verification for %s at '
                'pos%s: it is disabled because the camera view does not '
                'reliably include the placement zones; continuing after '
                'successful release and retreat',
                color, position)

    def run(self):
        try:
            if self.single_grasp_test:
                assignments = [(self.test_color, self.test_position)]
                rospy.logwarn(
                    'Starting one-cube supervised test only: color=%s, '
                    'place=pos%s. Each motion/action needs operator confirmation.',
                    self.test_color, self.test_position)
                self._set_state(
                    'WAITING_FOR_TASK',
                    'verifying initial sleep/open configuration before moving '
                    'to observation pose')
                self._verify_initial_configuration()
                self._capture_fixed_drop_zones()
                self._move_to_observation_pose()
                color, position = assignments[0]
                self._pick_and_place(color, position)
                self._set_state(
                    'SINGLE_GRASP_TEST_COMPLETE',
                    '{} cube placed at pos{}'.format(color, position))
                return

            assignments = pair_orders(self.color_order, self.place_order)
            rospy.loginfo(
                'Accepted randomized assignments: %s',
                ' -> '.join('{}:pos{}'.format(color, position)
                            for color, position in assignments))
            self._set_state(
                'WAITING_FOR_TASK',
                'task accepted; verifying initial sleep/open configuration')
            self._verify_initial_configuration()
            self._capture_fixed_drop_zones()
            self._move_to_observation_pose()
            for color, position in assignments:
                if rospy.is_shutdown():
                    raise RuntimeError('ROS shutdown during task execution')
                self._pick_and_place(color, position)
            self._set_state(
                'ALL_COMPLETE_RESET',
                'all cubes placed; returning arm to initial sleep pose')
            self._move_named_arm_pose(
                self.initial_pose_name, 'initial/sleep')
            self._set_state(
                'ALL_COMPLETE_RESET',
                'all cubes placed; arm returned to initial sleep pose')
        except (rospy.ROSException, rospy.ServiceException,
                moveit_commander.MoveItCommanderException,
                tf2_ros.TransformException, RuntimeError, ValueError) as error:
            self.arm.stop()
            self.gripper.stop()
            self.arm.clear_pose_targets()
            error_message = str(error)
            if self.base_requires_manual_recovery:
                error_message += (
                    '; chassis orientation may differ from the starting '
                    'orientation: keep the robot stopped and assess it '
                    'manually before recovery')
            self._set_state('ERROR', error_message)
            rospy.logerr('Task aborted safely: %s', error)
            rospy.signal_shutdown('vision-guided grasp task failed')


def main():
    rospy.init_node('vision_grasp_node')
    try:
        node = VisionGraspNode()
    except (rospy.ROSException, moveit_commander.MoveItCommanderException,
            ValueError, RuntimeError) as error:
        rospy.logfatal('Vision-grasp configuration/startup failed: %s', error)
        return 1
    if node.vision_only:
        node._set_state('VISION_ONLY', 'recognition active; arm motion is disabled')
        rospy.spin()
        return 0
    if node.depth_position_only:
        node._set_state(
            'DEPTH_POSITION_ONLY',
            '3D camera localization active; arm motion is disabled')
        rospy.spin()
        return 0
    node.run()
    return 0 if node.state in (
        'ALL_COMPLETE_RESET', 'SINGLE_GRASP_TEST_COMPLETE') else 1


if __name__ == '__main__':
    raise SystemExit(main())
