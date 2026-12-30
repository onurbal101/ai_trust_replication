"""Exercise release checks against missing, altered and cross-linked estimates."""

import csv
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from check_refit import check_refit
from exploratory import TABLES, REFERENCE
from publication import generate


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        for path in TABLES.glob("exploratory_*.csv"):
            shutil.copyfile(path, self.folder / path.name)
        shutil.copyfile(
            REFERENCE / "exploratory.json", self.folder / "exploratory.json"
        )

    def revise(self, table, field, replacement):
        path = self.folder / f"exploratory_{table}.csv"
        with path.open() as stream:
            rows = list(csv.DictReader(stream))
        rows[0][field] = (
            str(replacement).upper()
            if isinstance(replacement, bool)
            else str(replacement)
        )
        with path.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        path = self.folder / "exploratory.json"
        payload = json.loads(path.read_text())
        payload[table][0][field] = replacement
        path.write_text(json.dumps(payload))

    def test_all_scenarios(self):
        self.assertEqual(check_refit(self.folder), {})
        audit = generate(self.folder)["agreement.json"]
        self.assertEqual(audit["reference"], "tight_21")
        self.assertEqual(audit["manuscript_matches"], 6)
        self.assertEqual(len(audit["scenarios"]), 3)
        for results in audit["scenarios"].values():
            self.assertEqual(results["tests"], 77)
            self.assertEqual(results["q_changes_vs_reference"], 0)

    def test_reject_invalid_curvature(self):
        self.revise("attempts", "min_hessian_eigenvalue", -1)
        with self.assertRaisesRegex(ValueError, "Inspect"):
            generate(self.folder)

    def test_reject_wrong_reference(self):
        self.revise("interactions", "b", 0.2)
        with self.assertRaisesRegex(ValueError, "Primary"):
            generate(self.folder)

    def test_reject_bad_adjustment(self):
        self.revise("models", "q", 0.1)
        self.revise("interactions", "p_FDR", 0.1)
        with self.assertRaisesRegex(ValueError, "BH"):
            generate(self.folder)

    def test_reject_failed_attempt(self):
        self.revise("attempts", "accepted", False)
        with self.assertRaisesRegex(ValueError, "sequence"):
            generate(self.folder)

    def test_reject_incomplete_run(self):
        (self.folder / "exploratory_reduced.csv").unlink()
        with self.assertRaises(FileNotFoundError):
            generate(self.folder)


if __name__ == "__main__":
    unittest.main()
