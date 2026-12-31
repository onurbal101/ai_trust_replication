"""Render the replication handbook from the public checkout with Python 3.11+."""

import argparse
import csv
import json
import math
from pathlib import Path
import re
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
BOOK = "docs/handbook.md"
PROJECT = "onurbal101/ai_trust_replication"
REPO = f"https://github.com/{PROJECT}"
WIKI = REPO + "/wiki"
TABLES = "output/reference/tables/"
MARKER = "<!-- Generated from docs/handbook.md -->"
DOCUMENTS = {
    "readme.md",
    "materials/codebook.md",
    "verification/exploratory.md",
    "verification/stability.md",
    "license-data.md",
    "PRIVACY.md",
    "SECURITY.md",
    "SUPPORT.md",
    "CHANGELOG.md",
    "CONTRIBUTING.md",
}


def rows(name):
    with (ROOT / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def table(headers, records):
    def line(cells):
        return "| " + " | ".join(str(v).replace("|", r"\|") for v in cells) + " |"

    return "\n".join([line(headers), line(["---"] * len(headers)), *map(line, records)])


def source_link(path, label):
    return f"[{label}]({REPO}/blob/main/{path})"


def data_blocks():
    """Only public materials, field metadata and aggregate tables supply page text."""
    stimuli = rows("materials/stimuli.csv")
    yield (
        "stimuli",
        "\n\n".join(
            f"### {r['question']}\n\n`{r['topic']}`\n\n"
            f"**Informative**\n\n{r['informative']}\n\n**Vague**\n\n{r['vague']}"
            for r in stimuli
        ),
    )
    dictionary = rows("input/dictionary.csv")
    sections = []
    for name in dict.fromkeys(r["file"] for r in dictionary):
        fields = [
            (f"`{r['column']}`", r["description"], r["coding"], r["blank_count"])
            for r in dictionary
            if r["file"] == name
        ]
        sections.append(
            f"### {name}\n\n" + table(["Field", "Meaning", "Coding", "Blanks"], fields)
        )
    yield "dictionary", "\n\n".join(sections)
    yield (
        "reliability",
        table(
            ["Measure", "N", "Mean", "SD", "Alpha N", "Alpha"],
            [
                (
                    f"`{r['measure']}`",
                    r["n"],
                    f"{float(r['mean']):.2f}",
                    f"{float(r['sd']):.2f}",
                    r["alpha_n"],
                    f"{float(r['alpha']):.2f}",
                )
                for r in rows(TABLES + "r_scales.csv")
            ],
        ),
    )

    counts = rows(TABLES + "r_followup_counts.csv")
    summary = rows(TABLES + "r_summary.csv")
    observed, example = [], []
    for r in summary:
        label = {"accurate": "Informative", "vague": "Vague"}[r["condition"]]
        observed.append(
            [
                label,
                f"{int(r['trials']):,}",
                f"{float(r['trust']):.2f}",
                *(
                    f"{float(r[k + '_rate']):.1%}"
                    for k in ("choice", "attempted", "written")
                ),
            ]
        )
        group = [
            x
            for x in counts
            if x["sample"] == "capped" and x["condition"] == r["condition"]
        ]
        (ask,) = [x for x in group if x["followup_category"] == "ask"]
        total = sum(int(x["messages"]) for x in group)
        if total != int(r["capped_attempts"]) or ask["trials"] != r["trials"]:
            raise ValueError("Ask denominators do not match the reference sample")
        example.append(
            [
                label,
                f"{ask['trials_with_code']} / {int(r['trials']):,} ({float(ask['trial_pct']):.1f}%)",
                f"{ask['messages']} / {total} ({float(ask['message_pct']):.1f}%)",
            ]
        )
    yield (
        "observed",
        table(
            ["Answer", "Trials", "Mean trust", "Yes", "Submitted", "Completed"],
            observed,
        ),
    )
    yield (
        "ask",
        table(
            ["Answer", "Trials with Ask / all trials", "Ask messages / all messages"],
            example,
        ),
    )

    terms = rows(TABLES + "r_terms.csv")
    diagnostics = rows(TABLES + "r_diagnostics.csv")
    effects = []
    for model in ("trust", "choice", "attempted", "written"):
        (term,) = [
            r for r in terms if r["model"] == model and r["term"] == "informative"
        ]
        (sample,) = [r for r in diagnostics if r["model"] == model]
        values = [float(term[k]) for k in ("estimate", "lower", "upper")]
        if model != "trust":
            values = list(map(math.exp, values))
        point, low, high = values
        effects.append(
            [
                f"`{model}`",
                sample["people"],
                sample["trials"],
                "Rating points" if model == "trust" else "Odds ratio",
                f"{point:.2f}",
                f"{low:.2f}–{high:.2f}",
            ]
        )
    yield (
        "adjusted",
        table(["Model", "People", "Trials", "Unit", "Estimate", "95% CI"], effects),
    )

    index = rows("output/reference/table_index.csv")
    sections = []
    for section in dict.fromkeys(r["section"] for r in index):
        files = []
        for r in index:
            if r["section"] != section:
                continue
            name = r["file"]
            link = (
                name if section == "derived data" else source_link(TABLES + name, name)
            )
            files.append([link, r["rows"], r["purpose"]])
        sections.append(
            f"### {section.capitalize()}\n\n"
            + table(["Table", "Rows", "Contents"], files)
        )
    yield "tables", "\n\n".join(sections)
    yield (
        "figures",
        "\n".join(
            "- "
            + source_link(
                path.relative_to(ROOT).as_posix(), path.stem.replace("_", " ")
            )
            for path in sorted((ROOT / "output/figures").glob("*.svg"))
        ),
    )


def section(name, heading, intro=False):
    if name not in DOCUMENTS:
        raise ValueError(f"Unapproved handbook source: {name}")
    text = (ROOT / name).read_text(encoding="utf-8")
    if not heading:
        return text.split("\n", 1)[1].strip()
    (match,) = re.finditer(r"^(#+) " + re.escape(heading) + "$", text, re.M)
    depth = 6 if intro else len(match[1])
    return re.split(
        r"^#{1," + str(depth) + "} ", text[match.end() :], maxsplit=1, flags=re.M
    )[0].strip()


def links(text, name, pages):
    """Resolve repository-relative inline links before moving a section to the Wiki."""

    def replace(match):
        prefix, url = match.groups()
        if url.startswith(("https://", "mailto:")):
            return match[0]
        if url.startswith("#") and name == BOOK:
            target = pages[url[1:]]
            return f"{prefix}{WIKI}/{target})"
        file, _, anchor = url.partition("#")
        path = ((ROOT / name).parent / file).resolve() if file else ROOT / name
        rel = quote(path.relative_to(ROOT).as_posix())
        if not path.exists():
            raise ValueError(f"Broken source link in {name}: {url}")
        if prefix.startswith("!"):
            dest = f"https://raw.githubusercontent.com/{PROJECT}/main/{rel}"
        else:
            kind = "tree" if path.is_dir() else "blob"
            dest = f"{REPO}/{kind}/main/{rel}"
        return prefix + dest + ("#" + anchor if anchor else "") + ")"

    return re.sub(r"(!?\[[^\]\n]*\]\()([^\s)]+)\)", replace, text)


def render():
    version = json.loads((ROOT / ".zenodo.json").read_text())["version"]
    release = f"{REPO}/releases/tag/v{version}"
    blocks = dict(data_blocks())
    block_sources = {
        "stimuli": ["materials/stimuli.csv"],
        "dictionary": ["input/dictionary.csv"],
        "observed": [TABLES + "r_summary.csv"],
        "ask": [TABLES + "r_followup_counts.csv"],
        "adjusted": [TABLES + "r_terms.csv", TABLES + "r_diagnostics.csv"],
        "reliability": [TABLES + "r_scales.csv"],
        "tables": ["output/reference/table_index.csv"],
        "figures": [],
    }

    book = (ROOT / BOOK).read_text().replace("{{release}}", release)
    parts = re.split(r"^(#{1,2}) (.+)$", book, flags=re.M)
    chapters, pages, labels, sidebar = {}, {}, {}, []
    for level, title, body in zip(parts[1::3], parts[2::3], parts[3::3], strict=True):
        if level == "#":
            sidebar.append(f"\n**{title}**\n")
            continue
        slug = title.replace(" ", "-")
        if not re.fullmatch("[A-Za-z0-9-]+", slug) or slug.lower() in pages:
            raise ValueError(f"Invalid or duplicate chapter title: {title}")
        pages[slug.lower()] = slug
        labels[slug] = title
        sidebar.append(f"- [{title}]({WIKI}/{slug})")
        chapters[slug] = body.strip()

    output = {}
    titles = list(chapters)
    if titles[0] != "Home":
        raise ValueError("First chapter must be Home")
    for index, (slug, body) in enumerate(chapters.items()):
        sources = [BOOK]

        def expand(match):
            key = match[1]
            if key in blocks:
                sources.extend(block_sources[key])
                return blocks[key]
            spec, _, option = key.partition("|")
            name, _, title = spec.partition("#")
            sources.append(name)
            excerpt = section(name, title, option == "intro")
            if not excerpt or option not in ("", "intro"):
                raise ValueError(f"Invalid section: {key}")
            return links(excerpt, name, pages)

        body = re.sub(r"\{\{([^{}\n]+)\}\}", expand, links(body, BOOK, pages))
        if "{{" in body or "}}" in body:
            raise ValueError(f"Unresolved directive in {slug}")
        nav = []
        for i, arrow in ((index - 1, "← "), (index + 1, "Next → ")):
            if 0 <= i < len(titles):
                other = titles[i]
                nav.append(f"[{arrow}{labels[other]}]({WIKI}/{other})")
        refs = " · ".join(source_link(s, Path(s).name) for s in dict.fromkeys(sources))
        output[slug] = f"{body}\n\n---\n\n{' · '.join(nav)}\n\nSources · {refs}"
    output["_Sidebar"] = "\n".join(sidebar).strip()
    output["_Footer"] = (
        f"[Home]({WIKI}) · [Package v{version}]({release}) · "
        f"[Suggest a correction]({REPO}/issues/new/choose) · "
        f"[Private reporting]({REPO}/security/policy)\n\n"
        f"Maintainers update this handbook through the [source repository]({REPO}/blob/main/CONTRIBUTING.md#update-the-wiki)."
    )
    return {f"{slug}.md": f"{MARKER}\n\n{body}\n" for slug, body in output.items()}


def write_pages(directory, pages):
    if directory.resolve() == ROOT:
        raise ValueError("Use a separate Wiki checkout or preview folder")
    directory.mkdir(parents=True, exist_ok=True)
    for path in directory.glob("*.md"):
        if path.is_symlink():
            raise ValueError(f"Unexpected Wiki link: {path.name}")
        if path.name not in pages and path.read_text().startswith(MARKER):
            path.unlink()
    for name, text in pages.items():
        (directory / name).write_text(text, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "destination", type=Path, help="Wiki checkout or preview folder"
    )
    args = parser.parse_args()
    pages = render()
    write_pages(args.destination, pages)
    print(f"Built {len(pages) - 2} chapters, sidebar and footer.")
