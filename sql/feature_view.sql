DROP VIEW IF EXISTS churn_feature_view;
CREATE VIEW churn_feature_view AS
WITH service_intensity AS (
    SELECT
        customer_id,
        (CASE WHEN streaming_tv = 'Yes' THEN 1 ELSE 0 END
         + CASE WHEN streaming_movies = 'Yes' THEN 1 ELSE 0 END
         + CASE WHEN online_security = 'Yes' THEN 1 ELSE 0 END
         + CASE WHEN online_backup = 'Yes' THEN 1 ELSE 0 END
         + CASE WHEN device_protection = 'Yes' THEN 1 ELSE 0 END
         + CASE WHEN tech_support = 'Yes' THEN 1 ELSE 0 END
        ) / 6.0 AS engagement_score,
        (CASE WHEN streaming_tv = 'Yes' THEN 1 ELSE 0 END
         + CASE WHEN streaming_movies = 'Yes' THEN 1 ELSE 0 END) / 2.0 AS avg_streaming_flag,
        phone_service,
        CASE WHEN phone_service = 'Yes' THEN 1 ELSE 0 END AS phone_service_flag,
        CASE WHEN multiple_lines IN ('Yes', 'No phone service') THEN multiple_lines ELSE 'No' END AS multi_line_state,
        online_security,
        online_backup,
        device_protection,
        tech_support,
        internet_service,
        streaming_tv,
        streaming_movies
    FROM services
),
contract_features AS (
    SELECT
        customer_id,
        CASE
            WHEN contract = 'Month-to-month' THEN 1
            WHEN contract = 'One year' THEN 12
            WHEN contract = 'Two year' THEN 24
            ELSE 1
        END AS contract_length_months,
        contract AS contract_type
    FROM subscriptions
),
payment_risk AS (
    SELECT
        customer_id,
        CASE
            WHEN payment_method LIKE '%electronic check%' THEN 0.75
            WHEN payment_method LIKE '%mailed check%' THEN 0.55
            WHEN payment_method LIKE '%bank%' THEN 0.25
            WHEN payment_method LIKE '%credit%' THEN 0.3
            ELSE 0.5
        END AS payment_risk_score
    FROM subscriptions
)
SELECT
    c.customer_id,
    c.gender,
    c.senior_citizen,
    c.partner,
    c.dependents,
    c.paperless_billing,
    s.tenure,
    s.monthly_charges,
    s.total_charges,
    s.payment_method,
    cf.contract_length_months,
    cf.contract_type,
    pr.payment_risk_score,
    si.engagement_score,
    si.avg_streaming_flag,
    si.online_security,
    si.online_backup,
    si.device_protection,
    si.tech_support,
    si.internet_service,
    si.streaming_tv,
    si.streaming_movies,
    si.multi_line_state AS multiple_lines,
    si.phone_service AS phone_service,
    lbl.churn
FROM customers c
JOIN subscriptions s USING (customer_id)
JOIN contract_features cf USING (customer_id)
JOIN payment_risk pr USING (customer_id)
JOIN service_intensity si USING (customer_id)
JOIN churn_labels lbl USING (customer_id);
