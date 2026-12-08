
from pathlib import Path

import pandas as pd

from src.root_cause import investigate_incident


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
REPORTS_DIR = PROJECT_ROOT / "reports"

# Load benchmark metadata
cases = pd.read_parquet(
    DATA_DIR / "cases.parquet"
)

# Load original V1 validation results
v1_results = pd.read_csv(
    REPORTS_DIR / "validation_results_v1.csv"
)

# Identify previously failed incidents
failed_cases = v1_results.loc[
    v1_results["status"] == "error", "case"
].tolist()

successful = 0

for case_name in failed_cases:

    print("\n" + "=" * 60)
    print("Testing incident:", case_name)

    try:

        # Load telemetry
        df = pd.read_parquet(
            DATA_DIR / case_name / "metrics.parquet"
        )

        # Get incident metadata
        case = cases.loc[
            cases["case"] == case_name
        ].iloc[0]

        inject_time = int(case["inject_time"])

        # Execute the complete investigation pipeline
        rankings, summary = investigate_incident(
            df, inject_time
        )

        print("\nTop 3 suspected services:")
        print(rankings.head(3).round(3).to_string(index=False))

        # Ground truth used only after prediction
        print("\nActual service:", case["root_cause_service"])

        print("\nInvestigation summary:")

        for key, value in summary.items():
            print(f"{key}: {value}")

        successful += 1

        print("\nPipeline status: SUCCESS")

    except Exception as exc:

        print("\nPipeline status: FAILED")
        print("Error:", exc)

print("\n" + "=" * 60)
print("INTEGRATION TEST RESULTS")
print("Total cases:", len(failed_cases))
print("Successful:", successful)
print("Failed:", len(failed_cases) - successful)
