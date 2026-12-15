from flask import Blueprint, request, jsonify
from db_con import con_mysql

example_info_add_bp = Blueprint('example_info_add', __name__)

"""
API鎺ュ彛锛氭坊鍔爀xample_info鏁版嵁
鎺ュ彛璺緞锛歅OST /api/example_info/add

璇锋眰浣撶ず渚嬶細
{
  "emotion_state": "寮€蹇�",
  "video_path": "/videos/test1.mp4",
  "confidence": 0.95
}

瀛楁璇存槑锛�
- emotion_state (鍙€�)锛氬瓧绗︿覆锛屾弿杩癳motion_state
- video_path (鍙€�)锛氬瓧绗︿覆锛岃棰戞枃浠惰矾寰�
- confidence (鍙€�)锛氭诞鐐规暟锛宑onfidence鍊�(0-1)
"""


@example_info_add_bp.route('/api/example_info/add', methods=['POST'])
def add_example_info():
    try:
        data = request.get_json()

        # 楠岃瘉蹇呴渶瀛楁
        if not data:
            return jsonify({
                "success": False,
                "message": "璇锋眰鏁版嵁涓嶈兘涓虹┖"
            }), 400

        # 鑾峰彇璇锋眰鏁版嵁
        emotion_state = data.get('emotion_state')
        video_path = data.get('video_path')
        confidence = data.get('confidence')

        # 鏋勫缓SQL璇彞
        sql = """
        INSERT INTO group2_emo_info (emotion_state, video_path, confidence)
        VALUES (%s, %s, %s)
        """
        params = (emotion_state, video_path, confidence)

        # 鎵цSQL
        result = con_mysql(sql, params)

        if result['success']:
            return jsonify({
                "success": True,
                "message": "example_info鏁版嵁娣诲姞鎴愬姛",
                "data": {
                    "id": result.get('lastrowid'),
                    "emotion_state": emotion_state,
                    "video_path": video_path,
                    "confidence": confidence
                }
            }), 201
        else:
            return jsonify({
                "success": False,
                "message": "娣诲姞澶辫触",
                "error": result.get('error', '鏈煡閿欒')
            }), 500

    except Exception as e:
        return jsonify({
            "success": False,
            "message": "鏈嶅姟鍣ㄥ唴閮ㄩ敊璇�",
            "error": str(e)
        }), 500