import time
import threading
import pytz
from datetime import datetime, timedelta
import pymysql

def run_check_loop(app_config):
    """
    后台线程：双重任务
    1. 违约检测：迟到15分钟没签到 -> CANCELLED + 违约记过
    2. 自动结会：已签到且时间已过 -> COMPLETED
    """
    print(">>> 🛡️  后台自动巡检服务已启动 (违约检测 + 自动结会)...")
    
    while True:
        try:
            connection = pymysql.connect(
                host=app_config['MYSQL_HOST'],
                user=app_config['MYSQL_USER'],
                password=app_config['MYSQL_PASSWORD'],
                database=app_config['MYSQL_DB'],
                port=app_config['MYSQL_PORT'],
                charset='utf8mb4',
                cursorclass=pymysql.cursors.DictCursor
            )
            
            with connection.cursor() as cursor:
                # 获取当前时间
                tz = pytz.timezone('Asia/Shanghai')
                now = datetime.now(tz)
                now_naive = now.replace(tzinfo=None) # 去除时区信息以便对比

                # =======================================================
                # 🛡️ 任务 A: 违约检测 (迟到15分钟未签到)
                # =======================================================
                sql_violations = """
                    SELECT id, userId, roomName, userName, date, startTime
                    FROM group1_booking 
                    WHERE status = 'CONFIRMED' 
                      AND checkInTime IS NULL
                """
                cursor.execute(sql_violations)
                candidates_v = cursor.fetchall()

                for b in candidates_v:
                    try:
                        time_str = b['startTime'][0:5] 
                        start_dt = datetime.strptime(f"{b['date']} {time_str}", '%Y-%m-%d %H:%M')
                        deadline_time = start_dt + timedelta(minutes=15)

                        if now_naive > deadline_time:
                            print(f"\n[违约处理] 🚨 用户 {b['userName']} 迟到违约!")
                            
                            # 1. 释放会议室
                            cursor.execute("UPDATE group1_booking SET status = 'CANCELLED', purpose = CONCAT(purpose, ' [违约释放]') WHERE id = %s", (b['id'],))
                            # 2. 记过
                            cursor.execute("UPDATE group1_user SET violationCount = IFNULL(violationCount, 0) + 1 WHERE user_id = %s", (b['userId'],))
                            print("   -> 已释放并记录违约")
                    except ValueError: continue

                # =======================================================
                # ✅ 任务 B: 自动结会 (已签到 且 超过结束时间)
                # =======================================================
                sql_finished = """
                    SELECT id, roomName, userName, date, endTime
                    FROM group1_booking 
                    WHERE status = 'CHECKED_IN'
                """
                cursor.execute(sql_finished)
                candidates_f = cursor.fetchall()

                for b in candidates_f:
                    try:
                        # 解析结束时间
                        time_str = b['endTime'][0:5]
                        end_dt = datetime.strptime(f"{b['date']} {time_str}", '%Y-%m-%d %H:%M')
                        
                        # 如果 当前时间 > 结束时间，说明会议自然结束
                        if now_naive > end_dt:
                            print(f"\n[自动结会] 🏁 会议已结束: {b['roomName']} ({b['userName']})")
                            
                            # 更新状态为 COMPLETED
                            cursor.execute("UPDATE group1_booking SET status = 'COMPLETED' WHERE id = %s", (b['id'],))
                            print("   -> 状态已更新为 COMPLETED")
                            
                    except ValueError: continue

                connection.commit()
            
            connection.close()

        except Exception as e:
            print(f"[AutoCheck] ❌ 巡检出错: {e}")

        # 每 30 秒检查一次
        time.sleep(30)

def start_auto_release_task(app):
    config = {
        'MYSQL_HOST': app.config['MYSQL_HOST'],
        'MYSQL_USER': app.config['MYSQL_USER'],
        'MYSQL_PASSWORD': app.config['MYSQL_PASSWORD'],
        'MYSQL_DB': app.config['MYSQL_DB'],
        'MYSQL_PORT': app.config['MYSQL_PORT']
    }
    
    thread = threading.Thread(target=run_check_loop, args=(config,))
    thread.daemon = True 
    thread.start()