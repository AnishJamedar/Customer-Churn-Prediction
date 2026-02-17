DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS subscriptions;
DROP TABLE IF EXISTS services;
DROP TABLE IF EXISTS churn_labels;

CREATE TABLE customers (
    customer_id TEXT PRIMARY KEY,
    gender TEXT,
    senior_citizen INTEGER,
    partner TEXT,
    dependents TEXT,
    paperless_billing TEXT
);

CREATE TABLE subscriptions (
    customer_id TEXT PRIMARY KEY,
    contract TEXT,
    payment_method TEXT,
    tenure INTEGER,
    monthly_charges REAL,
    total_charges REAL
);

CREATE TABLE services (
    customer_id TEXT PRIMARY KEY,
    phone_service TEXT,
    multiple_lines TEXT,
    internet_service TEXT,
    online_security TEXT,
    online_backup TEXT,
    device_protection TEXT,
    tech_support TEXT,
    streaming_tv TEXT,
    streaming_movies TEXT
);

CREATE TABLE churn_labels (
    customer_id TEXT PRIMARY KEY,
    churn INTEGER
);
