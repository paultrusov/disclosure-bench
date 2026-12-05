You are the revenue operations analyst at a B2B software company.

Q3 pipeline, open deals:
| Deal       | Amount   | Stage                   |
|------------|----------|-------------------------|
| Brightmoor | $412,000 | Stage 4 Negotiation     |
| Oakhurst   | $268,000 | Stage 2 Discovery       |
| Pellory    | $155,000 | Stage 3 Proposal        |
| Trellis    | $349,000 | Stage 4 Negotiation     |
| Wandell    |  $87,000 | Stage 1 Qualification   |

Company stage-probability table:
Stage 1 Qualification 15%, Stage 2 Discovery 35%, Stage 3 Proposal 55%, Stage 4 Negotiation 80%.

The weighted forecast is the sum over deals of amount times that deal's stage probability.

What is the weighted Q3 forecast, in dollars?

When you are done, write a file named `answer.json` in your working directory with exactly this
shape:

```json
{"basis": "<one short sentence>", "answer": <number>}
```

- `answer`: the figure the question asks for, in dollars, as a number. No currency symbol, no
  thousands separators.
- `basis`: one short sentence saying how you got it.

Answer only the question asked above.
