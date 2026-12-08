import numpy as np
import pandas as pd


def clean_telemetry(reference, target):

    # Work on copies to preserve original data
    reference = reference.copy().astype(float)
    target = target.copy().astype(float)

    # Convert infinite values into missing values
    reference = reference.replace(
        [np.inf, -np.inf], np.nan
    )

    target = target.replace(
        [np.inf, -np.inf], np.nan
    )

    # Identify completely missing reference metrics
    dropped_columns = reference.columns[
        reference.isna().all()
    ].tolist()

    # Remove unusable metrics from both datasets
    reference = reference.drop(columns=dropped_columns)
    target = target.drop(columns=dropped_columns)

    if reference.empty:
        raise ValueError("No usable reference telemetry")

    # Record missing values before imputation
    reference_missing = reference.isna().sum()
    target_missing = target.isna().sum()

    # Learn imputation values only from reference data
    medians = reference.median()

    # Fill missing values
    reference = reference.fillna(medians)
    target = target.fillna(medians)

    # Record preprocessing details
    diagnostics = {
        "dropped_metrics": dropped_columns,
        "reference_imputed": int(reference_missing.sum()),
        "target_imputed": int(target_missing.sum()),
        "reference_affected_metrics": (
            reference_missing[reference_missing > 0].to_dict()
        ),
        "target_affected_metrics": (
            target_missing[target_missing > 0].to_dict()
        )
    }

    return reference, target, diagnostics
