from flask import Blueprint, request, jsonify
from db_configuration import con_mysql

# 1. 创建蓝图
booking_bp = Blueprint('booking_bp', __name__)

# 2. 定义路由
@booking_bp.route('/booking/create', methods=['POST'])
def create_booking():
    data = request.get_json()
    try:
        sql = """
            INSERT INTO group1_booking 
            (roomId, roomName, userId, userName, date, startTime, endTime, purpose, status) 
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        result = con_mysql(sql, (
            data.get('roomId'),
            data.get('roomName'),
            data.get('userId'),
            data.get('userName'),
            data.get('date'),
            data.get('startTime'),
            data.get('endTime'),
            data.get('purpose'),
            'PENDING'
        ))
        
        if result['success']:
            return jsonify({"success": True, "message": "预约成功，等待管理员审核"})
        else:
            return jsonify({"success": False, "message": f"数据库操作失败: {result.get('error')}"}), 500

    except Exception as e:
        return jsonify({"success": False, "message": f"服务器内部错误: {e}"}), 500

@booking_bp.route('/bookings/my', methods=['GET'])
def get_my_bookings():
    user_id = request.args.get('userId')
    if not user_id:
        return jsonify({"success": False, "message": "缺少用户ID"}), 400
        
    sql = """
        SELECT
            id, roomId, roomName, userId, userName,
            date, startTime, endTime, purpose, status
        FROM group1_booking 
        WHERE userId = %s 
        ORDER BY date DESC, startTime DESC
    """
    result = con_mysql(sql, (user_id,))

    if result['success']:
        return jsonify({"success": True, "data": result['data']})
    else:
        return jsonify({"success": False, "message": f"数据库查询失败: {result.get('error')}"}), 500
