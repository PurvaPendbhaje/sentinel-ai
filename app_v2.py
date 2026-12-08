"""Sentinel AI — local, read-only incident investigation dashboard."""
import json
from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
REPORTS = ROOT / "reports"
DEV_CASE = "re1ob_adservice_cpu_1"

st.set_page_config(
    page_title="Sentinel AI | Incident Investigation",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Static presentation only; report text is rendered with HTML disabled.
st.markdown("""
<style>
 .block-container {max-width: 1440px; padding-top: 1.6rem; padding-bottom: 3rem;}
[data-testid="stMetric"] {background: var(--secondary-background-color, #142238);
 border: 1px solid rgba(128,145,170,.28); border-radius: 14px; padding: 16px 17px;}
[data-testid="stMetricValue"] {font-size: clamp(1.15rem, 2.2vw, 1.85rem); font-weight: 650;}
[data-testid="stMetricLabel"] {font-size: .88rem;}
[data-testid="stSidebar"] {border-right: 1px solid rgba(128,145,170,.22);}
.sentinel-eyebrow {font-size: .72rem; font-weight: 700; letter-spacing: .16em; color: #38bdf8; margin-bottom: .35rem;}
.sentinel-title {font-size: clamp(2rem,4vw,3rem); font-weight: 760; letter-spacing: -.045em; line-height: 1.1; margin: 0 0 .55rem;}
.sentinel-sub {font-size: 1rem; opacity: .85; margin-bottom: .25rem;}
.sentinel-flow {display:grid; grid-template-columns:repeat(auto-fit,minmax(110px,1fr)); gap:8px; margin:.2rem 0 1rem;}
.sentinel-stage {border:1px solid rgba(128,145,170,.25); border-radius:10px; padding:10px; font-size:.8rem; background:var(--secondary-background-color,#142238);}
.sentinel-stage strong {display:block; font-size:.82rem; margin-bottom:4px;}
.sentinel-stage small {font-size:.72rem; opacity:.9;}
</style>
""", unsafe_allow_html=True)


def local_cases():
    cases = pd.read_parquet(DATA / "cases.parquet")
    # Demo excludes repetition 5, used for the frozen held-out evaluation.
    eligible = cases.loc[(cases["dataset"] == "RE1-OB") & (
        (cases["case"] == DEV_CASE) | (cases["repetition"] == 4)
    )].sort_values(["repetition", "case"])
    records = []
    for row in eligible.to_dict("records"):
        if (DATA / row["case"] / "metrics.parquet").is_file():
            records.append(row)
    return records


def get_workflow():
    # Per-session resource: avoids shared mutable agent state and repeated loading.
    if "sentinel_workflow" not in st.session_state:
        from src.workflow import SentinelWorkflow
        st.session_state["sentinel_workflow"] = SentinelWorkflow()
    return st.session_state["sentinel_workflow"]


def telemetry_chart(df, metric, inject_time):
    chart_df = df.loc[:, ["time", metric]].copy()
    chart_df["seconds"] = chart_df["time"] - inject_time
    chart_df = chart_df.loc[chart_df["seconds"].between(-300, 299)].copy()
    chart_df["value"] = pd.to_numeric(chart_df[metric], errors="coerce")
    chart_df["value"] = chart_df["value"].replace([np.inf, -np.inf], np.nan)
    chart_df = chart_df.sort_values("seconds")
    chart_df["phase"] = np.where(chart_df["seconds"] < 0, "Before injection", "After injection")
    chart_df = chart_df[["seconds", "value", "phase"]]
    if not chart_df["value"].notna().any():
        st.warning("No finite raw measurements for this metric in the displayed window.")
        return
    line = alt.Chart(chart_df).mark_line(strokeWidth=2).encode(
        x=alt.X("seconds:Q", title="Seconds relative to fault injection"),
        y=alt.Y("value:Q", title="Raw metric value", scale=alt.Scale(zero=False)),
        color=alt.Color("phase:N", title="Window", scale=alt.Scale(
            domain=["Before injection", "After injection"],
            range=["#4F8EF7", "#F59E0B"])),
        tooltip=[alt.Tooltip("seconds:Q", title="Relative seconds"),
                 alt.Tooltip("value:Q", title="Value", format=".5g"),
                 alt.Tooltip("phase:N", title="Window")],
    )
    rule = alt.Chart(pd.DataFrame({"seconds": [0]})).mark_rule(
        color="#EF6461", strokeDash=[6, 4], strokeWidth=2
    ).encode(x="seconds:Q")
    st.altair_chart((line + rule).properties(height=330), use_container_width=True)
    st.caption("Raw telemetry: last 300 seconds before injection and first 300 seconds after. "
               "The dashed line marks the known injection time. The RCA engine uses its full normal baseline; "
               "missing measurements are not imputed in this chart.")


def benchmark_panel():
    st.subheader("Frozen statistical ranker · RCAEval RE1-OB")
    st.caption("Recorded experiment results from commit f5d6886; these are not LLM or end-to-end agent accuracy.")
    cols = st.columns(4)
    cols[0].metric("Held-out Top-1", "84%", "21 / 25", delta_color="off")
    cols[1].metric("Held-out Top-3", "92%", "23 / 25", delta_color="off")
    cols[2].metric("Held-out MRR", "0.8893")
    cols[3].metric("Successful runs", "25 / 25")
    comparison = pd.DataFrame({
        "Experiment": ["V1 validation", "V2 validation", "V2 held-out test"],
        "Top-1": ["68%", "76%", "84%"],
        "Top-3": ["80%", "92%", "92%"],
        "MRR": [0.758, 0.858, 0.8893],
        "Processing failures": [3, 0, 0],
    })
    st.dataframe(comparison, hide_index=True, use_container_width=True)
    fault = pd.DataFrame({"Fault": ["CPU", "Network delay", "Disk", "Packet loss", "Memory"],
                          "Top-1": [100, 100, 80, 40, 100], "Top-3": [100, 100, 100, 60, 100]})
    long = fault.melt(id_vars="Fault", var_name="Measure", value_name="Accuracy (%)")
    bars = alt.Chart(long).mark_bar(cornerRadiusEnd=3).encode(
        x=alt.X("Accuracy (%):Q", scale=alt.Scale(domain=[0, 100])),
        y=alt.Y("Fault:N", sort=fault["Fault"].tolist(), title=None),
        yOffset="Measure:N", color=alt.Color("Measure:N", scale=alt.Scale(
            domain=["Top-1", "Top-3"], range=["#4F8EF7", "#14B8A6"])),
        tooltip=["Fault:N", "Measure:N", "Accuracy (%):Q"],
    ).properties(height=260)
    st.altair_chart(bars, use_container_width=True)
    st.info("Five incidents per fault type. Packet loss was the weakest category (40% Top-1). "
            "Testing used known injection times and unseen repetitions of existing service/fault combinations, not unseen systems.")
    st.divider()
    st.subheader("Runbook retrieval · project-authored evaluation")
    r = st.columns(4)
    r[0].metric("Hit@1", "100%")
    r[1].metric("Hit@3", "100%")
    r[2].metric("MRR", "1.0000")
    r[3].metric("Precision@3", "93.33%")
    st.caption("15 authored queries, 5 runbooks, 30 chunks. Relevance is measured at the document-category level, "
               "not section relevance or answer factuality.")
    with st.expander("Download original evaluation reports (if available locally)"):
        for filename in ("validation_results_v1.csv", "validation_results.csv", "test_results.csv",
                         "test_by_fault.csv", "retrieval_results.csv", "retrieval_by_document.csv"):
            path = REPORTS / filename
            if path.is_file():
                st.download_button(filename, path.read_bytes(), file_name=filename, mime="text/csv", key=f"bench_{filename}")
        st.caption("The figures above are the recorded results from the completed project experiments, not recalculated on this page.")


st.sidebar.title("🛡️ Sentinel AI")
st.sidebar.caption("Incident investigation workspace")
st.sidebar.divider()
try:
    records = local_cases()
except (OSError, KeyError, ValueError):
    records = []

selected = None
run_clicked = False
if records:
    ids = list(range(len(records)))
    selected_index = st.sidebar.selectbox(
        "1 · Select a benchmark incident", ids,
        format_func=lambda i: ("Development example" if records[i]["case"] == DEV_CASE
                               else f"Validation incident {i if records[0]['case'] == DEV_CASE else i + 1:02d}"),
    )
    selected = records[selected_index]
    st.sidebar.caption("Only locally downloaded development/validation cases. Fault labels are hidden during investigation.")
    consent = st.sidebar.checkbox("Allow sending the evidence summary to Groq", value=False,
                                  help="The hosted model receives ranked metrics, summary data and retrieved runbook text, not the full raw telemetry or benchmark answer labels.")
    run_clicked = st.sidebar.button("2 · Investigate incident", type="primary", use_container_width=True, disabled=not consent)
else:
    st.sidebar.warning("No local benchmark incidents found. Run the existing data download script first.")
st.sidebar.divider()
st.sidebar.markdown("**Investigation pipeline**")
st.sidebar.caption("Telemetry → Statistical RCA + Isolation Forest → Runbook retrieval → LLM → Citation checks → Human review")
st.sidebar.info("Read-only demo. No production actions are executed.")

st.markdown("""
<div class="sentinel-eyebrow">SENTINEL / INCIDENT INTELLIGENCE</div>
<div class="sentinel-title">Investigation workspace</div>
<div class="sentinel-sub">Evidence-grounded microservice incident investigation</div>
""", unsafe_allow_html=True)
st.caption("RCAEval / Online Boutique · Benchmark replay · Known injection time · Human review required")

if run_clicked and selected is not None:
    st.session_state.pop("sentinel_result", None)
    try:
        with st.spinner("Analyzing telemetry, retrieving runbooks and validating the AI report…"):
            df = pd.read_parquet(DATA / selected["case"] / "metrics.parquet")
            inject_time = int(selected["inject_time"])
            workflow_result = get_workflow().run(df, inject_time)
            st.session_state["sentinel_result"] = {
                "case": selected["case"], "telemetry": df,
                "inject_time": inject_time, "workflow": workflow_result,
            }
    except Exception as exc:
        # Avoid displaying raw hosted API errors that may include sensitive request details.
        st.error(f"Investigation could not finish ({type(exc).__name__}). Check the API key, internet connection, rate limits and local index, then retry.")

saved = st.session_state.get("sentinel_result")
current = saved if saved and selected and saved["case"] == selected["case"] else None
if current:
    workflow = current["workflow"]
    result = workflow["result"]
    evidence = result["evidence"]
    summary = evidence["E2"]["data"]
    rankings = pd.DataFrame(evidence["E1"]["data"])
    validation = result["citation_validation"]
    if workflow["status"] == "READY_FOR_HUMAN_REVIEW":
        st.success("Investigation complete · Ready for human review (not an approved or confirmed diagnosis)")
    else:
        st.warning("Manual investigation required · AI-generated analysis was withheld. Measured evidence remains available.")
    m = st.columns(4)
    m[0].metric("Leading suspect", str(summary["suspected_service"]))
    m[1].metric("System anomaly rate", f"{summary['system_anomaly_percentage']:.1f}%")
    m[2].metric("Service Z-score", f"{summary['service_score']:.2f}")
    analysis_label = {"LLM_ACCEPTED": "Accepted", "LLM_CORRECTED": "Corrected",
                      "LLM_WITHHELD": "Withheld"}.get(validation.get("analysis_status"), "Unknown")
    m[3].metric("AI analysis status", analysis_label)
    st.caption(f"Report citation-ID check: {validation['status']}. This is separate from AI analysis acceptance and does not verify claim accuracy.")
    # All stage text below is fixed or selected from known labels, never from the LLM.
    route_label = "Manual review" if analysis_label == "Withheld" else "Review required"
    stages = [("01 · Telemetry", "Loaded"), ("02 · ML ranking", "Complete"),
              ("03 · Runbook RAG", "Retrieved"), ("04 · AI analysis", analysis_label),
              ("05 · Human review", route_label)]
    flow = "".join(f'<div class="sentinel-stage"><strong>{name}</strong><small>{status}</small></div>'
                   for name, status in stages)
    st.markdown(f'<div class="sentinel-flow">{flow}</div>', unsafe_allow_html=True)
    st.caption("Service score is a statistical ranking score. System anomaly rate is the fraction of flagged observations. Neither is a root-cause probability.")
else:
    st.info("Start with the development example in the sidebar. Allow the hosted evidence request and click Investigate incident. Benchmark results are available without calling the agent.")
    c1, c2, c3 = st.columns(3)
    c1.metric("Local demo incidents", len(records))
    c2.metric("Knowledge base", "5 runbooks")
    c3.metric("Execution mode", "Read-only")

overview, telemetry, analysis, sources, benchmark = st.tabs([
    "Overview", "Telemetry", "AI report", "Sources & tools", "Benchmark results"
])

with overview:
    if current:
        st.subheader("Ranked root-cause candidates")
        st.caption("Largest mean absolute metric Z-score per service · leading suspect is not a confirmed cause")
        chart = alt.Chart(rankings).mark_bar(cornerRadiusEnd=4).encode(
            x=alt.X("service_score:Q", title="Service score (mean absolute Z)", scale=alt.Scale(zero=True)),
            y=alt.Y("service:N", sort=alt.SortField(field="rank", order="ascending"), title=None),
            color=alt.condition(alt.datum.rank == 1, alt.value("#F59E0B"), alt.value("#4F8EF7")),
            tooltip=["rank:Q", "service:N", "top_metric:N", alt.Tooltip("service_score:Q", format=".4f")],
        ).properties(height=230)
        st.altair_chart(chart, use_container_width=True)
        st.dataframe(rankings[["rank", "service", "top_metric", "service_score", "peak_zscore", "anomaly_percentage"]],
                     hide_index=True, use_container_width=True,
                     column_config={"rank": "Rank", "service": "Service", "top_metric": "Supporting metric",
                                    "service_score": st.column_config.NumberColumn("Score", format="%.4f"),
                                    "peak_zscore": st.column_config.NumberColumn("Peak Z", format="%.4f"),
                                    "anomaly_percentage": st.column_config.NumberColumn("Metric anomaly (%)", format="%.2f")})
        st.caption("Only the top five candidates are shown. Metric anomaly percentage counts observations with absolute Z > 3.")
        st.subheader("Additional evidence")
        constant = summary.get("constant_metric_evidence", [])
        if constant:
            st.dataframe(pd.DataFrame(constant), hide_index=True, use_container_width=True)
        else:
            st.caption("No changed constant-baseline metrics recorded in the structured evidence.")
        with st.expander("Reveal benchmark answer (for demonstration only)"):
            st.write("Injected-fault service:", selected["root_cause_service"])
            st.write("Injected fault type:", selected["fault"])
            st.caption("These labels were not passed to the investigation workflow. Do not use demo feedback to tune the frozen ranker.")
    else:
        st.caption("Rankings and measured evidence will appear here after investigation.")

with telemetry:
    if current:
        st.subheader("Raw telemetry around the injection")
        df = current["telemetry"]
        metrics = [name for name in df.columns if name != "time"]
        default = summary["supporting_metric"]
        if metrics:
            metric = st.selectbox("Metric to inspect", metrics, index=metrics.index(default) if default in metrics else 0,
                                  key=f"metric_{current['case']}")
            telemetry_chart(df, metric, current["inject_time"])
        st.caption(f"Isolation Forest decision threshold: {summary['isolation_forest_threshold']:.4f}. "
                   "No feature-level attribution is provided by this model.")
    else:
        st.caption("Run an investigation to explore the raw telemetry.")

with analysis:
    if current:
        st.subheader("Investigation report")
        st.caption(f"Analysis status: {validation['analysis_status']} · Human review required: {workflow['review_required']}")
        if validation.get("analysis_status") == "LLM_WITHHELD":
            st.warning("No AI-generated analysis is included in this report. Use the measured evidence and retrieved runbooks for manual investigation.")
        st.warning("Valid citation IDs do not establish factual grounding or causality. Review all AI hypotheses and recommendations before acting.")
        st.download_button("Download Markdown report", result["report"], file_name="sentinel_incident_report.md", mime="text/markdown")
        st.markdown(result["report"], unsafe_allow_html=False)
    else:
        st.caption("The validated or withheld AI analysis will appear here after investigation.")

with sources:
    if current:
        st.subheader("Retrieved knowledge")
        source_df = pd.DataFrame(result["sources"])
        st.dataframe(source_df[["source_id", "title", "section", "similarity_score", "source"]],
                     hide_index=True, use_container_width=True,
                     column_config={"similarity_score": st.column_config.NumberColumn("Cosine similarity", format="%.4f")})
        st.caption("Cosine similarity is not a probability. Source IDs are local to this report.")
        st.subheader("Tool execution history")
        for step, tool in enumerate(result["tool_history"], 1):
            with st.expander(f"{step} · {tool['tool']}", expanded=True):
                st.json(tool["arguments"])
        st.subheader("Citation validation")
        if validation.get("analysis_status") == "LLM_WITHHELD":
            st.caption("The report passed ID checks because the fallback contains valid references. Any analysis_citations listed below refer to that fallback, not accepted LLM analysis.")
        with st.expander("Raw validation metadata", expanded=False):
            st.json(validation)
        payload = {"evidence": evidence, "sources": result["sources"],
                   "tool_history": result["tool_history"], "citation_validation": validation,
                   "workflow_status": workflow["status"], "review_required": workflow["review_required"]}
        st.download_button("Download evidence JSON", json.dumps(payload, indent=2, allow_nan=False),
                           file_name="sentinel_incident_evidence.json", mime="application/json")
    else:
        st.caption("Retrieved sources, citation checks and tool calls will appear here.")

with benchmark:
    benchmark_panel()
