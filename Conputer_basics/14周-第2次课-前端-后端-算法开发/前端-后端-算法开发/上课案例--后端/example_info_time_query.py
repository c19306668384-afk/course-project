from flask import Blueprint, request, jsonify
from db_con import con_mysql

example_info_time_query_bp = Blueprint('example_info_time_query', __name__)

"""
API接口：时间段查询example_info数据
接口路径：POST /api/example_info/time_query

请求体示例：
{
  "start_time": "2025-01-01 00:00:00",
  "end_time": "2025-12-31 23:59:59"
}

字段说明：
- start_time (必需)：字符串，起始时间，格式：YYYY-MM-DD HH:MM:SS
- end_time (必需)：字符串，终止时间，格式：YYYY-MM-DD HH:MM:SS
"""

@example_info_time_query_bp.route('/api/example_info/time_query', methods=['POST'])
def time_query_example_info():
    try:
        data = request.get_json()
        
        # 验证必需字段
        if not data:
            return jsonify({
                "success": False,
                "message": "请求数据不能为空"
            }), 400
        
        start_time = data.get('start_time')
        end_time = data.get('end_time')
        
        # 验证时间参数
        if not start_time or not end_time:
            return jsonify({
                "success": False,
                "message": "起始时间和终止时间不能为空"
            }), 400
        
        # 构建SQL查询语句 - 根据时间段查询
        sql = "SELECT * FROM group2_emo_info WHERE execute_time BETWEEN %s AND %s ORDER BY execute_time DESC"
        params = (start_time, end_time)
        
        # 执行SQL
        result = con_mysql(sql, params)
        
        if result['success']:
            return jsonify({
                "success": True,
                "message": "时间段查询成功",
                "data": result.get('data', []),
                "count": len(result.get('data', [])),
                "time_range": {
                    "start_time": start_time,
                    "end_time": end_time
                }
            }), 200
        else:
            return jsonify({
                "success": False,
                "message": "时间段查询失败",
                "error": result.get('error', '未知错误')
            }), 500
            
    except Exception as e:
        return jsonify({
            "success": False,
            "message": "服务器内部错误",
            "error": str(e)
        }), 500