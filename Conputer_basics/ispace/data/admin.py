from flask import Blueprint, request, jsonify
from db_configuration import con_mysql 

admin_bp = Blueprint('admin_bp', __name__)

# --- 1. 获取所有用户 ---
@admin_bp.route('/admin/all-users', methods=['GET'])
def get_all_users():
    sql = """
        SELECT 
            user_id as id, 
            user_name as name, 
            role, 
            department,
            isApproved, 
            hasFaceRegistered ,
            violationCount
        FROM group1_user
    """
    result = con_mysql(sql)
    
    if result.get('success'):
        for user in result['data']:
            user['isApproved'] = bool(user['isApproved'])
            user['hasFaceRegistered'] = bool(user['hasFaceRegistered'])
        return jsonify({"success": True, "data": result['data']})
    else:
        return jsonify({"success": False, "message": f"查询失败: {result.get('error')}"}), 500

# --- 2. 获取待审核用户 ---
@admin_bp.route('/admin/pending-users', methods=['GET'])
def get_pending_users():
    sql = "SELECT user_id as id, user_name as name, role, department, register_time FROM group1_user WHERE isApproved = 0 ORDER BY register_time ASC"
    result = con_mysql(sql)
    
    if result.get('success'):
        return jsonify({"success": True, "data": result['data']})
    else:
        return jsonify({"success": False, "message": f"查询失败: {result.get('error')}"}), 500

# --- 3. 审批用户 ---
@admin_bp.route('/admin/approve-user', methods=['POST'])
def approve_user():
    data = request.get_json()
    user_id = data.get('userId')
    approve_action = data.get('approve') # True or False

    if user_id is None or approve_action is None:
        return jsonify({"success": False, "message": "参数不完整"}), 400

    if approve_action:
        sql = "UPDATE group1_user SET isApproved = 1 WHERE user_id = %s"
        result = con_mysql(sql, (user_id,))
        if result.get('success'):
            return jsonify({"success": True, "message": "用户已批准"})
        else:
            return jsonify({"success": False, "message": "操作失败"}), 500
    else:
        # 拒绝并删除
        try:
            con_mysql("DELETE FROM group1_booking WHERE userId = %s", (user_id,))
            result = con_mysql("DELETE FROM group1_user WHERE user_id = %s", (user_id,))
            if result.get('success'):
                return jsonify({"success": True, "message": "用户已拒绝并删除"})
            else:
                return jsonify({"success": False, "message": "删除失败"}), 500
        except Exception as e:
            return jsonify({"success": False, "message": f"异常: {str(e)}"}), 500

# --- 4. 获取所有预约 ---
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
    if result.get('success'):
        return jsonify({"success": True, "data": result['data']})
    else:
        return jsonify({"success": False, "message": "查询失败"}), 500

# --- 5. 更新预约状态 ---
@admin_bp.route('/admin/update-booking-status', methods=['POST'])
def update_booking_status():
    data = request.get_json()
    booking_id = data.get('bookingId')
    status = data.get('status') # 'CONFIRMED' or 'CANCELLED'

    if not booking_id or not status:
        return jsonify({"success": False, "message": "参数缺失"}), 400

    sql = "UPDATE group1_booking SET status = %s WHERE id = %s"
    result = con_mysql(sql, (status, booking_id))

    if result.get('success'):
        return jsonify({"success": True, "message": "状态已更新"})
    else:
        return jsonify({"success": False, "message": "更新失败"}), 500