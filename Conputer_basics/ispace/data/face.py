import base64
import json
import os
import cv2
import numpy as np
import pytz
from datetime import datetime
from flask import Blueprint, request, jsonify
from db_configuration import con_mysql

face_bp = Blueprint('face_bp', __name__)

DEEPFACE_AVAILABLE = False
try:
    from deepface import DeepFace
    # 延迟加载，防止启动过慢
    # DeepFace.build_model("Facenet512") 
    DEEPFACE_AVAILABLE = True
except ImportError:
    print("WARNING: DeepFace not installed.")

def base64_to_cv2(b64_str):
    if not b64_str: return None
    if ',' in b64_str: b64_str = b64_str.split(',')[1]
    try:
        img_data = base64.b64decode(b64_str)
        np_arr = np.frombuffer(img_data, np.uint8)
        return cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
    except: return None

def find_cosine_distance(source, test):
    a = np.matmul(np.transpose(source), test)
    b = np.sum(np.multiply(source, source))
    c = np.sum(np.multiply(test, test))
    return 1 - (a / (np.sqrt(b) * np.sqrt(c)))

@face_bp.route('/upload', methods=['POST'])
def face_upload():
    """
    用户上传多张人脸 (手机竖屏兼容版)
    逻辑：如果原图检测不到，尝试旋转图片（90度/180度/270度）再次检测
    """
    if not DEEPFACE_AVAILABLE:
        return jsonify({'status': 'error', 'message': '服务端组件缺失'}), 500

    data = request.get_json()
    if 'images' in data:
        image_list = data['images']
    elif 'image' in data:
        image_list = [data['image']]
    else:
        return jsonify({'status': 'error', 'message': '参数错误'}), 400

    user_id = data.get('userId')
    if not user_id:
        return jsonify({'status': 'error', 'message': '缺少 userId'}), 400

    try:
        vectors = []
        print(f"[{user_id}] 开始处理 {len(image_list)} 帧人脸数据 (含旋转尝试)...")

        for idx, img_b64 in enumerate(image_list):
            original_image = base64_to_cv2(img_b64)
            if original_image is None: continue

            # 定义尝试列表：[原图, 转90度, 转-90度, 转180度]
            # cv2.ROTATE_90_CLOCKWISE = 0
            # cv2.ROTATE_90_COUNTERCLOCKWISE = 2
            # cv2.ROTATE_180 = 1
            rotation_strategies = [None, cv2.ROTATE_90_CLOCKWISE, cv2.ROTATE_90_COUNTERCLOCKWISE, cv2.ROTATE_180]
            
            embedding_found = False

            for rotate_code in rotation_strategies:
                try:
                    # 处理旋转
                    if rotate_code is not None:
                        current_img = cv2.rotate(original_image, rotate_code)
                    else:
                        current_img = original_image

                    # 尝试提取
                    embedding_objs = DeepFace.represent(
                        img_path=current_img,
                        model_name='Facenet512',
                        detector_backend='opencv', 
                        enforce_detection=True
                    )
                    
                    # 如果成功执行到这里，说明检测到了
                    vectors.append(embedding_objs[0]['embedding'])
                    print(f"  -> 第 {idx+1} 帧: ✅ 提取成功 (旋转修正: {rotate_code if rotate_code is not None else '无'})")
                    embedding_found = True
                    break # 只要有一个角度成功，就跳出旋转循环，处理下一张图

                except ValueError:
                    # 当前角度没检测到，继续试下一个角度
                    continue
                except Exception:
                    continue
            
            if not embedding_found:
                print(f"  -> 第 {idx+1} 帧: ❌ 所有角度均未检测到人脸")

        # 2. 检查是否有有效数据
        if not vectors:
            return jsonify({'status': 'error', 'message': '录入失败：光线太暗或角度过大，请正对屏幕重试'}), 400

        # 3. 计算平均特征
        print(f"有效帧数: {len(vectors)}/{len(image_list)}，正在存入数据库...")
        avg_vector = [sum(col) / len(col) for col in zip(*vectors)]
        
        feature_json_str = json.dumps(avg_vector)
        feature_bytes = feature_json_str.encode('utf-8')

        sql = "UPDATE group1_user SET hasFaceRegistered = 1, face_feature = %s WHERE user_id = %s"
        result = con_mysql(sql, (feature_bytes, user_id))
        
        if result.get('success'):
            return jsonify({'status': 'success', 'message': '成功录入'})
        else:
            return jsonify({'status': 'error', 'message': '数据库更新失败'}), 500

    except Exception as e:
        print(f"Upload Error: {e}")
        return jsonify({'status': 'error', 'message': f'系统错误: {str(e)}'}), 500
    
@face_bp.route('/verify', methods=['POST'])
def access_verify():
    if not DEEPFACE_AVAILABLE: return jsonify({'status': 'error', 'message': '组件缺失'}), 500
    data = request.get_json()
    room_id = data.get('roomId')
    image = base64_to_cv2(data.get('image')) # 注意这里用回你原来的函数名
    
    if not room_id or image is None: return jsonify({'status': 'error', 'message': '参数错误'}), 400

    # 获取北京时间
    tz = pytz.timezone('Asia/Shanghai')
    now_str = datetime.now(tz).strftime('%Y-%m-%d %H:%M:%S')

    # 1. 查找当前有效的预约 (增加查询 id)
    # 注意：这里我们允许 'CONFIRMED' (还没到) 和 'CHECKED_IN' (已签到但再次进出) 的人开门
    sql_booking = """
        SELECT id, userId FROM group1_booking 
        WHERE roomId = %s 
          AND status IN ('CONFIRMED', 'CHECKED_IN')
          AND %s >= STR_TO_DATE(CONCAT(date, ' ', startTime), '%%Y-%%m-%%d %%H:%%i') 
          AND %s <= STR_TO_DATE(CONCAT(date, ' ', endTime), '%%Y-%%m-%%d %%H:%%i')
        LIMIT 1
    """
    res_bk = con_mysql(sql_booking, (room_id, now_str, now_str))
    
    if not res_bk.get('data'):
        return jsonify({'status': 'error', 'message': '当前无会议，无法进入', 'access': 'denied'}), 200
    
    booking_info = res_bk['data'][0]
    target_uid = booking_info['userId']
    current_booking_id = booking_info['id'] # 获取预约记录的唯一ID

    # 2. 获取已注册特征
    sql_u = "SELECT face_feature, user_name FROM group1_user WHERE user_id = %s"
    res_u = con_mysql(sql_u, (target_uid,))
    
    if not res_u.get('data') or not res_u['data'][0]['face_feature']:
        return jsonify({'status': 'error', 'message': '预约人未录入人脸', 'access': 'denied'}), 200

    try:
        stored_blob = res_u['data'][0]['face_feature']
        username = res_u['data'][0]['user_name']
        
        if isinstance(stored_blob, bytes): stored_blob = stored_blob.decode('utf-8')
        stored_vec = json.loads(stored_blob)

        # 3. 实时比对
        live_objs = DeepFace.represent(img_path=image, model_name='Facenet512', detector_backend='opencv', enforce_detection=True)
        live_vec = live_objs[0]['embedding']
        
        distance = find_cosine_distance(stored_vec, live_vec)
        threshold = float(os.getenv('FACE_THRESHOLD', 0.30)) # 保持严格阈值
        
        print(f"用户: {username}, 距离: {distance}, 阈值: {threshold}")

        if distance < threshold:
            # ✅【新增逻辑】验证通过，执行签到！
            # 更新 checkInTime 和 status
            update_sql = """
                UPDATE group1_booking 
                SET status = 'CHECKED_IN', checkInTime = %s 
                WHERE id = %s AND checkInTime IS NULL
            """
            # 只有第一次刷脸才更新时间，防止重复刷脸覆盖时间
            con_mysql(update_sql, (now_str, current_booking_id))

            return jsonify({
                'status': 'success', 
                'message': f'验证通过，欢迎 {username}', 
                'access': 'granted',
                'username': username
            })
        else:
            return jsonify({'status': 'error', 'message': '人脸不匹配', 'access': 'denied'}), 200

    except Exception as e:
        print(f"Verify Error: {e}")
        return jsonify({'status': 'error', 'message': '比对出错'}), 500