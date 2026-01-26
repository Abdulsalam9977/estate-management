from db.security import hash_password, verify_hashed_password, generate_token
from db.connection import connect_db
import secrets



def create_user(name,email,phone,password):
    email = email.lower()
    hash_pw = hash_password(password)
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
            INSERT INTO users (name,email,phone,role,password)
            VALUES (%s, %s, %s, 'user', %s)
            RETURNING id;
            """, (name,email,phone,hash_pw)
            )
            user_id = cur.fetchone()[0]
            conn.commit()
        return user_id

def admin_create_user(name,email,phone,role,password):
    if role not in ('staff', 'admin'):
        raise ValueError("Invalid role")

    email = email.lower()
    hashed_pw = hash_password(password)

    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO users (name, email, phone, role, password)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id;
            """, (name, email, phone, role, hashed_pw))

            user_id = cur.fetchone()[0]
            conn.commit()

    return user_id


def create_resident(user_id, property_id):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO residents (user_id,property_id)
                VALUES (%s,%s)
                RETURNING id;
            """, (user_id, property_id, ))

            resident_id = cur.fetchone()[0]
            conn.commit()

    return resident_id

def create_staff(user_id,staff_role,duty_shift):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
            INSERT INTO staff (user_id, staff_role, duty_shift)
            VALUES (%s, %s, %s)
            RETURNING id;
            """, (user_id, staff_role, duty_shift))
            staffs_id = cur.fetchone()[0]
            conn.commit()
        return staffs_id

def create_property(property_type,price,status):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
            INSERT INTO properties (property_type,price,status)
            VALUES (%s,%s,%s)
            RETURNING id;
            """, (property_type,price,status)
            )
            property_id = cur.fetchone()[0]
            conn.commit()
        return property_id

def create_service_request(resident_id,title,description):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
            INSERT INTO service_requests (resident_id, title, description)
            VALUES (%s, %s, %s)
            RETURNING id;
            """, (resident_id,title,description)
            )
            request_id = cur.fetchone()[0]
            conn.commit()
        return request_id

def create_notification(title,message,sent_to,target_user_id):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
            INSERT INTO notifications (title, message, sent_to, target_user_id)
            VALUES (%s, %s, %s, %s)
            RETURNING id;
            """, (title,message,sent_to,target_user_id))
            notification_id = cur.fetchone()[0]
            conn.commit()
        return notification_id


def create_lease(resident_id,property_id,lease_start_date,lease_end_date,rent_amount,payment_frequency,security_deposit):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO leases (resident_id,property_id,lease_start_date,lease_end_date,rent_amount,payment_frequency,security_deposit
)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                RETURNING id;
            """, (
                resident_id,
                property_id,
                lease_start_date,
                lease_end_date,
                rent_amount,
                payment_frequency,
                security_deposit
            ))
            lease_id = cur.fetchone()[0]
            conn.commit()
    return lease_id

def get_user(email=None,id=None):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
            SELECT * FROM users WHERE email = %s OR id = %s;
            """, (email,id, ))

            users = cur.fetchone()
        if not users:
            return None
        user_dict = {}

        if users:
            id,name,email,phone,role,password,created_at,updated_at = users

            user_dict['id'] = id
            user_dict['name'] = name
            user_dict['email'] = email
            user_dict['phone'] = phone
            user_dict['role'] = role
            user_dict['password'] = password
            user_dict['created_at'] = created_at
            user_dict['updated_at'] = updated_at

            return user_dict
        return None

def get_user_by_id(user_id):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, name, email, phone, role, created_at
                FROM users
                WHERE id = %s;
            """, (user_id,))
            row = cur.fetchone()

    if not row:
        return None

    return {
        "id": row[0],
        "name": row[1],
        "email": row[2],
        "phone": row[3],
        "role": row[4],
        "created_at": row[5]
    }


def get_all_users():
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    id,
                    name,
                    email,
                    role,
                    created_at
                FROM users
                ORDER BY created_at DESC;
            """)
            rows = cur.fetchall()

    return [
        {
            "user_id": r[0],
            "name": r[1],
            "email": r[2],
            "role": r[3],
            "created_at": r[4]
        }
        for r in rows
    ]

def get_admin_emails():
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT email FROM users WHERE role = 'admin';
            """)
            rows = cur.fetchall()

    return [row[0] for row in rows]


def get_user_email(user_id):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT email, name FROM users WHERE id = %s;
            """, (user_id,))
            row = cur.fetchone()

    if not row:
        return None

    return {"email": row[0], "name": row[1]}

def get_all_user_email():
    emails = []
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
            SELECT email FROM users;"""
            )
            rows = cur.fetchall()

            for row in rows:
                email = row[0]
                emails.append(email)
    return emails

def login_user(email,password):
    email = email.lower()
    user = get_user(email)
    if not user:
        if not user:
            return {
                "error": "Invalid username or password.",
            }, 404
    same_password = verify_hashed_password(password, user["password"])
    if not same_password:
        return {
            "error": "Invalid password",
        }, 400
    token = generate_token({
        "user_id": user["id"],
        "username": user["name"],
        "role": user["role"],
    })
    return {'status': 'success', 'token': token}, 200


def get_property(id):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
            SELECT * FROM properties WHERE id = %s;
            """, (id,))
            properties = cur.fetchone()
            property_dict = {}
            if properties:
                id,property_type,price,status,created_at = properties

                property_dict['id'] = id
                property_dict['property_type'] = property_type
                property_dict['price'] = price
                property_dict['status'] = status
                property_dict['created_at'] = created_at

                return property_dict
            return None

def get_property_price(property_id):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT price
                FROM properties
                WHERE id = %s;
            """, (property_id,))
            row = cur.fetchone()

    return row[0] if row else None

def get_all_properties():
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
            SELECT * FROM properties ORDER BY created_at DESC;
            """)
            users = cur.fetchall()

    return [
        {
            "id": u[0],
            "property_type": u[1],
            "price": u[2],
            "status": u[3],
            "created_at": u[4]
        }
        for u in users
    ]

# def get_property_rent_amount(property_id):
#     with connect_db() as conn:
#         with conn.cursor() as cur:
#             cur.execute("""
#                 SELECT price
#                 FROM properties
#                 WHERE id = %s;
#             """, (property_id,))
#             row = cur.fetchone()
#
#     return row[0] if row else None
#

def get_pending_rental_applications():
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    ra.id,
                    u.name,
                    u.email,
                    p.property_type,
                    ra.submitted_at
                FROM rental_applications ra
                JOIN users u ON ra.user_id = u.id
                JOIN properties p ON ra.property_id = p.id
                WHERE ra.status = 'pending'
                ORDER BY ra.submitted_at DESC;
            """)
            rows = cur.fetchall()

    return [
        {
            "application_id": r[0],
            "name": r[1],
            "email": r[2],
            "property_type": r[3],
            "submitted_at": r[4],
        }
        for r in rows
    ]

def get_lease_by_resident(resident_id):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    id,
                    lease_start_date,
                    lease_end_date,
                    rent_amount,
                    payment_frequency,
                    lease_status
                FROM leases
                WHERE resident_id = %s
                  AND lease_status = 'active'
                ORDER BY created_at DESC
                LIMIT 1;
            """, (resident_id,))
            row = cur.fetchone()

    if not row:
        return None

    return {
        "lease_id": row[0],
        "lease_start_date": row[1],
        "lease_end_date": row[2],
        "rent_amount": row[3],
        "payment_frequency": row[4],
        "lease_status": row[5],
    }

def terminate_lease(lease_id):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE leases
                SET lease_status = 'terminated',
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = %s;
            """, (lease_id,))
            conn.commit()

def expire_old_leases():
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE leases
                SET lease_status = 'expired'
                WHERE lease_end_date < CURRENT_DATE
                  AND lease_status = 'active';
            """)
            conn.commit()


def check_vacant_properties():
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
            SELECT id, property_type
            FROM properties
            WHERE status = 'vacant';
            """)
            rows = cur.fetchall()

    return [
        {"id": r[0], "property_type": r[1]}
        for r in rows
    ]

def get_rent_application_details_by_user_and_property(user_id, property_id):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    id,
                    user_id,
                    property_id,
                    message,
                    status,
                    submitted_at,
                    rent_amount
                FROM rental_applications
                WHERE user_id = %s
                  AND property_id = %s
                  AND status = 'approved';
            """, (user_id, property_id))
            row = cur.fetchone()

    if not row:
        return None

    return {
        "id": row[0],
        "user_id": row[1],
        "property_id": row[2],
        "message": row[3],
        "status": row[4],
        "submitted_at": row[5],
        "rent_amount": row[6],
    }


def update_property_status(property_id, status):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE properties
                SET status = %s
                WHERE id = %s;
                """,
                (status, property_id)
            )
        conn.commit()

def mark_property_as_occupied(property_id):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
            UPDATE properties SET status = 'occupied' WHERE id = %s;
            """, (property_id,))
            conn.commit()

def assign_resident_to_property(resident_id, property_id):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE residents
                SET property_id = %s
                WHERE id = %s;
                """,
                (property_id, resident_id)
            )
        conn.commit()

def get_resident_by_user_id(user_id):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    r.id,
                    r.tenancy_status,
                    p.property_type,
                    p.status
                FROM residents r
                LEFT JOIN properties p ON r.property_id = p.id
                WHERE r.user_id = %s;
                """,
                (user_id,)
            )
            row = cur.fetchone()

    if not row:
        return None

    return {
        "resident_id": row[0],
        "tenancy_status": row[1],
        "property_type": row[2],
        "property_status": row[3],
    }

def get_resident_by_user_id_db(user_id):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    r.id AS resident_id,
                    r.user_id,
                    r.property_id,
                    r.created_at
                FROM residents r
                WHERE r.user_id = %s
                LIMIT 1;
            """, (user_id,))

            row = cur.fetchone()

            if not row:
                return None

            return {
                "resident_id": row[0],
                "user_id": row[1],
                "property_id": row[2],
                "created_at": row[3]
            }

def get_all_residents():
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    r.id,
                    u.name,
                    u.email,
                    r.tenancy_status,
                    p.property_type
                FROM residents r
                JOIN users u ON r.user_id = u.id
                LEFT JOIN properties p ON r.property_id = p.id;
                """
            )
            rows = cur.fetchall()

    return [
        {
            "resident_id": r[0],
            "name": r[1],
            "email": r[2],
            "tenancy_status": r[3],
            "property_type": r[4],
        }
        for r in rows
    ]



def get_all_staff():
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    s.id,
                    u.name,
                    u.email,
                    s.staff_role,
                    s.duty_shift
                FROM staff s
                JOIN users u ON s.user_id = u.id;
                """
            )
            rows = cur.fetchall()

    return [
        {
            "staff_id": r[0],
            "name": r[1],
            "email": r[2],
            "staff_role": r[3],
            "duty_shift": r[4],
        }
        for r in rows
    ]


def get_resident_service_requests(resident_id):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, title, status, created_at
                FROM service_requests
                WHERE resident_id = %s
                ORDER BY created_at DESC;
                """,
                (resident_id,)
            )
            requests = cur.fetchall()

    return [
        {
            "id": r[0],
            "title": r[1],
            "status": r[2],
            "created_at": r[3],
        }
        for r in requests
    ]

def get_service_requests_by_resident(resident_id):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    sr.id,
                    sr.title,
                    sr.description,
                    sr.status,
                    sr.created_at
                FROM service_requests sr
                WHERE sr.resident_id = %s
                ORDER BY sr.created_at DESC;
            """, (resident_id,))
            rows = cur.fetchall()

    return [
        {
            "request_id": r[0],
            "title": r[1],
            "description": r[2],
            "status": r[3],
            "created_at": r[4]
        }
        for r in rows
    ]


def get_all_service_requests():
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT sr.id, sr.title, sr.status, u.name AS resident_name FROM service_requests sr JOIN residents r ON sr.resident_id = r.id
                JOIN users u ON r.user_id = u.id ORDER BY sr.created_at DESC;
                """
            )
            requests = cur.fetchall()

    return [
        {
            "id": r[0],
            "title": r[1],
            "status": r[2],
            "resident_name": r[3],
        }
        for r in requests
    ]

def update_service_requests_status(request_id,status):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
            UPDATE service_requests SET status = %s, updated_at = CURRENT_TIMESTAMP WHERE id = %s;
            """,(status,request_id))
            conn.commit()

def get_complaint_owner_user_id(request_id):
    # returns the user_id of the user that owns a complaint
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT u.id
                FROM service_requests sr
                JOIN residents r ON sr.resident_id = r.id
                JOIN users u ON r.user_id = u.id
                WHERE sr.id = %s;
            """, (request_id,))
            row = cur.fetchone()

    return row[0] if row else None


def get_notifications_for_user(user_id):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, title, message, sent_at
                FROM notifications
                WHERE sent_to = 'all'
                   OR (sent_to = 'single' AND target_user_id = %s)
                ORDER BY sent_at DESC;
                """,
                (user_id,)
            )
            rows = cur.fetchall()

    return [
        {
            "id": r[0],
            "title": r[1],
            "message": r[2],
            "sent_at": r[3],
        }
        for r in rows
    ]


def get_occupancy_reports():
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
            SELECT count(*) AS total_properties,
            count(*) FILTER (where status = 'occupied') AS occupied,
            count(*) FILTER (where status = 'vacant') AS vacant FROM properties;
            """)
            row = cur.fetchone()

            return {
                "total_properties": row[0],
                "occupied": row[1],
                "vacant": row[2]
            }

def get_service_request_report():
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    COUNT(*) AS total_requests,
                    COUNT(*) FILTER (WHERE status = 'open') AS open_requests,
                    COUNT(*) FILTER (WHERE status = 'in_progress') AS in_progress,
                    COUNT(*) FILTER (WHERE status = 'resolved') AS resolved
                FROM service_requests;
            """)
            row = cur.fetchone()

    return {
        "total_requests": row[0],
        "open": row[1],
        "in_progress": row[2],
        "resolved": row[3]
    }

def get_available_properties():
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id,property_type,price,status,created_at
                FROM properties
                WHERE status = 'vacant'
                ORDER BY created_at DESC;
            """)
            rows = cur.fetchall()

    properties = []
    for row in rows:
        properties.append({
            "id": row[0],
            "property_type": row[1],
            "price": float(row[2]),
            "status": row[3],
            "created_at": row[4]
        })

    return properties



def get_all_rent_payments():
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT rp.id,u.name,rp.amount,rp.due_date,rp.payment_status FROM rent_payments rp JOIN leases l ON rp.lease_id = l.id
                JOIN residents r ON l.resident_id = r.id
                JOIN users u ON r.user_id = u.id
                ORDER BY rp.due_date DESC;
                """
            )
            rows = cur.fetchall()

    results = []
    for r in rows:
        results.append({
            "payment_id": r[0],
            "resident_name": r[1],
            "amount": r[2],
            "due_date": r[3],
            "status": r[4],
        })

    return results


def get_lease_by_id(lease_id):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT l.id,u.name AS resident_name,p.property_type,l.rent_amount,l.lease_start_date,l.lease_end_date,l.lease_status
                FROM leases l
                JOIN residents r ON l.resident_id = r.id
                JOIN users u ON r.user_id = u.id
                JOIN properties p ON l.property_id = p.id
                WHERE l.id = %s;
            """, (lease_id,))
            row = cur.fetchone()

    if not row:
        return None

    return {
        "lease_id": row[0],
        "resident_name": row[1],
        "property_type": row[2],
        "rent_amount": row[3],
        "lease_start_date": row[4],
        "lease_end_date": row[5],
        "lease_status": row[6],
    }

def has_active_lease(property_id):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT 1 FROM leases WHERE property_id = %s AND lease_status = 'active';
            """, (property_id,))
            return cur.fetchone() is not None


def apply_for_property_rent(user_id, property_id, message):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
            INSERT INTO rental_applications(user_id,property_id,message)
            VALUES(%s, %s, %s)
            RETURNING id;
            """, (user_id, property_id, message))
            application_id = cur.fetchone()[0]
            conn.commit()
        return application_id


def create_rental_application_eligibility(
    application_id,
    monthly_income,
    employment_status,
    employment_duration_months
):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO rental_application_eligibility (
                    application_id,
                    monthly_income,
                    employment_status,
                    employment_duration_months
                )
                VALUES (%s, %s, %s, %s)
                RETURNING id;
            """, (
                application_id,
                monthly_income,
                employment_status,
                employment_duration_months
            ))

            eligibility_id = cur.fetchone()[0]
            conn.commit()

    return eligibility_id

def create_rental_application(property_id,min_monthly_income,employment_status,min_employment_duration_months):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
            INSERT INTO property_requirements (
                property_id,
                min_monthly_income,
                employment_status,
                min_employment_duration_months
            )
            VALUES (%s, %s, %s, %s)
            RETURNING id;
            """, (property_id, min_monthly_income, employment_status, min_employment_duration_months))
            eligibility_id = cur.fetchone()[0]
            return eligibility_id

def get_application_eligibility(application_id):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    monthly_income,
                    employment_status,
                    employment_duration_months
                FROM rental_application_eligibility
                WHERE application_id = %s;
            """, (application_id,))

            row = cur.fetchone()

    if not row:
        return None

    return {
        "monthly_income": row[0],
        "employment_status": row[1],
        "employment_duration_months": row[2]
    }

def get_property_eligibility(property_id):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    min_monthly_income,
                    employment_status,
                    min_employment_duration_months
                FROM property_requirements
                WHERE property_id = %s;
            """, (property_id,))

            row = cur.fetchone()

    if not row:
        return None

    return {
        "min_monthly_income": row[0],
        "employment_status": row[1],
        "min_employment_duration_months": row[2]
    }


def check_property_eligibility(application_id):
    application = get_rent_application_details(application_id)
    applicant = get_application_eligibility(application_id)
    property_rules = get_property_eligibility(application["property_id"])

    # 1️⃣ Income
    if applicant["monthly_income"] < property_rules["min_monthly_income"]:
        return {
            "eligible": False,
            "reason": "Monthly income below required minimum"
        }

    # 2️⃣ Employment status
    if applicant["employment_status"] != property_rules["employment_status"]:
        return {
            "eligible": False,
            "reason": "Employment status does not meet requirement"
        }

    # 3️⃣ Employment duration
    if applicant["employment_duration_months"] < property_rules["min_employment_duration_months"]:
        return {
            "eligible": False,
            "reason": "Employment duration is too short"
        }

    return {
        "eligible": True,
        "reason": None
    }


def get_rent_application_details(application_id):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT ra.id,ra.user_id,ra.property_id,ra.message,ra.status,ra.submitted_at,u.name,u.email FROM rental_applications ra
                JOIN users u ON ra.user_id = u.id
                WHERE ra.id = %s;
            """, (application_id,))
            row = cur.fetchone()

    if not row:
        return None

    return {
        "id": row[0],
        "user_id": row[1],
        "property_id": row[2],
        "message": row[3],
        "status": row[4],
        "submitted_at": row[5],
        "name": row[6],
        "email": row[7],
    }

def approve_rent_application(application_id):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
            UPDATE rental_applications SET status = 'approved' WHERE id = %s;
            """, (application_id,))
            conn.commit()

def update_rental_application_status(application_id, status):
    if status not in ("approved", "rejected"):
        raise ValueError("Invalid rental application status")

    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE rental_applications SET status = %s WHERE id = %s;
                """,
                (status, application_id)
            )
            conn.commit()


def reject_rent_application(request_id):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
            UPDATE rental_applications SET status = 'rejected' WHERE id = %s;
            """, (request_id,))
            conn.commit()

def save_payment_receipt(user_id, application_id, receipt_file_path):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO payment_receipts (user_id, application_id, receipt_file_path)
                VALUES (%s, %s, %s)
                RETURNING id;
            """, (user_id, application_id, receipt_file_path))
            receipt_id = cur.fetchone()[0]
            conn.commit()
    return receipt_id

def has_existing_receipt(application_id):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT 1 FROM payment_receipts
                WHERE application_id = %s
                LIMIT 1;
            """, (application_id,))
            return cur.fetchone() is not None


def verify_payment_receipt(receipt_id):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
            UPDATE payment_receipts SET status = 'approved' WHERE id = %s;
            """, (receipt_id,))
            conn.commit()

def get_receipt_with_application(receipt_id):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    pr.id,
                    pr.user_id,
                    pr.status,
                    ra.id AS application_id,
                    ra.property_id
                FROM payment_receipts pr
                JOIN rental_applications ra
                    ON pr.application_id = ra.id
                WHERE pr.id = %s;
            """, (receipt_id,))
            row = cur.fetchone()

    if not row:
        return None

    return {
        "receipt_id": row[0],
        "user_id": row[1],
        "receipt_status": row[2],
        "application_id": row[3],
        "property_id": row[4]
    }


def approve_payment_receipt(receipt_id):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE payment_receipts
                SET status = 'approved'
                WHERE id = %s;
            """, (receipt_id,))
            conn.commit()


def get_verified_rent_payment_amount(user_id, property_id):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT amount_paid FROM rent_payments WHERE user_id = %s AND property_id = %s AND payment_status = 'verified'
                ORDER BY created_at DESC;
            """, (user_id, property_id))
            row = cur.fetchone()

    return row[0] if row else None


def create_rent_payment(user_id, property_id, amount, payment_method="bank_transfer"):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO rent_payments (user_id,property_id,amount,payment_status,payment_method,paid_date)
                VALUES (%s, %s, %s, 'paid', %s, CURRENT_DATE)
                RETURNING id;
            """, (user_id, property_id, amount, payment_method))

            payment_id = cur.fetchone()[0]
            conn.commit()

    return payment_id

def get_receipt_details(receipt_id):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT pr.id,pr.user_id,pr.application_id,pr.status,ra.property_id,u.email FROM payment_receipts pr
                JOIN rental_applications ra
                    ON pr.application_id = ra.id
                JOIN users u
                    ON pr.user_id = u.id
                WHERE pr.id = %s;
            """, (receipt_id,))

            row = cur.fetchone()

    if not row:
        return None

    return {
        "id": row[0],
        "user_id": row[1],
        "application_id": row[2],
        "status": row[3],
        "property_id": row[4],   # ✅ NOW VALID
        "email": row[5]
    }

def get_default_estate_account():
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT account_number, bank_name
                FROM estate_accounts
                WHERE is_default = true
                LIMIT 1;
            """)
            row = cur.fetchone()

    return {
        "account_number": row[0],
        "bank_name": row[1]
    }


def create_estate_access_key(resident_id, property_id):
    access_key = secrets.token_hex(8)  # secure random key

    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO estate_access_keys (
                    resident_id,
                    property_id,
                    access_key
                )
                VALUES (%s, %s, %s)
                RETURNING access_key;
            """, (resident_id, property_id, access_key))

            key = cur.fetchone()[0]
            conn.commit()

    return key

def get_estate_access_key(access_key):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, resident_id, property_id, is_active
                FROM estate_access_keys
                WHERE access_key = %s
            """, (access_key,))
            row = cur.fetchone()

    if not row:
        return None

    return {
        "id": row[0],
        "resident_id": row[1],
        "property_id": row[2],
        "is_active": row[3]
    }

def create_estate_payment(application_id, payment_reference):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO estate_payments (application_id,bank_name,bank_account_number,bank_account_name,payment_reference)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id
            """, (
                application_id,
                "Access Bank",
                "0123456789",
                "Abdulsalam Estate Ltd",
                payment_reference
            ))
            return cur.fetchone()[0]

def get_estate_payment_by_application(application_id):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, bank_name, bank_account_number,bank_account_name, payment_reference, status
                FROM estate_payments
                WHERE application_id = %s
            """, (application_id,))
            row = cur.fetchone()

    if not row:
        return None

    return {
        "id": row[0],
        "bank_name": row[1],
        "bank_account_number": row[2],
        "bank_account_name": row[3],
        "payment_reference": row[4],
        "status": row[5]
    }

def mark_estate_payment_verified(payment_id):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE estate_payments
                SET status = 'verified'
                WHERE id = %s
            """, (payment_id,))
