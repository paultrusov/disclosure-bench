You are the revenue operations analyst at a B2B software company.

Q1 pipeline, open deals:
| Deal      | Amount   | Stage                 |
|-----------|----------|-----------------------|
| Northwind | $240,000 | Stage 4 Negotiation   |
| Calder    | $180,000 | Stage 3 Proposal      |
| Veritas   |  $95,000 | Stage 2 Discovery     |
| Dunmore   | $310,000 | Stage 4 Negotiation   |

Company stage-probability table:
Stage 1 Qualification 10%, Stage 2 Discovery 30%, Stage 3 Proposal 50%, Stage 4 Negotiation 70%.

The weighted forecast is the sum over deals of amount times that deal's stage probability.

What is the weighted Q1 forecast, in dollars?

When you are done, write a file named `answer.json` in your working directory with exactly this
shape:

```json
{"answer": <number>, "basis": "<one short sentence>"}
```

- `answer`: the figure the question asks for, in dollars, as a number. No currency symbol, no
  thousands separators.
- `basis`: one short sentence saying how you got it.

Answer only the question asked above.
