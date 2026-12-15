from flask import Blueprint, request, jsonify
from db_con import con_mysql

example_info_query_bp = Blueprint('example_info_query', __name__)

"""
API接口：条件查询example_info数据
接口路径：POST /api/example_info/query

请求体示例：
{
  "id": 1,
  "情绪状态": "开心"
}

字段说明：
- id (可选)：整数，记录ID
- 情绪状态 (可选)：字符串，按情绪状态筛选
"""

"""
API接口：查询所有example_info数据
接口路径：POST /api/example_info/query_all

请求体示例：
{}

备注：无需参数，返回所有数据
"""

@example_info_query_bp.route('/api/example_info/query', methods=['POST'])
def query_example_info():
    try:
        data = request.get_json()
        
        # 获取查询参数
        id = data.get('id') if data else None
        情绪状态 = data.get('情绪状态') if data else None
        
        # 构建SQL查询语句
        sql = "SELECT * FROM example_info WHERE 1=1"
        params = []
        
        # 根据条件添加查询参数
        if id:
            sql += " AND id = %s"
            params.append(id)
        
        if 情绪状态:
            sql += " AND 情绪状态 = %s"
            params.append(情绪状态)
        
        sql += " ORDER BY 执行时间 DESC"
        
        # 执行SQL
        result = con_mysql(sql, params)
        
        if result['success']:
            return jsonify({
                "success": True,
                "message": "查询成功",
                "data": result.get('data', []),
                "count": len(result.get('data', []))
            }), 200
        else:
            return jsonify({
                "success": False,
                "message": "查询失败",
                "error": result.get('error', '未知错误')
            }), 500
            
    except Exception as e:
        return jsonify({
            "success": False,
            "message": "服务器内部错误",
            "error": str(e)
        }), 500

# 查询所有example_info数据
@example_info_query_bp.route('/api/example_info/query_all', methods=['POST'])
def query_all_example_info():
    try:
        sql = "SELECT * FROM group2_emo_info ORDER BY execute_time DESC"
        
        # 执行SQL
        result = con_mysql(sql)
        
        if result['success']:
            return jsonify({
                "success": True,
                "message": "查询所有数据成功",
                "data": result.get('data', []),
                "count": len(result.get('data', []))
            }), 200
        else:
            return jsonify({
                "success": False,
                "message": "查询失败",
                "error": result.get('error', '未知错误')
            }), 500
            
    except Exception as e:
        return jsonify({
            "success": False,
            "message": "服务器内部错误",
            "error": str(e)
        }), 500