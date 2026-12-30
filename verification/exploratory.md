# All 77 exploratory interactions

## What changes with tighter fitting?

> **None of the 77 interactions met the adjusted .05 threshold.** With tighter fitting, 8 raw p values were below .05. The smallest adjusted p value was .090. The higher integration order and the simpler models gave the same adjusted decisions.

We tested whether the difference in follow-up behaviour after informative versus vague answers varied with five Godspeed ratings, UCLA loneliness or MAILS AI literacy. Each model included one standardized moderator, topic and centred AI-use frequency.

### Smallest adjusted p value in each family

| Measures | Outcome | Tests | Draft | v1.2.0 | 21 | 25 | Simple |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Godspeed | Submission | 5 | .523 | .523 | .523 | .523 | .523 |
| Godspeed | Occurrence | 25 | .414 | .469 | .414 | .414 | .414 |
| Godspeed | Composition | 25 | .090 | .090 | .090 | .090 | .090 |
| UCLA / MAILS | Submission | 2 | .750 | .750 | .750 | .750 | .750 |
| UCLA / MAILS | Occurrence | 10 | .540 | .542 | .540 | .540 | .540 |
| UCLA / MAILS | Composition | 10 | .136 | .136 | .136 | .136 | .136 |

The draft column gives the six numbers supplied for the manuscript. The authors’ reconstruction and version 1.2.0 agree at this precision. Columns 21 and 25 give the tighter fits at two integration orders. Simple uses alternative random effects for Disagree and Divert. Each column uses Benjamini–Hochberg adjustment within each row of the table.

### Which values should we report?

Version 1.3.2 uses the complete 21-point run as its reference. The models and integration order are unchanged. All 42 mixed models gave higher log likelihoods. All six minima match the draft to three decimals.

The team examined the manuscript discrepancies before choosing these checks. Agreement after rounding cannot establish the original settings or reproduce every historical coefficient. The original exploratory code was unavailable.

### Suggested Results text

“We tested 77 exploratory interactions between information quality and individual differences in follow-up behaviour. None met the .05 threshold after adjustment within the six test families (minimum adjusted p = .090). This conclusion held with additional integration points and with simpler random effects for Disagree and Divert.”

## How stable are the estimates?

### One protocol for each model type

**42 logistic mixed models.** Seven tested whether a participant submitted a follow-up. Another 35 tested whether a category occurred at least once on a trial. We used adaptive Gauss–Hermite quadrature with 21 points per random-effect dimension, then repeated all 42 fits with 25 points. We tightened the BFGS relative tolerance from 10⁻⁸ to 10⁻¹⁰. At 21 points, 42 of 42 log likelihoods increased relative to version 1.2.0.

**35 logistic GEEs.** These models estimate the category of a submitted message within the capped set. We used working independence and participant-clustered robust standard errors. With tolerance 10⁻¹⁰ and up to 100 iterations, the largest absolute coefficient change was below 10⁻¹². GEEs use no quadrature. Each comparison reuses the same 35 results.

### Checks on random effects

| Code | Warning | 21 | 25 | Simpler model |
| --- | --- | ---: | ---: | ---: |
| Disagree | Slope SD < .05 | 5 | 4 | Intercept only |
| Divert | Abs. corr. > .995 | 7 | 7 | Zero correlation |

Counts show flags out of seven models per category. A small slope variance or a correlation close to one can make separate random effects hard to estimate. We therefore fitted 14 simpler models at 25 points and repeated the adjustment. The other 63 estimates stayed fixed.

**11 unsuccessful attempts** were excluded across both integration orders. We added further starting values after three attempts failed. All 84 retained full mixed fits passed the positive Hessian check. A positive Hessian alone cannot rule out weak estimation near a boundary.

### How much did the results change?

| Run | Raw p < .05 | Raw changes | Adjusted changes | Min. q |
| --- | ---: | ---: | ---: | ---: |
| Reference 21 | 8 | 0 | 0 | .090 |
| Tighter 25 | 8 | 0 | 0 | .090 |
| Simpler 25 | 8 | 0 | 0 | .090 |

Changes count tests that crossed .05 compared with version 1.2.0. Across the 42 mixed models, the largest absolute differences between 21 and 25 points were 0.00051 for the coefficient, 0.00070 for the standard error and 0.00023 for the adjusted p value.

The sample began with 315 participants. Screening retained 314. Each fit used the same complete cases as its version 1.2.0 counterpart. The data do not establish that moderation is absent.

## Which tests had small raw p values?

The table shows all 8 interactions with a raw p value below .05. Each model includes one moderator. The last column accounts for the number of tests in its family.

| Measure | Outcome | Code | b | Raw p | Adjusted p |
| --- | --- | --- | ---: | ---: | ---: |
| Anthropomorphism | Composition | Reask | -0.874 | .006 | .090 |
| Likeability | Composition | Disagree | 0.790 | .008 | .090 |
| Animacy | Composition | Reask | -0.752 | .011 | .090 |
| MAILS | Composition | Disagree | 0.881 | .020 | .136 |
| Animacy | Occurrence | Disagree | 0.755 | .021 | .414 |
| MAILS | Composition | Explain | 0.525 | .027 | .136 |
| Animacy | Composition | Disagree | 0.666 | .030 | .187 |
| Likeability | Occurrence | Disagree | 0.801 | .033 | .414 |

### How to read an interaction

A positive coefficient means that the contrast in log odds between informative and vague answers increases as the moderator increases by one standard deviation. A negative coefficient means that the contrast decreases.

For example, the raw interaction between anthropomorphism and condition for Reask was negative. The adjusted p value was .090. The study gives insufficient evidence to claim that perceived human likeness changes this response to answer quality.

### Three outcomes answer three questions

- **Submission.** Did the participant submit at least one message on a trial? An attempt counts even if the system did not complete the exchange.
- **Occurrence.** Did the trial contain a message with this code? Trials without a submission count as zero.
- **Composition.** Among the first two submissions per trial, what proportion had this code? All eight nonblank categories contribute to the denominator.

The five Godspeed scales yield families of 5, 25 and 25 tests. UCLA and MAILS yield families of 2, 10 and 10. A change in the mix of submitted messages need not imply a change in the probability of asking a question.

## What changed from the earlier analysis?

### Reference and reconstruction

The team supplied six rounded manuscript values and a later reconstruction of all 77 tests. The original exploratory script was unavailable. We used the same participants, trials and standardized predictors as the reconstruction.

The tighter fits agree with the reconstruction on all coefficient signs and on all decisions before and after adjustment. The estimates differ beyond the strict numerical tolerance in the 42 mixed models. The 35 GEE results agree within tolerance.

### Why the occurrence minima moved

The Godspeed minimum changed from .469 to .414. Likeability × Disagree sets the minimum at rank 2 of 25. Its raw p value fell from .03754 to .03314. Multiplying by 25 and dividing by 2 gives about .414.

The UCLA and MAILS minimum changed from .542 to .540. MAILS × Ask sets the minimum at rank 4 of 10. Its raw p value changed from .21691 to .21598. The adjusted minimum is about .540.

### Why the team changed the reference

Version 1.2.0 checked six selected fits after discrepancies appeared. Version 1.3.2 applies the same fitting procedure across all eligible models. We kept the first fit that passed the numerical checks. No rule selected a fit by its p value or its agreement with the manuscript.

> The 21-point estimates are the reporting reference. The 25-point run checks integration accuracy. The simpler models test sensitivity to the random effects. All three analyses support the same statistical conclusion.

The previous targeted fits and the authors’ reconstruction remain available for review. A rounded match does not identify the original software settings.

## How did we handle unstable fits?

We retained the original participant intercept and condition slope for the mixed models. We allowed them to correlate except for Disagree. Four combinations of moderator and integration order required new starting values. This table gives the accepted fit in each case.

| Measure | Code | Points | Attempts | b | SE | Raw p |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Likeability | Divert | 21 | 3 | -0.2636 | 0.2270 | .2456 |
| MAILS | Divert | 21 | 5 | 0.0199 | 0.2271 | .9303 |
| Anthropomorphism | Divert | 25 | 4 | -0.1197 | 0.2127 | .5736 |
| Intelligence | Divert | 25 | 3 | -0.3767 | 0.2244 | .0932 |

### Acceptance checks

We checked convergence, finite estimates and standard errors, positive curvature and warnings from the optimizer. At 21 points we also checked that the log likelihood did not fall more than 0.00001 below the earlier 21-point value.

We first used the earlier covariance with the default fixed-effect start. Retries used ordinary logistic estimates, package defaults, the complete earlier fit and a fixed positive covariance matrix, in that order. We added the final two options after the first three attempts failed.

The audit retains the failed fits. A boundary flag indicates that a random effect can be difficult to estimate even after the fit passes these tests.

### Sensitivity to the random effects

Five Disagree models had a slope standard deviation below .05 at 21 points. All seven Divert models had an intercept–slope correlation above .995. We fitted all seven Disagree models with a random intercept only and all seven Divert models with independent intercepts and slopes. We recalculated the full adjustments in each affected family.

### Scope of this report

The remaining pages give all 77 interactions. The separate R and Python reports cover the main trust and follow-up analyses. The additional tests here do not measure whether participants could explicitly classify answers as vague.

## Submission · Godspeed and UCLA / MAILS

**7 interactions.** N counts participants. The coefficient b, standard error SE and raw p refer to the new reference fit. A positive b means that the informative versus vague log odds contrast increases as the moderator increases.

| Measure | Code | N | b | SE | p | q old | q 21 | q 25 | q S | Flag |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Anthropomorphism | Any | 313 | 0.0804 | 0.1140 | .4809 | .6493 | .6494 | .6494 | .6494 | – |
| Animacy | Any | 313 | 0.1843 | 0.1135 | .1046 | .5228 | .5229 | .5229 | .5229 | – |
| Likeability | Any | 312 | 0.0731 | 0.1135 | .5196 | .6493 | .6494 | .6494 | .6494 | – |
| Intelligence | Any | 313 | 0.1388 | 0.1148 | .2265 | .5660 | .5663 | .5663 | .5663 | – |
| Safety | Any | 313 | 0.0162 | 0.1142 | .8875 | .8876 | .8875 | .8875 | .8875 | – |
| UCLA | Any | 313 | 0.0355 | 0.1113 | .7496 | .7503 | .7496 | .7496 | .7496 | – |
| MAILS | Any | 311 | -0.0423 | 0.1155 | .7144 | .7503 | .7496 | .7496 | .7496 | – |

**q** is the adjusted p value. Old refers to version 1.2.0. S uses simpler models for Disagree and Divert occurrence. Flag gives the integration orders with a boundary warning. For composition, all three new columns use the same GEE fit.

## Occurrence · Godspeed

**25 interactions.** N counts participants. The coefficient b, standard error SE and raw p refer to the new reference fit. A positive b means that the informative versus vague log odds contrast increases as the moderator increases.

| Measure | Code | N | b | SE | p | q old | q 21 | q 25 | q S | Flag |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Anthropomorphism | Ask | 313 | -0.0451 | 0.1178 | .7020 | .9155 | .9136 | .9136 | .9136 | – |
| Anthropomorphism | Reask | 313 | -0.9488 | 0.5407 | .0793 | .5102 | .4434 | .4435 | .4434 | – |
| Anthropomorphism | Disagree | 313 | 0.5309 | 0.3288 | .1064 | .5117 | .4434 | .4435 | .4434 | 21 / 25 |
| Anthropomorphism | Explain | 313 | -0.2786 | 0.3495 | .4254 | .9155 | .9136 | .9136 | .8797 | – |
| Anthropomorphism | Divert | 313 | -0.1196 | 0.2128 | .5740 | .9155 | .9136 | .9136 | .8797 | 21 / 25 |
| Animacy | Ask | 313 | 0.0183 | 0.1186 | .8771 | .9155 | .9136 | .9136 | .9136 | – |
| Animacy | Reask | 313 | -0.7611 | 0.4661 | .1025 | .5102 | .4434 | .4435 | .4434 | – |
| Animacy | Disagree | 313 | 0.7554 | 0.3274 | .0211 | .4693 | .4143 | .4145 | .4143 | 21 / 25 |
| Animacy | Explain | 313 | -0.0585 | 0.3204 | .8551 | .9155 | .9136 | .9136 | .9136 | – |
| Animacy | Divert | 313 | -0.1014 | 0.2147 | .6369 | .9155 | .9136 | .9136 | .8973 | 21 / 25 |
| Likeability | Ask | 312 | -0.0927 | 0.1170 | .4282 | .9155 | .9136 | .9136 | .8797 | – |
| Likeability | Reask | 312 | -0.1564 | 0.3668 | .6698 | .9155 | .9136 | .9136 | .9136 | – |
| Likeability | Disagree | 312 | 0.8007 | 0.3759 | .0331 | .4693 | .4143 | .4145 | .4143 | 21 / 25 |
| Likeability | Explain | 312 | -0.0876 | 0.2829 | .7568 | .9155 | .9136 | .9136 | .9136 | – |
| Likeability | Divert | 312 | -0.2636 | 0.2270 | .2456 | .8110 | .8067 | .8068 | .6454 | 21 / 25 |
| Intelligence | Ask | 313 | -0.0309 | 0.1170 | .7915 | .9155 | .9136 | .9136 | .9136 | – |
| Intelligence | Reask | 313 | -0.2261 | 0.3586 | .5284 | .9155 | .9136 | .9136 | .8973 | – |
| Intelligence | Disagree | 313 | 0.1819 | 0.3567 | .6102 | .9155 | .9136 | .9136 | .8973 | 21 |
| Intelligence | Explain | 313 | -0.1584 | 0.2954 | .5918 | .9155 | .9136 | .9136 | .8973 | – |
| Intelligence | Divert | 313 | -0.3767 | 0.2244 | .0932 | .5102 | .4434 | .4435 | .4434 | 21 / 25 |
| Safety | Ask | 313 | 0.0010 | 0.1171 | .9929 | .9922 | .9929 | .9929 | .9929 | – |
| Safety | Reask | 313 | 0.2854 | 0.3457 | .4090 | .9155 | .9136 | .9136 | .8797 | – |
| Safety | Disagree | 313 | 0.0737 | 0.3576 | .8367 | .9155 | .9136 | .9136 | .9136 | – |
| Safety | Explain | 313 | 0.2188 | 0.2883 | .4478 | .9155 | .9136 | .9136 | .8797 | – |
| Safety | Divert | 313 | -0.2528 | 0.2235 | .2581 | .8110 | .8067 | .8068 | .8502 | 21 / 25 |

**q** is the adjusted p value. Old refers to version 1.2.0. S uses simpler models for Disagree and Divert occurrence. Flag gives the integration orders with a boundary warning. For composition, all three new columns use the same GEE fit.

## Occurrence · UCLA / MAILS

**10 interactions.** N counts participants. The coefficient b, standard error SE and raw p refer to the new reference fit. A positive b means that the informative versus vague log odds contrast increases as the moderator increases.

| Measure | Code | N | b | SE | p | q old | q 21 | q 25 | q S | Flag |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| UCLA | Ask | 313 | 0.0729 | 0.1143 | .5238 | .7487 | .7482 | .7482 | .7482 | – |
| UCLA | Reask | 313 | 0.3683 | 0.3451 | .2858 | .5682 | .5716 | .5716 | .5716 | – |
| UCLA | Disagree | 313 | 0.2953 | 0.3435 | .3899 | .6831 | .6499 | .6499 | .6493 | – |
| UCLA | Explain | 313 | -0.4038 | 0.3125 | .1963 | .5423 | .5399 | .5399 | .5399 | – |
| UCLA | Divert | 313 | 0.0517 | 0.2028 | .7989 | .9269 | .9303 | .9303 | .9506 | 21 / 25 |
| MAILS | Ask | 311 | -0.1468 | 0.1186 | .2160 | .5423 | .5399 | .5399 | .5399 | – |
| MAILS | Reask | 311 | -0.0453 | 0.3650 | .9012 | .9269 | .9303 | .9303 | .9506 | – |
| MAILS | Disagree | 311 | 0.8168 | 0.4365 | .0613 | .5423 | .5399 | .5399 | .5399 | 21 / 25 |
| MAILS | Explain | 311 | 0.4436 | 0.3020 | .1419 | .5423 | .5399 | .5399 | .5399 | – |
| MAILS | Divert | 311 | 0.0199 | 0.2271 | .9303 | .9269 | .9303 | .9303 | .9506 | 21 / 25 |

**q** is the adjusted p value. Old refers to version 1.2.0. S uses simpler models for Disagree and Divert occurrence. Flag gives the integration orders with a boundary warning. For composition, all three new columns use the same GEE fit.

## Composition · Godspeed

**25 interactions.** N counts participants. The coefficient b, standard error SE and raw p refer to the new reference fit. A positive b means that the informative versus vague log odds contrast increases as the moderator increases.

| Measure | Code | N | b | SE | p | q old | q 21 | q 25 | q S | Flag |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Anthropomorphism | Ask | 276 | 0.0322 | 0.1589 | .8393 | .8742 | .8742 | .8742 | .8742 | – |
| Anthropomorphism | Reask | 276 | -0.8742 | 0.3168 | .0058 | .0900 | .0900 | .0900 | .0900 | – |
| Anthropomorphism | Disagree | 276 | 0.5057 | 0.3568 | .1564 | .6519 | .6519 | .6519 | .6519 | – |
| Anthropomorphism | Explain | 276 | -0.2386 | 0.2192 | .2764 | .7298 | .7298 | .7298 | .7298 | – |
| Anthropomorphism | Divert | 276 | -0.2198 | 0.2086 | .2919 | .7298 | .7298 | .7298 | .7298 | – |
| Animacy | Ask | 276 | -0.0489 | 0.1662 | .7685 | .8733 | .8733 | .8733 | .8733 | – |
| Animacy | Reask | 276 | -0.7522 | 0.2951 | .0108 | .0900 | .0900 | .0900 | .0900 | – |
| Animacy | Disagree | 276 | 0.6664 | 0.3069 | .0299 | .1869 | .1869 | .1869 | .1869 | – |
| Animacy | Explain | 276 | -0.1256 | 0.2351 | .5931 | .7804 | .7804 | .7804 | .7804 | – |
| Animacy | Divert | 276 | -0.2576 | 0.2085 | .2167 | .7298 | .7298 | .7298 | .7298 | – |
| Likeability | Ask | 276 | -0.1323 | 0.1553 | .3943 | .7584 | .7584 | .7584 | .7584 | – |
| Likeability | Reask | 276 | -0.1399 | 0.2459 | .5696 | .7804 | .7804 | .7804 | .7804 | – |
| Likeability | Disagree | 276 | 0.7904 | 0.2996 | .0083 | .0900 | .0900 | .0900 | .0900 | – |
| Likeability | Explain | 276 | -0.1607 | 0.2700 | .5517 | .7804 | .7804 | .7804 | .7804 | – |
| Likeability | Divert | 276 | -0.1274 | 0.2309 | .5812 | .7804 | .7804 | .7804 | .7804 | – |
| Intelligence | Ask | 276 | -0.1042 | 0.1485 | .4831 | .7804 | .7804 | .7804 | .7804 | – |
| Intelligence | Reask | 276 | -0.2478 | 0.2737 | .3653 | .7584 | .7584 | .7584 | .7584 | – |
| Intelligence | Disagree | 276 | 0.1441 | 0.2974 | .6281 | .7851 | .7851 | .7851 | .7851 | – |
| Intelligence | Explain | 276 | -0.0769 | 0.2512 | .7594 | .8733 | .8733 | .8733 | .8733 | – |
| Intelligence | Divert | 276 | -0.3417 | 0.2315 | .1400 | .6519 | .6519 | .6519 | .6519 | – |
| Safety | Ask | 276 | -0.0247 | 0.1647 | .8808 | .8808 | .8808 | .8808 | .8808 | – |
| Safety | Reask | 276 | 0.2707 | 0.3068 | .3776 | .7584 | .7584 | .7584 | .7584 | – |
| Safety | Disagree | 276 | 0.0680 | 0.3323 | .8377 | .8742 | .8742 | .8742 | .8742 | – |
| Safety | Explain | 276 | 0.3337 | 0.3052 | .2742 | .7298 | .7298 | .7298 | .7298 | – |
| Safety | Divert | 276 | -0.1388 | 0.1889 | .4625 | .7804 | .7804 | .7804 | .7804 | – |

**q** is the adjusted p value. Old refers to version 1.2.0. S uses simpler models for Disagree and Divert occurrence. Flag gives the integration orders with a boundary warning. For composition, all three new columns use the same GEE fit.

## Composition · UCLA / MAILS

**10 interactions.** N counts participants. The coefficient b, standard error SE and raw p refer to the new reference fit. A positive b means that the informative versus vague log odds contrast increases as the moderator increases.

| Measure | Code | N | b | SE | p | q old | q 21 | q 25 | q S | Flag |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| UCLA | Ask | 276 | 0.0608 | 0.1262 | .6299 | .8998 | .8998 | .8998 | .8998 | – |
| UCLA | Reask | 276 | 0.2377 | 0.2123 | .2629 | .5259 | .5259 | .5259 | .5259 | – |
| UCLA | Disagree | 276 | 0.1501 | 0.2708 | .5795 | .8998 | .8998 | .8998 | .8998 | – |
| UCLA | Explain | 276 | -0.3907 | 0.2292 | .0883 | .2944 | .2944 | .2944 | .2944 | – |
| UCLA | Divert | 276 | -0.0491 | 0.1869 | .7926 | .9054 | .9054 | .9054 | .9054 | – |
| MAILS | Ask | 274 | -0.2177 | 0.1583 | .1692 | .4230 | .4230 | .4230 | .4230 | – |
| MAILS | Reask | 274 | -0.0049 | 0.3137 | .9875 | .9875 | .9875 | .9875 | .9875 | – |
| MAILS | Disagree | 274 | 0.8810 | 0.3790 | .0201 | .1363 | .1363 | .1363 | .1363 | – |
| MAILS | Explain | 274 | 0.5250 | 0.2378 | .0273 | .1363 | .1363 | .1363 | .1363 | – |
| MAILS | Divert | 274 | -0.0498 | 0.2124 | .8148 | .9054 | .9054 | .9054 | .9054 | – |

**q** is the adjusted p value. Old refers to version 1.2.0. S uses simpler models for Disagree and Divert occurrence. Flag gives the integration orders with a boundary warning. For composition, all three new columns use the same GEE fit.
