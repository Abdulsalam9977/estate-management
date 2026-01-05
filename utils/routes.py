from flask import Flask, request, jsonify

from db.connection import r
from queries import create_user, login_user, get_resident_by_user_id, create_property, get_all_staff, \
    create_service_request, get_resident_service_requests, get_all_service_requests, update_service_requests_status, \
    create_notification, get_user_email, get_all_user_email, get_occupancy_reports, get_service_request_report, \
    get_property, create_staff, create_residents, get_user, update_property_status
from security import authorize_user, send_notification

app = Flask(__name__)

@app.post('/signup')
def register():
    data = request.get_json()

    name = data.get("name")
    email = data.get("email")
    phone = data.get("phone")
    role = data.get("role")
    password = data.get("password")

    if not all([name, email, phone, role, password]):
        return jsonify({
            "error": "missing required field(s)",
        }),400

    new = create_user(name, email, phone, role, password)
    return jsonify({
        "message": 'user registered successfully',
        "user_id": new,
    }),201

@app.post('/login')
def login():
    data = request.get_json()
    email = data.get("email")
    password = data.get("password")
    if not all([email, password]):
        return jsonify({
            "error": "missing required field(s)",
        }),400

    response, status = login_user(email, password)
    return jsonify(response), status

@app.post('/residents')
def create_resident_route():
    token = authorize_user()
    if token is None:
        return jsonify({
            "error": "no bearer token found"
        }),404
    if token is False:
        return jsonify({
            "error": "incorrect or invalid bearer token"
        }),400

    if token['role'] != "admin":
        return jsonify({
            "error": "unauthorized",
        }),403

    data = request.get_json()

    user_id = data.get("user_id")
    property_id = data.get("property_id")
    tenancy_status = data.get("tenancy_status")

    if not all([user_id, property_id, tenancy_status]):
        return jsonify({
            "error": "missing required field(s)",
        }),400

    resident = create_residents(user_id, property_id, tenancy_status)
    update_property_status(property_id, 'occupied')
    return jsonify({
        "message": 'resident created successfully',
        "resident_id": resident,
    }),201

@app.get('/residents/<resident_id>')
def get_resident(resident_id):
    token = authorize_user()
    if token is None:
        return jsonify({
            "error": "no bearer token found"
        }),404
    if token is False:
        return jsonify({
            "error": "incorrect or invalid bearer token"
        }),400

    if token['role'] not in ['admin', 'staff']:
        return jsonify({
            "error": "unauthorized",
        }),403
    resident = get_resident_by_user_id(resident_id)
    if not resident:
        return jsonify({
            "error": "resident not found",
        }),404
    return jsonify({
        "resident": resident,
    }),200

@app.post('/properties')
def create_property_route():
    token = authorize_user()
    if token is None:
        return jsonify({
            "error": "no bearer token found"
        }),404
    if token is False:
        return jsonify({
            "error": "incorrect or invalid bearer token"
        }),400

    if token['role'] != "admin":
        return jsonify({
            "error": "unauthorized",
        }),403

    data = request.get_json()

    property_type = data.get("property_type")
    status = data.get("status")

    if not all([property_type, status]):
        return jsonify({
            "error": "missing required field(s)",
        }),400

    property = create_property(property_type, status)
    return jsonify({
        "message": 'property created successfully',
        "property_id": property
    }),201

@app.get('/properties/<property_id>')
def get_property_route(property_id):
    token = authorize_user()
    if token is None:
        return jsonify({
            "error": "no bearer token found"
        }),404
    if token is False:
        return jsonify({
            "error": "incorrect or invalid bearer token"
        }),400

    if token['role'] not in ['admin', 'resident']:
        return jsonify({
            "error": "unauthorized",
        }),403

    property_data = get_property(property_id)
    if not property_data:
        return jsonify({
            "error": "property not found",
        }),404

    return jsonify(property_data),200

@app.post('/staff')
def create_staff_route():
    token = authorize_user()
    if token is None:
        return jsonify({
            "error": "no bearer token found"
        }),404
    if token is False:
        return jsonify({
            "error": "incorrect or invalid bearer token"
        }),400

    if token['role'] != "admin":
        return jsonify({
            "error": "unauthorized",
        }),403

    data = request.get_json()

    user_id = data.get("user_id")
    staff_role = data.get("staff_role")
    duty_shift = data.get("duty_shift")

    if not all([user_id, staff_role, duty_shift]):
        return jsonify({
            "error": "missing required field(s)",
        }),400

    staff = create_staff(user_id, staff_role, duty_shift)
    return jsonify({
        "message": 'staff created successfully',
        "staff_id": staff,
    }),201

@app.get('/staff')
def get_staff_route():
    token = authorize_user()
    if token is None:
        return jsonify({
            "error": "no bearer token found"
        }),404
    if token is False:
        return jsonify({
            "error": "incorrect or invalid bearer token"
        }),400

    if token['role'] != "admin":
        return jsonify({
            "error": "unauthorized",
        }),403

    staff = get_all_staff()
    return jsonify({
        "count": len(staff),
        "staff": staff
    }),200

@app.post('/requests')
def create_request_routes():
    user = authorize_user()
    if user is None:
        return jsonify({
            "error": "no bearer token found"
        }), 404
    if user is False:
        return jsonify({
            "error": "incorrect or invalid bearer token"
        }), 400
    if user['role'] != "resident":
        return jsonify({
            "error": "unauthorized",
        }),403

    data = request.get_json()

    title = data.get("title")
    description = data.get("description")

    if not all([title, description]):
        return jsonify({
            "error": "missing required field(s)",
        }),400

    resident = get_resident_by_user_id(user["user_id"])
    if not resident:
        return jsonify({
            "error": "resident not found",
        }),404
    resident_id = resident['resident_id']
    request_id = create_service_request(resident_id, title, description)
    return jsonify({
        "message": 'service request created successfully',
        "request_id": request_id,
    }),201

@app.get('/my-requests')
def get_my_requests():
    user = authorize_user()
    if user is None:
        return jsonify({
            "error": "no bearer token found"
        }), 404
    if user is False:
        return jsonify({
            "error": "incorrect or invalid bearer token"
        }), 400
    if user['role'] != "resident":
        return jsonify({
            "error": "unauthorized",
        }), 403
    resident = get_resident_by_user_id(user["user_id"])
    if not resident:
        return jsonify({
            "error": "resident not found",
        }),404
    requests = get_resident_service_requests(resident['resident_id'])
    return jsonify({
        "count": len(requests),
        "requests": requests
    }),200

@app.get('/all-requests')
def get_all_requests():
    user = authorize_user()
    if user is None:
        return jsonify({
            "error": "no bearer token found"
        }), 404
    if user is False:
        return jsonify({
            "error": "incorrect or invalid bearer token"
        }), 400
    if user['role'] != "admin":
        return jsonify({
            "error": "unauthorized",
        }), 403
    requests = get_all_service_requests()
    return jsonify({
        "count": len(requests),
        "requests": requests
    }),200

@app.patch('/requests/<request_id>')
def update_request_status(request_id):
    user = authorize_user()
    if user is None:
        return jsonify({
            "error": "no bearer token found"
        }), 404
    if user is False:
        return jsonify({
            "error": "incorrect or invalid bearer token"
        }), 400
    if user['role'] not in  ["admin","staff"]:
        return jsonify({
            "error": "unauthorized",
        }), 403

    data = request.get_json()
    status = data.get("status")

    if not status:
        return jsonify({
            "error": "status is required",
        }),400

    new = update_service_requests_status(request_id, status)
    return jsonify({
        "message": 'service request updated successfully',
        "new": new
    }),200

@app.post('/notifications')
def create_notification_route():
    user = authorize_user()
    if user is None:
        return jsonify({
            "error": "no bearer token found"
        }), 404
    if user is False:
        return jsonify({
            "error": "incorrect or invalid bearer token"
        }), 400
    if user['role'] != "admin":
        return jsonify({
            "error": "unauthorized",
        }), 403
    data = request.get_json()
    title = data.get("title")
    message = data.get("message")
    sent_to = data.get("sent_to")
    target_user_id = data.get("target_user_id")

    notification_id = create_notification(title, message, sent_to, target_user_id)
    if sent_to == "single":
        email = get_user_email(target_user_id)
        if email:
            send_notification(email,title,message)
    elif sent_to == "all":
        emails = get_all_user_email()
        for email in emails:
            send_notification(email,title,message)

    return jsonify({
        "message": "notification sent successfully",
        "notification_id": notification_id
    }),201

@app.get('/occupancy-report')
def get_report():
    user = authorize_user()
    if user is None:
        return jsonify({
            "error": "no bearer token found"
        }), 404
    if user is False:
        return jsonify({
            "error": "incorrect or invalid bearer token"
        }), 400
    if user['role'] != "admin":
        return jsonify({
            "error": "unauthorized",
        }), 403
    report = get_occupancy_reports()
    return jsonify(report),200

@app.get('/request-reports')
def get_request_reports():
    user = authorize_user()
    if user is None:
        return jsonify({
            "error": "no bearer token found"
        }), 404
    if user is False:
        return jsonify({
            "error": "incorrect or invalid bearer token"
        }), 400
    if user['role'] != "admin":
        return jsonify({
            "error": "unauthorized",
        }), 403
    report = get_service_request_report()
    return jsonify(report),200

@app.post('/logout')
def logout():
    user = authorize_user()

    if user is None:
        return jsonify({
            "error": "no bearer token found"
        }), 401

    if user is False:
        return jsonify({
            "error": "invalid or expired token"
        }), 401

    key = f"user_token:{user}"
    r.delete(key)

    return jsonify({
        "message": "logged out successfully"
    }), 200


if __name__ == '__main__':
    app.run(debug=True)


















