
import unittest

import pandas as pd

from unittest.mock import patch
from src.workflow import SentinelWorkflow


class TestWorkflow(unittest.TestCase):

    def setUp(self):

        self.df = pd.DataFrame({
            "time": [1, 2, 3],
            "adservice_cpu": [10, 20, 90]
        })

        self.inject_time = 3

    def check_routing(self, analysis_status, expected_status):

        with patch("src.workflow.SentinelAgent") as mock_agent:

            mock_agent.return_value.investigate.return_value = {
                "citation_validation": {
                    "status": "PASSED",
                    "analysis_status": analysis_status
                }
            }

            workflow = SentinelWorkflow()

            result = workflow.run(
                self.df,
                self.inject_time
            )

            self.assertEqual(
                result["status"],
                expected_status
            )

            self.assertTrue(result["review_required"])

            mock_agent.return_value.investigate.assert_called_once()

    def test_accepted_analysis(self):

        self.check_routing(
            "LLM_ACCEPTED",
            "READY_FOR_HUMAN_REVIEW"
        )

    def test_corrected_analysis(self):

        self.check_routing(
            "LLM_CORRECTED",
            "READY_FOR_HUMAN_REVIEW"
        )

    def test_withheld_analysis(self):

        self.check_routing(
            "LLM_WITHHELD",
            "MANUAL_INVESTIGATION_REQUIRED"
        )


if __name__ == "__main__":
    unittest.main()
