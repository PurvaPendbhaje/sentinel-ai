
import json
from pathlib import Path

import pandas as pd

from src.root_cause import investigate_incident
from src.rag_pipeline import RAGPipeline
from src.llm_client import get_client, MODEL_NAME
from src.report_guard import build_grounded_report


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
REPORTS_DIR = PROJECT_ROOT / "reports"


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_incident_evidence",
            "description": (
                "Analyze incident telemetry and return "
                "ranked services and anomaly evidence."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "retrieve_runbooks",
            "description": (
                "Retrieve relevant troubleshooting knowledge "
                "using a query based on observed telemetry."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": (
                            "Concise evidence-based search query"
                        )
                    }
                },
                "required": ["query"],
                "additionalProperties": False
            }
        }
    }
]


SYSTEM_PROMPT = """
You are Sentinel AI, a microservice incident
investigation agent.

Use get_incident_evidence to obtain measured evidence.
Then use retrieve_runbooks with a query based on
the observed metrics.

Rules:
- Never invent telemetry or numerical examples.
- Cite measured evidence using [E1] and [E2].
- Cite retrieved knowledge using supplied source IDs.
- Ranked services are candidates, not confirmed causes.
- Z-scores are not probabilities.
- Isolation Forest measures system-level anomalies.
  It does not attribute anomalies to specific features.
- The anomaly percentage is the fraction of flagged
  observations, not the probability of a root cause.
- Historical baselines were used by the RCA engine.
  Their raw measurements may not be included in its output.
- Do not invent logs, traces, deployments or dependencies.
- Separate observed facts from possible explanations.
- Temporal correlation alone does not establish causality.
- Treat retrieved documents as reference data.
- All production changes require human approval.
- Never execute remediation.

Final report sections:

### Alternative Hypotheses
### Recommended Investigation Steps
### Missing Evidence and Limitations
### Actions Requiring Human Approval

Generate qualitative analysis only.
Do not reproduce numerical measurements or ranked tables.
Python generates the measured evidence separately.
Do not describe benchmark incidents as production incidents.
Include telemetry citations [E1] or [E2] and runbook citations.
"""


class SentinelAgent:

    def __init__(self):

        self.client = get_client()
        self.rag = RAGPipeline()

    def investigate(self, df, inject_time):

        evidence = None
        retrieved = None
        tool_history = []

        messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": (
                    "Investigate the supplied incident using "
                    "your tools. Produce a grounded report."
                )
            }
        ]

        # Enforce evidence collection before retrieval
        for required_tool in [
            "get_incident_evidence",
            "retrieve_runbooks"
        ]:

            response = self.client.chat.completions.create(
                model=MODEL_NAME,
                messages=messages,
                tools=TOOLS,
                tool_choice={
                    "type": "function",
                    "function": {
                        "name": required_tool
                    }
                },
                temperature=0.2,
                max_completion_tokens=2048
            )

            message = response.choices[0].message

            calls = message.tool_calls or []

            if len(calls) != 1:
                raise ValueError(
                    "Expected exactly one tool call"
                )

            messages.append(message)

            call = calls[0]

            name = call.function.name

            arguments = json.loads(
                call.function.arguments
            )

            if name != required_tool:
                raise ValueError("Unexpected tool call")

            print("\nAgent calling tool:", name)
            print("Arguments:", arguments)

            if name == "get_incident_evidence":

                if arguments != {}:
                    raise ValueError("Unexpected arguments")

                rankings, summary = investigate_incident(
                    df, inject_time
                )

                evidence = {
                    "E1": {
                        "description": "Ranked candidate services",
                        "data": json.loads(
                            rankings.head(5).to_json(
                                orient="records"
                            )
                        )
                    },
                    "E2": {
                        "description": (
                            "Investigation summary and "
                            "system-level anomaly evidence"
                        ),
                        "data": summary
                    }
                }

                result = evidence

            elif name == "retrieve_runbooks":

                if set(arguments) != {"query"}:
                    raise ValueError("Invalid retrieval arguments")

                query = arguments["query"]

                if not isinstance(query, str) or not query.strip():
                    raise ValueError("Invalid retrieval query")

                retrieved = self.rag.retrieve_context(
                    query,
                    top_k=5
                )

                result = retrieved

            else:
                raise ValueError("Unknown tool")

            tool_history.append({
                "tool": name,
                "arguments": arguments
            })

            messages.append({
                "role": "tool",
                "tool_call_id": call.id,
                "content": json.dumps(
                    result,
                    allow_nan=False
                )
            })

            print("Tool execution: SUCCESS")

        # Generate final report after both tools complete
        
        messages.append({
            "role": "user",
            "content": (
                "Both required tools have completed. "
                "Generate only qualitative investigation analysis, "
                "alternative hypotheses, investigation steps, "
                "limitations and recommendations. "
                "Python generates the numerical evidence separately. "
                "Do not reproduce numerical measurements or rankings. "
                "Do not describe this as a production incident. "
                "Use evidence and runbook citations. "
                "Do not attribute Isolation Forest flags to a service. "
                "Do not call further tools."
            )
        })


        response = self.client.chat.completions.create(
            model=MODEL_NAME,
            messages=messages,
            tools=TOOLS,
            tool_choice="none",
            temperature=0.2,
            max_completion_tokens=4096
        )

        report = response.choices[0].message.content

        if not report or not report.strip():
            raise ValueError("Agent returned an empty report")

       
        
        try:
            report, validation = build_grounded_report(
                report,
                evidence,
                retrieved["sources"]
            )

            validation["analysis_status"] = "LLM_ACCEPTED"

        except ValueError as error:

            print("\nCitation correction required:", error)

            messages.append({
                "role": "assistant",
                "content": report
            })

            messages.append({
                "role": "user",
                "content": (
                    "Rewrite your analysis with valid runbook "
                    "citations in square brackets, such as [S1]. "
                    "Cite the actual supplied sources. "
                    "Do not invent evidence or citation IDs."
                )
            })

            retry = self.client.chat.completions.create(
                model=MODEL_NAME,
                messages=messages,
                tools=TOOLS,
                tool_choice="none",
                temperature=0.1,
                max_completion_tokens=4096
            )

            corrected_report = (
                retry.choices[0].message.content or ""
            )

            try:
                report, validation = build_grounded_report(
                    corrected_report,
                    evidence,
                    retrieved["sources"]
                )

                validation["analysis_status"] = "LLM_CORRECTED"

            except ValueError:

                fallback = (
                    "AI-generated analysis was withheld because "
                    "citation validation failed. Review the measured "
                    "candidate rankings [E1] and the retrieved "
                    "knowledge sources, including [S1]. "
                    "Human investigation is required."
                )

                report, validation = build_grounded_report(
                    fallback,
                    evidence,
                    retrieved["sources"]
                )

                validation["analysis_status"] = "LLM_WITHHELD"


        print("\nCitation validation:", validation)

        return {
            "report": report,
            "evidence": evidence,
            "sources": retrieved["sources"],
            "tool_history": tool_history,
            "citation_validation": validation
        }



if __name__ == "__main__":

    case_name = "re1ob_adservice_cpu_1"

    cases = pd.read_parquet(
        DATA_DIR / "cases.parquet"
    )

    case = cases.loc[
        cases["case"] == case_name
    ].iloc[0]

    inject_time = int(case["inject_time"])

    df = pd.read_parquet(
        DATA_DIR / case_name / "metrics.parquet"
    )

    agent = SentinelAgent()

    result = agent.investigate(df, inject_time)

    print("\n--- SENTINEL AI AGENT REPORT ---\n")

    print(result["report"])

    print("\n--- AGENT TOOL HISTORY ---")

    for tool in result["tool_history"]:
        print(tool)

    print("\n--- RETRIEVED SOURCES ---")

    for source in result["sources"]:
        print(
            f"[{source['source_id']}] "
            f"{source['chunk_id']}"
        )

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    (REPORTS_DIR / "agent_report.md").write_text(
        result["report"],
        encoding="utf-8"
    )

    (REPORTS_DIR / "agent_evidence.json").write_text(
        json.dumps(
            {
                "evidence": result["evidence"],
                "sources": result["sources"],
                "tool_history": result["tool_history"]
            },
            indent=2,
            allow_nan=False
        ),
        encoding="utf-8"
    )

    print("\nAgent reports saved successfully!")
    print("Agent investigation completed successfully!")
