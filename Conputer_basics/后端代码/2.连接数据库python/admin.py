from flask import Blueprint, request, jsonify
from db_configuration import con_mysql 

admin_bp = Blueprint('admin_bp', __name__)

# --- 用户管理 API ---

@admin_bp.route('/admin/pending-users', methods=['GET'])
def get_pending_users():
    sql = "SELECT user_id as id, user_name as name, role FROM group1_user WHERE isApproved = 0"
    result = con_mysql(sql)
    
    if result['success']:
        return jsonify({"success": True, "data": result['data']})
    else:
        return jsonify({"success": False, "message": f"数据库查询失败: {result.get('error')}"}), 500

@admin_bp.route('/admin/all-users', methods=['GET'])
def get_all_users():
    sql = """
        SELECT 
            user_id as id, 
            user_name as name, 
            role, 
            isApproved, 
            hasFaceRegistered 
        FROM group1_user
    """
    result = con_mysql(sql)
    
    if result['success']:
        # 🐞 BUG FIX: The error was here. Changed function call syntax to assignment.
        for user in result['data']:
            user['isApproved'] = bool(user['isApproved']) # <-- 修正后的代码
            user['hasFaceRegistered'] = bool(user['hasFaceRegistered']) # <-- 修正后的代码
        return jsonify({"success": True, "data": result['data']})
    else:
        return jsonify({"success": False, "message": f"数据库查询失败: {result.get('error')}"}), 500

@admin_bp.route('/admin/approve-user', methods=['POST'])
def approve_user():
    data = request.get_json()
    user_id = data.get('userId')
    approve_action = data.get('approve')

    if user_id is None or approve_action is None:
        return jsonify({"success": False, "message": "缺少 userId 或 approve 参数"}), 400

    if approve_action:
        sql = "UPDATE group1_user SET isApproved = 1 WHERE user_id = %s"
        result = con_mysql(sql, (user_id,))
    else:
        sql = "DELETE FROM group1_user WHERE user_id = %s"
        result = con_mysql(sql, (user_id,))
    
    if result['success']:
        message = "用户已批准" if approve_action else "用户已拒绝并删除"
        return jsonify({"success": True, "message": message})
    else:
        return jsonify({"success": False, "message": f"数据库操作失败: {result.get('error')}"}), 500


# --- 预约管理 API (保持不变) ---

@admin_bp.route('/admin/all-bookings', methods=['GET'])
def get_all_bookings():
    sql = """
        SELECT
            id, roomId, roomName, userId, userName,
            date, startTime, endTime, purpose, status
        FROM group1_booking 
        ORDER BY date DESC, startTime DESC
    """
    result = con_mysql(sql)

    if result['success']:
        return jsonify({"success": True, "data": result['data']})
    else:
        return jsonify({"success": False, "message": f"数据库查询失败: {result.get('error')}"}), 500

@admin_bp.route('/admin/update-booking-status', methods=['POST'])
def update_booking_status():
    data = request.get_json()
    booking_id = data.get('bookingId')
    status = data.get('status')

    if not booking_id or not status:
        return jsonify({"success": False, "message": "缺少 bookingId 或 status 参数"}), 400
    
    if status not in ['CONFIRMED', 'CANCELLED']:
        return jsonify({"success": False, "message": "无效的状态值"}), 400

    sql = "UPDATE group1_booking SET status = %s WHERE id = %s"
    result = con_mysql(sql, (status, booking_id))

    if result['success']:
        return jsonify({"success": True, "message": "预约状态更新成功"})
    else:
        return jsonify({"success": False, "message": f"数据库操作失败: {result.get('error')}"}), 500
