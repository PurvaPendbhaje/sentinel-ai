
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.ensemble import IsolationForest
from sklearn.ensemble import IsolationForest
from src.preprocessing import clean_telemetry


def detect_anomalies(df, inject_time, window_seconds=300):

    df = df.sort_values("time").reset_index(drop=True)

    # Separate normal and incident observations
    normal = df[df["time"] < inject_time]

    incident = df[
        (df["time"] >= inject_time)
        & (df["time"] < inject_time + window_seconds)
    ]

    # Exclude timestamps from model features
    X_normal = normal.drop(columns=["time"])
    X_incident = incident.drop(columns=["time"])

    # Chronological training and calibration split
    split = int(len(X_normal) * 0.8)

    X_train = X_normal.iloc[:split]
    X_calibration = X_normal.iloc[split:]

    # Validate input
    
    # Validate input
    if len(X_train) < 2 or X_calibration.empty or X_incident.empty:
        raise ValueError("Insufficient telemetry")

    # Store the calibration window size
    calibration_size = len(X_calibration)

    # Combine calibration and incident observations
    targets = pd.concat(
        [X_calibration, X_incident],
        ignore_index=True
    )

    # Learn preprocessing statistics only from training data
    X_train, targets, diagnostics = clean_telemetry(
        X_train, targets
    )

    # Separate the cleaned target windows again
    X_calibration = targets.iloc[:calibration_size]
    X_incident = targets.iloc[calibration_size:]

    print("Preprocessing diagnostics:", diagnostics)

    # Validate cleaned telemetry
    for dataset in [X_train, X_calibration, X_incident]:
        if not np.isfinite(dataset.to_numpy()).all():
            raise ValueError("Invalid telemetry after preprocessing")


    # Initialize the machine learning model
    model = IsolationForest(
        n_estimators=100,
        max_samples="auto",
        contamination="auto",
        random_state=42,
        n_jobs=-1
    )

    # Train only on normal observations
    model.fit(X_train)

    # Higher score means more abnormal
    calibration_scores = -model.score_samples(
        X_calibration
    )

    incident_scores = -model.score_samples(
        X_incident
    )

    # Establish threshold using normal calibration data
    threshold = np.quantile(
        calibration_scores, 0.95
    )

    # Identify anomalous observations
    anomaly_flags = incident_scores > threshold

    results = pd.DataFrame({
        "time": incident["time"].to_numpy(),
        "relative_seconds": (
            incident["time"].to_numpy() - inject_time
        ),
        "anomaly_score": incident_scores,
        "is_anomaly": anomaly_flags
    })

    print("Training observations:", len(X_train))
    print("Calibration observations:", len(X_calibration))
    print("Incident observations:", len(X_incident))
    print("Model features:", X_train.shape[1])

    print("\nAnomaly threshold:", round(threshold, 4))

    print(
        "Calibration anomaly percentage:",
        round((calibration_scores > threshold).mean() * 100, 2)
    )

    print("Anomalous observations:", anomaly_flags.sum())

    print(
        "Incident anomaly percentage:",
        round(anomaly_flags.mean() * 100, 2)
    )

    return results, threshold


if __name__ == "__main__":

    PROJECT_ROOT = Path(__file__).resolve().parents[1]
    DATA_DIR = PROJECT_ROOT / "data"
    REPORTS_DIR = PROJECT_ROOT / "reports"

    REPORTS_DIR.mkdir(exist_ok=True)

    # Load development incident
    case_name = "re1ob_adservice_cpu_1"

    df = pd.read_parquet(
        DATA_DIR / case_name / "metrics.parquet"
    )

    cases = pd.read_parquet(
        DATA_DIR / "cases.parquet"
    )

    inject_time = int(
        cases.loc[
            cases["case"] == case_name,
            "inject_time"
        ].iloc[0]
    )

    # Run anomaly detection
    results, threshold = detect_anomalies(
        df, inject_time
    )

    # Save measured results
    results.to_csv(
        REPORTS_DIR / "isolation_forest_scores.csv",
        index=False
    )

    # Visualize anomaly scores
    plt.figure(figsize=(12, 5))

    plt.plot(
        results["relative_seconds"],
        results["anomaly_score"],
        label="Isolation Forest score"
    )

    plt.axhline(
        y=threshold,
        color="red",
        linestyle="--",
        label="Anomaly threshold"
    )

    plt.xlabel("Seconds after fault injection")
    plt.ylabel("Anomaly score")
    plt.title("Sentinel AI - Isolation Forest")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()

    plt.savefig(
        REPORTS_DIR / "isolation_forest_scores.png",
        dpi=150
    )

    print("\nIsolation Forest results saved successfully!")

    plt.show()
