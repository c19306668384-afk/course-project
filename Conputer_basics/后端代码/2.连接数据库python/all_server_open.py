from flask import Flask, jsonify
from flask_cors import CORS
from db_configuration import init_app as init_db_app, con_mysql
from datetime import datetime

# 导入所有蓝图变量
from user_login import login_bp
from user_add import add_user_bp
from booking import booking_bp
from admin import admin_bp
from face import face_bp # <-- 关键修复：使用我们新 face.py 中定义的 face_bp

def create_app():
    app = Flask(__name__)
    
    # --- 跨域配置 ---
    CORS(app) 
    
    # --- 数据库配置 ---
    app.config['MYSQL_HOST'] = "47.106.222.181"
    app.config['MYSQL_USER'] = "group1"
    app.config['MYSQL_PASSWORD'] = 'group1'
    app.config['MYSQL_DB'] = 'ClassDB'
    app.config['MYSQL_PORT'] = 25083 # <-- 关键修复：从您的旧 db_config 添加端口
    
    # --- 初始化数据库 ---
    init_db_app(app)

    # --- 注册蓝图 ---
    app.register_blueprint(login_bp, url_prefix='/api')
    app.register_blueprint(add_user_bp, url_prefix='/api')
    app.register_blueprint(booking_bp, url_prefix='/api')
    app.register_blueprint(admin_bp, url_prefix='/api')
    app.register_blueprint(face_bp, url_prefix='/api') # <-- 关键修复

    # --- 定义直接属于 app 的路由 ---
    @app.route('/api/rooms', methods=['GET'])
    def get_rooms():
        # 关键修复：查询正确的列名
        sql_rooms = "SELECT id, name, capacity, location, imageUrl, openTime, closeTime FROM group1_meeting_room"
        rooms_result = con_mysql(sql_rooms)
        
        if not rooms_result['success']:
            return jsonify({"success": False, "message": f"数据库查询失败: {rooms_result.get('error')}"}), 500

        rooms = rooms_result['data']

        # ... (动态计算 status 的逻辑保持不变) ...
        now_time = datetime.now().strftime('%H:%M')
        now_date = datetime.now().strftime('%Y-%m-%d')
        sql_bookings = "SELECT roomId, status FROM group1_booking WHERE date = %s AND startTime <= %s AND endTime > %s AND status IN ('CONFIRMED', 'PENDING')"
        bookings_result = con_mysql(sql_bookings, (now_date, now_time, now_time))
        active_bookings = {b['roomId']: b['status'] for b in bookings_result.get('data', [])}
        for room in rooms:
            if room['id'] in active_bookings:
                room['status'] = 'RESERVED' if active_bookings[room['id']] == 'PENDING' else 'OCCUPIED'
            else:
                room['status'] = 'AVAILABLE'

        # 关键修复：返回前端期望的 "data" 键
        return jsonify({"success": True, "data": rooms})

    return app

# --- 启动服务器 ---
if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=5000, debug=True)
