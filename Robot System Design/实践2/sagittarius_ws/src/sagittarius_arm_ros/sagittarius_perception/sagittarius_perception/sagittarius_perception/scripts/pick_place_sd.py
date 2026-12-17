#!/usr/bin/env python
# -*- coding: UTF-8 -*-

import copy
import math
import sys

import moveit_commander
import numpy as np
import rospy
import tf.transformations as transformations
from moveit_msgs.msg import DisplayTrajectory

TCP_OFFSET_X = -0.04


class SagittariusMoveitInterface:
    def __init__(self):
        moveit_commander.roscpp_initialize(sys.argv)

        self.moveit_namespace = self._resolve_moveit_namespace()
        self.robot_description_param = (
            self.moveit_namespace + '/robot_description'
            if self.moveit_namespace else 'robot_description')
        rospy.loginfo('MoveIt 命名空间: %s', self.moveit_namespace or '/')
        rospy.loginfo('机器人模型参数: %s', self.robot_description_param)

        self.arm = moveit_commander.MoveGroupCommander(
            'sagittarius_arm',
            robot_description=self.robot_description_param,
            ns=self.moveit_namespace)
        self.gripper = moveit_commander.MoveGroupCommander(
            'sagittarius_gripper',
            robot_description=self.robot_description_param,
            ns=self.moveit_namespace)

        self.end_effector_link = self.arm.get_end_effector_link()
        self.base_frame = self.arm.get_planning_frame()
        self.display_trajectory_pub = rospy.Publisher(
            self.moveit_namespace + '/move_group/display_planned_path'
            if self.moveit_namespace else '/move_group/display_planned_path',
            DisplayTrajectory,
            queue_size=10,
            latch=False)

        self.cartesian_eef_step = rospy.get_param('~cartesian_eef_step', 0.01)
        self.cartesian_jump_threshold = rospy.get_param(
            '~cartesian_jump_threshold', 0.0)
        self.max_cartesian_joint_step = rospy.get_param(
            '~max_cartesian_joint_step', 0.5)
        self.velocity_scale = rospy.get_param('~velocity_scale', 0.45)
        self.acceleration_scale = rospy.get_param('~acceleration_scale', 0.4)
        self.gripper_velocity_scale = rospy.get_param(
            '~gripper_velocity_scale', 0.6)
        self.gripper_acceleration_scale = rospy.get_param(
            '~gripper_acceleration_scale', 0.5)
        self.planning_time = rospy.get_param('~planning_time', 4.0)
        self.planning_attempts = rospy.get_param('~planning_attempts', 4)
        self.position_skip_tolerance = rospy.get_param(
            '~position_skip_tolerance', 0.002)
        self.orientation_skip_tolerance = rospy.get_param(
            '~orientation_skip_tolerance', 0.02)
        self.joint_skip_tolerance = rospy.get_param(
            '~joint_skip_tolerance', 0.01)

        self.arm.allow_replanning(True)
        self.arm.set_planning_time(self.planning_time)
        self.arm.set_num_planning_attempts(self.planning_attempts)
        self.arm.set_pose_reference_frame(self.base_frame)
        self.arm.set_goal_position_tolerance(0.001)
        self.arm.set_goal_orientation_tolerance(0.01)
        self.gripper.set_goal_joint_tolerance(0.001)
        self.arm.set_max_velocity_scaling_factor(self.velocity_scale)
        self.arm.set_max_acceleration_scaling_factor(self.acceleration_scale)
        self.gripper.set_max_velocity_scaling_factor(
            self.gripper_velocity_scale)
        self.gripper.set_max_acceleration_scaling_factor(
            self.gripper_acceleration_scale)

        rospy.loginfo('MoveIt 初始化完成: base=%s, end_effector=%s',
                      self.base_frame, self.end_effector_link)

    @staticmethod
    def _resolve_moveit_namespace():
        configured_namespace = rospy.get_param('~robot_namespace', None)
        if configured_namespace is None:
            configured_namespace = rospy.get_namespace()
        configured_namespace = configured_namespace.strip('/')

        if configured_namespace:
            namespace = '/' + configured_namespace
            if rospy.has_param(namespace + '/robot_description'):
                return namespace

        if rospy.has_param('/robot_description'):
            return ''

        robot_name = rospy.get_param('~robot_name', 'sgr532').strip('/')
        namespace = '/' + robot_name
        if rospy.has_param(namespace + '/robot_description'):
            return namespace

        raise rospy.ROSException(
            '找不到 robot_description。请先启动 MoveIt/机器人描述 launch，'
            '或设置 ~robot_namespace。检查过 /robot_description 和 '
            '%s/robot_description' % namespace)

    def stop_motion(self):
        self.arm.stop()
        self.gripper.stop()
        self.arm.clear_pose_targets()

    def _publish_trajectory(self, plan, start_state=None):
        display = DisplayTrajectory()
        display.trajectory_start = start_state or self.arm.get_current_state()
        display.trajectory.append(plan)
        self.display_trajectory_pub.publish(display)

    def _plan_and_execute(self):
        self.arm.set_start_state_to_current_state()
        result = self.arm.plan()
        if isinstance(result, tuple):
            success, plan = result[0], result[1]
        else:
            plan = result
            success = plan is not None

        if not success or plan is None or not plan.joint_trajectory.points:
            rospy.logerr('机械臂运动规划失败或轨迹为空')
            self.arm.clear_pose_targets()
            return False

        self._publish_trajectory(plan)
        rospy.loginfo('关节空间轨迹点数: %d', len(plan.joint_trajectory.points))
        executed = self.arm.execute(plan, wait=True)
        self.arm.stop()
        self.arm.clear_pose_targets()
        if not executed:
            rospy.logerr('机械臂轨迹执行失败')
            return False
        return True

    def _state_after_trajectory(self, start_state, trajectory):
        end_state = copy.deepcopy(start_state)
        joint_positions = dict(zip(
            trajectory.joint_names,
            trajectory.points[-1].positions))
        positions = list(end_state.joint_state.position)
        for index, joint_name in enumerate(end_state.joint_state.name):
            if joint_name in joint_positions:
                positions[index] = joint_positions[joint_name]
        end_state.joint_state.position = positions
        return end_state

    def _plan_cartesian_segment(self, waypoints, start_state):
        self.arm.set_start_state(start_state)
        plan, fraction = self.arm.compute_cartesian_path(
            waypoints,
            self.cartesian_eef_step,
            self.cartesian_jump_threshold,
            avoid_collisions=True)
        rospy.loginfo('分段笛卡尔路径覆盖率: %.4f', fraction)
        if fraction < 0.9999 or plan is None or not plan.joint_trajectory.points:
            return None

        points = plan.joint_trajectory.points
        for previous, current in zip(points, points[1:]):
            max_joint_step = max(
                abs(current_value - previous_value)
                for current_value, previous_value in zip(
                    current.positions, previous.positions))
            if max_joint_step > self.max_cartesian_joint_step:
                rospy.logerr(
                    '笛卡尔分段存在关节跳变 %.3f rad，取消轨迹合并',
                    max_joint_step)
                return None
        return plan

    def _plan_pose_segment(self, target, start_state):
        self.arm.set_start_state(start_state)
        self.arm.set_pose_target(list(target))
        result = self.arm.plan()
        self.arm.clear_pose_targets()
        if isinstance(result, tuple):
            success, plan = result[0], result[1]
        else:
            plan = result
            success = plan is not None
        if not success or plan is None or not plan.joint_trajectory.points:
            return None
        return plan

    def _combine_and_execute(self, start_state, plans, label):
        trajectories = [plan.joint_trajectory for plan in plans]
        joint_names = trajectories[0].joint_names
        if any(trajectory.joint_names != joint_names
               for trajectory in trajectories[1:]):
            rospy.logwarn('%s 的轨迹关节顺序不一致', label)
            return None

        for previous, current in zip(trajectories, trajectories[1:]):
            previous_end = previous.points[-1].positions
            current_start = current.points[0].positions
            start_error = max(
                abs(previous_value - current_value)
                for previous_value, current_value in zip(
                    previous_end, current_start))
            if start_error > 0.02:
                rospy.logwarn(
                    '%s 的分段起点不连续 (%.4f rad)', label, start_error)
                return None

        all_points = []
        for trajectory_index, trajectory in enumerate(trajectories):
            points = trajectory.points
            all_points.extend(points if trajectory_index == 0 else points[1:])
        for previous, current in zip(all_points, all_points[1:]):
            joint_step = max(
                abs(current_value - previous_value)
                for previous_value, current_value in zip(
                    current.positions, previous.positions))
            if joint_step > self.max_cartesian_joint_step:
                rospy.logwarn(
                    '%s 的合并轨迹存在关节跳变 %.3f rad',
                    label, joint_step)
                return None

        combined_plan = copy.deepcopy(plans[0])
        for trajectory in trajectories[1:]:
            for point in trajectory.points[1:]:
                combined_point = copy.deepcopy(point)
                combined_plan.joint_trajectory.points.append(combined_point)
        for point in combined_plan.joint_trajectory.points:
            point.time_from_start = rospy.Duration(0)
            point.velocities = []
            point.accelerations = []
            point.effort = []

        timed_plan = self.arm.retime_trajectory(
            start_state,
            combined_plan,
            velocity_scaling_factor=self.velocity_scale,
            acceleration_scaling_factor=self.acceleration_scale)
        if timed_plan is None or not timed_plan.joint_trajectory.points:
            rospy.logwarn('%s 的轨迹重定时失败', label)
            return None
        timed_points = timed_plan.joint_trajectory.points
        expected_endpoint = combined_plan.joint_trajectory.points[-1].positions
        actual_endpoint = timed_points[-1].positions
        if (len(expected_endpoint) != len(actual_endpoint) or
                max(abs(expected - actual)
                    for expected, actual in zip(
                        expected_endpoint, actual_endpoint)) > 1e-4):
            rospy.logwarn('%s 的重定时终点不匹配', label)
            return None

        self._publish_trajectory(timed_plan, start_state)
        rospy.loginfo('%s 合并轨迹点数: %d', label,
                      len(timed_plan.joint_trajectory.points))
        executed = self.arm.execute(timed_plan, wait=True)
        self.arm.stop()
        self.arm.clear_pose_targets()
        if not executed:
            rospy.logerr('%s 合并轨迹执行失败', label)
            return False
        return True

    def move_blended_approach(self, object_x, object_y, object_z,
                              object_height, pre_offset, approach_offset,
                              pitch, yaw):
        start_state = self.arm.get_current_state()
        pregrasp_target = self.ee_target_offset(
            object_x,
            object_y,
            object_z + object_height / 2.0 + pre_offset,
            pitch=pitch,
            yaw=yaw)
        pregrasp_plan = self._plan_pose_segment(pregrasp_target, start_state)
        if pregrasp_plan is None:
            rospy.logwarn('预抓取段规划失败，改用分段执行')
            return None

        approach_start = self._state_after_trajectory(
            start_state, pregrasp_plan.joint_trajectory)
        approach_waypoint, _ = self._tcp_waypoint(
            object_x,
            object_y,
            object_z + approach_offset,
            (0.0, pitch, yaw))
        approach_plan = self._plan_cartesian_segment(
            [approach_waypoint], approach_start)
        if approach_plan is None:
            rospy.logwarn('接近段规划失败，改用分段执行')
            return None
        return self._combine_and_execute(
            start_state, [pregrasp_plan, approach_plan], '预抓取与接近')

    def move_blended_retreat_home(self, lift_height, home_target):
        start_state = self.arm.get_current_state()
        retreat_pose = copy.deepcopy(self.arm.get_current_pose(
            self.end_effector_link).pose)
        retreat_pose.position.z += lift_height
        retreat_plan = self._plan_cartesian_segment(
            [retreat_pose], start_state)
        if retreat_plan is None:
            rospy.logwarn('撤离段规划失败，改用分段执行')
            return None

        home_start = self._state_after_trajectory(
            start_state, retreat_plan.joint_trajectory)
        self.arm.set_start_state(home_start)
        self.arm.set_named_target(home_target)
        result = self.arm.plan()
        self.arm.clear_pose_targets()
        if isinstance(result, tuple):
            success, home_plan = result[0], result[1]
        else:
            home_plan = result
            success = home_plan is not None
        if not success or home_plan is None or not home_plan.joint_trajectory.points:
            rospy.logwarn('回待机位段规划失败，改用分段执行')
            return None
        return self._combine_and_execute(
            start_state, [retreat_plan, home_plan], '撤离与回待机')

    def move_blended_pick_place(self, lift_height, place_x, place_y,
                                place_z, object_height, obj_offset_pre,
                                place_pitch, yaw_front):
        start_state = self.arm.get_current_state()
        current_pose = self.arm.get_current_pose(
            self.end_effector_link).pose
        lift_pose = copy.deepcopy(current_pose)
        lift_pose.position.z += lift_height
        lift_plan = self._plan_cartesian_segment([lift_pose], start_state)
        if lift_plan is None:
            rospy.logwarn('连续轨迹的抬升段规划失败，改用分段执行')
            return None

        transfer_start = self._state_after_trajectory(
            start_state, lift_plan.joint_trajectory)
        transfer_target = self.ee_target_offset(
            place_x,
            place_y,
            place_z + object_height / 2.0 + obj_offset_pre,
            pitch=place_pitch,
            yaw=yaw_front)
        self.arm.set_start_state(transfer_start)
        self.arm.set_pose_target(list(transfer_target))
        result = self.arm.plan()
        self.arm.clear_pose_targets()
        if isinstance(result, tuple):
            success, transfer_plan = result[0], result[1]
        else:
            transfer_plan = result
            success = transfer_plan is not None
        if (not success or transfer_plan is None or
                not transfer_plan.joint_trajectory.points):
            rospy.logwarn('连续轨迹的转运段规划失败，改用分段执行')
            return None

        descent_start = self._state_after_trajectory(
            transfer_start, transfer_plan.joint_trajectory)
        descent_waypoint, _ = self._tcp_waypoint(
            place_x,
            place_y,
            place_z + object_height / 2.0,
            (0.0, place_pitch, yaw_front))
        descent_plan = self._plan_cartesian_segment(
            [descent_waypoint], descent_start)
        if descent_plan is None:
            rospy.logwarn('连续轨迹的下降段规划失败，改用分段执行')
            return None

        return self._combine_and_execute(
            start_state,
            [lift_plan, transfer_plan, descent_plan],
            '抓取转运放置')

    def _is_pose_reached(self, target):
        current = self.arm.get_current_pose(self.end_effector_link).pose
        position_error = math.sqrt(
            (current.position.x - target[0]) ** 2 +
            (current.position.y - target[1]) ** 2 +
            (current.position.z - target[2]) ** 2)
        target_quaternion = transformations.quaternion_from_euler(
            target[3], target[4], target[5])
        current_quaternion = [
            current.orientation.x, current.orientation.y,
            current.orientation.z, current.orientation.w]
        quaternion_dot = abs(float(np.dot(target_quaternion, current_quaternion)))
        quaternion_dot = min(1.0, max(-1.0, quaternion_dot))
        orientation_error = 2.0 * math.acos(quaternion_dot)
        return (position_error <= self.position_skip_tolerance and
                orientation_error <= self.orientation_skip_tolerance)

    def move_named_target(self, target):
        named_values = self.arm.get_named_target_values(target)
        active_joints = self.arm.get_active_joints()
        current_values = self.arm.get_current_joint_values()
        matching_joints = [
            (joint, value) for joint, value in named_values.items()
            if joint in active_joints]
        if matching_joints and all(
                abs(current_values[active_joints.index(joint)] - value) <=
                self.joint_skip_tolerance
            for joint, value in matching_joints):
            rospy.loginfo('已在命名位姿附近，跳过移动: %s', target)
            return True

        self.arm.set_start_state_to_current_state()
        self.arm.set_named_target(target)
        return self._plan_and_execute()

    def move_gripper_named_target(self, target):
        self.gripper.set_named_target(target)
        executed = self.gripper.go(wait=True)
        self.gripper.stop()
        self.gripper.clear_pose_targets()
        return bool(executed)

    def move_gripper_joint_position(self, position):
        joint_names = self.gripper.get_active_joints()
        self.gripper.set_joint_value_target(
            {joint_name: position for joint_name in joint_names})
        executed = self.gripper.go(wait=True)
        self.gripper.stop()
        self.gripper.clear_pose_targets()
        return bool(executed)

    def move2pose_joint(self, px, py, pz, roll=0.0, pitch=0.0, yaw=0.0):
        target = self.ee_target_offset(px, py, pz, roll, pitch, yaw)
        rospy.loginfo(
            '关节空间规划目标 (TCP): x=%.3f y=%.3f z=%.3f '
            'roll=%.2f pitch=%.2f yaw=%.2f',
            px, py, pz, roll, pitch, yaw)
        if self._is_pose_reached(target):
            rospy.loginfo('目标位姿已到达，跳过重复规划')
            return True
        self.arm.set_start_state_to_current_state()
        self.arm.set_pose_target(list(target))
        return self._plan_and_execute()

    def _tcp_waypoint(self, px, py, pz, orientation):
        target = self.ee_target_offset(
            px, py, pz, orientation[0], orientation[1], orientation[2])
        pose = self.arm.get_current_pose(self.end_effector_link).pose
        pose.position.x, pose.position.y, pose.position.z = target[:3]
        quaternion = transformations.quaternion_from_euler(*target[3:])
        pose.orientation.x = quaternion[0]
        pose.orientation.y = quaternion[1]
        pose.orientation.z = quaternion[2]
        pose.orientation.w = quaternion[3]
        return pose, target

    def move_cartesian_tcp(self, px, py, pz, roll=None, pitch=None, yaw=None):
        current_pose = self.arm.get_current_pose(self.end_effector_link).pose
        current_orientation = transformations.euler_from_quaternion([
            current_pose.orientation.x, current_pose.orientation.y,
            current_pose.orientation.z, current_pose.orientation.w])
        orientation = (
            current_orientation[0] if roll is None else roll,
            current_orientation[1] if pitch is None else pitch,
            current_orientation[2] if yaw is None else yaw)
        waypoint, target = self._tcp_waypoint(
            px, py, pz, orientation)
        rospy.loginfo(
            '笛卡尔直线目标 (TCP): x=%.3f y=%.3f z=%.3f '
            'roll=%.2f pitch=%.2f yaw=%.2f',
            px, py, pz, orientation[0], orientation[1], orientation[2])
        if self._is_pose_reached(target):
            rospy.loginfo('笛卡尔目标已到达，跳过重复规划')
            return True
        return self._move_cartesian_waypoints([waypoint])

    def move_cartesian_tcp_path(self, waypoints):
        if not waypoints:
            rospy.logwarn('笛卡尔航点列表为空')
            return False

        pose = self.arm.get_current_pose(self.end_effector_link).pose
        orientation = transformations.euler_from_quaternion([
            pose.orientation.x, pose.orientation.y,
            pose.orientation.z, pose.orientation.w])
        poses = []
        for waypoint in waypoints:
            if len(waypoint) not in (3, 6):
                rospy.logerr('笛卡尔航点必须包含 xyz 或 xyz+rpy')
                return False
            px, py, pz = waypoint[:3]
            if len(waypoint) == 6:
                orientation = tuple(
                    orientation[index] if value is None else value
                    for index, value in enumerate(waypoint[3:]))
            pose, _ = self._tcp_waypoint(px, py, pz, orientation)
            poses.append(pose)
        return self._move_cartesian_waypoints(poses)

    def move_cartesian_delta(self, dx=0.0, dy=0.0, dz=0.0):
        pose = self.arm.get_current_pose(self.end_effector_link).pose
        pose.position.x += dx
        pose.position.y += dy
        pose.position.z += dz
        rospy.loginfo('笛卡尔增量: dx=%.3f dy=%.3f dz=%.3f', dx, dy, dz)
        if math.sqrt(dx * dx + dy * dy + dz * dz) <= self.position_skip_tolerance:
            rospy.loginfo('笛卡尔位移小于跳过阈值，跳过规划')
            return True
        return self._move_cartesian_waypoints([pose])

    def _move_cartesian_waypoints(self, waypoints):
        self.arm.set_start_state_to_current_state()
        plan, fraction = self.arm.compute_cartesian_path(
            waypoints,
            self.cartesian_eef_step,
            self.cartesian_jump_threshold,
            avoid_collisions=True)
        rospy.loginfo('笛卡尔路径规划覆盖率 fraction = %.4f', fraction)

        if fraction < 0.9999:
            rospy.logerr(
                '笛卡尔路径不完整，拒绝执行 (fraction=%.4f)', fraction)
            return False
        if plan is None or not plan.joint_trajectory.points:
            rospy.logerr('笛卡尔规划结果为空，拒绝执行')
            return False

        points = plan.joint_trajectory.points
        for previous, current in zip(points, points[1:]):
            max_joint_step = max(
                abs(current_value - previous_value)
                for previous_value, current_value in zip(
                    previous.positions, current.positions))
            if max_joint_step > self.max_cartesian_joint_step:
                rospy.logerr(
                    '笛卡尔轨迹存在关节跳变 %.3f rad，拒绝执行',
                    max_joint_step)
                return False

        start_state = self.arm.get_current_state()
        timed_plan = self.arm.retime_trajectory(
            start_state,
            plan,
            velocity_scaling_factor=self.velocity_scale,
            acceleration_scaling_factor=self.acceleration_scale)
        if timed_plan is None or not timed_plan.joint_trajectory.points:
            rospy.logwarn('retime_trajectory 失败，使用原始规划轨迹')
            timed_plan = plan

        self._publish_trajectory(timed_plan, start_state)
        rospy.loginfo('笛卡尔轨迹点数: %d',
                      len(timed_plan.joint_trajectory.points))
        executed = self.arm.execute(timed_plan, wait=True)
        self.arm.stop()
        self.arm.clear_pose_targets()
        if not executed:
            rospy.logerr('笛卡尔轨迹执行失败')
            return False
        return True

    @staticmethod
    def ee_target_offset(px, py, pz, roll=0.0, pitch=0.0, yaw=0.0):
        tcp_pose_mat = transformations.compose_matrix(
            angles=[roll, pitch, yaw], translate=[px, py, pz])
        link_pose_mat = np.dot(
            tcp_pose_mat,
            transformations.translation_matrix([TCP_OFFSET_X, 0, 0]))
        _, _, angles, translate, _ = transformations.decompose_matrix(
            link_pose_mat)
        return (
            translate[0], translate[1], translate[2],
            angles[0], angles[1], angles[2])


def abort_task(sgr, message):
    rospy.logerr(message)
    sgr.stop_motion()


def main():
    rospy.init_node('pick_place_sd_node', anonymous=True)

    obj_x = rospy.get_param('~object_x', 0.23)
    obj_y = rospy.get_param('~object_y', 0.0)
    object_z_override = rospy.get_param('~object_z', None)
    target_drop_from_arm = rospy.get_param('~target_drop_from_arm', 0.23)
    object_height = rospy.get_param('~object_height', 0.04)
    obj_offset_pre = rospy.get_param('~object_offset_pre', 0.08)
    approach_override = rospy.get_param('~object_offset_approach', None)
    obj_offset_approach = (
        object_height / 2.0 if approach_override is None
        else approach_override)
    lift_height = rospy.get_param('~lift_height', 0.08)

    place_x = rospy.get_param('~place_x', 0.42)
    place_y = rospy.get_param('~place_y', 0.0)
    place_z_override = rospy.get_param('~place_z', None)
    pitch_down = rospy.get_param('~pitch_down', 1.57)
    place_pitch = rospy.get_param('~place_pitch', 1.2)
    gripper_joint_position = rospy.get_param(
        '~gripper_joint_position', -0.018)
    yaw_front = rospy.get_param('~yaw_front', 0.0)
    gripper_settle_time = rospy.get_param('~gripper_settle_time', 0.2)

    sgr = None
    try:
        sgr = SagittariusMoveitInterface()
        sleep_pose = sgr.arm.get_current_pose(sgr.end_effector_link).pose
        obj_z = (object_z_override if object_z_override is not None else
                 sleep_pose.position.z - target_drop_from_arm)
        place_z = (place_z_override if place_z_override is not None else obj_z)

        rospy.loginfo('========== Pick-Place SD 任务开始 ==========')
        rospy.loginfo('物体中心: (%.3f, %.3f, %.3f)，放置中心: '
                      '(%.3f, %.3f, %.3f)',
                      obj_x, obj_y, obj_z, place_x, place_y, place_z)

        rospy.loginfo('阶段 1/5：连续移动到预抓取位并接近物体')
        approach_result = sgr.move_blended_approach(
            obj_x,
            obj_y,
            obj_z,
            object_height,
            obj_offset_pre,
            obj_offset_approach,
            pitch_down,
            yaw_front)
        if approach_result is None:
            rospy.logwarn('预抓取接近合并失败，回退到分段动作')
            if not sgr.move2pose_joint(
                    obj_x, obj_y,
                    obj_z + object_height / 2.0 + obj_offset_pre,
                    pitch=pitch_down, yaw=yaw_front):
                abort_task(sgr, '预抓取位规划或执行失败')
                return
            if not sgr.move_cartesian_tcp(
                    obj_x, obj_y, obj_z + obj_offset_approach,
                    roll=0.0, pitch=pitch_down, yaw=yaw_front):
                abort_task(sgr, '接近路径不完整或执行失败')
                return
        elif not approach_result:
            abort_task(sgr, '预抓取接近合并轨迹执行失败')
            return

        rospy.loginfo('阶段 2/5：夹持物体')
        if not sgr.move_gripper_joint_position(gripper_joint_position):
            abort_task(sgr, '夹爪闭合失败')
            return
        rospy.sleep(gripper_settle_time)

        rospy.loginfo('阶段 3/5：直线抬升、关节空间转运并直线下降')
        blended_result = sgr.move_blended_pick_place(
            lift_height,
            place_x,
            place_y,
            place_z,
            object_height,
            obj_offset_pre,
            place_pitch,
            yaw_front)
        if blended_result is None:
            rospy.logwarn('使用分段动作回退，保持原有碰撞与路径检查')
            if not sgr.move_cartesian_delta(dz=lift_height):
                abort_task(sgr, '抓取后抬升路径不完整或执行失败')
                return
            if not sgr.move2pose_joint(
                    place_x, place_y,
                    place_z + object_height / 2.0 + obj_offset_pre,
                    pitch=place_pitch, yaw=yaw_front):
                abort_task(sgr, '放置区上方关节空间规划或执行失败')
                return
            if not sgr.move_cartesian_tcp(
                    place_x, place_y, place_z + object_height / 2.0,
                    roll=0.0, pitch=place_pitch, yaw=yaw_front):
                abort_task(sgr, '放置下降路径不完整或执行失败')
                return
        elif not blended_result:
            abort_task(sgr, '合并轨迹执行失败')
            return

        rospy.loginfo('阶段 4/5：释放物体')
        if not sgr.move_gripper_named_target('open'):
            abort_task(sgr, '夹爪打开失败')
            return
        rospy.sleep(gripper_settle_time)

        rospy.loginfo('阶段 5/5：连续撤离并返回 sleep 位姿')
        retreat_result = sgr.move_blended_retreat_home(
            lift_height, 'sleep')
        if retreat_result is None:
            rospy.logwarn('撤离回待机合并失败，回退到分段动作')
            if not sgr.move_cartesian_delta(dz=lift_height):
                abort_task(sgr, '放置后撤离路径不完整或执行失败')
                return
            if not sgr.move_named_target('sleep'):
                abort_task(sgr, '返回 sleep 初始位姿失败')
                return
        elif not retreat_result:
            abort_task(sgr, '撤离回待机合并轨迹执行失败')
            return

        rospy.loginfo('========== Pick-Place SD 任务完成 ==========')
    except (rospy.ROSException, RuntimeError) as error:
        rospy.logerr('抓取放置任务中止：%s', error)
        if sgr is not None:
            sgr.stop_motion()
    finally:
        moveit_commander.roscpp_shutdown()


if __name__ == '__main__':
    main()