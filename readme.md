# Trust and Information-Seeking in Human–AI Interaction: The Role of Information Quality

**Replication package · Version 1.3.3** · [Dataset DOI](https://doi.org/10.5281/zenodo.25768504)

[**Replication handbook**](https://github.com/onurbal101/ai_trust_replication/wiki) · [Manuscript values](output/reference/tables/manuscript_values.csv) · [Data codebook](materials/codebook.md) · [Exploratory replication](verification/exploratory.md) · [Python notebook](trust.ipynb) · [Result tables](output/reference/tables/) · [Vector figures](output/figures/)

On each of eight topics, participants rated the initial AI answer and then decided whether to continue. The study distinguishes trust in the first answer, the choice to continue, actual message submission and the type of message sent.

| Observed outcome | Informative | Vague |
| --- | ---: | ---: |
| Trials after screening | 1,256 | 1,256 |
| Mean trust rating out of 5 | 4.09 | 2.85 |
| Selected Yes | 29.7% | 52.9% |
| Submitted at least one follow-up | 22.5% | 47.9% |

The adjusted trust difference was 1.23 points (95% CI 1.12–1.34). These are ratings of individual answers. The study did not directly test whether participants could label an answer as vague.

## What changed in version 1.3.3

This release adds [privacy guidance](PRIVACY.md), [private reporting instructions](SECURITY.md), [research support](SUPPORT.md) and a [release history](CHANGELOG.md). The input files, fitted models, reference results and figures are identical to those in version 1.3.2.

[Download this version](https://github.com/onurbal101/ai_trust_replication/releases/tag/v1.3.3) or [view the repository](https://github.com/onurbal101/ai_trust_replication). GitHub runs integrity checks, numerical comparisons and regression tests. These checks use the saved estimates. See the sections below to fit the models again.

## What changed in version 1.3.2

This version adds creator identifiers, a [citation file](CITATION.cff), [Zenodo metadata](.zenodo.json) and [reuse terms](license-data.md). The study inputs, models, reference tables and figures are unchanged from version 1.3.1.

## What changed in version 1.3.1

Use [trust.py](trust.py) to run the Python analysis without a notebook server. Both Python entry points share the models and plotting functions. The participant columns now follow topic, scale and item order. We kept the field names and all observed values. The [table index](output/reference/table_index.csv) gives the row key, size and purpose of each result table. The [codebook](materials/codebook.md) explains how to join files and handle incomplete scores.

The release checks now validate the dictionary, blank counts, table keys, score exports and reliability estimates. Run `python3 verification/verify.py` to check the supplied files. The checks apply to the reference sample.

## Exploratory results retained from version 1.3.0

**The reference uses tighter settings for all 77 exploratory interactions.** We used 21-point adaptive quadrature for the 42 logistic mixed models and a tighter convergence rule for the 35 GEEs. The main trust and follow-up models retain their previous specifications.

| Minimum adjusted p | Submission | Occurrence | Composition |
| --- | ---: | ---: | ---: |
| Godspeed | .523 | .414 | .090 |
| UCLA and MAILS | .750 | .540 | .136 |

All six minima match the manuscript to three decimals. Eight raw p values were below .05. None remained below .05 after adjustment. Repeating the mixed models at 25 points and using simpler random effects in 14 models preserved all decisions. The [numerical checks](verification/stability.md) describe 12 boundary flags, 11 rejected attempts across both orders and the earlier targeted checks.

## Choose a download

- **Source ZIP** contains the analysis code, executed notebook, pseudonymous data, editable documentation, tables, SVG figures, checks and version locks. The GitHub repository also contains issue forms, contribution guidelines and automated checks. The source ZIP omits these files and the rendered reports.
- **Full archive** adds four PDF and HTML pairs. Open `reports/index.html` to choose a report. All files work offline after extraction.
- **Reports only** contains the same reading materials without participant records or a software installation. Open `index.html` in a browser. The PDFs also work as individual attachments.

## Start here

| Goal | Open |
| --- | --- |
| Examine the paper analysis | [R Markdown](trust.rmd) and [reference tables](output/reference/tables/) |
| Review all 77 exploratory refits | [Summary](verification/exploratory.md) and [model comparison](verification/exploratory_comparison.csv) |
| Run or adapt the models | [R script](trust.r), [R Markdown](trust.rmd), [Python script](trust.py) or [executed Python notebook](trust.ipynb) |
| Understand the data | [Editable codebook](materials/codebook.md), [column dictionary](input/dictionary.csv) and [preset stimuli](materials/stimuli.csv) |
| Find a model or an original analysis step | [Analysis map](verification/analysis_map.csv) |
| Check the numerical evidence | [R reference checks](output/reference/tables/r_reference_checks.csv) and [R–Python comparison](verification/comparison.json) |

**For category occurrence, cite the R GLMM results.** The paper uses logistic generalized linear mixed models (GLMMs) with 21-point adaptive Gauss–Hermite quadrature. The Python solver here uses a Laplace approximation. It does not implement that quadrature. Both editions include population-average generalized estimating equations (GEEs) for occurrence as a sensitivity analysis. Both use GEEs for message composition.

## Reproduce the analysis

Extract the whole archive. Run commands from the folder containing `trust.r`. Use a writable local folder that supports hard links. The examples use a POSIX shell. Readers can open the saved reports without installing software.

### 1. Check the supplied files

With Python 3.11 or later, the following check needs only the standard library. It verifies file hashes, rebuilds the trial table and checks saved reference results and recalculates all exploratory comparisons and adjustments. It fits no models.

~~~sh
python3 verification/verify.py
~~~

### 2. Set up R

**Apple silicon macOS.** The explicit lock describes the R environment used for the reference run. See [runtime versions](verification/runtime.json) for the software used to fit and render the results. With a shell configured for micromamba, run the following commands. The environment includes R 4.6.2 and Pandoc.

~~~sh
micromamba create -y -n ai-trust-r -f environment/r-macos-arm64.lock
micromamba activate ai-trust-r
~~~

**Other systems or an existing R installation.** Install R 4.6.2 and Pandoc. Use the portable R package lock below. Native builds can require a compiler and system libraries. Set the library path in each new shell. The portable restore is an alternative to the macOS environment.

~~~sh
Rscript --vanilla environment/restore.r
export R_LIBS_USER="$PWD/environment/library"
~~~

For R only, run one of the following commands. The first creates CSV and JSON files. The second also creates SVG figures and a native R Markdown HTML report. In RStudio, open `trust.rmd` from the project root and use **Knit** with the same R library.

~~~sh
Rscript --vanilla trust.r
Rscript --vanilla source/r/knit.r
~~~

### 3. Run the Python script or notebook

Use uv and the pinned Python 3.11.18 project. Chromium prints the PDFs. Dependency installation requires access to the package sources or an existing cache. The analyses use local data and require no API credentials.

~~~sh
uv sync --project environment --frozen
uv run --project environment --frozen python trust.py
~~~

Run the script from the extracted project root. Keep `source/python/`, `environment/`, `input/` and the project settings together. The script needs neither R nor a Jupyter server. It saves ten CSV tables, a JSON record and four SVG figures to a new UTC folder under `output/runs/`. To reuse a destination, set `TRUST_RESULTS`. Existing names cause the script to add a timestamp to the new files. The R-only category occurrence GLMMs and the separate 77 exploratory fits have their own commands.

Install Chromium only to render publication reports.

~~~sh
uv run --project environment --frozen python -m playwright install chromium --only-shell
~~~

To work interactively, open a copy of `trust.ipynb` in the project root. Choose the kernel in `environment/.venv` and run all cells. The automated runner executes a copy and preserves the supplied notebook.

**Optional exact environment check.** For the Apple silicon reference build, run the following commands in the activated R environment. The thread limits also apply to the sensitivity runs. The [numerical environment](verification/numerics.json) identifies the R and Python math libraries, OS version and binary packages. The check reports differences on other platforms. Readers can still run portable analyses.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
uv run --project environment --frozen python environment/numerics.py --check
~~~

### 4. Build the publication reports

~~~sh
uv run --project environment --frozen python source/python/run.py both
~~~

Choose `r` or `python` in place of `both` to build just one edition. The Python edition runs without R. The R publication layout uses Python for typesetting. The R Markdown route above works without Python. Set `TRUST_RSCRIPT` to the Rscript executable if necessary. R runs five category models with three specifications each. Allow extra time for this step. In a noninteractive Unix shell, `TRUST_WORKERS=3` enables three concurrent category fits. The default is one.

The runner creates `output/runs/YYYYMMDD_HHMMSS_ffffff/` in UTC. Each complete run contains `tables/`, `figures/`, `reports/` and `verification/`. A paired run checks shared estimates before it saves the run. If a model or comparison fails, inspect the error and rerun the relevant edition separately. The supplied tables, figures and reports stay unchanged.

| Additional command | Purpose |
| --- | --- |
| `uv run --project environment --frozen python source/python/analysis.py` | Python estimates without report rendering |
| `uv run --project environment --frozen python source/python/compare.py` | Recalculate the comparison from the two supplied JSON files without refitting |
| `uv run --project environment --frozen python source/python/check_solver.py` | Check the gradient of the Python logistic solver |
| `uv run --project environment --frozen python source/python/codebook.py` | Build the codebook in PDF and HTML |
| `uv run --project environment --frozen python source/python/codebook.py exploratory` | Render the saved exploratory summary as PDF and HTML |
| `Rscript --vanilla source/r/exploratory.r` | Fit the 77 exploratory interactions with the version 1.3.3 reference protocol |

### 5. Package the saved reports

To recreate the three downloads from a source checkout, use the reference settings. First run `source/python/run.py both` as above. Run both `codebook.py` commands in the table. Set `run` to the resulting paired run directory. Keep its report names unchanged. The packaging script checks the saved results, input settings and paired report checksums.

~~~sh
uv run --project environment --frozen python source/release/package.py release --run "$run"
~~~

The complete archive also supports `python3 source/release/package.py release` with no `--run` argument. This reuses its archived reports. Each archive has a separate folder. To verify a download, run `shasum -a 256 -c sha256.txt` in a directory with the files listed in that manifest. The Zenodo manifest covers the full ZIP and codebook. The GitHub manifest also covers the two smaller ZIPs. To build another set, supply a different destination.

## Change the sample or use a new dataset

1. Copy `settings.json` to `settings.local.json`. Keep the original files unchanged.
2. Change `failed_checks_to_exclude` or `exclude_ids`. The threshold is the minimum number of failed checks for exclusion. The default is 2. Set 4 to retain all participants regardless of the three checks. Extra exclusions must be unique participant codes present in the input.
3. For new data, use a separate folder. Match the column names, coding and balanced eight-topic design in the dictionary. Set `TRUST_DATA` to that folder. Change the `people` and `coding` file names and their SHA-256 digests in the local settings. Use `shasum -a 256` or an equivalent tool to obtain the digests after checking the inputs.
4. Select the local settings for the run. The following example keeps the supplied data and uses the edited screening rule.

~~~sh
TRUST_SETTINGS=settings.local.json uv run --project environment --frozen python source/python/run.py both
~~~

The code reads [design.json](input/design.json) and [scales.json](input/scales.json) from this package for both editions. These define the topic mapping, category limits, moderator families and scoring rules. A different experimental design requires a review of the model formulas, displays and checks. The scripts stop on invalid joins, scoring mismatches and unstable fits. Custom settings disable manuscript-specific checks and reference-only conclusions. The supplied demographics and codebook always describe the reference sample.

## What the files count

- **315 participants** entered screening. One failed at least two checks. The 314 retained people supplied 2,512 trials. The models that require AI-use frequency have at most 313 people and 2,504 trials.
- **1,038 trials** had a Yes choice. A participant submitted text in 884 trials. The paper’s written follow-up model uses `attempted`. The separate `written` sensitivity outcome requires a completed exchange, which occurred in 880 trials.
- **1,196 submissions** include six with failed or pending system processing. For the paper, a post hoc protocol correction removes the single third submission and retains the participant. The primary message sample has 1,195 submissions, including 1,187 with AI-use frequency. The completion sensitivity sample uses a separate filter on the original rows.
- **Occurrence** asks whether a code appears at least once on a trial. **Composition** asks what fraction of submitted messages carry that code. For example, Ask occurred on fewer informative trials, yet represented a larger share of messages after informative answers. The denominators explain the difference.

## Verification and interpretation

The authors supplied the comparison targets and tolerances in [checks.csv](verification/checks.csv). The R reference run passed **124 of 124 checks** on counts, model terms, standard errors, selected adjusted p values and figure data. The [new check table](output/reference/tables/r_reference_checks.csv) distinguishes the authors’ results from this run and the comparison targets. These checks cover specific numerical claims. They do not verify every sentence of the paper.

The [paired comparison](source/python/compare.py) matches rows by model and term. All **31 adjusted interaction decisions** agreed at .05. The largest absolute difference among the 422 shared model coefficients was below 0.000003. R uses Satterthwaite tests for rating coefficients. Python uses asymptotic normal tests. For intuitive CRT responses × condition, unadjusted p was .0501 in R and .0492 in Python. Both adjusted results exceeded .05 (.1002 and .0984). The R-only occurrence GLMMs are outside the paired comparison.

The R table [occurrence GLMMs](output/reference/tables/r_occurrence_glmm.csv) distinguishes `paper_21` from `sensitivity_11` and `alternate_start_21`. For Disagree, an alternative start gave a slightly higher log likelihood (−385.327 vs −385.351) and an odds ratio of .055 vs .051. All five condition tests retained their adjusted decisions across fits. Convergence alone does not establish a global maximum.

### Exploratory replication

The [separate R analysis](source/r/exploratory.r) fits 42 logistic GLMMs and 35 GEEs. Seven moderators each enter one submission model, five category occurrence models and five message composition models. We use 21-point adaptive quadrature for the exploratory GLMMs. The main submission analysis in `trust.r` uses Laplace estimation.

The [report](verification/exploratory.md) includes all estimates and suggested Results text. The [manuscript table](output/reference/tables/manuscript_values.csv) gives the six values to cite. The [reference fits](output/reference/tables/exploratory_interactions.csv) and [family summaries](output/reference/tables/exploratory_families.csv) use the complete tighter run.

The team supplied [reconstructed estimates](verification/reconstructed_interactions.csv) and [six printed minima](verification/manuscript_comparison.csv). The original exploratory code was unavailable. We investigated numerical discrepancies after seeing them. The [comparison](verification/exploratory_comparison.csv) shows agreement for all 77 sample counts, coefficient signs and raw and adjusted decisions. All 42 mixed models exceed at least one strict numerical tolerance against the authors’ later reconstruction. The [input checks](verification/exploratory_input_check.csv) and the [agreement summary](verification/agreement.json) separate these questions.

Use the [77-row table](output/reference/tables/exploratory_sensitivity_comparison.csv) to compare the authors’ reconstruction, version 1.2.0, the new reference and both sensitivity scenarios. The [complete results](verification/exploratory.json) include every attempt and the Benjamini–Hochberg adjustments. For controls, definitions and limitations see [numerical stability](verification/stability.md).

#### Reproduce the 77 tests and the sensitivity analyses

From the project root with R active, run the following commands. Set `TRUST_WORKERS` to 1 through 6 on Unix. Windows and interactive R use one worker. Allow time for the mixed models. Use a new folder for each comparison.

~~~sh
(
  set -eu
  export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
  export TRUST_RESULTS="output/runs/$(date -u +%Y%m%d_%H%M%S)_exploratory"
  mkdir -p output/runs
  mkdir "$TRUST_RESULTS"
  TRUST_WORKERS=3 Rscript --vanilla source/r/exploratory.r --sensitivity
  python3 verification/publication.py "$TRUST_RESULTS/publication" --fits "$TRUST_RESULTS"
  python3 verification/check_refit.py "$TRUST_RESULTS"
)
~~~

For the reference fits alone, run `Rscript --vanilla source/r/exploratory.r`. The primary-only run saves the 77 interactions, six families and attempt log. With custom data the script first fits starting models on the new sample. Historical comparisons and reporting tools require the supplied sample. The main R and Python reports are independent of this additional R workflow.

To rebuild the saved publication table without fitting, run `python3 verification/publication.py output/runs/publication` with a new destination. Run `python3 verification/verify.py` for archive verification. To test the checks themselves, run `python3 -m unittest discover -s verification`.

For a separate strict comparison against the authors’ reconstruction, run `python3 verification/exploratory.py`. It deliberately exits with status 1 if any tolerance is exceeded. The archived reference has 42 such differences. Use `verification/check_refit.py` to compare a fresh run with **version 1.3.3**.

## Data provenance and scope

The participant and consensus files derive from the study team’s pseudonymized exports. We omitted the study-version field and retained demographics only for the screened sample to prevent subtraction of overlapping group summaries. We joined one completion flag per submission to distinguish participant behavior from system processing. We rebuilt the [trial table](output/reference/tables/trial_category_frequencies.csv) before screening and the protocol correction. All 2,520 rows matched the supplied table.

The archive includes the preset questions and answers. It excludes participant text, free-text survey responses, independent coder sheets, event times, original IDs, the crosswalk and linked demographics. Consensus codes cannot reproduce pre-consensus agreement or kappa. Detailed response patterns remain potentially identifying. Handle the data as pseudonymous and follow the study’s consent and ethics conditions.

## Citation and reuse

Bal, O., Ünlütabak, B., & Velioğlu, İ. *Replication Package for “Trust and Information-Seeking in Human–AI Interaction: The Role of Information Quality”* (Version 1.3.3) [Data set and analysis code]. Zenodo. https://doi.org/10.5281/zenodo.25768504

| Creator | Study affiliation | ORCID |
| --- | --- | --- |
| Onur Bal | — | [0000-0001-9516-112X](https://orcid.org/0000-0001-9516-112X) |
| Burcu Ünlütabak | American University of Sharjah | [0000-0002-1299-1177](https://orcid.org/0000-0002-1299-1177) |
| İlayda Velioğlu | Kadir Has University | [0000-0002-3443-8110](https://orcid.org/0000-0002-3443-8110) |

Please cite the version you used. If you changed the analysis, report the input version, exclusions and model specification. The [MIT License](license) covers original software, including code in the notebooks and reports. See [data and material licenses](license-data.md) for attribution, participant privacy and third-party rights.
