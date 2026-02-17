#!/usr/bin/env python
"""CLI to run the SQL staging + feature mart build."""

from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

from src.data.sql_pipeline import (
    build_staging_tables,
    clean_telco_dataframe,
    export_table,
    load_config,
    load_raw_telco_csv,
    run_sql_scripts,
    save_dataframe,
    write_tables_to_sqlite,
)

app = typer.Typer()
console = Console()


@app.command()
def main(config: Path = typer.Option(..., help="Path to ETL YAML config")) -> None:
    cfg = load_config(config)
    raw_csv = Path(cfg["raw_csv"])
    sqlite_db = Path(cfg["sqlite_db"])
    feature_sql = Path(cfg["feature_view"]["sql"])
    console.log(f"Loading raw dataset from {raw_csv}")
    raw_df = load_raw_telco_csv(raw_csv)
    clean_df = clean_telco_dataframe(raw_df)
    console.log("Building staging tables")
    staging_tables = build_staging_tables(clean_df, cfg["staging_schema"])
    conn = write_tables_to_sqlite(staging_tables, sqlite_db)
    console.log("Applying SQL scripts")
    run_sql_scripts(conn, [feature_sql, Path("sql/customer_dimension.sql")])
    view_name = cfg["feature_view"]["name"]
    console.log(f"Exporting feature view {view_name}")
    feature_df = export_table(conn, view_name)
    for export in cfg.get("exports", []):
        if export["table"] == view_name:
            save_dataframe(feature_df, Path(export["path"]), export.get("format", "parquet"))
    # Persist customer dimension for Tableau usage
    customer_dim = export_table(conn, "customer_dimension") if _table_exists(conn, "customer_dimension") else None
    if customer_dim is not None:
        save_dataframe(customer_dim, Path("data/interim/customer_dim.parquet"), "parquet")
    console.log("ETL complete")


def _table_exists(conn, table: str) -> bool:
    cursor = conn.execute(
        "SELECT name FROM sqlite_master WHERE (type='table' OR type='view') AND name=?",
        (table,),
    )
    return cursor.fetchone() is not None


if __name__ == "__main__":
    app()
