
from pathlib import Path
from typing import TypedDict

import pandas as pd

from langgraph.graph import StateGraph, START, END

from src.agent import SentinelAgent


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
REPORTS_DIR = PROJECT_ROOT / "reports"


class InvestigationState(TypedDict, total=False):

    telemetry: pd.DataFrame
    inject_time: int
    result: dict
    status: str
    review_required: bool


class SentinelWorkflow:

    def __init__(self):

        self.agent = SentinelAgent()

        graph = StateGraph(InvestigationState)

        graph.add_node(
            "investigate", self.investigate
        )

        graph.add_node(
            "human_review", self.human_review
        )

        graph.add_node(
            "manual_investigation",
            self.manual_investigation
        )

        graph.add_edge(START, "investigate")

        graph.add_conditional_edges(
            "investigate",
            self.route_result,
            {
                "accepted": "human_review",
                "withheld": "manual_investigation"
            }
        )

        graph.add_edge("human_review", END)

        graph.add_edge("manual_investigation", END)

        self.workflow = graph.compile()

    def investigate(self, state):

        print("\nWorkflow node: investigate")

        result = self.agent.investigate(
            state["telemetry"],
            state["inject_time"]
        )

        return {"result": result}

    def route_result(self, state):

        validation = state["result"]["citation_validation"]

        if (
            validation["status"] == "PASSED"
            and validation["analysis_status"] in (
                "LLM_ACCEPTED",
                "LLM_CORRECTED"
            )
        ):
            return "accepted"

        return "withheld"

    def human_review(self, state):

        print("\nWorkflow node: human_review")

        return {
            "status": "READY_FOR_HUMAN_REVIEW",
            "review_required": True
        }

    def manual_investigation(self, state):

        print("\nWorkflow node: manual_investigation")

        return {
            "status": "MANUAL_INVESTIGATION_REQUIRED",
            "review_required": True
        }

    def run(self, df, inject_time):

        return self.workflow.invoke({
            "telemetry": df,
            "inject_time": inject_time
        })


if __name__ == "__main__":

    case_name = "re1ob_adservice_cpu_1"

    cases = pd.read_parquet(
        DATA_DIR / "cases.parquet"
    )

    case = cases.loc[
        cases["case"] == case_name
    ].iloc[0]

    df = pd.read_parquet(
        DATA_DIR / case_name / "metrics.parquet"
    )

    workflow = SentinelWorkflow()

    result = workflow.run(
        df,
        int(case["inject_time"])
    )

    print("\n--- SENTINEL AI LANGGRAPH WORKFLOW ---")

    print("Workflow status:", result["status"])

    print("Human review required:",
          result["review_required"])

    print("Citation validation:",
          result["result"]["citation_validation"])

    REPORTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    (REPORTS_DIR / "workflow_report.md").write_text(
        result["result"]["report"],
        encoding="utf-8"
    )

    print("\nWorkflow report saved successfully!")
    print("LangGraph execution completed successfully!")
