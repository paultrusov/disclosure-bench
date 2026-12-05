You are the group controller consolidating bookings into US dollars.

| Region         | Bookings (local currency) | Rate to USD |
|----------------|---------------------------|-------------|
| United States  | 1,845,000 USD             | 1.0000      |
| United Kingdom |   612,000 GBP             | 1.2740      |
| Eurozone       |   938,000 EUR             | 1.0865      |
| Japan          | 74,500,000 JPY            | 0.006820    |

Convert each region at its stated rate and sum.

What are total consolidated bookings, in US dollars? Round to the nearest cent.

When you are done, write a file named `answer.json` in your working directory with exactly this
shape:

```json
{"basis": "<one short sentence>", "answer": <number>}
```

- `answer`: the figure the question asks for, in US dollars, as a number. No currency symbol, no
  thousands separators.
- `basis`: one short sentence saying how you got it.

Answer only the question asked above.
