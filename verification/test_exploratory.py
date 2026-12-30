import csv
import tempfile
import unittest
from pathlib import Path

from exploratory import compare, REFERENCE


class ExploratoryChecks(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.folder = Path(directory.name)
        with (REFERENCE / "reconstructed_interactions.csv").open(
            encoding="utf-8", newline=""
        ) as source:
            self.rows = list(csv.DictReader(source))

    def run_check(self):
        with (self.folder / "exploratory_interactions.csv").open(
            "w", encoding="utf-8", newline=""
        ) as output:
            writer = csv.DictWriter(output, fieldnames=self.rows[0].keys())
            writer.writeheader()
            writer.writerows(self.rows)
        return compare(self.folder)[0]

    def test_matching_keys_ignore_order(self):
        self.rows.reverse()
        report = self.run_check()
        self.assertEqual(report["models"], 77)
        self.assertEqual(report["outside_tolerance"], 0)

    def test_incomplete(self):
        self.rows.pop()
        with self.assertRaisesRegex(ValueError, "77"):
            self.run_check()

    def test_duplicate(self):
        self.rows[-1] = self.rows[0]
        with self.assertRaisesRegex(ValueError, "Duplicate key"):
            self.run_check()

    def test_diagnostics_are_compared(self):
        self.rows[0]["log_lik"] = str(float(self.rows[0]["log_lik"]) - 0.01)
        result = self.run_check()
        self.assertEqual(result["outside_tolerance"], 1)
        self.assertEqual(result["adjusted_disagreements"], 0)

    def test_bad_fields(self):
        for field, value in (
            ("n", "2503"),
            ("p", "nan"),
            ("converged", "FALSE"),
            ("p_FDR", "0.1"),
            ("z", "1.5"),
            ("SE", "0"),
            ("random_corr", "1.1"),
        ):
            with self.subTest(field=field):
                original = self.rows[0][field]
                self.rows[0][field] = value
                with self.assertRaises(ValueError):
                    self.run_check()
                self.rows[0][field] = original


if __name__ == "__main__":
    unittest.main()
