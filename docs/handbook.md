# Replication handbook

## Home

### Trust and Information-Seeking in Human–AI Interaction
**The Role of Information Quality**

How does the information in an AI assistant’s first answer affect trust and the decision to ask another question?

Participants rated informative answers more highly and sent follow-up messages more often after vague answers. Compare the two conditions below. Trust uses a five-point scale. Each percentage uses all screened trials in that condition.

{{observed}}

See [Main findings](#main-findings) for the adjusted estimates and [Follow-up coding](#follow-up-coding) for the distinction between a submission and a completed exchange.

### Start with a question

| I want to… | Start here |
| --- | --- |
| Read the study without installing software | [Study design](#study-design) · [Questions and answers](#questions-and-answers) · [Main findings](#main-findings) |
| Check a number in the paper | [Worked example](#worked-example) · [Results index](#results-index) · [Verification](#verification) |
| Repeat the analysis | [Quick start](#quick-start) · [Run R](#run-r) · [Run Python](#run-python) · [Build reports](#build-reports) |
| Understand the data | [Sample and exclusions](#sample-and-exclusions) · [Data dictionary](#data-dictionary) · [Measures and scoring](#measures-and-scoring) · [Follow-up coding](#follow-up-coding) |
| Review the statistics | [Statistical models](#statistical-models) · [Exploratory tests](#exploratory-tests) · [Numerical stability](#numerical-stability) |
| Use the materials in another project | [Secondary analysis](#secondary-analysis) · [Citation and reuse](#citation-and-reuse) · [Privacy](#privacy) |

[Download the release]({{release}}) · [Read the codebook](../materials/codebook.md) · [Get help](#troubleshooting) · [Report a privacy concern privately](#private-reporting)

# Study

## Study design

Each participant encountered both types of answer. This lets us compare how the same person responded to different levels of information across topics.

### What happened on each trial?

1. The participant saw a preset answer to a general-knowledge question.
2. They rated their trust in that answer from 1 to 5.
3. They selected **Yes** or **No** to continue. A Yes choice allowed them to send a message. A participant could also stop at that point.
4. The analysis distinguishes the participant’s action from the system’s completion of the exchange.

Each person saw four informative and four vague answers across eight topics. The [paired materials](#questions-and-answers) show both versions for comparison. Each trial used one version.

### What did the contrast measure?

For the question about bats, the informative answer explains how echoes help a bat locate prey. The vague answer describes nocturnal habits. Both mention bats. Only the first gives the requested mechanism.

The outcome is trust in the **initial answer**. A difference in ratings does not establish whether a participant could explicitly identify the vague answer. The Human–Computer Trust Scale measures an impression of the assistant after interaction. Keep it separate from trial ratings.

[Condition and topic definitions](../input/design.json) · [Follow-up coding](#follow-up-coding) · [Main findings](#main-findings)

## Questions and answers

These are the English study materials. The wording below comes from the [preset stimuli](../materials/stimuli.csv). The keys connect the questions to the [trial fields](#data-dictionary). The highlighted words follow the formatting in the file.

{{stimuli}}

## Main findings

Participants rated informative answers more highly. They chose to continue and sent messages more often after vague answers. The table below describes all screened trials.

{{observed}}

![Trust and follow-up outcomes by condition](../output/figures/r_followup_rates.svg)

### How large was the adjusted difference?

{{adjusted}}

The trust estimate is a difference in rating points. For each binary outcome, the table gives the odds after an informative answer divided by the odds after a vague answer, conditional on the model terms. A value below 1 means lower odds after the informative answer. An odds ratio is not a percentage-point change.

The [sample guide](#sample-and-exclusions) explains why the adjusted models use fewer trials. See the [worked example](#worked-example) for the difference between asking a question on a trial and the share of messages that are questions.

# Data and measures

## Sample and exclusions

{{materials/codebook.md#01 · Study files and sample}}

### Which rows qualify?

{{materials/codebook.md#Eligibility and linkage}}

### Which number should I report?

{{readme.md#What the files count}}

See [Follow-up coding](#follow-up-coding) for the two independent message filters. Check the actual sample in [model diagnostics](../output/reference/tables/r_diagnostics.csv) before you report an estimate.

## Data dictionary

{{materials/codebook.md#02 · Participant and trial fields}}

### Join a trial without duplicating its rating

{{materials/codebook.md#From the original export to this release}}

**Example with synthetic data.** Suppose a trial has a trust rating of 4 and two messages. Another trial has a rating of 2 and one message. The trial mean is (4 + 2) / 2 = 3. Joining each message directly to its rating gives (4 + 4 + 2) / 3 = 3.33. This gives the first trial twice the weight. Start with one row per trial, then join counts. Keep trials with no message.

### Field reference

Use the browser’s Find command to locate a column. Blank counts refer to the files as distributed. The [machine-readable dictionary](../input/dictionary.csv) also records the storage type. The entries below describe fields only.

{{dictionary}}

## Measures and scoring

{{materials/codebook.md#03 · Measures and scoring}}

### When a score is missing

{{materials/codebook.md#Score and sample exceptions}}

### Check a score by hand

For a synthetic UCLA response of 2 on item 1, the scored value is 5 − 2 = 3. If the stored scored value is 3, use it directly. Reversing it again would restore the raw answer. See the [scoring definitions](../input/scales.json) for the ordered item keys.

### Reference distributions

The mean and standard deviation (SD) describe available scores. Alpha uses only complete item sets. Compare the two sample sizes before interpreting a difference.

{{reliability}}

## Follow-up coding

{{materials/codebook.md#04 · Coding messages}}

### Why do the counts differ?

Subtracting the submitted trials from the Yes trials gives the number of trials on which a participant chose to continue and then sent nothing. A failed or pending exchange still counts as a submission. Several messages can belong to one trial. For this reason, six incomplete messages need not remove six trials from the completed outcome.

The study releases consensus labels. Independent coder decisions and message text are unavailable. These files cannot reproduce an agreement statistic such as Cohen’s kappa.

## Worked example

### Did people ask more questions after informative answers?

The answer depends on what you count. Use the **Ask** category, which covers a follow-up question. A repeat of the original question has the separate label **Reask**.

{{ask}}

**Occurrence** gives each trial one vote. A trial with two Ask messages contributes one positive trial. Trials without messages stay in the denominator.

**Composition** gives each submitted message one vote, subject to the two-message limit. The same trial can contribute two Ask messages. Trials without messages contribute nothing.

After informative answers, fewer trials included an Ask. Among the messages people did send, a larger fraction were Asks. Both statements follow from the table.

### Reproduce the calculation

Run this example in the extracted project root. It reads only the aggregate counts. Python’s standard library is sufficient.

~~~python
import csv
from pathlib import Path

path = Path("output/reference/tables/r_followup_counts.csv")
with path.open(encoding="utf-8") as stream:
    rows = [r for r in csv.DictReader(stream) if r["sample"] == "capped"]

for condition in ("accurate", "vague"):
    group = [r for r in rows if r["condition"] == condition]
    ask = next(r for r in group if r["followup_category"] == "ask")
    occurrence = int(ask["trials_with_code"]) / int(ask["trials"])
    composition = int(ask["messages"]) / sum(int(r["messages"]) for r in group)
    print(condition, f"{occurrence:.1%}", f"{composition:.1%}")
~~~

### Check the adjusted estimates

In the [occurrence table](../output/reference/tables/r_occurrence_glmm.csv), select `method = paper_21`, `category = ask` and `term = informative`. In the [composition table](../output/reference/tables/r_followup_models.csv), select `analysis = composition`, `sample = capped` and the same category and term. Read `odds_ratio`, `lower`, `upper` and `q`. These estimates account for predictors and repeated observations. The percentages above are descriptive.

# Replication

## Quick start

### Choose a download

[Open the release and its assets]({{release}}). Choose the reports ZIP to read the findings without handling individual records.

{{readme.md#Choose a download}}

### Check the archive

Keep the ZIP intact while checking its digest. The GitHub checksum file covers all four downloads. If you downloaded only one file, compare its `shasum -a 256` output with the matching line. A missing file warning for another download does not describe the file you checked.

{{readme.md#Reproduce the analysis|intro}}

{{readme.md#1. Check the supplied files}}

### Choose a route

| Goal | Procedure |
| --- | --- |
| Refit the paper’s category occurrence models | [Run R](#run-r) |
| Run a script without R, or explore the notebook | [Run Python](#run-python) |
| Generate both editions and compare them | [Build reports](#build-reports) |
| Repeat the additional interaction models | [Refit exploratory models](#refit-exploratory-models) |
| Evaluate the saved comparison results | [Verification](#verification) |

## Run R

Start in the folder containing [trust.r](../trust.r). Use the [quick start](#quick-start) to verify a clean copy before fitting models.

{{readme.md#2. Set up R}}

### Check your results

Start with the two rows in `r_summary.csv`. Compare them with [Main findings](#main-findings). Then find the `trust` model and `informative` term in `r_terms.csv`. For category occurrence use the `paper_21` rows. Keep the alternate starts and integration orders separate.

[R Markdown source](../trust.rmd) · [Results index](#results-index) · [Numerical comparisons](#verification)

## Run Python

Start in the folder containing [trust.py](../trust.py). The [executed notebook](../trust.ipynb) also lets you review the analysis without running it.

{{readme.md#3. Run the Python script or notebook}}

### Compare the right outputs

The shared models support a comparison between R and Python. For the paper’s category occurrence estimates, follow [Run R](#run-r). The Python population-average results answer a different statistical question. See [Verification](#verification) for the comparison limits.

## Build reports

Complete the [Python setup](#run-python), including Chromium. To build the R edition, also activate the [R environment](#run-r). Run all commands from the project root.

{{readme.md#4. Build the publication reports}}

### Recreate the downloads

{{readme.md#5. Package the saved reports}}

## Verification

### What does the automated check establish?

[GitHub Actions](https://github.com/onurbal101/ai_trust_replication/actions/workflows/verify.yml) checks the release inventory, privacy indicators, reference files, regression tests and saved comparisons. A passing run does not establish that a new model fit on another machine will return identical estimates.

{{readme.md#Verification and interpretation|intro}}

### Repeat the checks locally

Use a Git checkout with full history for the final repository check. For a downloaded research archive, use the [archive check](#quick-start).

{{CONTRIBUTING.md#Verify a checkout|intro}}

For a fresh exploratory run, use [Refit exploratory models](#refit-exploratory-models). For a failed check, use [Troubleshooting](#troubleshooting).

# Analysis

## Statistical models

{{materials/codebook.md#05 · Models and evidence}}

### Read a moderator coefficient

Find `trust.CRT` in the [interaction table](../output/reference/tables/r_interactions.csv). Its coefficient measures how the informative–vague rating difference changes for a one-standard-deviation increase in cognitive reflection. A positive value means a wider gap. To see which condition contributes to the change, inspect both rows for that model in the [slope table](../output/reference/tables/r_slopes.csv).

![Condition differences in trust by moderator](../output/figures/r_trust_gap.svg)

An association with a measured trait does not show that changing the trait would change trust. For the separate follow-up analyses, see [Exploratory tests](#exploratory-tests).

## Exploratory tests

{{readme.md#Exploratory replication|intro}}

### What changes with tighter fitting?

{{verification/exploratory.md#What changes with tighter fitting?}}

### How stable are the estimates?

{{verification/exploratory.md#How stable are the estimates?}}

### Which tests had small raw p values?

{{verification/exploratory.md#Which tests had small raw p values?}}

[Read all 77 estimates](../verification/exploratory.md) · [Review fitting decisions](#numerical-stability) · [Run the models](#refit-exploratory-models)

## Refit exploratory models

Use the [R setup](#run-r) and keep the reference files unchanged. Choose the reference run alone or the complete sensitivity analysis. The historical reconstruction is a separate comparison.

{{readme.md#Reproduce the 77 tests and the sensitivity analyses}}

## Numerical stability

{{verification/stability.md}}

## Results index

### Locate a result

{{materials/codebook.md#Output files}}

The [analysis map](../verification/analysis_map.csv) connects the analysis steps to the R and Python scripts. The [table index](../output/reference/table_index.csv) records dimensions and row keys. The links below open the reference tables. For the derived trial file, use the file description in the codebook.

{{tables}}

### Figures

{{figures}}

# Reuse and support

## Secondary analysis

First reproduce the [reference results](#verification) with the supplied settings. Keep a separate record of the sample rule, predictors and software versions you change. Do not commit local data or run folders.

{{readme.md#Change the sample or use a new dataset}}

### Report the difference

Give the original and revised estimates with their units and intervals. Include the number of people and the number of trials or messages. State which events entered the denominator, how you handled missing scores and which tests shared a correction. Identify analyses chosen after looking at the results.

[Privacy](#privacy) · [Citation and reuse](#citation-and-reuse)

## Citation and reuse

{{readme.md#Citation and reuse}}

Use the [release tag]({{release}}) and [citation metadata](../CITATION.cff) to identify the exact files. A DOI can be reserved before registration. If it does not resolve, use the GitHub release link and version until registration.

### Scope of the licences

See [Attribution and commercial use](../license-data.md#attribution-and-commercial-use) for the terms for documentation, stimuli, aggregate results and figures.

{{license-data.md#Participant records}}

{{license-data.md#Software}}

{{license-data.md#Other rights}}

## Privacy

{{PRIVACY.md}}

## Troubleshooting

### Common questions

| Symptom | Check first |
| --- | --- |
| The archive check reports a changed file | Compare with a fresh extraction of the same release. Keep edited files in a separate copy. Do not change the expected hash to clear an error. |
| R cannot find a package | Check the active environment and `.libPaths()`. With a portable restore, set `R_LIBS_USER` again in each shell. |
| A notebook import fails | Select the project kernel. Keep the notebook beside `trust.py` and run cells in order. |
| The script works but a PDF fails | Install the Chromium shell in the Python environment. Check the writable output directory and Pandoc for R Markdown. |
| My sample is smaller than the screened sample | Check AI-use frequency and the required items for the moderator. See [sample construction](#sample-and-exclusions). |
| My occurrence estimates differ from the paper | Check the analysis, condition reference and integration method. Use R and `paper_21` for the paper comparison. |
| The strict reconstruction check exits with code 1 | See the [two comparison targets](#refit-exploratory-models) before diagnosing a new failure. |

### Get help

{{SUPPORT.md}}

## Private reporting

{{SECURITY.md}}

## Release history

{{CHANGELOG.md}}
