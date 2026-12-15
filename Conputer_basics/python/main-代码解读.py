# -*- coding: utf-8 -*-
"""
Created on Mon Nov 24 11:38:03 2025

@author: Administrator
"""

import threading
import time
from queue import Queue
import cv2
from flask import app
from flask_restful import Resource

from main import dev, fun

# ... 其他导入 ...

# 【全局大动脉】消息队列
# 作用：连接“识别线程”和“主线程”的传送带。
# 识别线程把图扔进去，主线程把图取出来。防止两个线程打架。
q = Queue()

# ==========================================
# 模块一：后台识别工人 (对应图中绿色节点)
# ==========================================
class runDevThreading(threading.Thread):
    def __init__(self):
        threading.Thread.__init__(self)
        # 这些是【共享变量】，Web线程会来读取它们
        self.maskAllCount = 0  # 口罩总数
        self.personAllCount = 0 # 总人数

    def run(self):
        while True:
            # 1. 干活：从摄像头拿图
            image_data, _ = dev.getEntPic(...)
            
            # 2. 核心：调用AI算法识别
            result = fun.objectRecognition(image_data)
            
            # 3. 产出A：把统计结果更新到共享变量里
            # (这一步是为了让Web线程能查到最新数据)
            self.maskAllCount += result["maskCount"]
            
            # 4. 产出B：把画好框的图，扔到传送带(Queue)上
            # (这一步是为了让主线程能显示画面)
            q.put(result["resultImage"])
            
            time.sleep(3) # 休息3秒，模拟非实时处理

# ==========================================
# 模块二：Web服务接线员 (对应图中紫色节点)
# ==========================================
class runFlaskThreading(threading.Thread):
    def run(self):
        # 启动 Flask 网站服务，监听 8081 端口
        app.run(port=8081)

# 这是接线员的具体回复逻辑
class getMaskDataRoute(Resource):
    def get(self):
        # 【关键点】跨线程读取数据！
        # 这里直接读取了 runDev (模块一) 里面的变量
        return {
            "mask_count": runDev.maskAllCount, 
            "status": "ok"
        }

# ==========================================
# 模块三：主控室 (对应图中蓝色节点)
# ==========================================
if __name__ == '__main__':
    # 1. 雇佣识别工人，并让他开始干活
    runDev = runDevThreading()
    runDev.start()

    # 2. 雇佣接线员，并让他开始接电话
    runFlask = runFlaskThreading()
    runFlask.start()

    # 3. 主线程自己变身为“监控屏”
    while True:
        # 从传送带(Queue)上拿一张图
        img = q.get()
        # 显示在屏幕上
        cv2.imshow("Monitor", img)
