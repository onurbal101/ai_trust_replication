from base64 import b64encode
from html import escape
from pathlib import Path

import tomllib

import mistune
import nbformat
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import PythonLexer, SLexer

from inputs import read_json, require

HERE = Path(__file__).resolve().parent
VERSION = tomllib.loads((HERE.parents[1] / "environment/pyproject.toml").read_text())[
    "project"
]["version"]
PACKAGE_DOI = escape(read_json(HERE.parents[1] / ".zenodo.json")["doi"])
FORMATTER = HtmlFormatter(nowrap=True, style="friendly")


def code(source, language, label):
    lexer = SLexer() if language == "r" else PythonLexer()
    return (
        f'<pre class="source" data-label="{escape(label)}">'
        + highlight(source.rstrip(), lexer, FORMATTER)
        + "</pre>"
    )


def table_html(node):
    for element in [node, *node.find_all(True)]:
        element.attrs = {
            key: value
            for key, value in element.attrs.items()
            if key in ("rowspan", "colspan")
        }
    return str(node)


def from_r(path):
    raw = BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")
    blocks = []
    for node in raw.select(
        ".main-container h2,.main-container h3:not(.subtitle),.main-container p,.main-container pre,.main-container table"
    ):
        if node.name == "pre":
            if "sourceCode" in node.get("class", []):
                blocks.append(code(node.get_text(), "r", "R"))
            else:
                blocks.append(
                    '<pre class="result">'
                    + escape(node.get_text().replace("## ", ""))
                    + "</pre>"
                )
        elif node.name == "table":
            blocks.append(table_html(node))
        elif node.img:
            blocks.append("<figure>" + str(node.img) + "</figure>")
        else:
            if node.parent.name == "blockquote":
                node["class"] = "summary"
            blocks.append(str(node))
    require(len(blocks) > 10, "R Markdown returned incomplete HTML")
    return blocks


def from_notebook(path):
    markdown = mistune.create_markdown(escape=True)
    blocks = []
    notebook = nbformat.read(path, as_version=4)
    for cell in notebook.cells:
        if cell.cell_type == "markdown":
            fragment = BeautifulSoup(markdown(cell.source), "html.parser")
            for node in fragment.find_all(recursive=False):
                if node.name != "h1" and "BEHAVIORAL STUDY" not in node.get_text():
                    blocks.append(str(node))
            continue
        require(
            cell.execution_count is not None,
            "An unexecuted cell remains in the notebook",
        )
        blocks.append(
            code(cell.source, "python", f"Python   /   Cell {cell.execution_count:02d}")
        )
        for result in cell.outputs:
            data = result.get("data", {})
            if "image/svg+xml" in data:
                alt = escape(result.metadata["image/svg+xml"]["alt"])
                vector = b64encode(data["image/svg+xml"].encode("utf-8")).decode(
                    "ascii"
                )
                blocks.append(
                    f'<figure><img alt="{alt}" src="data:image/svg+xml;base64,{vector}"></figure>'
                )
            elif "text/html" in data:
                blocks.append(
                    table_html(BeautifulSoup(data["text/html"], "html.parser").table)
                )
            elif "text/markdown" in data:
                fragment = BeautifulSoup(markdown(data["text/markdown"]), "html.parser")
                for node in fragment.find_all(recursive=False):
                    if node.name == "blockquote":
                        node = node.p
                        node["class"] = "summary"
                    blocks.append(str(node))
            elif result.output_type == "stream" and result.name == "stdout":
                blocks.append('<pre class="result">' + escape(result.text) + "</pre>")
            else:
                raise ValueError(
                    "Unexpected notebook output. Inspect warnings and errors."
                )
    return blocks


def introduction(record, edition):
    rows = {r["condition"]: r for r in record["summary"]}
    informative, vague = rows["accurate"], rows["vague"]
    gap = next(
        row
        for row in record["terms"]
        if row["model"] == "trust" and row["term"] == "informative"
    )

    def metric(label, value, note):
        return f'<div class="metric"><span>{label}</span><b>{value}</b><small>{note}</small></div>'

    cards = [
        metric(
            "Trust rating",
            f"{informative['trust']:.2f} vs {vague['trust']:.2f}",
            "Mean score out of five",
        ),
        metric(
            "Chose to continue",
            f"{informative['choice_rate']:.1%} vs {vague['choice_rate']:.1%}",
            "Share of trials with a Yes choice",
        ),
        metric(
            "Wrote a follow-up",
            f"{informative['attempted_rate']:.1%} vs {vague['attempted_rate']:.1%}",
            "At least one submitted message",
        ),
    ]
    return [
        f'<div class="tag">Behavioral study &nbsp; / &nbsp; {edition} edition &nbsp; / &nbsp; v{VERSION} &nbsp; / &nbsp; Package DOI {PACKAGE_DOI}</div>',
        "<h1>Trust and follow-up after AI answers</h1>",
        "<p>Each pair shows informative answers first and vague answers second. The separate exploratory report covers all 77 tests and the numerical stability checks.</p>",
        '<div class="metrics">' + "".join(cards) + "</div>",
        f'<p class="summary">The adjusted trust difference was <b>{gap["estimate"]:.2f} points</b> on the five-point scale. The 95% confidence interval was {gap["lower"]:.2f} to {gap["upper"]:.2f}.</p>',
        '<nav><a href="#analysis">Analysis and results</a><a href="#models">Model code</a></nav>',
    ]


def appendix(language):
    files = (
        ["models.py", "categories.py", "paired.py", "charts.py"]
        if language == "python"
        else ["trust.r", "source/r/occurrence.r"]
    )
    blocks = [
        '<h2 class="appendix" id="models">Appendix · Model code</h2>',
        "<p>These functions define the fitted models and follow-up comparisons. The source package also contains input validation, score calculation and export functions.</p>",
    ]
    for file in files:
        text = (HERE / file if language == "python" else Path(file)).read_text(
            encoding="utf-8"
        )
        if file == "trust.r":
            text = (
                text[text.index("model_plan <-") : text.index("occurrence_data <-")]
                + text[
                    text.index("occurrence_data <-") : text.index("prepare_analysis <-")
                ]
            )
        elif file == "categories.py":
            text = text[text.index("def fit_categories") :]
        elif file == "paired.py":
            text = text[text.index("def category_counts") :]
        blocks.append(code(text, language, file))
    return blocks


def render(language, raw, results, reports):
    edition = {"r": "R", "python": "Python"}[language]
    blocks = introduction(read_json(results / f"{language}.json"), edition)
    content = from_r(raw) if language == "r" else from_notebook(raw)
    blocks.append('<h2 id="analysis">Analysis and results</h2>')
    blocks.extend(content)
    blocks.extend(appendix(language))
    css = (HERE / "report.css").read_text() + FORMATTER.get_style_defs(".source")
    html = f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Trust and follow-up · {edition}</title><style>{css}</style></head><body><main>{"".join(blocks)}</main></body></html>'
    target = reports / f"trust_{language}.html"
    target.write_text(html, encoding="utf-8")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        page.route("https://**/*", lambda route: route.abort())
        page.goto(target.resolve().as_uri())
        page.emulate_media(media="print")
        page.evaluate("document.fonts.ready")
        require(
            page.locator("img").count() >= 4
            and page.evaluate("Array.from(document.images).every(x=>x.naturalWidth>0)"),
            "Missing or broken chart",
        )
        pages = page.evaluate((HERE / "paginate.js").read_text(), edition.upper())
        page.pdf(
            path=target.with_suffix(".pdf"),
            prefer_css_page_size=True,
            print_background=True,
        )
        browser.close()
    print(f"{edition} report saved with {pages} pages.")
