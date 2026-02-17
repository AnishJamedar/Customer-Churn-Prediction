# Tableau Dashboard Blueprint

The workbook is organized into three dashboards fed by the exported Hyper/CSV:

1. **Churn Overview**
   - KPIs: active customers, churn rate, ROC-AUC, recall, precision.
   - Visuals: probability distribution histogram, trend of churn risk by contract type.
   - Interactions: slicers for contract length, payment method, risk band.

2. **Driver Deep Dive**
   - Visuals: stacked bar showing churn contribution by feature bucket (tenure, engagement_segment, payment_risk_bucket).
   - Includes SHAP-like feature attribution approximated with permutation importances from the model output (optional CSV to be added later).
   - Drill-down actions to open Retention Playbook for the same filters.

3. **Retention Playbook**
   - Table of high-risk customers with columns: churn_probability, tenure, monthly_charges, retention_priority, recommended action.
   - Action buttons (URL actions) to open CRM or marketing automation playbooks.

## Data Sources
- `churn_retention_extract.hyper` (or CSV fallback) includes probability, churn labels, segmentation metadata.
- `customer_dim.parquet` provides demographic context and is blended inside Tableau for slower-changing dims.

## Build Steps
1. Run `python scripts/export_tableau_sources.py --config config/viz.yml`.
2. In Tableau Desktop, connect to the `.hyper` (preferred) or `.csv` at `tableau/`.
3. Create data source filters for `risk_band` so "High" is default.
4. Publish workbook/Data Source to Tableau Server or Tableau Public.
