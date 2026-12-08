
from pathlib import Path

import numpy as np
import pandas as pd

from src.preprocessing import clean_telemetry


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
REPORTS_DIR = PROJECT_ROOT / "reports"

# Load benchmark metadata
cases = pd.read_parquet(
    DATA_DIR / "cases.parquet"
)

# Select validation incidents only
validation_cases = cases[
    (cases["dataset"] == "RE1-OB")
    & (cases["repetition"] == 4)
]

affected_cases = 0
records = []

for _, case in validation_cases.iterrows():

    case_name = case["case"]
    inject_time = int(case["inject_time"])

    # Load telemetry
    df = pd.read_parquet(
        DATA_DIR / case_name / "metrics.parquet"
    )

    # Separate normal and incident windows
    normal = df.loc[
        df["time"] < inject_time
    ].drop(columns=["time"])

    incident = df.loc[
        (df["time"] >= inject_time)
        & (df["time"] < inject_time + 300)
    ].drop(columns=["time"])

    # Apply our existing preprocessing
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

    changed = []

    for col in constant_columns:

        baseline = normal_clean[col].iloc[0]

        # Use actual observations, not imputed values
        observed = incident[col].replace(
            [np.inf, -np.inf], np.nan
        ).dropna()

        deviations = observed != baseline

        if deviations.any():

            changed.append(col)

            records.append({
                "case": case_name,
                "metric": col,
                "baseline_value": baseline,
                "valid_incident_observations": len(observed),
                "changed_observations": int(deviations.sum()),
                "maximum_absolute_change": float(
                    (observed - baseline).abs().max()
                )
            })

    if changed:

        affected_cases += 1

        print("\nIncident:", case_name)
        print("Changed constant metrics:", changed)


print("\n--- CONSTANT METRIC AUDIT ---")

print("Total validation incidents:", len(validation_cases))
print("Affected incidents:", affected_cases)
print("Changed metric occurrences:", len(records))

report = pd.DataFrame(records, columns=[
    "case",
    "metric",
    "baseline_value",
    "valid_incident_observations",
    "changed_observations",
    "maximum_absolute_change"
])

report.to_csv(
    REPORTS_DIR / "constant_metric_audit.csv",
    index=False
)

print("\nConstant metric audit saved successfully!")
