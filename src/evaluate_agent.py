
from pathlib import Path
from time import perf_counter

import pandas as pd

from src.workflow import SentinelWorkflow


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
REPORTS_DIR = PROJECT_ROOT / "reports"


def evaluate_agent():

    cases = pd.read_parquet(
        DATA_DIR / "cases.parquet"
    )

    # Use validation incidents only.
    validation = cases[
        cases["case"].str.startswith("re1ob_")
        & (cases["repetition"] == 4)
    ].copy()

    # Select one incident per fault category.
    selected = (
        validation.sort_values("case")
        .groupby("fault", sort=True)
        .head(1)
    )

    if len(selected) != 5:
        raise ValueError(
            "Expected five validation fault categories."
        )

    print("\nSelected evaluation cases:", len(selected))

    workflow = SentinelWorkflow()

    results = []

    REPORTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    output_path = (
        REPORTS_DIR / "agent_evaluation_pilot.csv"
    )

    for index, (_, case) in enumerate(
        selected.iterrows(), start=1
    ):

        case_name = case["case"]

        print("\n" + "=" * 60)

        print(
            f"Evaluating {index}/{len(selected)}: "
            f"{case_name}"
        )

        row = {
            "case": case_name,
            "fault": case["fault"],
            "actual_service": case["root_cause_service"],
            "predicted_service": "",
            "workflow_success": False,
            "tools_success": False,
            "top1_correct": False,
            "citation_passed": False,
            "analysis_status": "FAILED",
            "workflow_status": "FAILED",
            "human_review_required": False,
            "latency_seconds": 0.0,
            "error": ""
        }

        start = perf_counter()

        try:

            df = pd.read_parquet(
                DATA_DIR
                / case_name
                / "metrics.parquet"
            )

            state = workflow.run(
                df,
                int(case["inject_time"])
            )

            result = state["result"]

            summary = result["evidence"]["E2"]["data"]

            validation_result = result[
                "citation_validation"
            ]

            predicted_service = summary[
                "suspected_service"
            ]

            tools = [
                item["tool"]
                for item in result["tool_history"]
            ]

            row.update({
                "predicted_service": predicted_service,

                "workflow_success": True,

                "tools_success": tools == [
                    "get_incident_evidence",
                    "retrieve_runbooks"
                ],

                "top1_correct": (
                    predicted_service
                    == row["actual_service"]
                ),

                "citation_passed": (
                    validation_result["status"]
                    == "PASSED"
                ),

                "analysis_status": validation_result[
                    "analysis_status"
                ],

                "workflow_status": state["status"],

                "human_review_required": state[
                    "review_required"
                ]
            })

        except Exception as error:

            row["error"] = type(error).__name__

            print("Evaluation failed:", row["error"])

        row["latency_seconds"] = round(
            perf_counter() - start, 2
        )

        results.append(row)

        # Save after every incident.
        pd.DataFrame(results).to_csv(
            output_path,
            index=False
        )

        print("Predicted service:",
              row["predicted_service"])

        print("Actual service:",
              row["actual_service"])

        print("Analysis status:",
              row["analysis_status"])

        print("Latency:",
              row["latency_seconds"], "seconds")

    results_df = pd.DataFrame(results)

    total = len(results_df)

    print("\n" + "=" * 60)
    print("SENTINEL AI — AGENT PILOT EVALUATION")
    print("=" * 60)

    print("Total incidents:", total)

    for column in [
        "workflow_success",
        "tools_success",
        "top1_correct",
        "citation_passed",
        "human_review_required"
    ]:

        count = int(results_df[column].sum())

        print(
            f"{column}: {count}/{total} "
            f"({100 * count / total:.2f}%)"
        )

    print("\nAI analysis outcomes:")

    for status in [
        "LLM_ACCEPTED",
        "LLM_CORRECTED",
        "LLM_WITHHELD",
        "FAILED"
    ]:

        count = int(
            (results_df["analysis_status"] == status)
            .sum()
        )

        print(
            f"{status}: {count}/{total} "
            f"({100 * count / total:.2f}%)"
        )

    successful = results_df[
        results_df["workflow_success"]
    ]

    if not successful.empty:

        print(
            "\nMean successful investigation latency:",
            round(
                successful["latency_seconds"].mean(),
                2
            ),
            "seconds"
        )

    print("\nDetailed results:")

    print(results_df.to_string(index=False))

    print("\nResults saved to:", output_path)

    print("Agent pilot evaluation completed!")


if __name__ == "__main__":
    evaluate_agent()
