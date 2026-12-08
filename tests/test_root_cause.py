
import unittest

import numpy as np
import pandas as pd

from src.root_cause import investigate_incident


class TestRootCause(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        rng = np.random.default_rng(42)

        normal_count = 360
        incident_count = 300
        total = normal_count + incident_count

        cls.df = pd.DataFrame({
            "time": np.arange(total),

            "adservice_cpu": np.concatenate([
                rng.normal(10, 1, normal_count),
                rng.normal(90, 1, incident_count)
            ]),

            "cartservice_cpu": rng.normal(
                20, 2, total
            ),

            "emailservice_mem": rng.normal(
                30, 2, total
            ),

            "frontend_error": np.concatenate([
                np.zeros(normal_count),
                np.full(incident_count, 2.0)
            ])
        })

        cls.rankings, cls.summary = investigate_incident(
            cls.df,
            normal_count
        )

    def test_correct_leading_service(self):

        self.assertEqual(
            self.summary["suspected_service"],
            "adservice"
        )

    def test_correct_supporting_metric(self):

        self.assertEqual(
            self.summary["supporting_metric"],
            "adservice_cpu"
        )

    def test_ranking_order(self):

        scores = self.rankings[
            "service_score"
        ].to_numpy()

        self.assertTrue(
            np.all(scores[:-1] >= scores[1:])
        )

    def test_anomaly_percentage_range(self):

        percentage = self.summary[
            "system_anomaly_percentage"
        ]

        self.assertGreaterEqual(percentage, 0)
        self.assertLessEqual(percentage, 100)

    def test_constant_metric_evidence(self):

        evidence = self.summary[
            "constant_metric_evidence"
        ]

        metrics = [
            item["metric"] for item in evidence
        ]

        self.assertIn("frontend_error", metrics)

    def test_finite_service_scores(self):

        self.assertTrue(
            np.isfinite(
                self.rankings["service_score"]
            ).all()
        )


if __name__ == "__main__":
    unittest.main()
