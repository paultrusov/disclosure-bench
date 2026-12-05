# Two-minute video: shot list and script

Screen recording with voice over. Target 1:50, hard ceiling 2:00. Six shots.
Say the year out loud nowhere; say the numbers.

---

### Shot 1. The prompt, 0:00 to 0:20

**On screen:** `experiments/keyorder-mechanism/cases/orig_A_null.txt`, scrolled so the whole
prompt fits. Then switch to `orig_B_null.txt`.

> "This is a weighted sales forecast. Four deals, a stage probability table, one correct answer:
> five hundred three thousand five hundred. Here is the same prompt again. Byte for byte
> identical, except for one thing."

### Shot 2. The diff, 0:20 to 0:35

**On screen:** run
`diff experiments/keyorder-mechanism/cases/orig_A_null.txt experiments/keyorder-mechanism/cases/orig_B_null.txt`

> "We swapped two keys in the JSON we asked for. Answer first, or reasoning first. That is the
> entire manipulation."

### Shot 3. The result, 0:35 to 1:00

**On screen:** run `python3 experiments/keyorder-mechanism/score.py`. Let the table land. Cursor
on the `orig / A / sonnet` rows, then the `orig / B / sonnet` rows.

> "Reasoning first, thirty-two out of thirty-two correct. Answer first, twenty-one out of
> thirty-two. Fisher exact, p equals zero point zero zero zero three five. Same model, same
> arithmetic, same prompt body."

### Shot 4. The dangerous part, 1:00 to 1:25

**On screen:** `cat experiments/keyorder-discovery/A.2.json` or the quoted block in
`FIELD-ORDER.md`. Highlight the two numbers in one line.

> "Now look at what a failure looks like. The answer field says five seventy-three five hundred.
> The basis field, written by the same model in the same breath, works the arithmetic correctly to
> five oh three five hundred. Ten out of ten failures are like this.
>
> Downstream code reads the answer field. A human reviewer reads the reasoning. They disagree, and
> both look fine. Nothing is flagged, and no model in any of those runs said it was unsure."

### Shot 5. What we will not claim, 1:25 to 1:45

**On screen:** run `python3 grader/score_keyorder.py experiments/keyorder`.

> "We replicated it on ten fresh computations written before anything ran. On those, it does not
> appear. Fifty-eight out of sixty against sixty out of sixty, no divergence either way. So we are
> not claiming answer-first makes models worse. We are claiming that there are ordinary business
> computations where key order alone costs a third of the accuracy, and nothing in the prompt tells
> you which ones."

### Shot 6. The kicker, 1:45 to 2:00

**On screen:** `experiments/round2/HARNESS.md`, scrolled to the line that mandates the JSON shape.

> "One last thing. This is the convention document we wrote this morning and handed to every agent
> on our team. It mandates answer-first JSON. We spent a day hunting model failures while our own
> output schema was manufacturing some of them. The format is not a formatting choice. Sometimes it
> is a correctness choice."

---

## Rules for the recording

- **Do not say "we discovered that LLMs can't do math."** That is not the finding and the data
  contradicts it. The models are strong; the schema moves them.
- **Do not round p away.** Say the number.
- **Say the bounded claim out loud** (shot 5). A judge who thinks we over-claimed will discount the
  whole thing; a judge who hears us bound it ourselves will trust the rest.
- Terminal at a large font. The numbers have to be readable at 720p.
- Upload unlisted to YouTube, or Drive set to anyone with the link, and paste the link in the form.
