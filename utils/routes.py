import re
import uuid

from flask import Flask, request, jsonify, url_for
from werkzeug.utils import secure_filename, send_from_directory
import os
from db.connection import r
from utils.response import success_response,error_response

from flask import send_from_directory

from utils.queries import create_user, login_user, get_resident_by_user_id, create_property, get_all_staff, \
    create_service_request, get_all_service_requests, update_service_requests_status, \
    create_notification, get_user_email, get_all_user_email, get_occupancy_reports, get_service_request_report, \
    get_property, create_staff, create_lease, get_available_properties, admin_create_user, apply_for_property_rent, \
    get_rent_application_details, save_payment_receipt,  \
    get_receipt_details, create_resident, mark_property_as_occupied, assign_resident_to_property, \
    has_active_lease, update_rental_application_status, \
    get_lease_by_resident, get_all_users, get_all_residents, get_all_properties, get_user_by_id, \
    get_service_requests_by_resident, get_resident_service_requests, get_complaint_owner_user_id, \
    approve_payment_receipt, \
    get_resident_by_user_id_db, get_admin_emails, \
    check_property_eligibility, create_rental_application_eligibility, has_existing_receipt, \
    get_estate_access_key, create_estate_access_key, get_estate_payment_by_application, create_rental_application, \
    create_estate_payment, get_property_price
from db.security import authorize_user, send_notification

app = Flask(__name__)
UPLOAD_FOLDER = 'uploads/receipt'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif','pdf'}
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

EMAIL_REGEX = r"^[a-zA-Z0-9._%+-]*[0-9]+[a-zA-Z0-9._%+-]*@gmail\.com$"


# 1. no admin, residents, and staffs dashboard
# 2. residents onboarding/properties allocation is not feasible
# 3. login not case-insensitive
# 4. inconsistent json response
# 5. no data validation
# 6. no error handling
# 7. wrong file structure and organization
# 8. no welcome email or login alert
# 9. send notification the admin on request made from residents and also a notification to the residents tellin them that
# their request has been received and will be worked on within 48 hours on weekdays and also follow-up notification e.g
# admin update on the request
# 10. get particular resident's complaint(s)
# 11. properties listing for users

@app.post('/signup')
def register():
    data = request.get_json() or {}

    name = data.get("name")
    email = data.get("email")
    phone = data.get("phone")
    password = data.get("password")

    if not all([name, email, password]):
        return error_response("Missing required fields", 400)

    if not re.match(EMAIL_REGEX, email):
        return error_response(
            "Email must be a Gmail address and include at least one number", 400
        )
    try:
        user_id = create_user(name, email, phone, password)

        send_notification(
            email=email,
            subject="Welcome to the Estate Management System",
            body=f"Hello {name},\n\nYour account has been created successfully."
        )

        return success_response(
            "Account created successfully",
            {"user_id": user_id},
            201
        )
    except Exception:
        return error_response("unable to create account", 500)

@app.post('/admin/staff/register')
def create_staff_or_admin():
    admin = authorize_user()
    if not admin or admin["role"] != "admin":
        return {"error": "Unauthorized"}, 403

    data = request.json

    user_id = admin_create_user(
        name=data["name"],
        email=data["email"],
        phone=data.get("phone"),
        role=data["role"],  # staff or admin
        password=data["password"]
    )

    return {
        "message": "User created successfully",
        "user_id": user_id
    }, 201


@app.get('/public/properties')
def list_available_properties():
    properties = get_available_properties()

    return success_response(
        "Available properties retrieved",
        {
            "count": len(properties),
            "properties": properties
        }
    )

@app.post('/login')
def login():
    data = request.get_json() or {}

    email = data.get("email")
    password = data.get("password")

    if not all([email, password]):
        return error_response("Email and password are required", 400)
    try:
        response, status = login_user(email, password)

        if status != 200:
            return error_response("Invalid email or password", 401)

        send_notification(
            email=email,
            subject="Login Alert",
            body="Your account was just logged into."
        )

        return success_response(
            "Login successful",
            response,
            200
        )
    except Exception:
        return error_response("unable to log in", 500)

@app.post("/rent-applications")
def submit_rent_application():
    user = authorize_user()
    if not user or user["role"] != "user":
        return error_response("Unauthorized", 403)

    data = request.get_json() or {}

    property_id = data.get("property_id")
    message = data.get("message")
    monthly_income = data.get("monthly_income")
    employment_status = data.get("employment_status")
    employment_duration_months = data.get("employment_duration_months")

    if not all([
        property_id,
        message,
        monthly_income,
        employment_status,
        employment_duration_months
    ]):
        return error_response("Missing required fields", 400)

    try:
        application_id = apply_for_property_rent(
            user_id=user["user_id"],
            property_id=property_id,
            message=message
        )

        create_rental_application_eligibility(
            application_id=application_id,
            monthly_income=monthly_income,
            employment_status=employment_status,
            employment_duration_months=employment_duration_months
        )

        # Check eligibility
        result = check_property_eligibility(application_id)

        if not result["eligible"]:
            update_rental_application_status(application_id, "rejected")

            send_notification(
                email=get_user_email(user["user_id"])["email"],
                subject="Rental Application Unsuccessful",
                body=(
                    "Unfortunately, you do not meet the requirements "
                    "for this property.\n\n"
                    f"Reason: {result['reason']}\n\n"
                    "Please consider other available properties."
                )
            )

            return error_response(result["reason"], 400)

        # Auto-approve application
        update_rental_application_status(application_id, "approved")

        #  Create estate payment record
        payment_reference = f"EST-{uuid.uuid4().hex[:10].upper()}"

        create_estate_payment(
            application_id=application_id,
            payment_reference=payment_reference
        )

        estate_payment = get_estate_payment_by_application(application_id)

        if not estate_payment:
            return error_response(
                "Estate payment details not found",
                500
            )

        send_notification(
            email=get_user_email(user["user_id"])["email"],
            subject="Rental Application Approved 🎉",
            body=(
                "Your rental application has been approved.\n\n"
                "Please proceed with payment using the details below:\n\n"
                f"Bank: {estate_payment['bank_name']}\n"
                f"Account Number: {estate_payment['bank_account_number']}\n"
                f"Account Name: {estate_payment['bank_account_name']}\n"
                f"Payment Reference: {estate_payment['payment_reference']}\n\n"
                "Upload your payment receipt once payment is complete."
            )
        )

        return success_response(
            "Application approved. Payment instructions sent.",
            {
                "application_id": application_id,
                "payment_details": estate_payment
            },
            201
        )

    except Exception as e:
        return error_response(f"Failed to submit application: {str(e)}", 500)

@app.post("/rent-applications/<application_id>/upload_receipt")
def upload_receipt(application_id):
    user = authorize_user()
    if not user or user["role"] != "user":
        return error_response("Unauthorized", 403)

    if "receipt" not in request.files:
        return error_response("Receipt file is required", 400)

    receipt_file = request.files["receipt"]
    if receipt_file.filename == "":
        return error_response("Receipt file is required", 400)

    try:
        # Ensure application exists & is approved
        application = get_rent_application_details(application_id)
        if not application:
            return error_response("Rental application not found", 404)

        if application["user_id"] != user["user_id"]:
            return error_response("Forbidden", 403)

        if application["status"] != "approved":
            return error_response(
                "Receipt upload allowed only for approved applications",
                400
            )

        # Prevent duplicate receipt upload
        if has_existing_receipt(application_id):
            return error_response("Receipt already uploaded", 400)

        # Save file
        if not allowed_file(receipt_file.filename):
            return error_response("Invalid file type", 400)

        filename = secure_filename(receipt_file.filename)
        file_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
        receipt_file.save(file_path)

        receipt_url = url_for(
            "uploaded_file",
            filename=f"kyc/{filename}",
            _external=True
        )

        # Save receipt record
        receipt_id = save_payment_receipt(
            user_id=user["user_id"],
            application_id=application_id,
            receipt_file_path=receipt_url
        )

        send_notification(
            email="abdulsalam730731@gmail.com",
            subject="New Payment Receipt Uploaded",
            body=f"A payment receipt has been uploaded.\n"
                 f"Application ID: {application_id}\n"
                 f"User ID: {user['user_id']}\n"
                 f"Please verify the payment.")

        return success_response(
            "Receipt uploaded successfully. Awaiting verification",
            {"receipt_id": receipt_id},
            201
        )

    except Exception as e:
        return error_response(str(e), 500)


@app.route('/uploads/receipt/<path:filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)


from datetime import date, timedelta


@app.post("/admin/payment-receipts/<receipt_id>/verify")
def admin_verify_receipt(receipt_id):
    admin = authorize_user()
    if not admin or admin["role"] != "admin":
        return error_response("Unauthorized", 403)

    try:
        receipt = get_receipt_details(receipt_id)
        if not receipt:
            return error_response("Receipt not found", 404)

        if receipt["status"] != "pending":
            return error_response("Receipt already processed", 400)

        application_id = receipt["application_id"]
        user_id = receipt["user_id"]

        application = get_rent_application_details(application_id)
        if not application:
            return error_response("Rental application not found", 404)

        property_id = application["property_id"]

        #  Prevent double leasing
        if has_active_lease(property_id):
            return error_response("Property already occupied", 400)

        approve_payment_receipt(receipt_id)

        update_rental_application_status(application_id, "approved")

        #  Create resident (NO lease duplication)
        resident_id = create_resident(
            user_id=user_id,
            property_id=property_id
        )

        rent_amount = get_property_price(property_id)
        duration = timedelta(days=365)
        #  Create lease (resident MUST exist first before creating)
        lease_id = create_lease(
            resident_id=resident_id,
            property_id=property_id,
            lease_start_date=date.today(),
            lease_end_date=date.today() + duration,
            rent_amount=rent_amount,
            payment_frequency="annually",
            security_deposit=0
        )

        assign_resident_to_property(resident_id, property_id)
        mark_property_as_occupied(property_id)

        # Generate estate access key
        access_key = create_estate_access_key(
            resident_id=resident_id,
            property_id=property_id
        )

        send_notification(
            email=application["email"],
            subject="Welcome to the Estate",
            body=(
                "Your payment has been verified successfully.\n\n"
                f"Estate Access Key: {access_key}\n"
                "Please keep this key safe.\n\n"
                "Welcome to your new home."
            )
        )

        return success_response(
            "Receipt verified and resident onboarded successfully",
            {
                "resident_id": resident_id,
                "lease_id": lease_id,
                "access_key": access_key
            },
            200
        )

    except Exception as e:
        return error_response(
            f"Failed to verify receipt: {str(e)}", 500
        )

@app.post("/estate/access-key/verify")
def verify_estate_access_key():
    user = authorize_user()
    if not user or user["role"] != "user":
        return error_response("Unauthorized", 403)

    data = request.get_json() or {}
    access_key = data.get("access_key")

    if not access_key:
        return error_response("Access key is required", 400)

    try:
        key_record = get_estate_access_key(access_key)

        if not key_record:
            return error_response("Invalid estate access key", 403)

        if not key_record["is_active"]:
            return error_response("Access key is inactive", 403)

        # Optional: ensure key belongs to user
        resident = get_resident_by_user_id(user["user_id"])
        if not resident or resident["resident_id"] != key_record["resident_id"]:
            return error_response("Access key does not belong to this user", 403)

        return success_response(
            "Estate access granted",
            {
                "resident_id": key_record["resident_id"],
                "property_id": key_record["property_id"]
            }
        )

    except Exception as e:
        return error_response(f"Failed to verify access key: {str(e)}", 500)


@app.post("/properties")
def create_property_route():
    admin = authorize_user()
    if not admin or admin.get("role") != "admin":
        return error_response("Unauthorized", 403)

    data = request.get_json() or {}

    property_type = data.get("property_type")
    price = data.get("price")
    status = data.get("status")
    eligibility = data.get("eligibility")

    if not property_type or not price or not status:
        return error_response("Missing property fields", 400)

    if not eligibility:
        return error_response("Eligibility rules are required", 400)

    min_monthly_income = eligibility.get("min_monthly_income")
    employment_status = eligibility.get("employment_status")
    min_employment_duration_months = eligibility.get(
        "min_employment_duration_months"
    )

    if not all([
        min_monthly_income,
        employment_status,
        min_employment_duration_months
    ]):
        return error_response(
            "Missing eligibility fields", 400
        )

    try:
        property_id = create_property(
            property_type=property_type,
            price=price,
            status=status
        )

        # Attach eligibility to property
        create_rental_application(
            property_id=property_id,
            min_monthly_income=min_monthly_income,
            employment_status=employment_status,
            min_employment_duration_months=min_employment_duration_months
        )

        return success_response(
            "Property created with eligibility rules",
            {"property_id": property_id},
            201
        )

    except Exception as e:
        return error_response(
            f"Failed to create property: {str(e)}",
            500
        )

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

@app.post("/service-requests")
def create_complaint():
    user = authorize_user()
    if not user or user["role"] != "user":
        return error_response("Unauthorized", 403)

    data = request.get_json() or {}

    title = data.get("title")
    description = data.get("description")

    if not title or not description:
        return error_response("Title and description are required", 400)

    try:
        # Get resident
        resident = get_resident_by_user_id_db(user["user_id"])
        if not resident:
            return error_response("Only residents can submit complaints", 403)
        email = get_user_email(user["user_id"])
        # Create complaint
        request_id = create_service_request(resident_id=resident['resident_id'],title=title,description=description)

        admin_emails = get_admin_emails()

        for email in admin_emails:
            send_notification(
                email=email,
                subject="New Complaint Submitted",
                body=(
                    f"A new complaint has been submitted.\n\n"
                    f"Title: {title}\n"
                    f"Description: {description}\n\n"
                    f"Please attend to this within 48 hours (weekdays)."
                )
            )

        # Save db notification
        create_notification(
            title="New Complaint Submitted",
            message=f"Title: {title}",
            sent_to="all",
            target_user_id=None
        )

        send_notification(
            email=email,
            subject="Complaint Received",
            body=(
                "Your complaint has been received.\n\n"
                "It will be worked on within 48 hours on weekdays.\n"
                "You will receive updates."
            )
        )
        return success_response(
            "Complaint submitted successfully",
            {"request_id": request_id},
            201
        )

    except Exception as e:
        print("SERVICE REQUEST ERROR:", e)
        return error_response(str(e), 500)

@app.patch("/admin/service_requests/<request_id>")
def update_complaint_status(request_id):
    admin = authorize_user()
    if not admin or admin["role"] != "admin":
        return jsonify({
            "status": "error",
            "message": "Unauthorized"
        }), 403

    data = request.get_json()
    status = data.get("status")

    if status not in ("open", "in_progress", "resolved"):
        return jsonify({
            "status": "error",
            "message": "Invalid status"
        }), 400

    try:
        update_service_requests_status(request_id, status)
        user = get_resident_by_user_id(user_id=request_id)
        resident_user_id = get_complaint_owner_user_id(request_id["user_id"])
        email = get_user_email(request_id)
        if resident_user_id:
            create_notification(
                title="Complaint Update",
                message=f"Your complaint status has been updated to '{status}'.",
                sent_to="single",
                target_user_id=resident_user_id
            )
        send_notification(
            email=email,
            subject="Complaint Updated",
            body="Your complaint has been resolved.\n\n"
                 f"enjoy your day"
        )

        return jsonify({
            "status": "success",
            "message": "Complaint status updated successfully"
        }), 200
    except Exception:
        return error_response("fail to update complaint",500)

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
    if user['role'] != "user":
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

@app.get("/admin/residents/<resident_id>/complaints")
def get_resident_complaints(resident_id):
    admin = authorize_user()
    if not admin or admin["role"] != "admin":
        return jsonify({
            "status": "error",
            "message": "Unauthorized"
        }), 403
    user = get_resident_by_user_id(user_id=resident_id)
    complaints = get_service_requests_by_resident(user["resident_id"])

    return jsonify({
        "status": "success",
        "resident_id": resident_id,
        "total_complaints": len(complaints),
        "complaints": complaints
    }), 200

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

@app.get("/dashboard/user")
def user_dashboard():
    user = authorize_user()
    if not user or user["role"] != "user":
        return error_response("Unauthorized", 403)

    try:
        user_data = get_user_by_id(user["user_id"])

        # Resident is OPTIONAL
        resident = get_resident_by_user_id(user["user_id"])

        lease = None
        if resident:
            lease = get_lease_by_resident(resident["resident_id"])

        return success_response(
            "User dashboard loaded",
            {
                "onboarding_status": (
                    "lease_active" if lease
                    else "resident" if resident
                    else "not_onboarded"
                ),
                "user": user_data,
                "resident": resident,
                "lease": lease
            }
        )

    except Exception as e:
        print("USER DASHBOARD ERROR:", e)
        return error_response(str(e), 500)




@app.get("/dashboard/admin")
def admin_dashboard():
    admin = authorize_user()
    if not admin or admin["role"] != "admin":
        return error_response("Unauthorized", 403)
    try:
        return success_response(
            "Admin dashboard loaded",
            {
                "users": get_all_users(),
                "residents": get_all_residents(),
                "staff": get_all_staff(),
                "properties": get_all_properties(),
                "stats": {
                    "occupancy": get_occupancy_reports(),
                    "service_requests": get_service_request_report()
                }
            }
        )
    except Exception:
        return error_response("Failed to load dashboard", 500)

@app.post('/logout')
def logout():
    user = authorize_user()

    if not user:
        return error_response("Unauthorized", 401)

    r.delete(f"user_token:{user}")

    return success_response("Logged out successfully")


import traceback

# @app.errorhandler(Exception)
# def handle_exception(e):
#     # Log full traceback (for debugging)
#     traceback.print_exc()
#
#     return error_response(
#         "Internal server error. Please try again later.",
#         500
#     )



if __name__ == '__main__':
    app.run(debug=True)


















