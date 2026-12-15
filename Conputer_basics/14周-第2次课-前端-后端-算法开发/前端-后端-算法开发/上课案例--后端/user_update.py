from flask import Blueprint, request, jsonify
from db_con import con_mysql

user_update_bp = Blueprint('user_update', __name__)

"""
API接口：修改用户密码
接口路径：POST /api/user/update

请求体示例：
{
  "username": "testuser",
  "password": "newpassword"
}

字段说明：
- username (必需)：字符串，用户名
- password (必需)：字符串，新密码(最长8个字符)
"""

@user_update_bp.route('/api/user/update', methods=['POST'])
def update_user():
    try:
        data = request.get_json()
        
        # 验证必需字段
        if not data:
            return jsonify({
                "success": False,
                "message": "请求数据不能为空"
            }), 400
        
        username = data.get('username')
        password = data.get('password')
        
        # 验证用户名是否为空
        if not username:
            return jsonify({
                "success": False,
                "message": "用户名不能为空"
            }), 400
        
        # 验证密码是否为空
        if not password:
            return jsonify({
                "success": False,
                "message": "密码不能为空"
            }), 400
        
        # 验证密码长度
        if len(password) > 8:
            return jsonify({
                "success": False,
                "message": "密码长度不能超过8个字符"
            }), 400
        
        # 首先检查用户是否存在
        check_sql = "SELECT username FROM group2_user WHERE username = %s"
        check_result = con_mysql(check_sql, (username,))
        
        if not check_result['success'] or not check_result['data']:
            return jsonify({
                "success": False,
                "message": "用户不存在"
            }), 404
        
        # 构建更新SQL语句
        sql = "UPDATE group2_user SET password = %s WHERE username = %s"
        params = (password, username)
        
        # 执行SQL
        result = con_mysql(sql, params)
        
        if result['success']:
            return jsonify({
                "success": True,
                "message": "用户密码更新成功",
                "data": {
                    "username": username,
                    "affected_rows": result.get('affected_rows')
                }
            }), 200
        else:
            return jsonify({
                "success": False,
                "message": "更新用户失败",
                "error": result.get('error', '未知错误')
            }), 500
            
    except Exception as e:
        return jsonify({
            "success": False,
            "message": "服务器内部错误",
            "error": str(e)
        }), 500