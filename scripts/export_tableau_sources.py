#!/usr/bin/env python
"""Export scored churn data + lookup tables for Tableau dashboards."""

from __future__ import annotations

import contextlib
from pathlib import Path
from typing import Optional

import pandas as pd
import typer
from rich.console import Console

from src.data.sql_pipeline import load_config

try:
    from tableauhyperapi import (
        Connection,
        CreateMode,
        HyperProcess,
        SqlType,
        TableDefinition,
        Telemetry,
        TableName,
    )

    HYPER_AVAILABLE = True
except ImportError:  # pragma: no cover
    HYPER_AVAILABLE = False

app = typer.Typer()
console = Console()


@app.command()
def main(config: Path = typer.Option(..., help="Path to viz YAML config")) -> None:
    cfg = load_config(config)
    predictions_path = Path(cfg["prediction_scored_data"])
    lookup_path = Path(cfg["customer_lookup"])
    output_path = Path(cfg["output_extract"])
    predictions = pd.read_parquet(predictions_path)
    customer_dim = pd.read_parquet(lookup_path)

    viz_df = customer_dim.merge(predictions, on="customer_id", how="inner")
    viz_df["churn_probability"] = viz_df["nn_score"]
    viz_df["risk_band"] = pd.cut(viz_df["nn_score"], bins=[0, 0.3, 0.6, 1.0], labels=["Low", "Medium", "High"])
    viz_df["retention_priority"] = viz_df["risk_band"].map({"High": "Immediate", "Medium": "Proactive", "Low": "Monitor"})

    if HYPER_AVAILABLE:
        try:
            _export_hyper(viz_df, output_path)
            console.log(f"Exported Tableau Hyper extract to {output_path}")
        except Exception as exc:  # pragma: no cover
            console.log(f"Hyper export failed ({exc}); writing CSV instead")
            _write_csv_fallback(viz_df, output_path)
    else:
        _write_csv_fallback(viz_df, output_path)

    viz_df.to_parquet(output_path.with_suffix(".parquet"), index=False)


def _export_hyper(df: pd.DataFrame, output_path: Path) -> None:
    table = TableDefinition(
        table_name=TableName("Extract", "ChurnScores"),
        columns=[
            TableDefinition.Column("customer_id", SqlType.text()),
            TableDefinition.Column("gender", SqlType.text()),
            TableDefinition.Column("contract", SqlType.text()),
            TableDefinition.Column("tenure", SqlType.int()),
            TableDefinition.Column("monthly_charges", SqlType.double()),
            TableDefinition.Column("churn", SqlType.int()),
            TableDefinition.Column("nn_score", SqlType.double()),
            TableDefinition.Column("nn_prediction", SqlType.int()),
            TableDefinition.Column("risk_segment", SqlType.text()),
            TableDefinition.Column("risk_band", SqlType.text()),
            TableDefinition.Column("retention_priority", SqlType.text()),
        ],
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with HyperProcess(Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU) as hyper:
        with Connection(hyper.endpoint, output_path, CreateMode.CREATE_AND_REPLACE) as connection:
            connection.catalog.create_schema("Extract")
            connection.catalog.create_table(table)
            columns = [col.name.unescaped for col in table.columns]
            connection.insert_dataframe(table=table.table_name, dataframe=df[columns])


def _write_csv_fallback(df: pd.DataFrame, output_path: Path) -> None:
    csv_path = output_path.with_suffix(".csv")
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(csv_path, index=False)
    console.log(f"Wrote CSV fallback to {csv_path}")


if __name__ == "__main__":
    app()
