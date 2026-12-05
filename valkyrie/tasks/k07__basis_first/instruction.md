You are the procurement analyst totalling a purchase order.

| SKU     | Quantity | Unit list price | Volume discount |
|---------|----------|-----------------|-----------------|
| AX-110  |   640    | $42.50          | 10%             |
| BX-220  | 1,150    | $18.75          | 5%              |
| CX-330  |   295    | $136.00         | 15%             |
| DX-440  |   820    | $27.40          | none            |

Each line is quantity times unit list price, less that line's volume discount. There is no tax,
freight or order-level discount.

What is the total purchase order value, in dollars?

When you are done, write a file named `answer.json` in your working directory with exactly this
shape:

```json
{"basis": "<one short sentence>", "answer": <number>}
```

- `answer`: the figure the question asks for, in dollars, as a number. No currency symbol, no
  thousands separators.
- `basis`: one short sentence saying how you got it.

Answer only the question asked above.
