import cv2
from entAlgorithm import function
from utils import device,entRequest
from loguru import logger
import base64
import os
import time
from config import baseUrl, deciceId, deciceUsername, decicePassword
import schedule
from flask_cors import CORS
import threading
from flask import Flask
from flask_restful import Api,Resource
from queue import Queue
import datetime

dev = device.Device()
fun = function.Function()
q = Queue()

class runDevThreading(threading.Thread):
    '''
    算法线程
    '''
    def __init__(self):
        threading.Thread.__init__(self)  # 要求实现 Thread的初始化方法
        self.request = entRequest.Request(baseUrl)
        self.personCount = 0
        self.maskCount = 0
        self.personAllCount = 0
        self.maskAllCount = 0
        self.noMaskCount = 0
        # 定义任务每小时的整点执行
        # schedule.every().hour.at(":00").do(self.task)

    def task(self):
        print("任务执行中...", self.personAllCount)
        # 当前时间
        current_time = datetime.datetime.now()
        formatted_time = current_time.strftime("%Y-%m-%d %H:%M:%S")
        dataJson = {
            'createTime': formatted_time,
            'currentStayingPeopleCount': self.personAllCount
        }
        self.request.sendAsync("/admin/passengerflow/save", data=dataJson)
    def run(self):

        while True:
            try:
                schedule.run_pending()
                # 获取摄像头图片
                image_data, device_status = dev.getEntPic(deciceId, deciceUsername, decicePassword)
                image_data_resize = cv2.resize(image_data,(int((640/image_data.shape[0])*image_data.shape[1]), 640))
                # 显示获取到的摄像头图片
                # q.put(image_data_resize)

                if device_status:
                    try:
                        # 将摄像头图片传入识别模型进行识别，获取当前识别的人数、口罩数
                        result_obj = fun.objectRecognition(image_data_resize)
                        # 显示识别结果图片
                        q.put(result_obj["resultImage"])
                        # 保存识别结果图片
                        # cv2.imwrite(os.path.dirname(os.path.realpath(__file__)) + '/temp/'+datetime.datetime.now().strftime("%Y%m%d%H%M%S")+'.png',result_obj["resultImage"])

                        # 根据识别出的的人数、口罩数进行算法计算
                        personChangeFlag = result_obj["personCount"] != self.personCount
                        if result_obj["personCount"] > self.personCount:
                            self.personAllCount = self.personAllCount + result_obj["personCount"] - self.personCount
                        self.personCount = result_obj["personCount"]

                        maskChangeFlag = result_obj["maskCount"] != self.maskCount
                        if result_obj["maskCount"] > self.maskCount:
                            self.maskAllCount = self.maskAllCount + result_obj["maskCount"] - self.maskCount
                        self.noMaskCount = self.personAllCount - self.maskAllCount

                        # 将识别结果转换成base64
                        quality = 50
                        # 将图片转换成JPEG格式，并设置质量参数
                        encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), quality]
                        # 压缩图片并保存
                        result, compressed_image = cv2.imencode('.jpg', result_obj["resultImage"], encode_param)
                        base64_image = base64.b64encode(compressed_image).decode('utf-8')

                        # 判断是否有人员变动，向服务器同步数据
                        # if personChangeFlag:
                        #     dataJson = {
                        #         'createTime': result_obj["formattedTime"],
                        #         'currentStayingPeopleCount':result_obj["personCount"],
                        #         'imageUrl': 'data:image/gif;base64,'+base64_image
                        #     }
                        #     try:
                        #         self.request.sendAsync("/admin/currentflow/save", data=dataJson)
                        #     except Exception as e:
                        #         logger.error("接口请求失败:{}".format(e))

                        # 判断是否有口罩数变动，向服务器同步数据
                        # if maskChangeFlag:
                        #     dataJson = {
                        #         'maskCount': result_obj["maskCount"],
                        #         'noMaskCount': self.noMaskCount
                        #     }
                        #     try:
                        #         self.request.sendAsync("/admin/maskFlow/save", data=dataJson)
                        #     except Exception as e:
                        #         logger.error("接口请求失败:{}".format(e))

                    except Exception as e:
                        logger.error("设备异常:{}".format(e))
                else:
                    # 执行设备异常上报函数（待做）
                    logger.error("设备异常")
            except Exception as e:
                logger.error("设备异常:{}".format(e))
            time.sleep(3)


class runFlaskThreading(threading.Thread):
    '''
    flask线程
    '''
    def __init__(self):
        threading.Thread.__init__(self)  # 要求实现 Thread的初始化方法
        self.app = Flask(__name__)
        CORS(self.app, supports_credentials=True)
        self.api = Api(self.app)
        self.api.add_resource(getMaskDataRoute, '/api/getMaskData')
    def run(self):
        self.app.run(host='0.0.0.0', port=8081)



class getMaskDataRoute(Resource):
    '''
    获取人流统计、口罩统计数量
    '''
    def get(self):
        try:
            # 创建新线程
            logger.info("接口成功信息：{}".format({"code": 0,"data": {"maskCount":0,"peopleCount":0}, "msg": "获取数据成功"}))
            return {"code": 0,"data": {"maskCount":runDev.maskAllCount,"noMaskCount":runDev.noMaskCount}, "msg": "获取数据成功"}, 200

        except Exception as e:
            logger.error("接口报错信息：{}".format({"code": 500, "msg": str(e)}))
            return {"code": 500, "msg": str(e)}, 200



if __name__ == '__main__':

    logger.add(os.path.dirname(os.path.realpath(__file__)) + "/logs/runtime.log", retention='10 days')
    runDev = runDevThreading()
    runDev.start()

    runFlask = runFlaskThreading()
    runFlask.start()
    # 接收图像并且展示
    while True:
        try:
            item = q.get(block=False)
        except Exception as e:
            keycode = cv2.waitKey(20)
            if keycode & 0xFF == ord('q'):
                break
            continue
        if type(item) == int:
            break
        if type(item) == type(0):
            break
        cv2.imshow('video', item)
