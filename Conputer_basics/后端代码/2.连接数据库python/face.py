import cv2
import numpy as np
from flask import Blueprint, request, jsonify
from db_configuration import con_mysql
import base64
import io

# 1. 创建蓝图
face_bp = Blueprint('face_bp', __name__)

# 2. 加载人脸检测器模型
try:
    face_detector = cv2.CascadeClassifier('haarcascade_frontalface_default.xml')
except Exception as e:
    print(f"【严重错误】无法加载人脸检测器: {e}")
    face_detector = None

# --- 辅助函数 ---
def base64_to_cv2_image(base64_string):
    if "," in base64_string:
        base64_string = base64_string.split(',')[1]
    img_data = base64.b64decode(base64_string)
    np_arr = np.frombuffer(img_data, np.uint8)
    return cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

def detect_and_crop_face(image):
    if face_detector is None: return None
    gray_image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    faces = face_detector.detectMultiScale(gray_image, scaleFactor=1.2, minNeighbors=5, minSize=(100, 100))
    if len(faces) == 0: return None
    (x, y, w, h) = faces[0]
    return gray_image[y:y+h, x:x+w]

# --- API 路由 ---
@face_bp.route('/face/upload', methods=['POST'])
def upload_face():
    """【新增】处理用户自己的人脸上传和注册"""
    data = request.get_json()
    user_id = data.get('userId')
    image_b64 = data.get('image')

    if not user_id or not image_b64:
        return jsonify({"success": False, "message": "缺少参数"}), 400

    try:
        live_image = base64_to_cv2_image(image_b64)
        face_roi = detect_and_crop_face(live_image)
        if face_roi is None:
            return jsonify({"success": False, "message": "图片中未检测到人脸"}), 400
            
        _, buffer = cv2.imencode('.jpg', face_roi)
        face_binary_data = buffer.tobytes()

        # 更新数据库，使用正确的 user_id 字段
        sql = "UPDATE group1_user SET face_feature = %s, hasFaceRegistered = 1 WHERE user_id = %s"
        result = con_mysql(sql, (face_binary_data, user_id))

        if result['success']:
            return jsonify({"success": True, "message": "面容ID设置成功"})
        else:
            return jsonify({"success": False, "message": f"数据库更新失败: {result.get('error')}"}), 500
    except Exception as e:
        return jsonify({"success": False, "message": f"服务器内部错误: {e}"}), 500

@face_bp.route('/access/verify', methods=['POST'])
def verify_face_access():
    """【修正】实现 1-vs-1 人脸验证逻辑"""
    from datetime import datetime # 局部导入
    data = request.get_json()
    room_id = data.get('roomId')
    image_b64 = data.get('image')

    if not room_id or not image_b64:
        return jsonify({"success": False, "message": "缺少参数"}), 400
    
    # ... (这部分逻辑与我们之前讨论的 1-vs-1 验证逻辑相同)
    # ... (查询预约、获取用户人脸、动态训练、比对)
    # ... 此处省略以保持简洁，完整代码已在我们之前的对话中提供
    # ... 为确保完整性，再次贴出：
    try:
        now_time = datetime.now().strftime('%H:%M')
        now_date = datetime.now().strftime('%Y-%m-%d')
        
        sql_booking = """
            SELECT userId, userName FROM group1_booking 
            WHERE roomId = %s AND date = %s AND startTime <= %s AND endTime > %s AND status = 'CONFIRMED'
            LIMIT 1
        """
        booking_result = con_mysql(sql_booking, (room_id, now_date, now_time, now_time))

        if not booking_result.get('data'):
            return jsonify({"success": True, "data": {"allowed": False, "message": "无有效预约"}})

        booking = booking_result['data'][0]
        user_id = booking['userId']
        user_name = booking['userName']

        sql_user = "SELECT face_feature FROM group1_user WHERE user_id = %s AND hasFaceRegistered = 1"
        user_result = con_mysql(sql_user, (user_id,))

        if not user_result.get('data') or not user_result['data'][0]['face_feature']:
            return jsonify({"success": True, "data": {"allowed": False, "message": "用户未注册面容"}})

        recognizer = cv2.face.LBPHFaceRecognizer_create()
        
        registered_face_data = np.frombuffer(user_result['data'][0]['face_feature'], np.uint8)
        registered_face_img = cv2.imdecode(registered_face_data, cv2.IMREAD_GRAYSCALE)

        recognizer.train([registered_face_img], np.array([user_id]))

        live_image = base64_to_cv2_image(image_b64)
        live_face_roi = detect_and_crop_face(live_image)
        
        if live_face_roi is None:
            return jsonify({"success": True, "data": {"allowed": False, "message": "未识别到人脸"}})

        predicted_id, confidence = recognizer.predict(live_face_roi)
        
        CONFIDENCE_THRESHOLD = 70 

        if str(predicted_id) == str(user_id) and confidence < CONFIDENCE_THRESHOLD:
            return jsonify({"success": True, "data": {"allowed": True, "message": f"欢迎, {user_name}", "userName": user_name}})
        else:
            return jsonify({"success": True, "data": {"allowed": False, "message": "身份验证失败"}})

    except Exception as e:
        return jsonify({"success": False, "message": f"服务器内部错误: {e}"}), 500

