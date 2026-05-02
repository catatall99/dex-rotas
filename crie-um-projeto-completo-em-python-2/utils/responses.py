from flask import jsonify


def success_response(data=None, message="OK", status_code=200):
    response = {
        "success": True,
        "message": message,
        "data": data or {},
    }
    return jsonify(response), status_code
