from flask import Blueprint, request, jsonify, current_app
from db_configuration import con_mysql
from werkzeug.security import check_password_hash
import jwt
import datetime

login_bp = Blueprint('user_login_bp', __name__)

@login_bp.route('/user/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')

    if not username or not password:
        return jsonify({"success": False, "message": "参数缺失"}), 400

    sql = "SELECT * FROM group1_user WHERE user_name = %s"
    res = con_mysql(sql, (username,))

    if not res['data']:
        return jsonify({"success": False, "message": "用户不存在"}), 401
    
    user = res['data'][0]

    if check_password_hash(user['password'], password):
        if not user.get('isApproved'):
            return jsonify({"success": False, "message": "账户待审核"}), 403

        # 使用环境变量中的 Key
        secret = current_app.config.get('JWT_SECRET_KEY')
        payload = {
            'id': user['user_id'],
            'name': user['user_name'],
            'role': user['role'],
            'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=24)
        }
        token = jwt.encode(payload, secret, algorithm='HS256')

        return jsonify({
            "success": True, 
            "data": {
                "id": user['user_id'],
                "name": user['user_name'],
                "role": user['role'],
                "department": user.get('department'), 
                "token": token,
                "hasFaceRegistered": bool(user['hasFaceRegistered'])
            }
        })
    else:
        return jsonify({"success": False, "message": "密码错误"}), 401

# --- 新增：验证 Token (README中提及) ---
@login_bp.route('/user/verify-token', methods=['POST'])
def verify_token():
    token = request.headers.get('Authorization')
    if not token:
        return jsonify({"success": False, "message": "无Token"}), 401
    
    if token.startswith("Bearer "): token = token[7:]

    try:
        secret = current_app.config.get('JWT_SECRET_KEY')
        decoded = jwt.decode(token, secret, algorithms=['HS256'])
        return jsonify({"success": True, "data": decoded})
    except jwt.ExpiredSignatureError:
        return jsonify({"success": False, "message": "Token已过期"}), 401
    except jwt.InvalidTokenError:
        return jsonify({"success": False, "message": "无效Token"}), 401