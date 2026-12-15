# -*- coding: utf-8 -*-
"""
Created on Mon Nov 01 10:49:42 2025

@author: Administrator
"""

import cv2
import time
import os
from datetime import datetime

def record_camera_video():
    print("="*40)
    print(" 🎥 视频采集程序  ")
    print("="*40)

    # --- 1. 准备保存路径 ---
    # 在当前代码目录下创建一个叫 'videos' 的文件夹，防止文件乱放
    save_dir = "videos"
    if not os.path.exists(save_dir):
        os.makedirs(save_dir)
        print(f"[信息] 已创建保存目录: {save_dir}")

    # --- 2. 初始化摄像头 ---
    # 0 通常代表笔记本自带摄像头。如果有外接USB摄像头，可能需要改成 1
    cap = cv2.VideoCapture(0)

    # 鲁棒性检查：确保摄像头真的打开了
    if not cap.isOpened():
        print("\n[错误] 无法打开摄像头！")
        print("请检查：1. 摄像头是否被其他程序占用？")
        print("        2. 隐私设置里是否允许应用访问摄像头？")
        input("\n按回车键退出程序...")
        return

    # --- 3. 设置视频参数 ---
    # 获取摄像头实际的分辨率（有些摄像头不支持随意设置，所以先读再用）
    frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    print(f"[状态] 摄像头就绪，分辨率: {frame_width}x{frame_height}")

    # 生成带时间戳的文件名，防止覆盖 (例如: 2023-10-27_14-30-05.mp4)
    filename = datetime.now().strftime("%Y-%m-%d_%H-%M-%S") + ".mp4"
    filepath = os.path.join(save_dir, filename)

    # 设置编码格式。'mp4v' 是在Windows下兼容性较好的mp4编码
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(filepath, fourcc, 20.0, (frame_width, frame_height))

    print(f"[信息] 正在录制... 文件将保存为: {filepath}")
    print("[提示] 按键盘上的 'q' 键停止录制并退出")
    print("-" * 40)

    # --- 4. 循环读取与保存 ---
    frame_count = 0
    start_time = time.time()

    try:
        while True:
            ret, frame = cap.read()

            if not ret:
                print("[警告] 无法接收帧（摄像头断开？），录制停止。")
                break

            # 写入一帧到文件
            out.write(frame)
            
            # 在画面上显示实时画面，方便确认
            # 注意：cv2.imshow 的窗口标题最好用英文，中文在某些旧版OpenCV会乱码
            cv2.imshow('Camera Preview (Press q to quit)', frame)

            frame_count += 1

            # 监听键盘输入，按 'q' 退出
            if cv2.waitKey(1) & 0xFF == ord('q'):
                print("\n[指令] 用户主动停止录制。")
                break

    except Exception as e:
        print(f"\n[异常] 程序发生未知错误: {e}")
    
    finally:
        # --- 5. 资源释放（非常重要！）---
        # 无论程序怎么结束，都要确保摄像头和文件被正确关闭
        cap.release()
        out.release()
        cv2.destroyAllWindows()
        
        duration = time.time() - start_time
        print("="*40)
        print(f" ✅ 录制结束！")
        print(f"⏱️  时长: {duration:.2f} 秒")
        print(f"🎞️  总帧数: {frame_count}")
        print(f"📂 文件位置: {os.path.abspath(filepath)}")
        print("="*40)
        input("按回车键关闭窗口...")

if __name__ == "__main__":
    record_camera_video()
