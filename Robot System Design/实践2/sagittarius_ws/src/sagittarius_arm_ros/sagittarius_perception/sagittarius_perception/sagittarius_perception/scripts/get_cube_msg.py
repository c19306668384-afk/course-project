#!/usr/bin/env python
# -*- coding: UTF-8 -*-
import rospy
import sys
import math

import moveit_commander
from sagittarius_perception_modules.pointcloud import SagittariusPointCloudInterface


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

    def __del__(self):
        moveit_commander.roscpp_shutdown()
        moveit_commander.os._exit(0)


def hsv2rgb(h, s, v):
    h = float(h)
    s = float(s)
    v = float(v)
    h60 = h / 60.0
    h60f = math.floor(h60)
    hi = int(h60f) % 6
    f = h60 - h60f
    p = v * (1 - s)
    q = v * (1 - f * s)
    t = v * (1 - (1 - f) * s)
    r, g, b = 0, 0, 0
    if hi == 0:
        r, g, b = v, t, p
    elif hi == 1:
        r, g, b = q, v, p
    elif hi == 2:
        r, g, b = p, v, t
    elif hi == 3:
        r, g, b = p, q, v
    elif hi == 4:
        r, g, b = t, p, v
    elif hi == 5:
        r, g, b = v, p, q
    r, g, b = int(r * 255), int(g * 255), int(b * 255)
    return r, g, b


def rgb2hsv(r, g, b):
    r, g, b = r/255.0, g/255.0, b/255.0
    mx = max(r, g, b)
    mn = min(r, g, b)
    df = mx-mn
    if mx == mn:
        h = 0
    elif mx == r:
        h = (60 * ((g-b)/df) + 360) % 360
    elif mx == g:
        h = (60 * ((b-r)/df) + 120) % 360
    elif mx == b:
        h = (60 * ((r-g)/df) + 240) % 360
    if mx == 0:
        s = 0
    else:
        s = df/mx
    v = mx
    return h, s, v


def main():
    pcl = SagittariusPointCloudInterface()
    sgr = SagittariusMoveitInterface()
    while not rospy.is_shutdown():
        success, clusters = pcl.get_cluster_positions(
            ref_frame=rospy.get_namespace()[1:] + "base_link", sort_axis="x", reverse=True)
        if success:
            rospy.loginfo("----------")
            for cluster in clusters:
                rospy.loginfo("    position(XYZ): %.3f %.3f %.3f" % (
                    cluster['position'][0], cluster['position'][1], cluster['position'][2]))
                # rospy.loginfo("    RGB: %.3f %.3f %.3f" % (cluster['color'][0], cluster['color'][1], cluster['color'][2]))
                h, s, v = rgb2hsv(
                    cluster['color'][0], cluster['color'][1], cluster['color'][2])
                rospy.loginfo("    HSV: %.3f %.3f %.3f" % (h, s, v))
                if 61 <= h <= 180:
                    rospy.loginfo("    is green")
                elif 300 <= h <= 360 or 0 <= h <= 60:
                    rospy.loginfo("    is red")
                elif 181 <= h <= 299:
                    rospy.loginfo("    is blue")
                rospy.loginfo("")
            rospy.loginfo("----------")
        rospy.sleep(1)


if __name__ == '__main__':
    # 初始化ROS节点
    rospy.init_node('perception_get_cube_msg_node', anonymous=True)
    main()
