from flask import jsonify


def success_response(message,data=None,status_code=200):

    response = {
        "message": message,
        "status_code": status_code,
    }
    if data is not None:
        response["data"] = data

    return jsonify(response), status_code

def error_response(message,status_code=400):
    return jsonify({
        "status": "error",
        "message": message,
    }), status_code


