# Contributing to the replication package

Start with the [release](https://github.com/onurbal101/ai_trust_replication/releases) you tested. For a discrepancy, [open a replication report](https://github.com/onurbal101/ai_trust_replication/issues/new/choose) with aggregate values and the exact command. For sensitive concerns, use [private reporting](SECURITY.md).

## Submit a change

1. Create a branch from main. Keep each change focused. Cite the relevant table, variable or model.
2. Use synthetic examples. Keep independent datasets, run folders, logs and credentials outside Git. Use the local settings described in the [README](readme.md#change-the-sample-or-use-a-new-dataset).
3. Add a regression test for a code fix. If you propose a different model or dependency version, explain its effect on the original results. Keep the reference inputs, outputs and locks intact for review.
4. Run the checks below. Report any differences, including differences that leave the statistical decision unchanged.
5. Submit a pull request. Follow the [code of conduct](CODE_OF_CONDUCT.md).

## Verify a checkout

Run these commands from the project root with uv installed.

~~~sh
uv sync --project environment --locked
uv run --project environment --frozen python -m unittest discover -s verification
uv run --project environment --frozen python source/python/compare.py
uv run --project environment --frozen python verification/verify.py
uv run --no-project --python 3.11 --with pyyaml==6.0.3 python .github/check_release.py
~~~

### Review archive changes

The integrity check flags any edit to a file in the research archive. After reviewing the diff, update only the SHA-256 entries for intentionally changed files in `verification/manifest.json`. Use `shasum -a 256 path/to/file` to calculate each digest. Never remove a check to make a discrepancy disappear. A change to the study data or reference results requires a separate review and a documented new baseline.

Keep GitHub workflows, forms and contributor policies outside the research manifest. The repository check uses the Git index. Stage the intended files before running it. The automated checks compare saved results. Use the [full procedure](readme.md#reproduce-the-analysis) to refit the models.

## Update the Wiki

Edit the [handbook source](docs/handbook.md) or the document that supplies the section. Direct edits to generated Wiki pages will be replaced. The public [Wiki](https://github.com/onurbal101/ai_trust_replication/wiki) follows the verified main branch. Download a tagged release for the original study files.

- A single `#` groups pages in the sidebar. Each `##` starts a page. Use `###` for sections within a page. Keep page names stable for readers who bookmark them.
- Link to another chapter with its lowercase heading anchor, for example `[Run R](#run-r)`. Link to files relative to `docs/`.
- Use `{{materials/codebook.md#Counting rule}}` to insert a named section. Append `|intro` before the closing braces to stop at the first subheading. Use `{{PRIVACY.md}}` for a whole document without its title. The renderer checks source headings and rewrites relative links.
- The [renderer](.github/wiki.py) reads the approved field dictionary, preset stimuli, index and aggregate tables. Keep participant rows, individual messages and local runs out of all pages. The handbook and its build files stay outside the research archive.

Preview with Python 3.11 or later from the repository root. Use a separate output directory.

~~~sh
python3 .github/wiki.py .git/wiki-preview
python3 -m unittest discover -s .github -p test_wiki.py -v
~~~

[Verify replication package](https://github.com/onurbal101/ai_trust_replication/actions/workflows/verify.yml) tests pull requests. On main, a successful check also updates the Wiki. To restore generated pages, run that workflow manually on main. The publisher skips unchanged content, removes obsolete generated chapters and preserves unrelated Wiki pages. It never force-pushes.
