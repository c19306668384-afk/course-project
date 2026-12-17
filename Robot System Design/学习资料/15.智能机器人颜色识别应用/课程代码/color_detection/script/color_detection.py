#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import rospy
import cv2 as cv
import numpy as np
from std_msgs.msg import String
from sensor_msgs.msg import Image
from cv_bridge import CvBridge, CvBridgeError

class Color_Detection:

    def __init__(self):
        self.image_sub = rospy.Subscriber("/camera/color/image_raw", Image, self.callback)  # 订阅彩色图像消息
        rospy.init_node('detector_from_color', anonymous=True)  # 初始化ROS节点

    def callback(self, data):
        try:
            image = CvBridge().imgmsg_to_cv2(data, "bgr8")  # 将ROS图像格式转换为OpenCV图像格式
        except CvBridgeError as e:
            print(e)

        hsv = cv.cvtColor(image, cv.COLOR_BGR2HSV)  # 将图像转换为HSV颜色空间
        mask = cv.inRange(hsv, (71, 120, 120), (100, 255, 255))  # 根据颜色阈值范围创建掩膜
        line = cv.getStructuringElement(cv.MORPH_RECT, (15, 15), (-1, -1))  # 创建用于形态学操作的线状结构元素
        mask = cv.morphologyEx(mask, cv.MORPH_OPEN, line)  # 进行形态学开运算

        contours, hierarchy = cv.findContours(mask, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)  # 查找轮廓
        index = -1
        max_area = 0

        for c in range(len(contours)):
            area = cv.contourArea(contours[c])  # 计算轮廓的面积
            if area > max_area:  # 找到最大面积的轮廓
                max_area = area
                index = c

        if index >= 0:
            rect = cv.minAreaRect(contours[index])  # 拟合最小外接矩形
            cv.ellipse(image, rect, (0, 255, 0), 2, 8)  # 绘制椭圆
            cv.circle(image, (np.int32(rect[0][0]), np.int32(rect[0][1])), 2, (255, 0, 0), 2, 8, 0)  # 绘制圆点

        cv.imshow("output", image)  # 显示图像
        cv.waitKey(1)

def main():
    Color_Detection()
    try:
        rospy.spin()
    except KeyboardInterrupt:
        print("Shutting down")
    cv.destroyAllWindows()

if __name__ == '__main__':
    main()
