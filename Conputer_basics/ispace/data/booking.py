from flask import Blueprint, request, jsonify
from db_configuration import con_mysql
from datetime import datetime
import pytz

booking_bp = Blueprint('booking_bp', __name__)

@booking_bp.route('/booking/create', methods=['POST'])
def create_booking():
    data = request.get_json()
    
    # 1. 参数完整性校验
    required_fields = ['roomId', 'userId', 'date', 'startTime', 'endTime']
    for field in required_fields:
        if not data.get(field):
            return jsonify({"success": False, "message": f"缺少必要参数: {field}"}), 400

    # --- ✅ 关键修复：必须先获取变量，再使用它们 ---
    room_id = data.get('roomId')
    date_str = data.get('date')      
    start_str = data.get('startTime') # 这里定义了，后面才能用
    end_str = data.get('endTime')     
    # ---------------------------------------------

    try:
        # --- 2. 时间逻辑校验 (现在 start_str 已经有值了) ---
        
        # A. 校验结束时间是否晚于开始时间
        if start_str >= end_str:
             return jsonify({"success": False, "message": "结束时间必须晚于开始时间"}), 400

        # B. 校验是否是过去的时间
        # 构造预约的完整时间对象
        meeting_dt_str = f"{date_str} {start_str}"
        meeting_dt = datetime.strptime(meeting_dt_str, '%Y-%m-%d %H:%M')
        
        # 获取当前北京时间
        tz = pytz.timezone('Asia/Shanghai')
        now = datetime.now(tz)
        # 将预约时间也设为北京时区
        meeting_dt = tz.localize(meeting_dt)

        if meeting_dt < now:
            return jsonify({"success": False, "message": "无法预约过去的时间"}), 400
        # ---------------------------------------------------

        # --- 3. 冲突检测 (记得包含 CHECKED_IN) ---
        check_sql = """
            SELECT COUNT(*) as count 
            FROM group1_booking 
            WHERE roomId = %s 
              AND date = %s 
              AND status IN ('CONFIRMED', 'PENDING', 'CHECKED_IN')
              AND startTime < %s 
              AND endTime > %s
        """
        check_result = con_mysql(check_sql, (room_id, date_str, end_str, start_str))
        
        if not check_result.get('success'):
             return jsonify({"success": False, "message": "检查冲突时数据库出错"}), 500
             
        if check_result['data'][0]['count'] > 0:
            return jsonify({"success": False, "message": "该时段已被预约或正在审核中，请选择其他时间"}), 409

        # --- 4. 执行插入 ---
        insert_sql = """
            INSERT INTO group1_booking 
            (roomId, roomName, userId, userName, date, startTime, endTime, purpose, status) 
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'PENDING')
        """
        result = con_mysql(insert_sql, (
            room_id,
            data.get('roomName', '未知会议室'),
            data.get('userId'),
            data.get('userName', '未知用户'),
            date_str,
            start_str,
            end_str,
            data.get('purpose', '')
        ))
        
        if result.get('success'):
            return jsonify({"success": True, "message": "预约申请已提交，等待管理员审核"})
        else:
            return jsonify({"success": False, "message": f"数据库操作失败: {result.get('error')}"}), 500

    except Exception as e:
        print(f"Booking Error: {e}")
        return jsonify({"success": False, "message": f"服务器内部错误: {str(e)}"}), 500

@booking_bp.route('/bookings/my', methods=['GET'])
def get_my_bookings():
    user_id = request.args.get('userId')
    if not user_id:
        return jsonify({"success": False, "message": "缺少 userId"}), 400
        
    sql = """
        SELECT id, roomId, roomName, date, startTime, endTime, purpose, status
        FROM group1_booking 
        WHERE userId = %s 
        ORDER BY date DESC, startTime DESC
    """
    result = con_mysql(sql, (user_id,))
    return jsonify({"success": True, "data": result['data']}) if result.get('success') else (jsonify({"success": False}), 500)

# --- 新增：取消预约 (README中提及) ---
@booking_bp.route('/booking/cancel', methods=['POST'])
def cancel_booking():
    data = request.get_json()
    booking_id = data.get('bookingId')
    user_id = data.get('userId') # 校验身份，防止删除别人的

    if not booking_id or not user_id:
        return jsonify({"success": False, "message": "参数不完整"}), 400

    sql = "UPDATE group1_booking SET status = 'CANCELLED' WHERE id = %s AND userId = %s AND status IN ('PENDING', 'CONFIRMED')"
    result = con_mysql(sql, (booking_id, user_id))

    if result.get('success') and result.get('affected_rows', 0) > 0:
        return jsonify({"success": True, "message": "预约已取消"})
    else:
        return jsonify({"success": False, "message": "取消失败或记录不存在"}), 400