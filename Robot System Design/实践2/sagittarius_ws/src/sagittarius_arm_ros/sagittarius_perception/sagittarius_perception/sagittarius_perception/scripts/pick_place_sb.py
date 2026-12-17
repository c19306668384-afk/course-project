#!/usr/bin/env python
# -*- coding: UTF-8 -*-
import math
import sys

import moveit_commander
import numpy as np
import rospy
import tf.transformations as transformations
from moveit_msgs.msg import DisplayTrajectory

TCP_OFFSET_X = -0.04

CARTESIAN_EEF_STEP = 0.005
CARTESIAN_JUMP_THRESHOLD = 0.0
MAX_CARTESIAN_JOINT_STEP = 0.5

VELOCITY_SCALE = 0.2
ACCELERATION_SCALE = 0.2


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
        rospy.loginfo('MoveIt 初始化完成:')
        rospy.loginfo('  base_frame   = %s', self.base_frame)
        rospy.loginfo('  end_effector = %s', self.end_effector_link)

        self.display_trajectory_pub = rospy.Publisher(
            self.moveit_namespace + '/move_group/display_planned_path'
            if self.moveit_namespace else '/move_group/display_planned_path',
            DisplayTrajectory,
            queue_size=10,
            latch=False)

        self.arm.allow_replanning(True)
        self.arm.set_planning_time(5.0)
        self.arm.set_num_planning_attempts(5)
        self.arm.set_pose_reference_frame(self.base_frame)
        self.arm.set_goal_position_tolerance(0.001)
        self.arm.set_goal_orientation_tolerance(0.01)
        self.gripper.set_goal_joint_tolerance(0.001)
        self.arm.set_max_velocity_scaling_factor(VELOCITY_SCALE)
        self.arm.set_max_acceleration_scaling_factor(ACCELERATION_SCALE)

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
            '或设置 ~robot_namespace。检查过 /robot_description 和 %s/robot_description' % namespace)

    def stop_motion(self):
        self.arm.stop()
        self.gripper.stop()
        self.arm.clear_pose_targets()
        rospy.sleep(0.3)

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

        display = DisplayTrajectory()
        display.trajectory_start = self.arm.get_current_state()
        display.trajectory.append(plan)
        self.display_trajectory_pub.publish(display)

        rospy.loginfo('关节空间轨迹点数: %d', len(plan.joint_trajectory.points))
        executed = self.arm.execute(plan, wait=True)
        self.arm.stop()
        self.arm.clear_pose_targets()
        if not executed:
            rospy.logerr('机械臂轨迹执行失败')
            return False
        return True

    def move_named_target(self, target):
        self.arm.set_start_state_to_current_state()
        self.arm.set_named_target(target)
        return self._plan_and_execute()

    def move_gripper_named_target(self, target):
        self.gripper.set_named_target(target)
        executed = self.gripper.go(wait=True)
        self.gripper.stop()
        self.gripper.clear_pose_targets()
        rospy.sleep(0.3)
        return bool(executed)

    def move_gripper_joint_position(self, position):
        joint_names = self.gripper.get_active_joints()
        self.gripper.set_joint_value_target(
            {joint_name: position for joint_name in joint_names})
        executed = self.gripper.go(wait=True)
        self.gripper.stop()
        self.gripper.clear_pose_targets()
        rospy.sleep(0.3)
        return bool(executed)

    def move2pose_joint(self, px, py, pz, roll=0.0, pitch=0.0, yaw=0.0):
        rospy.loginfo(
            '关节空间规划目标 (TCP): x=%.3f y=%.3f z=%.3f '
            'roll=%.2f pitch=%.2f yaw=%.2f',
            px, py, pz, roll, pitch, yaw)
        self.arm.set_start_state_to_current_state()
        target = self.ee_target_offset(px, py, pz, roll, pitch, yaw)
        self.arm.set_pose_target(list(target))
        return self._plan_and_execute()

    def move_cartesian_tcp(self, px, py, pz, roll=None, pitch=None, yaw=None):
        pose = self.arm.get_current_pose(self.end_effector_link).pose

        if roll is None or pitch is None or yaw is None:
            cur_roll, cur_pitch, cur_yaw = transformations.euler_from_quaternion([
                pose.orientation.x, pose.orientation.y,
                pose.orientation.z, pose.orientation.w])
            roll = roll if roll is not None else cur_roll
            pitch = pitch if pitch is not None else cur_pitch
            yaw = yaw if yaw is not None else cur_yaw
        else:
            q = transformations.quaternion_from_euler(roll, pitch, yaw)
            pose.orientation.x = q[0]; pose.orientation.y = q[1]
            pose.orientation.z = q[2]; pose.orientation.w = q[3]

        rospy.loginfo(
            '笛卡尔直线目标 (TCP): x=%.3f y=%.3f z=%.3f '
            'roll=%.2f pitch=%.2f yaw=%.2f',
            px, py, pz, roll, pitch, yaw)

        target = self.ee_target_offset(px, py, pz, roll, pitch, yaw)
        pose.position.x = target[0]
        pose.position.y = target[1]
        pose.position.z = target[2]
        return self._move_cartesian_waypoint(pose)

    def move_cartesian_delta(self, dx=0.0, dy=0.0, dz=0.0):
        pose = self.arm.get_current_pose(self.end_effector_link).pose
        rospy.loginfo('笛卡尔增量: dx=%.3f dy=%.3f dz=%.3f', dx, dy, dz)
        pose.position.x += dx
        pose.position.y += dy
        pose.position.z += dz
        return self._move_cartesian_waypoint(pose)

    def _move_cartesian_waypoint(self, waypoint):
        self.arm.set_start_state_to_current_state()
        plan, fraction = self.arm.compute_cartesian_path(
            [waypoint], CARTESIAN_EEF_STEP, CARTESIAN_JUMP_THRESHOLD,
            avoid_collisions=True)

        rospy.loginfo('笛卡尔路径规划覆盖率 fraction = %.4f', fraction)

        if fraction < 0.9999:
            rospy.logerr(
                '笛卡尔路径不完整，拒绝执行 (fraction=%.4f < 1.0)', fraction)
            return False

        if plan is None or not plan.joint_trajectory.points:
            rospy.logerr('笛卡尔规划结果为空，拒绝执行')
            return False

        trajectory_points = plan.joint_trajectory.points
        for previous, current in zip(trajectory_points, trajectory_points[1:]):
            max_joint_step = max(
                abs(current_value - previous_value)
                for previous_value, current_value in zip(
                    previous.positions, current.positions))
            if max_joint_step > MAX_CARTESIAN_JOINT_STEP:
                rospy.logerr(
                    '笛卡尔轨迹存在关节跳变 %.3f rad，拒绝执行', max_joint_step)
                return False

        start_state = self.arm.get_current_state()
        timed_plan = self.arm.retime_trajectory(
            start_state, plan,
            velocity_scaling_factor=VELOCITY_SCALE,
            acceleration_scaling_factor=ACCELERATION_SCALE)

        if timed_plan is None or not timed_plan.joint_trajectory.points:
            rospy.logwarn('retime_trajectory 失败，使用原始规划轨迹')
            timed_plan = plan

        display = DisplayTrajectory()
        display.trajectory_start = start_state
        display.trajectory.append(timed_plan)
        self.display_trajectory_pub.publish(display)

        rospy.loginfo('笛卡尔轨迹点数: %d',
                      len(timed_plan.joint_trajectory.points))

        executed = self.arm.execute(timed_plan, wait=True)
        self.arm.stop()
        self.arm.clear_pose_targets()
        if not executed:
            rospy.logerr('笛卡尔轨迹执行失败')
            return False
        return True

    def ee_target_offset(self, px, py, pz, roll=0.0, pitch=0.0, yaw=0.0):
        tcp_pose_mat = transformations.compose_matrix(
            angles=[roll, pitch, yaw], translate=[px, py, pz])
        link_pose_mat = np.dot(
            tcp_pose_mat,
            transformations.translation_matrix([TCP_OFFSET_X, 0, 0]))
        _, _, angles, translate, _ = transformations.decompose_matrix(
            link_pose_mat)
        return (translate[0], translate[1], translate[2],
                angles[0], angles[1], angles[2])


def abort_task(sgr, message):
    rospy.logerr(message)
    sgr.stop_motion()


def main():
    rospy.init_node('pick_place_below_node', anonymous=True)

    obj_x = rospy.get_param('~object_x', 0.23)
    obj_y = rospy.get_param('~object_y', 0.0)
    object_z_override = rospy.get_param('~object_z', None)
    target_drop_from_arm = rospy.get_param('~target_drop_from_arm', 0.23)
    object_height = rospy.get_param('~object_height', 0.04)
    obj_offset_pre = rospy.get_param('~object_offset_pre', 0.08)
    approach_offset_override = rospy.get_param('~object_offset_approach', None)
    obj_offset_approach = (object_height / 2.0
                           if approach_offset_override is None
                           else approach_offset_override)
    lift_height = rospy.get_param('~lift_height', 0.08)

    place_x = rospy.get_param('~place_x', 0.42)
    place_y = rospy.get_param('~place_y', 0.0)
    place_z_override = rospy.get_param('~place_z', None)

    pitch_down = rospy.get_param('~pitch_down', 1.57)
    place_pitch = rospy.get_param('~place_pitch', 1.2)
    gripper_joint_position = rospy.get_param('~gripper_joint_position', -0.018)
    yaw_front = rospy.get_param('~yaw_front', 0.0)

    sgr = None
    try:
        sgr = SagittariusMoveitInterface()
        sleep_pose = sgr.arm.get_current_pose(sgr.end_effector_link).pose
        obj_z = (object_z_override if object_z_override is not None else
                 sleep_pose.position.z - target_drop_from_arm)
        place_z = place_z_override if place_z_override is not None else obj_z

        rospy.loginfo('========== 机械臂 Pick-Place 任务开始 ==========')
        rospy.loginfo(
            'sleep TCP z=%.3f m，物体中心相对下移=%.3f m，物体高度=%.3f m',
            sleep_pose.position.z, target_drop_from_arm, object_height)
        rospy.loginfo(
            '物体中心坐标: obj=(%.3f, %.3f, %.3f)',
            obj_x, obj_y, obj_z)
        rospy.loginfo(
            '放置物体中心坐标: place=(%.3f, %.3f, %.3f)',
            place_x, place_y, place_z)
        rospy.loginfo(
            '夹爪对称关节目标: %.3f rad（左右各一）',
            gripper_joint_position)

        rospy.loginfo('')
        rospy.loginfo(
            '--- 阶段 1: 关节空间规划到预抓取位 '
            '(距离物体顶面上方 %.0f cm) ---', obj_offset_pre * 100)
        if not sgr.move2pose_joint(
                obj_x, obj_y,
                obj_z + object_height / 2.0 + obj_offset_pre,
                pitch=pitch_down, yaw=yaw_front):
            abort_task(sgr, '预抓取位规划或执行失败')
            return

        rospy.loginfo('')
        rospy.loginfo(
            '--- 阶段 2: 笛卡尔直线接近物体上方 '
            '(距离物体 %.0f cm) ---', obj_offset_approach * 100)
        if not sgr.move_cartesian_tcp(
                obj_x, obj_y, obj_z + obj_offset_approach):
            abort_task(sgr, '接近路径不完整或执行失败')
            return

        rospy.loginfo('')
        rospy.loginfo('--- 阶段 3: 适度收紧夹爪夹持 ---')
        if not sgr.move_gripper_joint_position(gripper_joint_position):
            abort_task(sgr, '夹爪闭合失败')
            return
        rospy.sleep(0.5)

        rospy.loginfo('')
        rospy.loginfo(
            '--- 阶段 4: 笛卡尔直线抬升物体 '
            '(高度 %.0f cm) ---', lift_height * 100)
        if not sgr.move_cartesian_delta(dz=lift_height):
            abort_task(sgr, '抬升路径不完整或执行失败')
            return

        rospy.loginfo('')
        rospy.loginfo(
            '--- 阶段 5: 关节空间转运到放置区上方 '
            '(距离物体顶面上方 %.0f cm) ---', obj_offset_pre * 100)
        if not sgr.move2pose_joint(
                place_x, place_y,
                place_z + object_height / 2.0 + obj_offset_pre,
            pitch=place_pitch, yaw=yaw_front):
            abort_task(sgr, '放置区上方规划或执行失败')
            return

        rospy.loginfo('')
        rospy.loginfo('--- 阶段 6: 笛卡尔直线下降到物体顶面 ---')
        if not sgr.move_cartesian_tcp(
            place_x, place_y, place_z + object_height / 2.0):
            abort_task(sgr, '下降路径不完整或执行失败')
            return

        rospy.loginfo('')
        rospy.loginfo('--- 阶段 7: 打开夹爪释放物体 ---')
        if not sgr.move_gripper_named_target('open'):
            abort_task(sgr, '夹爪打开失败')
            return
        rospy.sleep(0.5)

        rospy.loginfo('')
        rospy.loginfo(
            '--- 阶段 8: 笛卡尔撤离 + 关节空间返回 sleep ---')
        if not sgr.move_cartesian_delta(dz=lift_height):
            abort_task(sgr, '放置后撤离路径不完整或执行失败')
            return
        rospy.sleep(0.3)
        if not sgr.move_named_target('sleep'):
            abort_task(sgr, '返回 sleep 初始位姿失败')
            return

        rospy.loginfo('')
        rospy.loginfo('========== Pick-Place 任务完成 ==========')
    except (rospy.ROSException, RuntimeError) as error:
        rospy.logerr('抓取放置任务中止：%s', error)
        if sgr is not None:
            sgr.stop_motion()
    finally:
        moveit_commander.roscpp_shutdown()


if __name__ == '__main__':
    main()
