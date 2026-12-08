
from pathlib import Path

import numpy as np
import pandas as pd

from src.zscore_baseline import rank_metrics
from src.isolation_forest import detect_anomalies
from src.preprocessing import clean_telemetry


def rank_services(metric_rankings):

    # Convert metric names from index to column
    metrics = metric_rankings.rename_axis(
        "metric"
    ).reset_index()

    if metrics.empty:
        raise ValueError("No scored metrics available")

    # Extract service names from metric names
    metrics["service"] = metrics["metric"].apply(
        lambda name: name.rsplit("_", 1)[0]
    )

    # Extract metric type
    metrics["metric_type"] = metrics["metric"].apply(
        lambda name: name.rsplit("_", 1)[-1]
    )

    # Sort metrics from highest to lowest anomaly
    metrics = metrics.sort_values(
        "anomaly_score",
        ascending=False
    )

    # Select the strongest metric for each service
    services = metrics.drop_duplicates(
        subset="service",
        keep="first"
    ).copy()

    # Rename columns for clarity
    services = services.rename(columns={
        "anomaly_score": "service_score",
        "metric": "top_metric"
    })

    # Add service ranking
    services = services.reset_index(drop=True)
    services.insert(0, "rank", services.index + 1)

    return services[[
        "rank",
        "service",
        "service_score",
        "top_metric",
        "metric_type",
        "peak_zscore",
        "anomaly_percentage"
    ]]


def get_constant_evidence(df, inject_time, window_seconds=300):

    # Separate normal and incident telemetry
    normal = df.loc[
        df["time"] < inject_time
    ].drop(columns=["time"])

    incident = df.loc[
        (df["time"] >= inject_time)
        & (df["time"] < inject_time + window_seconds)
    ].drop(columns=["time"])

    # Apply existing preprocessing
    normal_clean, incident_clean, _ = clean_telemetry(
        normal, incident
    )

    # Identify constant baseline metrics
    std = normal_clean.std(ddof=0)

    valid = (
        (std > 0)
        & (normal_clean.nunique() > 1)
    )

    constant_columns = std[~valid].index

    evidence = []

    for col in constant_columns:

        baseline = normal_clean[col].iloc[0]

        # Consider only actual valid incident measurements
        observed = incident[col].replace(
            [np.inf, -np.inf], np.nan
        ).dropna()

        changed = observed != baseline

        if changed.any():

            evidence.append({
                "metric": col,
                "service": col.rsplit("_", 1)[0],
                "baseline_value": float(baseline),
                "valid_observations": int(len(observed)),
                "changed_observations": int(changed.sum()),
                "changed_percentage": float(
                    changed.mean() * 100
                ),
                "maximum_absolute_change": float(
                    (observed - baseline).abs().max()
                )
            })

    return evidence

def investigate_incident(df, inject_time):

    # Statistical evidence
    metric_rankings = rank_metrics(
        df, inject_time
    )

    # System-level ML evidence
    anomaly_results, threshold = detect_anomalies(
        df, inject_time
    )

    # Service-level ranking
    service_rankings = rank_services(
        metric_rankings
    )

    # Summarize investigation
    top_service = service_rankings.iloc[0]

    summary = {
        "suspected_service": top_service["service"],
        "supporting_metric": top_service["top_metric"],
        "service_score": float(
            top_service["service_score"]
        ),
        "system_anomaly_percentage": float(
            anomaly_results["is_anomaly"].mean() * 100
        ),
        "isolation_forest_threshold": float(
            threshold
        )
        }

    # Preserve additional evidence from constant metrics
    summary["constant_metric_evidence"] = get_constant_evidence(
        df, inject_time
    )

    return service_rankings, summary


if __name__ == "__main__":

    PROJECT_ROOT = Path(__file__).resolve().parents[1]
    DATA_DIR = PROJECT_ROOT / "data"
    REPORTS_DIR = PROJECT_ROOT / "reports"

    REPORTS_DIR.mkdir(exist_ok=True)

    # Select development incident
    case_name = "re1ob_adservice_cpu_1"

    # Load telemetry
    df = pd.read_parquet(
        DATA_DIR / case_name / "metrics.parquet"
    )

    # Load incident timestamp
    cases = pd.read_parquet(
        DATA_DIR / "cases.parquet"
    )

    inject_time = int(
        cases.loc[
            cases["case"] == case_name,
            "inject_time"
        ].iloc[0]
    )

    # Run RCA investigation
    rankings, summary = investigate_incident(
        df, inject_time
    )

    print("\nTop 5 suspected services:")

    print(
        rankings.head(5).round(3).to_string(
            index=False
        )
    )

    print("\n--- SENTINEL AI INCIDENT SUMMARY ---")

    for key, value in summary.items():
        print(f"{key}: {value}")

    # Save service rankings
    rankings.to_csv(
        REPORTS_DIR / "service_rankings.csv",
        index=False
    )

    print("\nRoot cause rankings saved successfully!")
