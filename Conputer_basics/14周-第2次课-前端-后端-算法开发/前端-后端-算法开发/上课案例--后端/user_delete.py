from flask import Blueprint, request, jsonify
from db_con import con_mysql

user_delete_bp = Blueprint('user_delete', __name__)

"""
API接口：删除用户
接口路径：POST /api/user/delete

请求体示例：
{
  "username": "testuser"
}

字段说明：
- username (必需)：字符串，要删除的用户名
"""

@user_delete_bp.route('/api/user/delete', methods=['POST'])
def delete_user():
    try:
        data = request.get_json()
        
        # 验证必需字段
        if not data:
            return jsonify({
                "success": False,
                "message": "请求数据不能为空"
            }), 400
        
        username = data.get('username')
        
        # 验证用户名是否为空
        if not username:
            return jsonify({
                "success": False,
                "message": "用户名不能为空"
            }), 400
        
        # 首先检查用户是否存在
        check_sql = "SELECT username FROM group2_user WHERE username = %s"
        check_result = con_mysql(check_sql, (username,))
        
        if not check_result['success'] or not check_result['data']:
            return jsonify({
                "success": False,
                "message": "用户不存在"
            }), 404
        
        # 构建删除SQL语句
        sql = "DELETE FROM group2_user WHERE username = %s"
        params = (username,)
        
        # 执行SQL
        result = con_mysql(sql, params)
        
        if result['success']:
            return jsonify({
                "success": True,
                "message": "用户删除成功",
                "data": {
                    "username": username,
                    "affected_rows": result.get('affected_rows')
                }
            }), 200
        else:
            return jsonify({
                "success": False,
                "message": "删除用户失败",
                "error": result.get('error', '未知错误')
            }), 500
            
    except Exception as e:
        return jsonify({
            "success": False,
            "message": "服务器内部错误",
            "error": str(e)
        }), 500