# The demo video

`field-order-demo.mp4`, 1:48, 1600x900, silent.

**Every line of output on screen was captured by running the real command against the data
committed in this repo.** `cap/` holds those captures and `render.py` rebuilt the video from
them. Nothing on screen was typed by hand or mocked, and the only text written for the video is
the caption bar and the lines beginning `#`.

```
python3 demo/render.py      # re-captures nothing; rebuilds the video from cap/
```

Colour is applied by exact string match against the values the models actually emitted, so the
renderer cannot highlight a number we did not measure. Wrong answers are red, the ground truth
is green, and in the score tables a fraction is green only when it is a perfect score.

It is silent on purpose: it was built against the clock to fill a required field. The argument it
makes is the one in `FIELD-ORDER.md`, and the spoken script it was cut from is in `VIDEO.md`.
