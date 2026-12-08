
from pathlib import Path

import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
REPORTS_DIR = PROJECT_ROOT / "reports"

# Load benchmark metadata
cases = pd.read_parquet(
    DATA_DIR / "cases.parquet"
)

# Load previous validation results
results = pd.read_csv(
    REPORTS_DIR / "validation_results.csv"
)

# Select failed incidents
failed_cases = results.loc[
    results["status"] == "error", "case"
].tolist()


def inspect_values(df, period):

    # Count invalid values for every metric
    quality = pd.DataFrame({
        "missing": df.isna().sum(),
        "positive_inf": (df == np.inf).sum(),
        "negative_inf": (df == -np.inf).sum()
    })

    quality["total_invalid"] = quality.sum(axis=1)

    quality["invalid_percentage"] = (
        quality["total_invalid"] / len(df) * 100
    )

    # Display only problematic metrics
    invalid = quality[
        quality["total_invalid"] > 0
    ]

    print(f"\n{period}")
    print("Total observations:", len(df))

    if invalid.empty:
        print("No invalid values found.")
    else:
        print(invalid.round(3).to_string())


for case_name in failed_cases:

    print("\n" + "=" * 60)
    print("Incident:", case_name)

    df = pd.read_parquet(
        DATA_DIR / case_name / "metrics.parquet"
    )

    inject_time = int(
        cases.loc[
            cases["case"] == case_name,
            "inject_time"
        ].iloc[0]
    )

    # Separate normal and incident windows
    normal = df.loc[
        df["time"] < inject_time
    ].drop(columns=["time"])

    incident = df.loc[
        (df["time"] >= inject_time)
        & (df["time"] < inject_time + 300)
    ].drop(columns=["time"])

    inspect_values(normal, "NORMAL PERIOD")
    inspect_values(incident, "INCIDENT PERIOD")
