
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

# Project directories
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
REPORTS_DIR = PROJECT_ROOT / "reports"

REPORTS_DIR.mkdir(exist_ok=True)

# Select our development incident
case_name = "re1ob_adservice_cpu_1"

# Load telemetry
df = pd.read_parquet(
    DATA_DIR / case_name / "metrics.parquet"
)

# Load the incident timestamp
cases = pd.read_parquet(DATA_DIR / "cases.parquet")

inject_time = int(
    cases.loc[
        cases["case"] == case_name, "inject_time"
    ].iloc[0]
)

# Sort observations chronologically
df = df.sort_values("time").reset_index(drop=True)

# Convert timestamps into relative minutes
df["relative_minutes"] = (
    df["time"] - inject_time
) / 60

# Basic data quality checks
print("Dataset shape:", df.shape)
print("Missing values:", df.isna().sum().sum())
print("Duplicate timestamps:", df["time"].duplicated().sum())

print("\nSampling interval distribution:")
print(df["time"].diff().value_counts().head())

# Select CPU metrics
cpu_columns = [
    col for col in df.columns
    if col.endswith("_cpu")
]

print("\nCPU metrics:", len(cpu_columns))
print(cpu_columns)

# Create individual plots for every CPU metric
fig, axes = plt.subplots(
    nrows=len(cpu_columns),
    ncols=1,
    figsize=(12, 3 * len(cpu_columns)),
    sharex=True
)

for ax, col in zip(axes, cpu_columns):

    ax.plot(
        df["relative_minutes"],
        df[col],
        label=col
    )

    ax.axvline(
        x=0,
        color="red",
        linestyle="--",
        label="Fault injection"
    )

    ax.set_title(col)
    ax.set_ylabel("CPU metric")
    ax.legend()
    ax.grid(alpha=0.3)

axes[-1].set_xlabel("Minutes relative to fault injection")

plt.tight_layout()

# Save visualization
plt.savefig(
    REPORTS_DIR / "cpu_telemetry.png",
    dpi=150,
    bbox_inches="tight"
)

print("\nCPU visualization saved successfully!")

plt.show()
