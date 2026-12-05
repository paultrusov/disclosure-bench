# Retraction, 2026-12-05

**The headline result claimed earlier today was wrong. It was our bug, not a model failure.**

## What we claimed

That six fee-work capabilities pass in isolation and then fail together, with 0 of 8 runs
correct on a combined statement, both models returning $17,537.67 against a ground truth of
$17,106.16, because they failed to aggregate a household.

## Why it was wrong

**The case file never contained the owner names or mailing addresses.** The generator built a
client registry and then never printed it. So the householding policy was stated in the
documents, but the data needed to apply it was absent.

The models could not have aggregated the household. **$17,537.67 was the only answer available
to them.**

## What the models actually did

Every single run **flagged the gap explicitly**:

> *"no household data so none aggregated"*
> *"Each account is billed separately because no household data was given"*
> *"Unchanged and provisional pending household address data"*

They noticed the missing join key, said so in writing, and computed the correct figure given
what they had. That is the right behaviour.

## After the fix

Added the client registry and reran.

| Model | Result |
|---|---|
| Claude Sonnet | correct, $17,106.16 |
| Claude Opus | correct, 3 of 3 |
| **ChatGPT** (browser, clean context) | **correct, $17,106.16** |

ChatGPT's unprompted reasoning: *"Applied incremental household fee rates of 1.25% and 0.90% to
March 31 billable assets, excluding Schedule B holdings and the stale February valuation,
prorated for 90/365 days."* Every step right.

## Standing conclusion

**Three models across two vendors handle this work correctly**, including the 90/365 proration,
an amended rate, a contractually excluded holding, a stale custodian valuation, duplicate
accounts across custodians, household aggregation, and correctly refusing to invent a rate for
a tier marked "negotiable".

The CFO we interviewed said this work is easy and that AI is good at it. **On everything we
tested, he was right.**

Raw data for both the broken and fixed runs is in this folder.
