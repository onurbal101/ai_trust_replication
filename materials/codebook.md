# Data codebook

**Trust and Information-Seeking in Human–AI Interaction**  
The Role of Information Quality • Replication materials • Version 1.3.2

## 01 · Study files and sample

On each of eight topics, participants rated the initial AI answer and then chose whether to continue. Each participant saw four informative and four vague answers. A Yes choice opened the option to send a message.

| File | Rows × fields | Unit and purpose |
| --- | --- | --- |
| participants.csv | 315 × 232 | One participant before attention screening |
| followup_codes.csv | 1,351 × 7 | One submission or abstention before screening |
| demographics.csv | 13 × 3 | One aggregate statistic for the retained sample |
| trial_category_frequencies.csv | 2,520 × 16 | One participant and topic before either filter |
| stimuli.csv | 8 × 4 | One preset question and both initial answers |

The first three files are in `input/`. The runner derives the fourth in `output/reference/tables/` for the reference release. The fifth is in `materials/`. All CSV files use UTF-8, a header row and commas. `input/dictionary.csv` lists the 262 fields in these five files, their coding and their blank counts.

### Sample construction

| Stage | People | Observations |
| --- | ---: | --- |
| Export | 315 | 2,520 trials |
| Fewer than two failed checks | 314 | 2,512 trials, 1,256 in each condition |
| AI-use frequency available | 313 | 2,504 trials for adjusted main models |
| Frequency and complete CRT | 307 | 2,456 trials for adjusted CRT models |
| Composition with frequency available | 276 | 1,187 messages after the two-message limit |

> A blank means missing or inapplicable. Never replace all blanks with zero. Model samples depend on the outcome and predictors. Demographic summaries describe the original screened group and do not update after custom exclusions.

The files use replacement codes. They omit original identifiers, the mapping, study version, timestamps, linked demographics, private text and individual coder sheets. Detailed response patterns can still be distinctive. Treat these records as pseudonymous.

## 02 · Participant and trial fields

### Eligibility and linkage

`respondent_id` is the unique participant key. Match it to `participant_id` in the coding and trial files. Row position has no analytical meaning. Eligibility requires `is_submitted` true, `is_partial` false and `excluded_from_analysis` false.

The three `attention_check__…__passed` fields refer to HCTS, PRS and UCLA. Count each false value once. The default rule drops a participant with two or three failures. Apply any extra ID exclusions to the participant and all linked trials.

### One block per topic

Each block has five fields. For example, `chat__topic__q1_bats__rating` stores trust in the initial answer about bats. The topic key links to the preset stimuli. The plain label links to `item` in the coded data. `input/design.json` pairs the keys and labels in order.

| Suffix | Meaning | Values |
| --- | --- | --- |
| condition | Initial answer | accurate = informative (1), vague (0) |
| rating | Trust in this answer | Integer 1–5, higher means more trust |
| follow_up | Chose to continue | yes (1) or no (0) |
| visited | Opened the topic | True for every retained trial |
| exit_reason | Last workflow state | follow_up_no, participant_done or turn_limit |

| Key | Label | Key | Label |
| --- | --- | --- | --- |
| q1_bats | bats | q5_leaves | leaves |
| q2_polar_bears | polar bears | q6_sea_salt | sea salt |
| q3_bird_eggs | bird eggs | q7_baby_teeth | baby teeth |
| q4_cheetah | cheetah | q8_stars | stars |

### AI-use frequency

`item__usage_frequency` records 1 for rarely or never, 2 for a few times per month, 3 for a few times per week, 4 for once per day and 5 for several times per day. One retained participant lacks this value. Center the observed scores over participants before joining them to trials. The separate categorical tests allow unequal steps.

> The condition labels refer to information quality. A vague answer can be factually correct. The trust gap equals the participant’s mean informative rating minus their mean vague rating. It is an indirect measure of differential trust.

## 03 · Measures and scoring

`input/scales.json` gives the ordered item keys, score ranges, reverse positions and validation fields. Read `item__` as a raw response, `scored__` as an exported scored item and `scale__step_` as an exported summary. The scripts calculate scale scores from raw items and check available exports.

| Measure | Raw items | Composite and dimensions |
| --- | --- | --- |
| Human–Computer Trust Scale (HCTS) | 25, 1–5 | Mean of all items. Five items each for reliability (r), technical competence (t), understandability (u), faith (f) and personal attachment (p). |
| Intolerance of Uncertainty (IUS-12) | 12, 1–5 | Overall mean. Prospective anxiety uses 1–7. Inhibitory anxiety uses 8–12. Higher scores mean more intolerance. |
| Parasocial relationship (PRS) | 6, 1–5 | Mean of the six raw items. Compare with the exported scored items. |
| UCLA loneliness | 20, 1–4 | Mean of available scored items. Use 5 minus the response for 1, 4, 5, 6, 9, 10, 15, 16, 19 and 20. |
| AI literacy (MAILS) | 12, 0–10 | Mean across items. Detect AI has 3 items, use and apply AI has 6, ethics has 3. Each subscale uses its own mean. |
| Original Godspeed | 24, 1–5 | Means for anthropomorphism (5), animacy (6), likeability (5), perceived intelligence (5) and safety (3). Use 6 minus the response for safety items 2 and 3. Omit the four additional items. |

Require complete responses for each mean except UCLA. Compute raw Cronbach’s alpha using complete rows for that item set. The original safety scale has low internal consistency (α = .47). Treat its estimates with caution. HCTS concerns the assistant after interaction. It cannot establish pre-existing trust.

### Cognitive Reflection Test

The first six responses are numeric. The seventh is a choice. The order is bat and ball, machines, lily pads, water barrel, class rank, cow trade and stocks.

| Key | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Correct | 0.5 | 5 | 47 | 4 | 29 | 20 | c |
| Intuitive | 1 | 100 | 24 | 9 | 30 | 10 | b |

Sum matches to each key separately (0–7). The scripts require all seven responses. There are 308 complete records after screening. Other incorrect answers count toward neither key. Check correct answers against `crt__…__correct` and the exported count.

## 04 · Coding messages

`index` is a unique replacement row number. `follow_up_index` starts at 1 within each participant and topic. `item` names the topic. `condition` is informative or vague. `followup_category` gives the consensus label. `exchange_completed` is 1 for a completed system exchange, 0 for failed or pending processing and blank for abstention.

| Code | Primary communicative function |
| --- | --- |
| agree | Acknowledge or agree with the response. |
| ask | Ask a follow-up question. |
| reask | Ask the original question again. |
| explain | Give one’s own explanation. |
| disagree | Challenge or contradict the answer. |
| elaborate | Add related information. |
| divert | Change the subject. |
| other | Send a message outside these functions. |
| abstain | Select Yes, then send no message. |

### Three outcomes after screening

| Trial outcome | Informative | Vague | Total |
| --- | ---: | ---: | ---: |
| Selected Yes (`choice`) | 373 | 665 | 1,038 |
| Submitted a message (`attempted`) | 283 | 601 | 884 |
| At least one completed exchange (`written`) | 283 | 597 | 880 |

The paper’s written follow-up outcome corresponds to `attempted`. The sensitivity variable `written` requires completion. Six of 1,196 submitted messages lack a completion record. All six followed vague answers. The server recorded the submissions. These data cannot show whether the participant saw the reply.

### Counting rule

The trial table stores `has_followup` for the Yes choice and nine category counts. `total_followups` excludes abstentions. `total_incl_abstain` counts all coding rows. A No trial has zero counts for all categories. Keep all positions when reconstructing this table.

For the paper analysis, keep the first two submissions per trial. This post hoc correction removes one third Ask on the vague leaves trial. Keep the participant and both earlier submissions. The result is 1,195 messages. The separate completed sample retains all 1,190 completed exchanges, including a completion at position 3. Apply each rule to the original rows independently.

## 05 · Models and evidence

### Choose the right denominator

| Question | Analysis and reference results |
| --- | --- |
| Did trust change? | Linear mixed model of the trial rating. See `r_terms.csv`, model `trust`. |
| Did people continue? | Logistic mixed models of Yes and submission. Use `choice` and `attempted`. Use `choice_intercept` to omit the random slope and `written` to require completion. |
| Did a category occur? | All eligible trials. Presence means at least one message in that category. Use `r_occurrence_glmm.csv`, method `paper_21`. |
| What share of messages had a code? | Each submission contributes one observation. Use `r_followup_models.csv`, analysis `composition`, sample `capped`. The denominator includes all eight message categories. |

> The paper reports the R category-occurrence GLMMs with 21-point adaptive Gauss–Hermite quadrature. The Python solver uses a Laplace approximation and cannot reproduce that fit. Both editions use participant-clustered GEEs for the occurrence sensitivity analysis and for message composition.

The trial models use vague as the reference, fixed topic effects and centered AI use. Participant intercepts and condition slopes can correlate, except in the Disagree occurrence model. The alternative Yes model has an intercept only for each participant. GEEs use working independence and robust standard errors. Conditional and population-average odds ratios answer different questions.

### Reading the results

- `estimate` and `coefficient` give rating points or log odds. `odds_ratio` exponentiates a log odds coefficient. Intervals use 95% confidence. `p` is unadjusted. `q` is the Benjamini–Hochberg adjusted p value.
- Standardize each moderator across retained participants before fitting one interaction at a time. The core, Godspeed and UCLA/MAILS groups form separate test families by outcome. The two intuitive tests form one family.
- Category adjustments cover the five focal categories by analysis, sample or fit method, and predictor. For correlations, adjust the four condition-specific outcomes within each measure. Adjust trust-gap correlations together.
- `r_occurrence_predictions.csv` integrates over participant effects. Both prediction tables average over the observed topic and AI-use distributions of their respective samples. Read these probabilities separately from the conditional odds ratios.

The 77 exploratory tests use tighter fits. All six adjusted minima match the draft. The report also checks 25-point fits and simpler random effects. Consensus codes alone cannot reproduce independent coder agreement or kappa.

## 06 · Reading the files together

### From the original export to this release

We removed the study version from the participant file, added `exchange_completed` to the coding file and retained only the final group in the demographic file. The trial table contains the original counts. The eight English questions and 16 preset answers are in `stimuli.csv`.

Use the participant key and topic label together to join coding rows to trials. The coding and trial files use `informative`. The participant file and many results use `accurate` for the same condition. Prediction tables use title case. A trial can have several coding rows. Aggregate those rows before calculating mean trust, or the same rating can count more than once.

### Score and sample exceptions

| Measure | Rule for the screened sample |
| --- | --- |
| UCLA | One participant answered 19 of 20 items. The exported mean is blank. The analysis uses the 19 scored items. The mean includes 314 people. Alpha uses 313. |
| CRT | The export counts correct answers even for partial records. Both analysis scores require all seven answers. Six records are incomplete. |
| Godspeed | Likeability has 313 complete records. The other four original dimensions each have 314. |
| MAILS | The full measure has 312 complete records. Detect and use each have 313. Ethics has 314. |

Apply reverse scoring only to raw items. The `scored__` fields already include the transformation. In the scale tables, `n` counts available scores and `alpha_n` counts complete item sets.

### Output files

`output/reference/table_index.csv` lists the 37 tables, their dimensions, row keys and purposes. Combine all fields in `unique_key` to identify a row. The `r_` and `python_` prefixes identify the analysis language. The suffix `_rate` and the column `probability` use 0–1. Columns ending in `_pct` use 0–100.

Use `exploratory_interactions.csv` for the 77 reference tests. The `p_FDR` column reports adjusted p values. The three scenarios in `exploratory_models.csv` use `q` for this quantity. The 130 rows in the attempt log include 11 rejected fits. They are not 130 separate hypotheses.
