from flask import Blueprint, request, jsonify
from db_configuration import con_mysql
from werkzeug.security import generate_password_hash  # 导入哈希函数

# 1. 创建蓝图，并确保变量名为 add_user_bp
add_user_bp = Blueprint('user_add_bp', __name__)

# 2. 定义路由
@add_user_bp.route('/user/add', methods=['POST'])
def add_user():
    data = request.get_json()
    user_name = data.get('username')
    password = data.get('password')
    role = data.get('role', 'student')

    if not user_name or not password:
        return jsonify({"success": False, "message": "用户名和密码不能为空"}), 400

    # --- 关键修改：对密码进行哈希处理 ---
    hashed_password = generate_password_hash(password)

    # isApproved 和 hasFaceRegistered 字段由数据库默认值处理
    # --- 关键修改：将哈希后的密码存入数据库 ---
    sql = "INSERT INTO group1_user (user_name, password, role) VALUES (%s, %s, %s)"
    result = con_mysql(sql, (user_name, hashed_password, role))

    if result['success']:
        return jsonify({"success": True, "message": "注册成功，请等待管理员审核"})
    else:
        if 'Duplicate entry' in result.get('error', ''):
            return jsonify({"success": False, "message": "该用户名已被注册"}), 409
        return jsonify({"success": False, "message": f"数据库错误: {result.get('error')}"}), 500
