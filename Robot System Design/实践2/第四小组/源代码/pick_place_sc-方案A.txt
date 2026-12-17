#!/usr/bin/env python
# -*- coding: UTF-8 -*-

import sys

import moveit_commander
import numpy as np
import rospy
import tf.transformations as transformations
from moveit_msgs.msg import DisplayTrajectory

TCP_OFFSET_X = -0.04
MAX_CARTESIAN_JOINT_STEP = 0.5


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
        self.velocity_scale = rospy.get_param('~velocity_scale', 0.4)
        self.acceleration_scale = rospy.get_param('~acceleration_scale', 0.35)
        self.gripper_settle_time = rospy.get_param('~gripper_settle_time', 0.25)
        self.planning_time = rospy.get_param('~planning_time', 3.0)
        self.planning_attempts = rospy.get_param('~planning_attempts', 3)

        self.arm.allow_replanning(True)
        self.arm.set_planning_time(self.planning_time)
        self.arm.set_num_planning_attempts(self.planning_attempts)
        self.arm.set_pose_reference_frame(self.base_frame)
        self.arm.set_goal_position_tolerance(0.001)
        self.arm.set_goal_orientation_tolerance(0.01)
        self.gripper.set_goal_joint_tolerance(0.001)
        self.arm.set_max_velocity_scaling_factor(self.velocity_scale)
        self.arm.set_max_acceleration_scaling_factor(self.acceleration_scale)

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
        self.arm.clear_pose_targets()
        if not executed:
            self.arm.stop()
            rospy.logerr('机械臂轨迹执行失败')
            return False
        return True

    def _publish_trajectory(self, plan, start_state=None):
        display = DisplayTrajectory()
        display.trajectory_start = start_state or self.arm.get_current_state()
        display.trajectory.append(plan)
        self.display_trajectory_pub.publish(display)

    def move_named_target(self, target):
        self.arm.set_named_target(target)
        executed = self.arm.go(wait=True)
        self.arm.clear_pose_targets()
        if not executed:
            self.arm.stop()
            rospy.logerr('机械臂无法到达命名位姿: %s', target)
        return bool(executed)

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
        rospy.loginfo(
            '关节空间规划目标 (TCP): x=%.3f y=%.3f z=%.3f '
            'roll=%.2f pitch=%.2f yaw=%.2f',
            px, py, pz, roll, pitch, yaw)
        target = self.ee_target_offset(px, py, pz, roll, pitch, yaw)
        self.arm.set_pose_target(list(target))
        return self._plan_and_execute()

    def move_cartesian_tcp(self, px, py, pz, roll=None, pitch=None, yaw=None):
        pose = self.arm.get_current_pose(self.end_effector_link).pose

        if roll is None or pitch is None or yaw is None:
            current = transformations.euler_from_quaternion([
                pose.orientation.x, pose.orientation.y,
                pose.orientation.z, pose.orientation.w])
            roll = current[0] if roll is None else roll
            pitch = current[1] if pitch is None else pitch
            yaw = current[2] if yaw is None else yaw
        else:
            q = transformations.quaternion_from_euler(roll, pitch, yaw)
            pose.orientation.x = q[0]
            pose.orientation.y = q[1]
            pose.orientation.z = q[2]
            pose.orientation.w = q[3]

        target = self.ee_target_offset(px, py, pz, roll, pitch, yaw)
        pose.position.x, pose.position.y, pose.position.z = target[:3]
        rospy.loginfo(
            '笛卡尔直线目标 (TCP): x=%.3f y=%.3f z=%.3f '
            'roll=%.2f pitch=%.2f yaw=%.2f',
            px, py, pz, roll, pitch, yaw)
        return self._move_cartesian_waypoint(pose)

    def move_cartesian_delta(self, dx=0.0, dy=0.0, dz=0.0):
        pose = self.arm.get_current_pose(self.end_effector_link).pose
        pose.position.x += dx
        pose.position.y += dy
        pose.position.z += dz
        rospy.loginfo('笛卡尔增量: dx=%.3f dy=%.3f dz=%.3f', dx, dy, dz)
        return self._move_cartesian_waypoint(pose)

    def _move_cartesian_waypoint(self, waypoint):
        self.arm.set_start_state_to_current_state()
        plan, fraction = self.arm.compute_cartesian_path(
            [waypoint], self.cartesian_eef_step, 0.0,
            avoid_collisions=True)
        rospy.loginfo('笛卡尔路径规划覆盖率 fraction = %.4f', fraction)

        if fraction < 0.9999:
            rospy.logerr('笛卡尔路径不完整，拒绝执行 (fraction=%.4f)', fraction)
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
            if max_joint_step > MAX_CARTESIAN_JOINT_STEP:
                rospy.logerr('笛卡尔轨迹存在关节跳变 %.3f rad，拒绝执行', max_joint_step)
                return False

        start_state = self.arm.get_current_state()
        timed_plan = self.arm.retime_trajectory(
            start_state, plan,
            velocity_scaling_factor=self.velocity_scale,
            acceleration_scaling_factor=self.acceleration_scale)
        if timed_plan is None or not timed_plan.joint_trajectory.points:
            rospy.logwarn('retime_trajectory 失败，使用原始规划轨迹')
            timed_plan = plan

        self._publish_trajectory(timed_plan, start_state)
        rospy.loginfo('笛卡尔轨迹点数: %d', len(timed_plan.joint_trajectory.points))

        executed = self.arm.execute(timed_plan, wait=True)
        self.arm.clear_pose_targets()
        if not executed:
            self.arm.stop()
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
    rospy.init_node('pick_place_sc_node', anonymous=True)

    obj_x = rospy.get_param('~object_x', 0.23)
    obj_y = rospy.get_param('~object_y', 0.0)
    object_z_override = rospy.get_param('~object_z', None)
    target_drop_from_arm = rospy.get_param('~target_drop_from_arm', 0.23)
    object_height = rospy.get_param('~object_height', 0.04)
    obj_offset_pre = rospy.get_param('~object_offset_pre', 0.08)
    approach_override = rospy.get_param('~object_offset_approach', None)
    obj_offset_approach = (
        object_height / 2.0 if approach_override is None else approach_override)
    lift_height = rospy.get_param('~lift_height', 0.08)

    place_x = rospy.get_param('~place_x', 0.41)
    place_y = rospy.get_param('~place_y', 0.0)
    place_z_override = rospy.get_param('~place_z', None)
    pitch_down = rospy.get_param('~pitch_down', 1.57)
    place_pitch = rospy.get_param('~place_pitch', 1.2)
    gripper_joint_position = rospy.get_param(
        '~gripper_joint_position', -0.018)
    yaw_front = rospy.get_param('~yaw_front', 0.0)
    gripper_settle_time = rospy.get_param('~gripper_settle_time', 0.25)

    sgr = None
    try:
        sgr = SagittariusMoveitInterface()
        sleep_pose = sgr.arm.get_current_pose(sgr.end_effector_link).pose
        obj_z = (object_z_override if object_z_override is not None else
                 sleep_pose.position.z - target_drop_from_arm)
        place_z = place_z_override if place_z_override is not None else obj_z

        rospy.loginfo('========== Pick-Place SC 任务开始 ==========' )
        rospy.loginfo('物体中心: (%.3f, %.3f, %.3f)，放置中心: '
                      '(%.3f, %.3f, %.3f)',
                      obj_x, obj_y, obj_z, place_x, place_y, place_z)

        rospy.loginfo('阶段 1/8：移动到预抓取位')
        if not sgr.move2pose_joint(
                obj_x, obj_y,
                obj_z + object_height / 2.0 + obj_offset_pre,
                pitch=pitch_down, yaw=yaw_front):
            abort_task(sgr, '预抓取位规划或执行失败')
            return

        rospy.loginfo('阶段 2/8：直线接近物体')
        if not sgr.move_cartesian_tcp(obj_x, obj_y, obj_z + obj_offset_approach):
            abort_task(sgr, '接近路径不完整或执行失败')
            return

        rospy.loginfo('阶段 3/8：夹持物体')
        if not sgr.move_gripper_joint_position(gripper_joint_position):
            abort_task(sgr, '夹爪闭合失败')
            return
        rospy.sleep(gripper_settle_time)

        rospy.loginfo('阶段 4/8：直线抬升物体')
        if not sgr.move_cartesian_delta(dz=lift_height):
            abort_task(sgr, '抬升路径不完整或执行失败')
            return

        rospy.loginfo('阶段 5/8：移动到放置区上方')
        if not sgr.move2pose_joint(
                place_x, place_y,
                place_z + object_height / 2.0 + obj_offset_pre,
                pitch=place_pitch, yaw=yaw_front):
            abort_task(sgr, '放置区上方规划或执行失败')
            return

        rospy.loginfo('阶段 6/8：直线下降到放置位置')
        if not sgr.move_cartesian_tcp(
                place_x, place_y, place_z + object_height / 2.0):
            abort_task(sgr, '下降路径不完整或执行失败')
            return

        rospy.loginfo('阶段 7/8：释放物体')
        if not sgr.move_gripper_named_target('open'):
            abort_task(sgr, '夹爪打开失败')
            return
        rospy.sleep(gripper_settle_time)

        rospy.loginfo('阶段 8/8：撤离并返回 sleep 位姿')
        if not sgr.move_cartesian_delta(dz=lift_height):
            abort_task(sgr, '放置后撤离路径不完整或执行失败')
            return
        if not sgr.move_named_target('sleep'):
            abort_task(sgr, '返回 sleep 初始位姿失败')
            return

        rospy.loginfo('========== Pick-Place SC 任务完成 ==========' )
    except (rospy.ROSException, RuntimeError) as error:
        rospy.logerr('抓取放置任务中止：%s', error)
        if sgr is not None:
            sgr.stop_motion()
    finally:
        moveit_commander.roscpp_shutdown()


if __name__ == '__main__':
    main()
