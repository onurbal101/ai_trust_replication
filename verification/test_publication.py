"""Test the archived sensitivity workflow, including failed-fit handling."""

import csv
import shutil
import tempfile
import unittest
from pathlib import Path

from targeted import TABLES, generate, write_results


class PublicationChecks(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.folder = Path(self.temporary.name)
        for path in TABLES.glob("*_fits.csv"):
            shutil.copyfile(path, self.folder / path.name)

    def revise(self, update):
        path = self.folder / "stability_fits.csv"
        with path.open() as stream:
            rows = list(csv.DictReader(stream))
        update(rows)
        with path.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)

    def test_rounding_and_full_families(self):
        tables = generate(self.folder)
        records = tables["manuscript_values.csv"]
        self.assertEqual(sum(row["tests"] for row in records), 77)
        targeted = [row for row in records if row["targeted_21"] != ""]
        self.assertEqual(len(targeted), 2)
        for row in targeted:
            for method in ("targeted_21", "targeted_25"):
                self.assertEqual(f"{row[method]:.3f}", row["historical_minimum"])
        self.assertTrue(
            all(
                row["adjusted_changes"] == 0
                for row in tables["sensitivity_families.csv"]
            )
        )

    def test_excluded_start_retains_reference_test(self):
        results = generate(self.folder)
        omitted = [
            row for row in results["sensitivity_comparison.csv"] if not row["included"]
        ]
        self.assertEqual(len(omitted), 1)
        self.assertEqual((omitted[0]["p"], omitted[0]["q"]), ("", ""))
        record = next(r for r in results["sensitivity_families.csv"] if r["excluded"])
        self.assertEqual((record["tests"], record["replaced"]), (25, 3))

    def test_invalid_curvature(self):
        self.revise(lambda rows: rows[0].update(min_hessian_eigenvalue="-1"))
        with self.assertRaisesRegex(ValueError, "Unstable fit"):
            generate(self.folder)

    def test_partial_run(self):
        self.revise(lambda rows: rows.pop())
        with self.assertRaisesRegex(ValueError, "Missing or unexpected"):
            generate(self.folder)

    def test_prevent_overwrite(self):
        results = generate(self.folder)
        with self.assertRaises(FileExistsError):
            write_results(self.folder, results)


if __name__ == "__main__":
    unittest.main()
