
import unittest

from src.report_guard import validate_citations


class TestReportGuard(unittest.TestCase):

    def setUp(self):

        self.evidence = {
            "E1": {},
            "E2": {}
        }

        self.sources = [
            {"source_id": "S1"},
            {"source_id": "S2"}
        ]

    def test_valid_citations(self):

        result = validate_citations(
            "Measured evidence [E1]. Guidance [S1].",
            self.evidence,
            self.sources
        )

        self.assertEqual(result["status"], "PASSED")

    def test_invalid_citation(self):

        with self.assertRaises(ValueError):

            validate_citations(
                "Evidence [E1]. Guidance [S99].",
                self.evidence,
                self.sources
            )

    def test_missing_telemetry_citation(self):

        with self.assertRaises(ValueError):

            validate_citations(
                "Guidance [S1].",
                self.evidence,
                self.sources
            )

    def test_missing_runbook_citation(self):

        with self.assertRaises(ValueError):

            validate_citations(
                "Measured evidence [E1].",
                self.evidence,
                self.sources
            )

    def test_analysis_without_telemetry(self):

        result = validate_citations(
            "Recommended investigation [S1].",
            self.evidence,
            self.sources,
            require_telemetry=False
        )

        self.assertEqual(result["status"], "PASSED")

    def test_empty_report(self):

        with self.assertRaises(ValueError):

            validate_citations(
                "",
                self.evidence,
                self.sources
            )


if __name__ == "__main__":
    unittest.main()

