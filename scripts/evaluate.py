#!/usr/bin/env python
"""Generate evaluation plots + summary metrics for churn models."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import typer
from rich.console import Console

from src.data.sql_pipeline import load_config
from src.models.evaluation import (
    classification_report,
    plot_confusion_matrix,
    plot_lift_chart,
    plot_pr_curve,
    plot_roc_curve,
)

app = typer.Typer()
console = Console()


@app.command()
def main(config: Path = typer.Option(..., help="Path to model YAML config")) -> None:
    cfg = load_config(config)
    predictions_path = Path("data/processed/churn_predictions.parquet")
    metrics_path = Path(cfg["experiment_dir"]) / "metrics.json"
    predictions = pd.read_parquet(predictions_path)
    stored_metrics = json.loads(metrics_path.read_text(encoding="utf-8"))

    y_true = predictions["label"].values
    logistic_scores = predictions["logistic_score"].values
    nn_scores = predictions["nn_score"].values
    threshold = stored_metrics["neural_network"]["threshold"]

    logistic_report = classification_report(y_true, logistic_scores)
    nn_report = classification_report(y_true, nn_scores, threshold=threshold)
    recall_delta = nn_report["recall"] - logistic_report["recall"]

    summary = {
        "logistic": logistic_report,
        "neural_network": nn_report,
        "recall_improvement": recall_delta,
    }
    reports_path = Path("reports/evaluation_summary.json")
    reports_path.parent.mkdir(parents=True, exist_ok=True)
    reports_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    plots = cfg["plots"]
    plot_roc_curve(y_true, nn_scores, Path(plots["roc_curve"]))
    plot_pr_curve(y_true, nn_scores, Path(plots["pr_curve"]))
    plot_confusion_matrix(y_true, nn_scores, threshold, Path(plots["confusion_matrix"]))
    plot_lift_chart(y_true, nn_scores, Path(plots["lift_chart"]))
    console.log(f"Evaluation complete. Recall improvement vs logistic: {recall_delta:.2%}")


if __name__ == "__main__":
    app()
