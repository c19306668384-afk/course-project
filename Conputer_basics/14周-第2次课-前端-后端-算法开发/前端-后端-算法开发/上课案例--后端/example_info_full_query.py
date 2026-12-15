from flask import Blueprint,  jsonify
from db_con import con_mysql

example_info_full_query_bp = Blueprint('example_info_full_query', __name__)

"""
API接口：全量查询example_info数据
接口路径：POST /api/example_info/full_query

请求体示例：
{}

备注：无需参数，返回所有数据的完整字段
"""

@example_info_full_query_bp.route('/api/example_info/full_query', methods=['POST'])
def full_query_example_info():
    try:
        # 查询所有example_info数据，返回全部字�?
        sql = "SELECT * FROM group2_emo_info ORDER BY execute_time DESC"
        # 执行SQL
        result = con_mysql(sql)
        
        if result['success']:
            return jsonify({
                "success": True,
                "message": "全量查询成功",
                "data": result.get('data', []),
                "count": len(result.get('data', []))
            }), 200
        else:
            return jsonify({
                "success": False,
                "message": "全量查询失败",
                "error": result.get('error', '未知错误')
            }), 500
            
    except Exception as e:
        return jsonify({
            "success": False,
            "message": "服务器内部错�?",
            "error": str(e)
        }), 500