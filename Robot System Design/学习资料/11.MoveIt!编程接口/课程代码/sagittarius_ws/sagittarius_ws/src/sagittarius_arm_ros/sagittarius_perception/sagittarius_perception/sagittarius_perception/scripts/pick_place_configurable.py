#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Configurable MoveIt pick-and-place sequence for the Sagittarius arm."""

import sys

import moveit_commander
import rospy
import tf.transformations as transformations
from geometry_msgs.msg import Pose


class PickPlaceController:
    def __init__(self):
        self.reference_frame = rospy.get_param(
            "~reference_frame", rospy.get_namespace()[1:] + "base_link")
        self.initial_pose = rospy.get_param("~initial_named_pose", "home")
        self.target = (
            rospy.get_param("~target_x", 0.15),
            rospy.get_param("~target_y", 0.0),
            rospy.get_param("~target_z", 0.02))
        self.place = (
            rospy.get_param("~place_x", 0.35),
            rospy.get_param("~place_y", 0.0),
            rospy.get_param("~place_z", 0.02))
        self.pregrasp_height = rospy.get_param("~pregrasp_height", 0.10)
        self.lift_height = rospy.get_param("~lift_height", 0.12)
        self.retreat_height = rospy.get_param("~retreat_height", 0.10)
        self.roll = rospy.get_param("~grasp_roll", 0.0)
        self.pitch = rospy.get_param("~grasp_pitch", 1.5708)
        self.grasp_yaw = rospy.get_param("~grasp_yaw", 0.0)
        self.place_yaw = rospy.get_param("~place_yaw", self.grasp_yaw)
        self.ee_offset = rospy.get_param("~ee_offset", 0.04)
        self.gripper_open = rospy.get_param("~gripper_open_joints", [0.0, 0.0])
        self.gripper_closed = rospy.get_param(
            "~gripper_closed_joints", [-0.021, -0.021])
        self.velocity_scale = rospy.get_param("~velocity_scale", 0.20)
        self.acceleration_scale = rospy.get_param("~acceleration_scale", 0.20)
        self.cartesian_step = rospy.get_param("~cartesian_step", 0.005)
        self.cartesian_fraction_min = rospy.get_param(
            "~cartesian_fraction_min", 0.99)

        if len(self.gripper_open) != 2 or len(self.gripper_closed) != 2:
            raise ValueError("Gripper joint targets must each contain two values")
        if not 0.0 < self.velocity_scale <= 1.0:
            raise ValueError("~velocity_scale must be in (0, 1]")
        if not 0.0 < self.acceleration_scale <= 1.0:
            raise ValueError("~acceleration_scale must be in (0, 1]")

        moveit_commander.roscpp_initialize(sys.argv)
        self.arm = moveit_commander.MoveGroupCommander("sagittarius_arm")
        self.gripper = moveit_commander.MoveGroupCommander("sagittarius_gripper")

        self.arm.set_pose_reference_frame(self.reference_frame)
        self.gripper.set_pose_reference_frame(self.reference_frame)
        self.arm.allow_replanning(True)
        self.arm.set_goal_position_tolerance(0.005)
        self.arm.set_goal_orientation_tolerance(0.03)
        self.gripper.set_goal_joint_tolerance(0.002)
        self.arm.set_max_velocity_scaling_factor(self.velocity_scale)
        self.arm.set_max_acceleration_scaling_factor(self.acceleration_scale)
        self.end_effector_link = self.arm.get_end_effector_link()

        rospy.loginfo("MoveIt reference frame: %s", self.reference_frame)
        rospy.loginfo("MoveIt end-effector link: %s", self.end_effector_link)

    def _pose(self, xyz, yaw):
        matrix = transformations.compose_matrix(
            angles=[self.roll, self.pitch, yaw], translate=xyz)
        if self.ee_offset:
            matrix = matrix.dot(
                transformations.translation_matrix([-self.ee_offset, 0.0, 0.0]))

        pose = Pose()
        pose.position.x, pose.position.y, pose.position.z = \
            transformations.translation_from_matrix(matrix)
        quaternion = transformations.quaternion_from_matrix(matrix)
        pose.orientation.x = quaternion[0]
        pose.orientation.y = quaternion[1]
        pose.orientation.z = quaternion[2]
        pose.orientation.w = quaternion[3]
        return pose

    def _move_named(self, name, description):
        rospy.loginfo("Moving to %s (%s)", name, description)
        self.arm.set_named_target(name)
        if not self.arm.go(wait=True):
            self.arm.stop()
            raise RuntimeError("Failed to move to named pose: " + name)
        self.arm.stop()

    def _move_pose(self, xyz, yaw, description):
        rospy.loginfo("Planning joint-space motion to %s: %s", description, xyz)
        self.arm.set_start_state_to_current_state()
        self.arm.set_pose_target(self._pose(xyz, yaw), self.end_effector_link)
        result = self.arm.plan()
        plan = result[1] if isinstance(result, tuple) else result
        self.arm.clear_pose_targets()
        if not plan.joint_trajectory.points:
            raise RuntimeError("No joint-space plan for " + description)
        if not self.arm.execute(plan, wait=True):
            self.arm.stop()
            raise RuntimeError("Failed to execute motion to " + description)
        self.arm.stop()

    def _move_cartesian(self, waypoints, description):
        self.arm.set_start_state_to_current_state()
        plan, fraction = self.arm.compute_cartesian_path(
            waypoints, self.cartesian_step, 0.0, True)
        rospy.loginfo("Cartesian path %s coverage: %.3f", description, fraction)
        if fraction < self.cartesian_fraction_min or not plan.joint_trajectory.points:
            raise RuntimeError("Incomplete Cartesian path: " + description)
        if not self.arm.execute(plan, wait=True):
            self.arm.stop()
            raise RuntimeError("Failed to execute Cartesian path: " + description)
        self.arm.stop()

    def _set_gripper(self, joints, description):
        rospy.loginfo("Gripper: %s", description)
        self.gripper.set_joint_value_target(joints)
        if not self.gripper.go(wait=True):
            self.gripper.stop()
            raise RuntimeError("Failed to command gripper: " + description)
        self.gripper.stop()

    def run(self):
        target_x, target_y, target_z = self.target
        place_x, place_y, place_z = self.place

        pregrasp = (target_x, target_y, target_z + self.pregrasp_height)
        grasp = self.target
        lifted = (target_x, target_y, target_z + self.lift_height)
        preplace = (place_x, place_y, place_z + self.retreat_height)
        placement = self.place

        self._move_named(self.initial_pose, "initial pose")
        self._set_gripper(self.gripper_open, "open before approach")
        self._move_pose(pregrasp, self.grasp_yaw, "pre-grasp pose")
        self._move_cartesian(
            [self._pose(grasp, self.grasp_yaw)], "vertical approach")
        self._set_gripper(self.gripper_closed, "close on object")
        self._move_cartesian(
            [self._pose(lifted, self.grasp_yaw)], "vertical lift")

        self._move_pose(preplace, self.place_yaw, "pre-place pose")
        self._move_cartesian(
            [self._pose(placement, self.place_yaw)], "vertical placement")
        self._set_gripper(self.gripper_open, "release object")
        self._move_cartesian(
            [self._pose(preplace, self.place_yaw)], "safe retreat")
        self._move_named(self.initial_pose, "return to initial pose")
        rospy.loginfo("Pick-and-place sequence completed")


def main():
    rospy.init_node("sagittarius_pick_place_configurable")
    controller = None
    try:
        controller = PickPlaceController()
        controller.run()
    except (rospy.ROSInterruptException, KeyboardInterrupt):
        rospy.logwarn("Pick-and-place interrupted; stopping MoveIt controllers")
        if controller is not None:
            controller.arm.stop()
            controller.gripper.stop()
    except Exception as error:
        rospy.logerr("Pick-and-place stopped: %s", error)
        if controller is not None:
            controller.arm.stop()
            controller.gripper.stop()
        raise
    finally:
        moveit_commander.roscpp_shutdown()


if __name__ == "__main__":
    main()