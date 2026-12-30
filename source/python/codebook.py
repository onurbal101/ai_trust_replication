"""Publish the study codebook or the separate exploratory comparison from Markdown."""

import argparse
import re
import tempfile
import tomllib
from html import escape
from pathlib import Path

import mistune
from playwright.sync_api import sync_playwright

from full_report import report_text
from inputs import publish, read_json, require, run_stamp

ROOT = Path(__file__).resolve().parents[2]
VERSION = tomllib.loads((ROOT / "environment/pyproject.toml").read_text())["project"][
    "version"
]
PACKAGE_DOI = escape(read_json(ROOT / ".zenodo.json")["doi"])
DOCUMENTS = {
    "codebook": ("materials/codebook.md", "materials", "Data codebook"),
    "exploratory": (
        "verification/exploratory.md",
        "reports",
        f"Exploratory models · v{VERSION}",
    ),
}


def html_document(source, title):
    preface, *sections = re.split(r"(?=^## )", source, flags=re.MULTILINE)
    require(sections, "Add a level-two heading for each report page.")
    sections[0] = preface + sections[0]
    markdown = mistune.create_markdown(plugins=["table"])
    sheets = []
    for number, section in enumerate(sections, start=1):
        sheets.append(
            f'<section class="{"models" if number > 5 and title.startswith("Exploratory models") else "standard"}"><header>AI TRUST &nbsp; / &nbsp; REPLICATION <span>{escape(title.upper())}</span></header>'
            f"<article>{markdown(section)}</article>"
            f"<footer>Package DOI {PACKAGE_DOI} <span>{number:02d} &nbsp; / &nbsp; {len(sections):02d}</span></footer></section>"
        )
    style = Path(__file__).with_suffix(".css").read_text(encoding="utf-8")
    if title.startswith("Exploratory"):
        style += "section.standard table{font-size:9.6pt} section.standard td,section.standard th{padding:1.5mm 1.9mm} section.models td,section.models th{padding:1.25mm .85mm;font-size:8.7pt} article table{font-variant-numeric:tabular-nums}"
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>AI trust · {escape(title)}</title><style>{style}</style></head><body>{"".join(sheets)}</body></html>'


def render(name):
    source, folder, title = DOCUMENTS[name]
    target = ROOT / folder
    target.mkdir(parents=True, exist_ok=True)
    text = (ROOT / source).read_text(encoding="utf-8")
    if name == "exploratory":
        calculated = report_text(ROOT / "output/reference/tables")
        require(
            text == calculated,
            "Update verification/exploratory.md from full_report.report_text before rendering.",
        )
    html = html_document(text, title)
    with tempfile.TemporaryDirectory(dir=target) as stage, sync_playwright() as tool:
        page_file = Path(stage) / f"{name}.html"
        page_file.write_text(html, encoding="utf-8")
        browser = tool.chromium.launch()
        page = browser.new_page()
        page.emulate_media(media="print")
        page.set_content(html)
        overflow = page.evaluate("""() => Array.from(document.querySelectorAll('article'))
          .map(box => Math.max(box.scrollHeight-box.clientHeight, box.scrollWidth-box.clientWidth))""")
        require(max(overflow) < 2, f"{title} overflow in pixels per page: {overflow}")
        pdf = page_file.with_suffix(".pdf")
        page.pdf(path=pdf, print_background=True, prefer_css_page_size=True)
        browser.close()
        for path in publish([page_file, pdf], target, run_stamp()):
            print(path.relative_to(ROOT))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", choices=DOCUMENTS, nargs="?", default="codebook")
    render(parser.parse_args().name)
