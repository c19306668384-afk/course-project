#运行代码
## 1. 激活虚拟环境 (前面会出现 (venv) 字样)
#venv\Scripts\activate

# 2. 启动主程序
#python all_server_open.py


import os
from flask import Flask, jsonify
from flask_cors import CORS
from dotenv import load_dotenv # 需安装: pip install python-dotenv
from datetime import datetime
import pytz

# 导入配置和数据库
from db_configuration import init_app as init_db_app, con_mysql

# 导入蓝图
from user_login import login_bp
from user_add import add_user_bp
from booking import booking_bp
from admin import admin_bp
from face import face_bp
from auto_release import start_auto_release_task

# 加载环境变量
load_dotenv()

def create_app():
    app = Flask(__name__)
    
    # --- 1. 配置加载 ---
    app.config['MYSQL_HOST'] = os.getenv('MYSQL_HOST', 'localhost')
    app.config['MYSQL_USER'] = os.getenv('MYSQL_USER', 'root')
    app.config['MYSQL_PASSWORD'] = os.getenv('MYSQL_PASSWORD', '')
    app.config['MYSQL_DB'] = os.getenv('MYSQL_DB', 'ClassDB')
    app.config['MYSQL_PORT'] = int(os.getenv('MYSQL_PORT', 3306))
    app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'dev_secret')

    # --- 2. 跨域配置 ---
    origins = os.getenv('ALLOWED_ORIGINS', '*')
    CORS(app, resources={r"/api/*": {"origins": origins}})
    
    # --- 3. 初始化数据库 ---
    init_db_app(app)

    # --- 4. 注册蓝图 ---
    app.register_blueprint(login_bp, url_prefix='/api')
    app.register_blueprint(add_user_bp, url_prefix='/api')
    app.register_blueprint(booking_bp, url_prefix='/api')
    app.register_blueprint(admin_bp, url_prefix='/api')
    app.register_blueprint(face_bp, url_prefix='/api')

    # --- 5. 获取会议室列表及其实时状态 ---
    @app.route('/api/rooms', methods=['GET'])
    def get_rooms():
        # A. 查询基础信息
        sql_rooms = "SELECT id, name, capacity, location, imageUrl, openTime, closeTime FROM group1_meeting_room"
        rooms_result = con_mysql(sql_rooms)
        
        if not rooms_result.get('success'):
            return jsonify({"success": False, "message": f"数据库查询失败: {rooms_result.get('error')}"}), 500

        rooms = rooms_result['data']

        # B. 获取当前北京时间
        tz = pytz.timezone('Asia/Shanghai')
        now = datetime.now(tz)
        now_time_str = now.strftime('%H:%M')    
        now_date_str = now.strftime('%Y-%m-%d') 

        # C. 查询占用情况
        sql_bookings = """
            SELECT roomId, status FROM group1_booking 
            WHERE date = %s 
              AND startTime <= %s 
              AND endTime > %s 
              AND status IN ('CONFIRMED', 'PENDING','CHECKED_IN')
        """
        bookings_result = con_mysql(sql_bookings, (now_date_str, now_time_str, now_time_str))
        active_bookings = {b['roomId']: b['status'] for b in bookings_result.get('data', [])}

        # D. 计算状态
        for room in rooms:
            room_id = room['id']
            # 确保时间格式有前导零 (8:00 -> 08:00)
            open_t = room.get('openTime', '00:00').zfill(5)
            close_t = room.get('closeTime', '23:59').zfill(5)

            if not (open_t <= now_time_str <= close_t):
                room['status'] = 'CLOSED' 
            elif room_id in active_bookings:
                if active_bookings[room_id] == 'PENDING':
                    room['status'] = 'RESERVED'
                elif active_bookings[room_id] in ['CONFIRMED', 'CHECKED_IN']:
                    room['status'] = 'OCCUPIED'
            else:
                room['status'] = 'AVAILABLE'

        return jsonify({"success": True, "data": rooms})

    return app

if __name__ == '__main__':
    app = create_app()
    # DeepFace 在 reloader 模式下可能崩溃，调试时建议 False
    start_auto_release_task(app)
    app.run(host='0.0.0.0', port=5000, debug=True, use_reloader=False)