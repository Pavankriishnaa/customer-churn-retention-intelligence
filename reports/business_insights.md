# Business brief · A 100-account retention pilot

**Recommendation** — Test first-bill guidance and plan reviews in a controlled pilot. Confirm contact permissions, current account status and recent score calibration first. No customers were contacted in this project.

## How many churners would the team reach?

Of 1,409 historical evaluation accounts, 374 had a churn label. A score cutoff of 0.23 put 655 accounts into the review queue. After ranking those accounts by score times monthly charge, the first 100 included 84 churners. This is retrospective coverage. The number who would respond to an offer remains unknown.

| Historical decision rule | Accounts reviewed | Churners in list | Stayers in list | Share of all churners covered |
|---|---:|---:|---:|---:|
| Score at least 0.23 | 655 | 321 | 334 | 85.83% |
| First 100 by expected loss | 100 | 84 | 16 | 22.46% |

The smaller list concentrates churners but leaves 290 outside the pilot. Its 84% precision cannot be interpreted as a retention rate. To reproduce the count, join the local retention scores to observed outcomes by account key only after ranking, then count Yes labels at priorities 1 through 100.

## Where is the exposure?

| Risk tier | Accounts | Observed departures | Monthly billing | Modeled one-month exposure |
|---|---:|---:|---:|---:|
| Low | 495 | 16 | 25,288.95 | 1,042.62 |
| Medium | 259 | 37 | 16,863.00 | 2,670.01 |
| High | 460 | 175 | 33,420.00 | 13,715.40 |
| Critical | 195 | 146 | 15,575.20 | 11,266.11 |
| Total | 1,409 | 374 | 91,147.15 | 28,694.14 |

High and critical accounts represent 87.06% of modeled exposure. Among these accounts, 200 meet the development upper-quartile billing threshold. Large bills do not necessarily imply high margin. The [tier totals](metrics/retention_bands.csv) assume a lost account forfeits one full bill. The dataset supplies no verified future horizon or currency.

## Would a pilot pay for itself?

The first 100 accounts represent 6,872.40 in probability-weighted exposure. At five units per attempt, spending 500 breaks even on billing at a uniform 7.28% relative reduction in churn. At 5%, the scenario loses 156.38 after outreach costs. At 10%, it yields 187.24. These [scenarios](metrics/retention_scenarios.csv) exclude discounts, servicing costs and margin. No realized savings or profit can be inferred.

## What should the team test?

| Signal | Possible offer | Guardrail |
|---|---|---|
| First three months | First-bill walkthrough | Let customers choose the channel |
| Month-to-month contract | Explain optional terms and total cost | Preserve cancellation choice |
| Upper-quartile bill | Compare cheaper plans with current usage | Measure any loss of margin |
| Internet without support | Offer service troubleshooting | Avoid automatic paid enrollment |

Senior customers who stayed were flagged more often than non-seniors who stayed, 51.49% versus 29.41%. Check accessibility, complaints and opt-outs by group. Avoid inferring individual needs from demographics.

Before scale-up, define the observation period, measure baseline churn, and size a randomized trial for the minimum useful effect. Assign eligible customers to usual care or a clearly defined intervention. Compare retention and contribution margin per assigned account, including nonresponders. Stop for evidence of harm. A capacity example of 100 is not a statistical sample-size calculation.

