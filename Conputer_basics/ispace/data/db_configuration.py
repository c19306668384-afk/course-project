import pymysql
from flask import g, current_app

def get_db():
    if 'db' not in g:
        try:
            port = int(current_app.config.get('MYSQL_PORT', 3306))
        except (ValueError, TypeError):
            port = 3306

        # 增加 connect_timeout 防止网络不通时长时间卡死
        g.db = pymysql.connect(
            host=current_app.config['MYSQL_HOST'],
            user=current_app.config['MYSQL_USER'],
            password=current_app.config['MYSQL_PASSWORD'],
            database=current_app.config['MYSQL_DB'],
            port=port, 
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor,
            connect_timeout=10 
        )
    return g.db

def close_db(e=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_app(app):
    app.teardown_appcontext(close_db)

def con_mysql(sql, params=None):
    """通用 SQL 执行函数"""
    cursor = None
    try:
        db = get_db()
        cursor = db.cursor()
        cursor.execute(sql, params)
        
        sql_upper = sql.strip().upper()
        if sql_upper.startswith(('INSERT', 'UPDATE', 'DELETE', 'REPLACE')):
            db.commit()
            result = {
                "success": True, 
                "affected_rows": cursor.rowcount,
                "message": "操作成功"
            }
            if sql_upper.startswith('INSERT'):
                result['lastrowid'] = cursor.lastrowid
            return result
        else:
            return {"success": True, "data": cursor.fetchall()}

    except pymysql.MySQLError as e:
        print(f"DATABASE ERROR: {e}")
        # 尝试回滚
        try:
            if 'db' in locals() and db: db.rollback()
        except: pass
        return {"success": False, "error": f"DB Error: {e.args[1] if len(e.args)>1 else str(e)}"}
        
    except Exception as e:
        print(f"SYSTEM ERROR: {e}")
        return {"success": False, "error": str(e)}
        
    finally:
        if cursor: cursor.close()