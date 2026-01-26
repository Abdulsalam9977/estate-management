from connection import connect_db

query = """

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(120) NOT NULL,
    email VARCHAR(150) UNIQUE NOT NULL,
    phone VARCHAR(30),
    role VARCHAR(20) NOT NULL CHECK (role IN ('admin', 'user', 'staff')),
    password TEXT NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE properties (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    property_type VARCHAR(20) NOT NULL
        CHECK (property_type IN ('house', 'flat', 'plot')),
    price NUMERIC(12,2) NOT NULL DEFAULT 0,
    status VARCHAR(20) DEFAULT 'vacant'
        CHECK (status IN ('occupied', 'vacant')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE residents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    user_id UUID NOT NULL UNIQUE,
    property_id UUID,

    tenancy_status VARCHAR(20) DEFAULT 'active'
        CHECK (tenancy_status IN ('active', 'inactive')),

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (property_id) REFERENCES properties(id) ON DELETE RESTRICT
);

CREATE UNIQUE INDEX one_active_resident_per_property
    ON residents(property_id)
    WHERE tenancy_status = 'active';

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

CREATE TABLE leases (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    resident_id UUID NOT NULL,
    property_id UUID NOT NULL,
    lease_start_date DATE NOT NULL,
    lease_end_date DATE,
    rent_amount NUMERIC(12,2) NOT NULL,
    payment_frequency VARCHAR(20) NOT NULL check(payment_frequency IN ('monthly', 'annually')),
    security_deposit NUMERIC(12,2) NOT NULL,
    lease_status VARCHAR(20) DEFAULT 'active'
    CHECK (lease_status IN ('active', 'expired', 'terminated')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (resident_id) REFERENCES residents (id) ON DELETE CASCADE,
    FOREIGN KEY (property_id) REFERENCES properties (id) ON DELETE CASCADE
);

CREATE TABLE rent_payments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lease_id UUID NOT NULL,
    amount_paid NUMERIC(12,2) NOT NULL,
    due_date DATE NOT NULL,
    paid_date DATE,
    payment_status VARCHAR(20) DEFAULT 'pending'
    CHECK (payment_status IN ('pending', 'paid', 'verified', 'rejected')),
    verified_by UUID,
    payment_method VARCHAR(30)
    CHECK (payment_method IN ('cash', 'bank_transfer')),
    receipt_file_path TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (lease_id) REFERENCES leases (id) ON DELETE CASCADE,
    FOREIGN KEY (verified_by) REFERENCES users (id) ON DELETE CASCADE
);  

CREATE TABLE rental_applications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    property_id UUID NOT NULL,
    message TEXT,
    status VARCHAR(20) DEFAULT 'pending'
        CHECK (status IN ('pending', 'approved', 'rejected')),
    submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (property_id) REFERENCES properties(id) ON DELETE CASCADE
);

CREATE TABLE rental_application_eligibility (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    application_id UUID NOT NULL,

    monthly_income NUMERIC(12,2) NOT NULL,
    employment_status VARCHAR(30) NOT NULL,
    employment_duration_months INT NOT NULL,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (application_id)
        REFERENCES rental_applications(id)
        ON DELETE CASCADE


);

CREATE TABLE payment_receipts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    user_id UUID NOT NULL,
    application_id UUID NOT NULL,

    receipt_file_path TEXT NOT NULL,

    status VARCHAR(20) DEFAULT 'pending'
        CHECK (status IN ('pending', 'approved', 'rejected')),

    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (application_id) REFERENCES rental_applications(id) ON DELETE CASCADE
);

CREATE TABLE property_requirements (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    property_id UUID NOT NULL UNIQUE,

    min_monthly_income NUMERIC(12,2) NOT NULL,
    employment_status VARCHAR(30) NOT NULL,
    min_employment_duration_months INT NOT NULL,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (property_id) REFERENCES properties(id) ON DELETE CASCADE
);
);

CREATE TABLE estate_payments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    application_id UUID NOT NULL,
    bank_name VARCHAR(50) NOT NULL,
    bank_account_number VARCHAR(20) NOT NULL,
    bank_account_name VARCHAR(100) NOT NULL,
    payment_reference VARCHAR(50) UNIQUE NOT NULL,
    status VARCHAR(20) DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE estate_access_keys (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    resident_id UUID NOT NULL,
    property_id UUID NOT NULL,
    access_key VARCHAR(100) UNIQUE NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (resident_id) REFERENCES residents(id) ON DELETE CASCADE,
    FOREIGN KEY (property_id) REFERENCES properties(id) ON DELETE CASCADE
);



"""

# if __name__ == "__main__":
#     with connect_db() as conn:
#         with conn.cursor() as cur:
#             cur.execute(query)
#         conn.commit()

# def alter_table():
#     with connect_db() as conn:
#         with conn.cursor() as cur:
#             cur.execute("""ALTER TABLE property_requirements ADD CONSTRAINT unique_property_eligibility UNIQUE (property_id);""")
# alter_table()