import pymysql
from flask import g, current_app

def get_db():
    if 'db' not in g:
        g.db = pymysql.connect(
            host=current_app.config['MYSQL_HOST'],
            user=current_app.config['MYSQL_USER'],
            password=current_app.config['MYSQL_PASSWORD'],
            database=current_app.config['MYSQL_DB'],
            port=current_app.config.get('MYSQL_PORT', 3306), # 增加端口支持
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor
        )
    return g.db

def close_db(e=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_app(app):
    app.teardown_appcontext(close_db)

def con_mysql(sql, params=None):
    db = get_db()
    cursor = db.cursor()
    try:
        cursor.execute(sql, params)
        if sql.strip().upper().startswith(('INSERT', 'UPDATE', 'DELETE')):
            db.commit()
            result = {"success": True, "affected_rows": cursor.rowcount}
            if sql.strip().upper().startswith('INSERT'):
                result['lastrowid'] = cursor.lastrowid
            return result
        else:
            result_data = cursor.fetchall()
            return {"success": True, "data": result_data}
    except Exception as e:
        db.rollback()
        print(f"DATABASE ERROR: {e}")
        return {"success": False, "error": str(e)}
    finally:
        cursor.close()
