#!/usr/bin/env python
# -*- coding: UTF-8 -*-

import rospy, sys
import math
import numpy as np
import moveit_commander
import tf.transformations as transformations
from sagittarius_perception_modules.armtag import SagittariusArmTagInterface
from sagittarius_perception_modules.pointcloud import SagittariusPointCloudInterface

isPython3 = True if sys.version_info.major == 3 else False


class SagittariusMoveitInterface:
    def __init__(self) -> None:
        # moveit commander 初始化
        moveit_commander.roscpp_initialize(sys.argv)

        # 是否需要使用笛卡尔空间的运动规划，获取参数，如果没有设置，则默认为True，即走直线
        self.cartesian = rospy.get_param('~cartesian', False)

        # 初始化需要使用move group控制的机械臂中的arm group
        self.arm = moveit_commander.MoveGroupCommander('sagittarius_arm')

        # 初始化需要使用move group控制的机械臂中的gripper group
        self.gripper = moveit_commander.MoveGroupCommander(
            'sagittarius_gripper')
        # 当运动规划失败后，允许重新规划
        self.arm.allow_replanning(True)

        # 设置目标位置所使用的参考坐标系
        self.arm.set_pose_reference_frame(
            rospy.get_namespace()[1:] + 'base_link')

        # 设置目标位置所使用的参考坐标系
        self.gripper.set_pose_reference_frame(
            rospy.get_namespace()[1:] + 'base_link')

        # 设置位置(单位：米)和姿态（单位：弧度）的允许误差
        self.arm.set_goal_position_tolerance(0.001)
        self.arm.set_goal_orientation_tolerance(0.001)

        self.gripper.set_goal_joint_tolerance(0.001)
        # 设置允许的最大速度和加速度
        self.arm.set_max_acceleration_scaling_factor(0.5)
        self.arm.set_max_velocity_scaling_factor(0.5)

        # 获取终端link的名称
        self.end_effector_link = self.arm.get_end_effector_link()

        # 回到sleep位置
        self.arm.set_named_target('sleep')
        self.arm.go()
        rospy.sleep(1)

        self.gripper.set_named_target('open')
        self.gripper.go()
        rospy.sleep(1)

    def __del__(self):
        moveit_commander.roscpp_shutdown()
        moveit_commander.os._exit(0)

    def stop(self):
        self.arm.set_named_target('home')
        self.arm.go()
        rospy.sleep(1)

        self.arm.set_named_target('sleep')
        self.arm.go()
        self.gripper.set_named_target('open')
        self.gripper.go()


    def move2pose(self, times, px, py, pz, roll=0, pitch=0, yaw=0):
        self.arm.set_start_state_to_current_state()
        px, py, pz, roll, pitch, yaw = self.ee_target_offset(px, py, pz, roll, pitch, yaw)
        self.arm.set_pose_target([px, py, pz, roll, pitch, yaw])
        plan = self.arm.plan()
        if isPython3:
            plan = plan[1]

        if len(plan.joint_trajectory.points) != 0:
            self.arm.execute(plan)
            rospy.sleep(times)
            return True
        else: 
            rospy.logwarn("plan can not found!")
            return False

    def ee_target_offset(self, px, py, pz, roll=0, pitch=0, yaw=0, ee_type='grasp'):
        M = transformations.compose_matrix(angles=[roll, pitch, yaw], translate=[px, py, pz])
        if ee_type == 'grasp':
            M1 = np.dot(M, transformations.translation_matrix([-0.04, 0, 0]))
        else:
            M1 = M
        scale, shear, angles, translate, perspective = transformations.decompose_matrix(M1)
        return translate[0], translate[1], translate[2], angles[0], angles[1], angles[2]
        

def main():
    sgr = SagittariusMoveitInterface()
    pcl = SagittariusPointCloudInterface()
    # armtag = SagittariusArmTagInterface()
    # armtag.find_ref_to_arm_base_transform()

    # get the cluster positions
    success, clusters = pcl.get_cluster_positions(
        ref_frame=rospy.get_namespace()[1:] + "base_link", sort_axis="x", reverse=True)
    if not success:
        rospy.logerr("get the cluster positions failed.")
        return

    # move end-effect to 'home'
    sgr.arm.set_named_target('home')
    sgr.arm.go()
    rospy.sleep(1)
    x = 0.00
    y = 0.00
    z = 0.00 
    
    # pick up all the objects and drop them in a virtual basket in front of the robot
    for cluster in clusters:
        
        x, y, z = cluster["position"]
        rospy.loginfo("移动到方块上方")
        if not rospy.is_shutdown(): sgr.move2pose(1, x, y, z + 0.10, pitch=math.pi / 4, yaw=math.atan2(y, x))
        else: break
        rospy.loginfo("移动到方块")
        if not rospy.is_shutdown(): sgr.move2pose(1, x, y, z + 0.02, pitch=math.pi / 4, yaw=math.atan2(y, x))
        else: break
        sgr.gripper.set_joint_value_target([-0.02, -0.02])
        sgr.gripper.go()
        rospy.sleep(2)
        rospy.loginfo("移动到固定位置")
        if not rospy.is_shutdown(): sgr.move2pose(1, 0.3, 0, 0.3)
        else: break
        sgr.gripper.set_named_target('open')
        sgr.gripper.go()
        rospy.sleep(1)
    sgr.stop()


if __name__ == '__main__':
    #初始化ROS节点
    rospy.init_node('perception_pick_place_sa_node', anonymous=True)
    main()
