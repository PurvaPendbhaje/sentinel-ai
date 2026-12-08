
import unittest

import numpy as np
import pandas as pd

from src.preprocessing import clean_telemetry


class TestPreprocessing(unittest.TestCase):

    def test_missing_value_imputation(self):

        reference = pd.DataFrame({
            "cpu": [10, 12, np.nan, 14]
        })

        target = pd.DataFrame({
            "cpu": [90, np.nan]
        })

        ref, tgt, diagnostics = clean_telemetry(
            reference, target
        )

        self.assertEqual(ref["cpu"].iloc[2], 12)
        self.assertEqual(tgt["cpu"].iloc[1], 12)

        self.assertEqual(
            diagnostics["reference_imputed"], 1
        )

        self.assertEqual(
            diagnostics["target_imputed"], 1
        )

    def test_drop_missing_reference_metric(self):

        reference = pd.DataFrame({
            "cpu": [10, 20],
            "error": [np.nan, np.nan]
        })

        target = pd.DataFrame({
            "cpu": [90, 100],
            "error": [5, 8]
        })

        ref, tgt, diagnostics = clean_telemetry(
            reference, target
        )

        self.assertNotIn("error", ref.columns)
        self.assertNotIn("error", tgt.columns)

        self.assertIn(
            "error", diagnostics["dropped_metrics"]
        )

    def test_infinite_values(self):

        reference = pd.DataFrame({
            "cpu": [10, 20, np.inf]
        })

        target = pd.DataFrame({
            "cpu": [-np.inf, 100]
        })

        ref, tgt, _ = clean_telemetry(
            reference, target
        )

        self.assertTrue(
            np.isfinite(ref.to_numpy()).all()
        )

        self.assertTrue(
            np.isfinite(tgt.to_numpy()).all()
        )

        self.assertEqual(tgt["cpu"].iloc[0], 15)

    def test_no_data_leakage(self):

        reference = pd.DataFrame({
            "cpu": [10, 20, 30]
        })

        target = pd.DataFrame({
            "cpu": [10000, np.nan]
        })

        ref, tgt, _ = clean_telemetry(
            reference, target
        )

        self.assertEqual(tgt["cpu"].iloc[1], 20)

    def test_clean_data_preserved(self):

        reference = pd.DataFrame({
            "cpu": [10.0, 20.0, 30.0]
        })

        target = pd.DataFrame({
            "cpu": [80.0, 90.0]
        })

        ref, tgt, _ = clean_telemetry(
            reference, target
        )

        np.testing.assert_array_equal(
            ref.to_numpy(), reference.to_numpy()
        )

        np.testing.assert_array_equal(
            tgt.to_numpy(), target.to_numpy()
        )


if __name__ == "__main__":
    unittest.main()
