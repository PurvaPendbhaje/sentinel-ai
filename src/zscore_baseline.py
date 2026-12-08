
from pathlib import Path

import numpy as np
import pandas as pd

from src.preprocessing import clean_telemetry


def rank_metrics(df, inject_time, window_seconds=300):

    # Exclude timestamp from model features
    metrics = df.drop(columns=["time"])

    # Select normal observations
    normal = metrics.loc[df["time"] < inject_time]

    # Select the first five minutes of the incident
    incident = metrics.loc[
        (df["time"] >= inject_time)
        & (df["time"] < inject_time + window_seconds)
    ]

    # Validate the selected data
    if len(normal) < 2 or incident.empty:
        raise ValueError("Insufficient telemetry observations")

    
    # Clean telemetry using normal-period statistics
    normal, incident, diagnostics = clean_telemetry(
        normal, incident
    )

    print("Preprocessing diagnostics:", diagnostics)

    # Validate cleaned telemetry
    if not np.isfinite(normal.to_numpy()).all():
        raise ValueError("Invalid values after preprocessing")

    if not np.isfinite(incident.to_numpy()).all():
        raise ValueError("Invalid values after preprocessing")

    # Learn normal behaviour
    mean = normal.mean()
    std = normal.std(ddof=0)

    # Identify metrics with non-zero variation
    valid = (std > 0) & (normal.nunique() > 1)
    valid_columns = std[valid].index

    # Calculate absolute Z-scores
    z_scores = (
        (
            incident[valid_columns]
            - mean[valid_columns]
        ) / std[valid_columns]
    ).abs()

    # Calculate metric-level anomaly scores
    results = pd.DataFrame({
        "anomaly_score": z_scores.mean(),
        "peak_zscore": z_scores.max(),
        "anomaly_percentage": (
            (z_scores > 3).mean() * 100
        )
    })

    # Check constant baseline metrics separately
    constant_columns = std[~valid].index

    changed_constants = [
        col for col in constant_columns
        if (incident[col] != normal[col].iloc[0]).any()
    ]

    print("Normal observations:", len(normal))
    print("Incident observations:", len(incident))
    print("Scored metrics:", len(valid_columns))
    print("Constant baseline metrics:", len(constant_columns))
    print("Changed constant metrics:", changed_constants)

    # Rank metrics from most to least suspicious
    return results.sort_values(
        "anomaly_score",
        ascending=False
    )


if __name__ == "__main__":

    PROJECT_ROOT = Path(__file__).resolve().parents[1]
    DATA_DIR = PROJECT_ROOT / "data"
    REPORTS_DIR = PROJECT_ROOT / "reports"

    case_name = "re1ob_adservice_cpu_1"

    # Load telemetry
    df = pd.read_parquet(
        DATA_DIR / case_name / "metrics.parquet"
    )

    # Load incident metadata
    cases = pd.read_parquet(DATA_DIR / "cases.parquet")

    inject_time = int(
        cases.loc[
            cases["case"] == case_name,
            "inject_time"
        ].iloc[0]
    )

    # Run our statistical baseline
    rankings = rank_metrics(df, inject_time)

    print("\nTop 10 suspicious metrics:")
    print(rankings.head(10).round(3))

    # Save measured results
    REPORTS_DIR.mkdir(exist_ok=True)

    rankings.to_csv(
        REPORTS_DIR / "zscore_rankings.csv"
    )

    print("\nZ-score rankings saved successfully!")
