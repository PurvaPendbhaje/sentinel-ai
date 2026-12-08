
from pathlib import Path

import pandas as pd
from huggingface_hub import hf_hub_download

# Define project and data directories
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"

DATA_DIR.mkdir(exist_ok=True)

# Dataset repository
REPO_ID = "phamquiluan/RCAEval"

# Download the incident metadata
print("Downloading RCAEval dataset index...")

index_path = hf_hub_download(
    repo_id=REPO_ID,
    filename="cases.parquet",
    repo_type="dataset",
    local_dir=DATA_DIR
)

# Load the dataset index
cases = pd.read_parquet(index_path)

# Select Online Boutique incidents
ob_cases = cases[cases["dataset"] == "RE1-OB"]

# Inspect the dataset
print("\nTotal benchmark cases:", len(cases))
print("Online Boutique cases:", len(ob_cases))

print("\nDataset shape:", cases.shape)

print("\nColumn names:")
print(cases.columns.tolist())

print("\nFirst five incidents:")
print(ob_cases.head().to_string(index=False))

print("\nDataset index downloaded successfully!")

# Select the first development incident
case = ob_cases[ob_cases["repetition"] == 1].iloc[0]

case_name = case["case"]

# Download telemetry data
print("\nDownloading incident telemetry...")

metrics_path = hf_hub_download(
    repo_id=REPO_ID,
    filename=f"{case_name}/metrics.parquet",
    repo_type="dataset",
    local_dir=DATA_DIR
)

# Load telemetry into a DataFrame
df = pd.read_parquet(metrics_path)

# Get the fault injection timestamp
inject_time = int(case["inject_time"])

# Separate normal and post-injection observations
normal = df[df["time"] < inject_time]
faulty = df[df["time"] >= inject_time]

# Inspect the telemetry
print("\nTelemetry shape:", df.shape)

print("\nFirst five observations:")
print(df.iloc[:5, :6])

print("\nMetric columns:")
print(df.columns.tolist())

print("\nInjection timestamp:", inject_time)
print("Normal observations:", len(normal))
print("Post-injection observations:", len(faulty))

print("\nTotal missing values:", df.isna().sum().sum())

print("\nTelemetry downloaded successfully!")
