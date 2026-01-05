from connection import connect_db

query = """

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(120) NOT NULL,
    email VARCHAR(150) UNIQUE NOT NULL,
    phone VARCHAR(30),
    role VARCHAR(20) NOT NULL CHECK (role IN ('admin', 'resident', 'staff')),
    password TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE properties (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    property_type VARCHAR(20) NOT NULL
        CHECK (property_type IN ('house', 'flat', 'plot')),
    status VARCHAR(20) DEFAULT 'vacant'
        CHECK (status IN ('occupied', 'vacant')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE residents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    property_id UUID,
    tenancy_status VARCHAR(20) DEFAULT 'active'
        CHECK (tenancy_status IN ('active', 'inactive')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (property_id) REFERENCES properties (id) ON DELETE SET NULL
);

CREATE TABLE staff (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    staff_role VARCHAR(30) NOT NULL
        CHECK (staff_role IN ('security', 'maintenance', 'cleaner', 'other')),
    duty_shift VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE service_requests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    resident_id UUID NOT NULL,

    title VARCHAR(200) NOT NULL,
    description TEXT NOT NULL,

    status VARCHAR(20) DEFAULT 'open'
        CHECK (status IN ('open', 'in_progress', 'resolved')),

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (resident_id) REFERENCES residents (id) ON DELETE CASCADE
);

CREATE TABLE notifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title VARCHAR(200) NOT NULL,
    message TEXT NOT NULL,

    sent_to VARCHAR(20) NOT NULL
        CHECK (sent_to IN ('all', 'residents', 'staff', 'single')),

    target_user_id UUID,
    sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (target_user_id) REFERENCES users (id) ON DELETE SET NULL
);

"""

if __name__ == "__main__":
    with connect_db() as conn:
        with conn.cursor() as cur:
            cur.execute(query)
        conn.commit()
# def delete_tables():
#     with connect_db() as conn:
#         with conn.cursor() as cur:
#             cur.execute("""
#             DROP TABLE users, properties,residents, staff,service_requests,notifications;
#             """)
#         conn.commit()
# delete_tables()