from flask import Blueprint, request, jsonify
from db_configuration import con_mysql
from werkzeug.security import generate_password_hash
import re

add_user_bp = Blueprint('user_add_bp', __name__)

@add_user_bp.route('/user/add', methods=['POST'])
def add_user():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')

    if not username or not password:
        return jsonify({"success": False, "message": "参数不能为空"}), 400

    if not re.match(r'^\w{4,20}$', username):
        return jsonify({"success": False, "message": "用户名格式错误(4-20位字母数字)"}), 400
    
    if len(password) < 8:
        return jsonify({"success": False, "message": "密码至少8位"}), 400

    role = 'student' # 默认角色
    hashed = generate_password_hash(password)

    sql = "INSERT INTO group1_user (user_name, password, role) VALUES (%s, %s, %s)"
    res = con_mysql(sql, (username, hashed, role))

    if res['success']:
        return jsonify({"success": True, "message": "注册成功，请等待管理员审核"})
    else:
        if 'Duplicate entry' in res.get('error', ''):
            return jsonify({"success": False, "message": "用户名已存在"}), 409
        return jsonify({"success": False, "message": "系统错误"}), 500