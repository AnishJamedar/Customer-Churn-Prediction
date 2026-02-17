from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Dict, Iterable

import pandas as pd
import yaml

_COLUMN_OVERRIDES = {
    "customerID": "customer_id",
    "SeniorCitizen": "senior_citizen",
    "MultipleLines": "multiple_lines",
    "MonthlyCharges": "monthly_charges",
    "TotalCharges": "total_charges",
}


def load_config(config_path: Path) -> dict:
    with open(config_path, "r", encoding="utf-8") as fp:
        return yaml.safe_load(fp)


def _snake_case(name: str) -> str:
    if name in _COLUMN_OVERRIDES:
        return _COLUMN_OVERRIDES[name]
    out = []
    for idx, char in enumerate(name):
        if char.isupper() and idx > 0 and not name[idx - 1].isupper():
            out.append("_")
        out.append(char.lower())
    return "".join(out)


def load_raw_telco_csv(csv_path: Path) -> pd.DataFrame:
    if not csv_path.exists():
        raise FileNotFoundError(f"Missing CSV at {csv_path}")
    df = pd.read_csv(csv_path)
    return df


def clean_telco_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [_snake_case(col) for col in df.columns]
    df["total_charges"] = pd.to_numeric(df["total_charges"], errors="coerce")
    df["monthly_charges"] = pd.to_numeric(df["monthly_charges"], errors="coerce")
    df["tenure"] = pd.to_numeric(df["tenure"], errors="coerce").fillna(0).astype(int)
    missing_total = df["total_charges"].isna()
    df.loc[missing_total, "total_charges"] = (
        df.loc[missing_total, "monthly_charges"] * df.loc[missing_total, "tenure"]
    ).round(2)
    df["churn"] = df["churn"].str.strip().map({"Yes": 1, "No": 0})
    bool_cols = [
        "paperless_billing",
        "partner",
        "dependents",
        "phone_service",
        "multiple_lines",
        "online_security",
        "online_backup",
        "device_protection",
        "tech_support",
        "streaming_tv",
        "streaming_movies",
    ]
    for col in bool_cols:
        if col in df.columns:
            df[col] = df[col].fillna("No").str.strip().replace({"No internet service": "No", "No phone service": "No"})
    return df


def build_staging_tables(df: pd.DataFrame, schema: Dict[str, Dict]) -> Dict[str, pd.DataFrame]:
    tables: Dict[str, pd.DataFrame] = {}
    for table_name, meta in schema.items():
        cols = meta.get("columns", [])
        missing = set(cols) - set(df.columns)
        if missing:
            raise KeyError(f"Missing columns {missing} for table {table_name}")
        tables[table_name] = df[cols].copy()
    return tables


def write_tables_to_sqlite(tables: Dict[str, pd.DataFrame], sqlite_path: Path) -> sqlite3.Connection:
    sqlite_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(sqlite_path)
    for table_name, table_df in tables.items():
        table_df.to_sql(table_name, conn, if_exists="replace", index=False)
    return conn


def run_sql_scripts(conn: sqlite3.Connection, scripts: Iterable[Path]) -> None:
    for script in scripts:
        sql_text = Path(script).read_text(encoding="utf-8")
        conn.executescript(sql_text)


def export_table(conn: sqlite3.Connection, table: str) -> pd.DataFrame:
    return pd.read_sql_query(f"SELECT * FROM {table}", conn)


def save_dataframe(df: pd.DataFrame, destination: Path, fmt: str = "parquet") -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if fmt == "parquet":
        df.to_parquet(destination, index=False)
    elif fmt == "csv":
        df.to_csv(destination, index=False)
    else:
        raise ValueError(f"Unsupported format: {fmt}")

