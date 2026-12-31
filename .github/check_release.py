"""Check a release checkout against the first public study snapshot."""

import json
import os
from pathlib import Path
import re
import subprocess
import tomllib

import yaml

ROOT = Path(__file__).resolve().parents[1]
BASELINE = "bc3b81fecfd591d5fddae648588b761cffc26f6c"  # v1.3.2 file tree
REPOSITORY = "https://github.com/onurbal101/ai_trust_replication"
ARCHIVE_DOCS = {"SECURITY.md", "SUPPORT.md", "PRIVACY.md", "CHANGELOG.md"}
COMMUNITY = {"CONTRIBUTING.md", "CODE_OF_CONDUCT.md"}
ADMIN = {
    ".github/CODEOWNERS",
    ".github/PULL_REQUEST_TEMPLATE.md",
    ".github/check_release.py",
    ".github/dependabot.yml",
    ".github/workflows/verify.yml",
    ".github/wiki.py",
    ".github/test_wiki.py",
    "docs/handbook.md",
    *{
        f".github/ISSUE_TEMPLATE/{key}.yml"
        for key in ("config", "bug_report", "replication", "data_correction")
    },
}
SENSITIVE = re.compile(
    rb"/(?:Users|home)/[^/\s]+/|[A-Za-z]:\\Users\\|"
    rb"-----BEGIN [A-Z ]*PRIVATE KEY-----|\b(?:gh[pousr]_|github_pat_|sk-proj-)[\w-]{20,}|"
    rb"\b[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}\b|"
    rb"[\w.+-]{1,64}@[\w.-]+\.[a-z]{2,}",
    re.I,
)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def check_inventory():
    original = set(git("ls-tree", "-r", "--name-only", BASELINE).decode().splitlines())
    tracked = set(git("ls-files", "-z").decode().split("\0")) - {""}
    archive = original | ARCHIVE_DOCS
    check(
        tracked == archive | COMMUNITY | ADMIN,
        "Unexpected or missing tracked files. Review git status locally.",
    )
    manifest = json.loads((ROOT / "verification/manifest.json").read_text())
    check(
        set(manifest) == archive - {"verification/manifest.json"},
        "Archive inventory differs from approved files.",
    )
    for entry in sorted(tracked):
        path = ROOT / entry
        check(
            path.is_file() and path.resolve() == path,
            "Unexpected symbolic link or missing file.",
        )
        data = path.read_bytes()
        for allowed in (b"contact@onurbal.com", b"security@onurbal.com"):
            data = data.replace(allowed, b"")
        check(
            not SENSITIVE.search(data),
            f"Inspect {entry} privately for identifiers or credentials.",
        )
    protected = [
        "input",
        "output",
        "settings.json",
        "materials/stimuli.csv",
        "verification/*.json",
    ]
    changes = git(
        "diff",
        "--name-only",
        BASELINE,
        "--",
        *protected,
        ":(exclude)verification/manifest.json",
    )
    check(
        not changes,
        "The study data or saved results differ from the approved public baseline.",
    )


def check_metadata():
    citation = yaml.safe_load((ROOT / "CITATION.cff").read_text())
    deposit = json.loads((ROOT / ".zenodo.json").read_text())
    project = tomllib.loads((ROOT / "environment/pyproject.toml").read_text())[
        "project"
    ]
    version = project["version"]
    tag = os.environ.get("GITHUB_REF", "")
    if tag.startswith("refs/tags/"):
        check(tag == f"refs/tags/v{version}", "Git tag differs from package version.")
    for field in ("title", "version", "doi", "keywords"):
        check(citation[field] == deposit[field], f"Inconsistent metadata for {field}.")
    check(deposit["version"] == version, "Update the package version.")
    check(
        citation["date-released"] == deposit["publication_date"],
        "Release dates differ.",
    )
    check(citation["repository-code"] == REPOSITORY, "Unexpected repository URL.")
    check(
        any(
            item["identifier"] == REPOSITORY for item in deposit["related_identifiers"]
        ),
        "Repository link missing.",
    )
    check(
        set(citation["license"]) == {"MIT", "CC-BY-4.0"}
        and deposit["license"] == "cc-by-4.0",
        "Review licences.",
    )
    for author, creator in zip(citation["authors"], deposit["creators"], strict=True):
        name = f"{author['family-names']}, {author['given-names']}"
        check(name == creator["name"], "Author list differs.")
        check(
            author["orcid"] == "https://orcid.org/" + creator["orcid"], "ORCID differs."
        )
        check(
            author.get("affiliation") == creator.get("affiliation"),
            "Affiliation differs.",
        )
    for name in ("readme.md", "trust.rmd", "trust.ipynb", "license-data.md"):
        text = (ROOT / name).read_text()
        check(
            version in text and deposit["doi"] in text,
            f"Update the citation in {name}.",
        )
    check(
        f"Version {version}" in (ROOT / "materials/codebook.md").read_text(),
        "Codebook version differs.",
    )
    check(len(citation["authors"]) == 3, "Review the creator list.")


if __name__ == "__main__":
    check_inventory()
    check_metadata()
    print(
        "Checked file inventory, privacy indicators, study baseline and citation metadata."
    )
