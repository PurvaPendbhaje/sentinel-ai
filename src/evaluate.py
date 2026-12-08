
from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO

import pandas as pd
from huggingface_hub import hf_hub_download

from src.zscore_baseline import rank_metrics
from src.root_cause import rank_services


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
REPORTS_DIR = PROJECT_ROOT / "reports"

REPO_ID = "phamquiluan/RCAEval"



def evaluate(repetition=4):

    if repetition not in (4, 5):
        raise ValueError("Use repetition 4 or 5")

    report_prefix = (
        "validation" if repetition == 4 else "test"
    )

    # Load benchmark metadata
    cases = pd.read_parquet(
        DATA_DIR / "cases.parquet"
    )

    # Select the required evaluation incidents
    validation_cases = cases[
        (cases["dataset"] == "RE1-OB")
        & (cases["repetition"] == repetition)
    ].sort_values("case")

    if len(validation_cases) != 25:
        raise ValueError(
            "Expected 25 evaluation incidents"
        )

    results = []

    print("Evaluation split:", report_prefix)
    print("Incident repetition:", repetition)
    print("Total incidents:", len(validation_cases))


    # Evaluate every selected incident
    for i, (_, case) in enumerate(
        validation_cases.iterrows(), start=1
    ):

        case_name = case["case"]
        inject_time = int(case["inject_time"])

        # Ground truth: evaluation only
        actual_service = case["root_cause_service"]

        record = {
            "case": case_name,
            "fault": case["fault"],
            "actual_service": actual_service,
            "predicted_service": "",
            "actual_rank": 0,
            "top1": 0,
            "top3": 0,
            "reciprocal_rank": 0.0,
            "status": "error",
            "error": ""
        }

        try:

            # Download telemetry if not already present
            metrics_path = hf_hub_download(
                repo_id=REPO_ID,
                filename=f"{case_name}/metrics.parquet",
                repo_type="dataset",
                local_dir=DATA_DIR
            )

            df = pd.read_parquet(metrics_path)

            # Suppress repeated diagnostic prints
            diagnostics = StringIO()

            # Predict using telemetry only
            with redirect_stdout(diagnostics):

                metric_rankings = rank_metrics(
                    df, inject_time
                )

                service_rankings = rank_services(
                    metric_rankings
                )

            ranked_services = (
                service_rankings["service"].tolist()
            )

            predicted_service = ranked_services[0]

            # Compare prediction with ground truth
            if actual_service in ranked_services:

                rank = (
                    ranked_services.index(actual_service) + 1
                )

            else:
                rank = 0

            record.update({
                "predicted_service": predicted_service,
                "actual_rank": rank,
                "top1": int(rank == 1),
                "top3": int(1 <= rank <= 3),
                "reciprocal_rank": 1 / rank if rank else 0.0,
                "status": "success"
            })

            print(
                f"[{i:02d}/{len(validation_cases)}] "
                f"Actual: {actual_service} | "
                f"Predicted: {predicted_service} | "
                f"Rank: {rank if rank else 'Not found'}"
            )

        except Exception as exc:

            record["error"] = str(exc)

            print(
                f"[{i:02d}/{len(validation_cases)}] "
                f"ERROR: {exc}"
            )

        results.append(record)

    # Convert evaluation results to a DataFrame
    results_df = pd.DataFrame(results)

    successful = (
        results_df["status"] == "success"
    ).sum()

    failed = len(results_df) - successful

    # Calculate metrics across all selected incidents
    top1 = results_df["top1"].mean() * 100
    top3 = results_df["top3"].mean() * 100
    mrr = results_df["reciprocal_rank"].mean()

    print(
        f"\n--- SENTINEL AI {report_prefix.upper()} RESULTS ---"
    )

    print("Total incidents:", len(results_df))
    print("Successfully evaluated:", successful)
    print("Failed evaluations:", failed)

    print(f"Top-1 Accuracy: {top1:.2f}%")
    print(f"Top-3 Accuracy: {top3:.2f}%")
    print(f"Mean Reciprocal Rank: {mrr:.4f}")

    # Evaluate performance for each fault category
    fault_summary = results_df.groupby("fault").agg(
        incidents=("case", "count"),
        top1=("top1", "mean"),
        top3=("top3", "mean"),
        mrr=("reciprocal_rank", "mean")
    )

    fault_summary["top1"] *= 100
    fault_summary["top3"] *= 100

    print("\nPerformance by fault type:")
    print(fault_summary.round(3))

    # Save evaluation reports
    REPORTS_DIR.mkdir(exist_ok=True)

    
    results_df.to_csv(
        REPORTS_DIR / f"{report_prefix}_results.csv",
        index=False
    )

    fault_summary.to_csv(
        REPORTS_DIR / f"{report_prefix}_by_fault.csv"
    )

    print(f"\n{report_prefix.title()} reports saved successfully!")



if __name__ == "__main__":
    evaluate()
