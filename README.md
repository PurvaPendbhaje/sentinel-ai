# Sentinel AI

**Evidence-grounded, agentic incident investigation for microservices.**

Sentinel AI combines statistical root-cause ranking, unsupervised anomaly detection, semantic runbook retrieval and a tool-calling LLM in a read-only investigation workflow. It replays incidents from the RCAEval Online Boutique benchmark and produces a ranked list of suspected services, measured telemetry evidence, investigation hypotheses and recommendations for human review.

This is a working research and portfolio MVP, not a production monitoring or automatic remediation system.

## Results at a glance

| Evaluation | Result | Scope |
|---|---:|---|
| Root-cause Top-1 | **84% (21/25)** | Held-out repetition 5 |
| Root-cause Top-3 | **92% (23/25)** | Held-out repetition 5 |
| Mean reciprocal rank (MRR) | **0.8893** | Held-out repetition 5 |
| Runbook retrieval Hit@1 / Hit@3 | **100% / 100%** | 15 project-authored queries |
| Retrieval Precision@3 | **93.33%** | Document-category relevance, 42/45 chunks |
| Agent workflow completion | **25/25** | Repetition 4 validation |
| AI analysis accepted after citation checks | **88% (22/25)** | Repetition 4 validation |
| Automated tests | **20/20 passed** | Local unit and synthetic regression tests |

These are separate evaluations. The held-out RCA scores measure the statistical ranker, not the LLM or full agent. Citation-ID validity does not establish factual correctness.

## Architecture

```mermaid
flowchart TD
    A[RCAEval telemetry and known injection time] --> B[Reference-only preprocessing]
    B --> C[Z-score metric and service ranking]
    B --> D[Isolation Forest system anomaly detection]
    C --> E[Structured incident evidence]
    D --> E
    E --> F[Sentinel tool-calling agent]
    F --> G[Runbook retrieval tool]
    K[5 runbooks / 30 section chunks] --> L[MiniLM embeddings / NumPy vector index]
    L --> G
    G --> H[Groq-hosted LLM analysis]
    E --> H
    H --> I[Deterministic evidence table and citation-ID guard]
    I -->|Invalid analysis| J[One correction attempt]
    J --> I2[Revalidate]
    I -->|Valid analysis| M[Human review required]
    I2 -->|Valid| M
    I2 -->|Still invalid| N[Withhold analysis / manual investigation]
    M --> O[Streamlit investigation dashboard]
    N --> O
```

LangGraph orchestrates the outer investigation and conditional review routing. The agent uses two controlled, read-only tools: `get_incident_evidence` and `retrieve_runbooks`. No tool performs production changes.

### Implementation

- **Telemetry preprocessing:** replace infinite values, remove metrics with no usable reference values, and impute missing values using reference-window medians only.
- **Root-cause ranking:** calculate metric-level mean absolute Z-scores over the first 300 post-injection observations relative to a normal baseline; rank services by their highest metric score. Changed constant-baseline metrics are retained as separate evidence rather than assigned artificial Z-scores.
- **Anomaly detection:** train Isolation Forest on the first 80% of normal telemetry and calibrate its threshold on the remaining 20%, using the 95th percentile of calibration anomaly scores. System anomaly rate is not service attribution or a probability of root cause.
- **Retrieval:** five project-authored troubleshooting runbooks, split into 30 sections, encoded into normalized 384-dimensional embeddings using `sentence-transformers/all-MiniLM-L6-v2`. Exact cosine similarity is computed using a NumPy vector index.
- **Agent:** sequential native tool calling with a configurable Groq model (default `openai/gpt-oss-120b`). Numeric evidence is formatted deterministically; generated analysis must cite supplied runbook IDs. One correction attempt is allowed before withholding invalid analysis.
- **Dashboard:** incident selection, service rankings, interactive raw telemetry, investigation report, source and tool history, citation status, exports and benchmark results. Explicit consent is requested before sending evidence summaries to the hosted LLM.

## Evaluation

### Statistical RCA — RCAEval RE1-OB

The experiments use metric telemetry from Online Boutique with known injection timestamps. Repetition 4 is validation; repetition 5 is held-out testing. The ranker was frozen before the held-out evaluation. Each evaluation contains 25 incidents spanning five services and five fault categories. Test repetitions are unseen, but service/fault combinations and the benchmark system are not novel.

| Experiment | Top-1 | Top-3 | MRR | Processing failures |
|---|---:|---:|---:|---:|
| Initial validation | 68% | 80% | 0.7580 | 3/25 |
| Validation after preprocessing | 76% | 92% | 0.8580 | 0/25 |
| Frozen held-out ranker | 84% | 92% | 0.8893 | 0/25 |

All-case metrics include failed runs. Held-out fault-wise Top-1/Top-3: CPU 100%/100%, network delay 100%/100%, disk 80%/100%, packet loss 40%/60%, memory 100%/100% (five incidents each).

### Retrieval

The 15-query project-authored benchmark covers CPU saturation, memory pressure, disk I/O bottlenecks, network delay and packet loss. Hit@1 and Hit@3 were 100%, MRR was 1.0, and Precision@3 was 93.33%. This small evaluation uses document-category relevance, not independent external labels, section-level relevance or answer correctness.

### Agent workflow — 25 validation incidents

| Metric | Observed result |
|---|---:|
| Workflow completion | 25/25 (100%) |
| Both required tools executed | 25/25 (100%) |
| Final report citation-ID check, including fallbacks | 25/25 (100%) |
| First-attempt analysis acceptance | 19/25 (76%) |
| Accepted after correction | 3/25 (12%) |
| Analysis withheld | 3/25 (12%) |
| Human review required | 25/25 (100%) |
| Underlying ranker Top-1 | 19/25 (76%) |
| Mean investigation latency | 39.74 seconds |
| Maximum investigation latency | 226.98 seconds |

Six responses required citation correction; three recovered and three were withheld. The five-case pilot overlaps the full evaluation and is not pooled with it. The workflow correctly caught an invented citation ID in one case. All six incorrect Top-1 rankings had AI analysis accepted, demonstrating why citation checks are not a substitute for diagnosis validation.

Evaluation CSVs are available in `reports/` (including the held-out ranker, retrieval and full agent evaluation reports).

## Getting started (Windows / PowerShell)

The project was developed locally with Python 3.11.9. A clean installation on another platform and cloud deployment have not yet been verified.

From the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
Copy-Item .env.example .env
```

Edit `.env` locally and replace the placeholder `GROQ_API_KEY` with your own key. Never commit it. `GROQ_MODEL` can be configured in the same file. Hosted inference requires network access and may be subject to API quotas.

Prepare the demo data and vector index:

```powershell
python src/download_data.py
python -m src.vector_store
```

The initial downloader prepares the development example and metadata from [RCAEval on Hugging Face](https://huggingface.co/datasets/phamquiluan/RCAEval). The dashboard expects:

```text
data/
  cases.parquet
  re1ob_adservice_cpu_1/metrics.parquet
  vector_store/knowledge_index.npz
```

Additional downloaded RE1-OB repetition-4 incidents are available in the selector when their `data/<case>/metrics.parquet` files exist. Repetition 5 is excluded from the interactive demo. Raw data and the generated vector index are intentionally not committed; a fresh clone must prepare them first. Consult the benchmark source for dataset terms and additional cases.

Launch:

```powershell
python -m streamlit run app_v2.py
```

Open `http://localhost:8501`, select a demo incident, review the hosted inference consent and click **Investigate incident**.

### Testing and evaluation

```powershell
python -m unittest discover -s tests -v
python -m src.evaluate_retrieval
python -m src.workflow
```

The unit tests do not require hosted LLM calls. The workflow command does. With the corresponding benchmark cases available locally, the following commands run the evaluation scripts (agent evaluations use hosted API calls and may take substantial time):

```powershell
python -c "from src.evaluate import evaluate; evaluate(5)"
python -m src.evaluate_agent_full
```

Evaluation outputs may overwrite their corresponding local CSV files; preserve the original results when comparing runs. Hosted model output and latency may vary.

## Repository layout

```text
sentinel-ai/
├── app_v2.py             # Streamlit dashboard
├── .streamlit/           # Dashboard theme
├── .env.example          # Public configuration template
├── requirements.txt      # Verified direct dependency versions
├── knowledge_base/       # Five project-authored runbooks
├── reports/              # Selected evaluation CSVs
├── src/                  # ML, retrieval, LLM tools and workflow
│   ├── preprocessing.py
│   ├── root_cause.py
│   ├── isolation_forest.py
│   ├── vector_store.py
│   ├── retriever.py
│   ├── rag_pipeline.py
│   ├── agent.py
│   ├── report_guard.py
│   └── workflow.py
└── tests/                # 20 automated tests
```

## Limitations and future work

- Known incident injection times are supplied by the benchmark; online incident discovery is not evaluated.
- Metric deviation is evidence of abnormality, not proof of causality. Downstream symptoms can dominate service ranking, particularly under network faults.
- No distributed tracing, dependency-graph causal inference, production integration or automated remediation is implemented.
- Citation validation checks recognized source IDs and required citation presence, not claim-level factuality or completeness. Human review is mandatory.
- The knowledge base is small and project-authored. Broader runbook coverage, independent retrieval/grounding evaluation, structured outputs and latency profiling are future improvements.
- Local verification does not guarantee clean cross-platform installation or cloud readiness.

## Acknowledgements

Built using the [RCAEval benchmark](https://github.com/phamquiluan/RCAEval), Python, pandas, scikit-learn, Sentence Transformers, Groq, LangGraph, Streamlit and Altair. The benchmark and pretrained models retain their respective upstream terms.
