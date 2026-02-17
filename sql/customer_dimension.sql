DROP VIEW IF EXISTS customer_dimension;
CREATE VIEW customer_dimension AS
SELECT
    c.customer_id,
    c.gender,
    c.partner,
    c.dependents,
    s.contract,
    s.tenure,
    s.monthly_charges,
    s.total_charges,
    sv.internet_service,
    lbl.churn,
    CASE
        WHEN lbl.churn = 1 AND s.tenure < 12 THEN 'High Risk - New'
        WHEN lbl.churn = 1 AND s.tenure >= 12 THEN 'High Risk - Established'
        WHEN lbl.churn = 0 AND s.tenure < 12 THEN 'Watchlist'
        ELSE 'Stable'
    END AS risk_segment
FROM customers c
JOIN subscriptions s USING (customer_id)
JOIN services sv USING (customer_id)
JOIN churn_labels lbl USING (customer_id);
