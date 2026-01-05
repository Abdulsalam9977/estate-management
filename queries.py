from security import hash_password, verify_hashed_password, generate_token
from db.connection import connect_db


def create_user(name,email,phone,role,password):
    hash_pw = hash_password(password)
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
            INSERT INTO users (name,email,phone,role,password)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id;
            """, (name,email,phone,role,hash_pw)
                           )
            user_id = cur.fetchone()[0]
            conn.commit()
        return user_id

def create_residents (user_id,property_id, tenancy_status):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
            INSERT INTO residents (user_id, property_id, tenancy_status)
            VALUES (%s, %s, %s)
            RETURNING id;
            """, (user_id, property_id, tenancy_status))
            residents_id = cur.fetchone()[0]
            conn.commit()
        return residents_id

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

def create_property(property_type,status):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
            INSERT INTO properties (property_type, status)
            VALUES (%s, %s)
            RETURNING id;
            """, (property_type,status)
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

def get_user_email(id):
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute("""
            SELECT email FROM users WHERE id = %s;
            """, (id, )
            )
            row = cur.fetchone()
            if row:
                return row[0]
            else:
                return None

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
                id,property_type,status,created_at = properties

                property_dict['id'] = id
                property_dict['property_type'] = property_type
                property_dict['status'] = status
                property_dict['created_at'] = created_at

                return property_dict
            return None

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
            "status": u[2],
            "created_at": u[3]
        }
        for u in users
    ]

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

# def get_staff(user_id):
#     with connect_db() as conn:
#         cursor = conn.cursor()
#         cursor.execute("""
#         SELECT s.id, u.name, s.staff_role, s.duty_shift FROM staff s JOIN users u ON s.user_id = u.id WHERE s.staff_role = %s;
#         """, (user_id))
#         staff = cursor.fetchone()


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



