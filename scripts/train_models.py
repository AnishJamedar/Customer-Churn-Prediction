#!/usr/bin/env python
"""Train logistic baseline and PyTorch neural net for churn prediction."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import typer
from rich.console import Console
from sklearn.model_selection import train_test_split

from src.data.sql_pipeline import load_config
from src.features.feature_engineering import build_feature_dataframe, persist_feature_metadata
from src.features.transformer import FeatureTransformer
from src.models.evaluation import classification_report, optimize_threshold
from src.models.logistic import LogisticChurnModel
from src.models.neural_net import TorchChurnModel

app = typer.Typer()
console = Console()


@app.command()
def main(config: Path = typer.Option(..., help="Path to model YAML config")) -> None:
    cfg = load_config(config)
    data_path = Path(cfg["feature_data"])
    df = pd.read_parquet(data_path)
    console.log(f"Loaded {len(df)} rows from {data_path}")
    feature_df = build_feature_dataframe(df)
    persist_feature_metadata(feature_df, cfg["label_column"], cfg.get("id_column"))
    feature_df.to_parquet(Path("features/churn_feature_set.parquet"), index=False)

    label_col = cfg["label_column"]
    id_col = cfg["id_column"]
    y = feature_df[label_col].values
    feature_matrix = feature_df.drop(columns=[label_col, id_col])
    ids = feature_df[id_col].values

    (
        train_df,
        test_df,
        y_train,
        y_test,
        train_ids,
        test_ids,
    ) = train_test_split(
        feature_matrix,
        y,
        ids,
        test_size=cfg["modeling"]["test_size"],
        stratify=y,
        random_state=cfg["random_seed"],
    )
    (
        train_df,
        val_df,
        y_train,
        y_val,
        _train_ids,
        _val_ids,
    ) = train_test_split(
        train_df,
        y_train,
        train_ids,
        test_size=cfg["modeling"]["validation_size"],
        stratify=y_train,
        random_state=cfg["random_seed"],
    )

    transformer = FeatureTransformer(cfg["numerical_features"], cfg["categorical_features"])
    transformer.fit(train_df)
    transformer_path = Path(cfg["experiment_dir"]) / "feature_transformer.joblib"
    transformer.save(transformer_path)

    X_train = transformer.transform(train_df)
    X_val = transformer.transform(val_df)
    X_test = transformer.transform(test_df)

    class_weight = {0: 1.0, 1: cfg["modeling"].get("target_positive_weight", 1.0)}
    clf = LogisticChurnModel(
        C=cfg["modeling"]["logistic_regression"]["C"],
        penalty=cfg["modeling"]["logistic_regression"]["penalty"],
        class_weight=class_weight,
    )
    clf.fit(X_train, y_train)
    logistic_path = Path(cfg["experiment_dir"]) / "logistic_model.joblib"
    clf.save(logistic_path)

    val_scores_log = clf.predict_proba(X_val)
    test_scores_log = clf.predict_proba(X_test)

    torch_model = TorchChurnModel(
        input_dim=X_train.shape[1],
        hidden_dims=cfg["modeling"]["neural_network"]["hidden_dims"],
        dropout=cfg["modeling"]["neural_network"]["dropout"],
        lr=cfg["modeling"]["neural_network"]["lr"],
        batch_size=cfg["modeling"]["neural_network"]["batch_size"],
        epochs=cfg["modeling"]["neural_network"]["epochs"],
        class_weight=cfg["modeling"]["neural_network"].get("class_weight"),
    )
    torch_model.fit(X_train, y_train, X_val, y_val)
    nn_path = Path(cfg["experiment_dir"]) / "neural_net.pt"
    torch_model.save(nn_path)

    val_scores_nn = torch_model.predict_proba(X_val)
    test_scores_nn = torch_model.predict_proba(X_test)

    target_recall = cfg["modeling"].get("target_recall", 0.65)
    nn_baseline = classification_report(y_val, val_scores_nn)
    opt_thresh, nn_report = optimize_threshold(y_val, val_scores_nn, target_recall=target_recall)

    metrics_payload = {
        "logistic": {
            "val": classification_report(y_val, val_scores_log),
            "test": classification_report(y_test, test_scores_log),
        },
        "neural_network": {
            "val": nn_report,
            "val_baseline": nn_baseline,
            "test": classification_report(y_test, test_scores_nn, threshold=opt_thresh),
            "threshold": opt_thresh,
            "target_recall": target_recall,
        },
    }

    metrics_path = Path(cfg["experiment_dir"]) / "metrics.json"
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_path.write_text(json.dumps(metrics_payload, indent=2), encoding="utf-8")

    predictions = pd.DataFrame(
        {
            id_col: test_ids,
            "label": y_test,
            "logistic_score": test_scores_log,
            "nn_score": test_scores_nn,
        }
    )
    predictions["nn_prediction"] = (predictions["nn_score"] >= opt_thresh).astype(int)
    predictions["logistic_prediction"] = (predictions["logistic_score"] >= 0.5).astype(int)
    predictions.to_parquet("data/processed/churn_predictions.parquet", index=False)
    console.log("Training complete. Metrics saved to models/metrics.json")


if __name__ == "__main__":
    app()
