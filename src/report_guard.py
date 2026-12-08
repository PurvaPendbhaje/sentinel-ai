
import re
import json


def validate_citations(
    report, evidence, sources, require_telemetry=True
):

    allowed = set(evidence.keys())

    allowed.update(
        source["source_id"]
        for source in sources
    )

    citations = set(
        re.findall(r"\[([ES]\d+)\]", report)
    )

    invalid = citations - allowed

    if invalid:
        raise ValueError(
            f"Invalid citations: {sorted(invalid)}"
        )

    if require_telemetry and not citations.intersection(evidence.keys()):
        raise ValueError("Missing telemetry citations")

    if not any(c.startswith("S") for c in citations):
        raise ValueError("Missing runbook citations")

    return {
        "status": "PASSED",
        "valid_citations": sorted(citations)
    }


def build_grounded_report(report, evidence, sources):

    analysis_validation = validate_citations(
        report,
        evidence,
        sources,
        require_telemetry=False
    )

    candidates = evidence["E1"]["data"]
    summary = evidence["E2"]["data"]

    lines = [
        "# Sentinel AI — Incident Investigation",
        "",
        "## Measured Incident Summary",
        "",
        f"- Leading suspect: {summary['suspected_service']} [E2]",
        f"- Supporting metric: {summary['supporting_metric']} [E2]",
        f"- Service score: {summary['service_score']:.4f} [E2]",
        f"- System anomaly rate: {summary['system_anomaly_percentage']:.2f}% [E2]",
        f"- Isolation Forest threshold: {summary['isolation_forest_threshold']:.4f} [E2]",
        "",
        "## Ranked Root Cause Candidates [E1]",
        "",
        "| Rank | Service | Metric | Score | Peak Z | Anomaly % |",
        "|---:|---|---|---:|---:|---:|"
    ]

    for candidate in candidates:

        lines.append(
            f"| {candidate['rank']} "
            f"| {candidate['service']} "
            f"| {candidate['top_metric']} "
            f"| {candidate['service_score']:.4f} "
            f"| {candidate['peak_zscore']:.4f} "
            f"| {candidate['anomaly_percentage']:.2f}% |"
        )

    lines.extend([
        "",
        "## Additional Constant Metric Evidence [E2]",
        "",
        "```json",
        json.dumps(
            summary.get("constant_metric_evidence", []),
            indent=2,
            allow_nan=False
        ),
        "```",
        "",
        "Isolation Forest identifies system-level anomalies, "
        "not responsible services. Statistical rankings do "
        "not establish causality.",
        "",
        "## AI Investigation Analysis",
        "",
        report,
        "",
        "## Knowledge Sources",
        ""
    ])

    for source in sources:

        lines.append(
            f"- [{source['source_id']}] "
            f"{source['title']} — "
            f"{source['section']} "
            f"({source['source']})"
        )

    
    final_report = "\n".join(lines)

    validation = validate_citations(
        final_report, evidence, sources
    )

    validation["analysis_citations"] = (
        analysis_validation["valid_citations"]
    )

    return final_report, validation

