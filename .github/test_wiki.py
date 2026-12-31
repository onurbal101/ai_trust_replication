"""Check the complete handbook before any Wiki write."""

from pathlib import Path
import re
import tempfile
import unittest
from urllib.parse import unquote

import wiki


class HandbookTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = wiki.render()

    def test_navigation_and_links(self):
        sidebar = self.pages["_Sidebar.md"]
        for name, content in self.pages.items():
            if not name.startswith("_"):
                self.assertIn(f"({wiki.WIKI}/{name[:-3]})", sidebar)
            self.assertTrue(content.startswith(wiki.MARKER))
            self.assertEqual(content.count("~~~") % 2, 0, name)
            for url in re.findall(r"\]\(([^)]+)\)", content):
                self.assertTrue(url.startswith(("https://", "mailto:")), (name, url))
                if url.startswith(wiki.WIKI + "/"):
                    self.assertIn(url.split("/")[-1] + ".md", self.pages, name)
                if "/main/" in url:
                    path = unquote(url.split("/main/", 1)[1].split("#")[0])
                    self.assertTrue((wiki.ROOT / path).exists(), (name, path))

    def test_sections(self):
        self.assertIn("Rscript --vanilla trust.r", self.pages["Run-R.md"])
        self.assertNotIn("python trust.py", self.pages["Run-R.md"])
        self.assertIn("python trust.py", self.pages["Run-Python.md"])
        self.assertIn("python3 verification/verify.py", self.pages["Quick-start.md"])
        with self.assertRaises(ValueError):
            wiki.section("readme.md", "Missing heading")
        with self.assertRaises(ValueError):
            wiki.section("input/participants.csv", "")

    def test_reference_data(self):
        for row in wiki.rows("input/dictionary.csv"):
            self.assertIn(f"`{row['column']}`", self.pages["Data-dictionary.md"])
        for row in wiki.rows("materials/stimuli.csv"):
            self.assertIn(row["question"], self.pages["Questions-and-answers.md"])
        for number in ("15.8%", "63.0%", "23.8%", "40.5%"):
            self.assertIn(number, self.pages["Worked-example.md"])
        self.assertIn("1.12–1.34", self.pages["Main-findings.md"])

    def test_repeat_and_retire(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "Other.md").write_text("Independent page")
            (folder / "Old.md").write_text(wiki.MARKER + "\nold chapter")
            for _ in range(2):
                wiki.write_pages(folder, wiki.render())
                self.assertEqual((folder / "Other.md").read_text(), "Independent page")
                self.assertFalse((folder / "Old.md").exists())
                for name, expected in self.pages.items():
                    self.assertEqual((folder / name).read_text(), expected)
