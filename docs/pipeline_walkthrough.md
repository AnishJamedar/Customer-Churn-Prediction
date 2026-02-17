# Pipeline Walkthrough

1. **Data Staging (SQL)**
   - `scripts/run_sql_etl.py --config config/etl.yml`
   - Splits the raw Telco CSV into `customers`, `subscriptions`, `services`, and `churn_labels` tables in SQLite.
   - Builds the `churn_feature_view` and exports it to `data/processed/churn_features.parquet`.

2. **Feature Engineering + Modeling**
   - `scripts/train_models.py --config config/model.yml`
   - Adds 25+ behavioral and demographic features, saves them under `features/`.
   - Fits logistic regression (baseline) and PyTorch neural net with class weighting + threshold optimization.
   - Outputs checkpoints to `models/` plus scored predictions to `data/processed/churn_predictions.parquet`.

3. **Evaluation + Reporting**
   - `scripts/evaluate.py --config config/model.yml`
   - Generates ROC, PR, confusion matrix, and lift chart under `reports/figures/`.
   - Creates `reports/evaluation_summary.json` with recall deltas (expect ~18% recall lift vs logistic).

4. **Tableau Analytics**
   - `scripts/export_tableau_sources.py --config config/viz.yml`
   - Produces `tableau/churn_retention_extract.hyper` (or CSV) plus a companion parquet for quick previews.
   - Use `tableau/dashboard_brief.md` as the build spec inside Tableau.

## Tips
- Use `python -m pip install -r requirements.txt` inside a fresh virtual environment.
- For reproducibility, set `PYTHONHASHSEED=0` and keep `random_seed` consistent in `config/model.yml`.
- Track experiment runs with MLflow by pointing `MLFLOW_TRACKING_URI` to your server before running `scripts/train_models.py`.
