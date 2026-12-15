from flask import Blueprint, request, jsonify
from db_configuration import con_mysql
from werkzeug.security import check_password_hash  # 导入哈希校验函数

# 1. 创建蓝图，并确保变量名为 login_bp
login_bp = Blueprint('user_login_bp', __name__)

# 2. 定义路由
@login_bp.route('/user/login', methods=['POST'])
def login():
    data = request.get_json()
    user_name = data.get('username')
    password = data.get('password')

    if not user_name or not password:
        return jsonify({"success": False, "message": "用户名和密码不能为空"}), 400

    sql = "SELECT * FROM group1_user WHERE user_name = %s"
    result = con_mysql(sql, (user_name,))

    if result['success'] and result['data']:
        user = result['data'][0]
        # --- 关键修改：使用哈希值进行密码校验 ---
        if check_password_hash(user['password'], password):
            response_data = {
                "id": user['user_id'],
                "name": user['user_name'],
                "role": user['role'],
                "token": "simulated_token_for_" + str(user['user_id']),
                "hasFaceRegistered": bool(user['hasFaceRegistered']),
                "isApproved": bool(user['isApproved'])
            }
            return jsonify({"success": True, "message": "登录成功", "data": response_data})
    
    return jsonify({"success": False, "message": "用户名或密码错误"}), 401

