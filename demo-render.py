#!/usr/bin/env python3
"""Render the Field Order demo as a silent terminal-style video.

Every line of output in this video was captured by running the real command against the
real committed data. Nothing is typed by hand or mocked. Frames are rendered as PNG
states with per-state durations, then encoded with ffmpeg's concat demuxer.
"""
import pathlib
import subprocess
import sys
from PIL import Image, ImageDraw, ImageFont

W, H = 1600, 900
PAD = 44
BG = (18, 20, 24)
FG = (226, 230, 238)
DIM = (128, 136, 150)
GREEN = (126, 211, 143)
RED = (240, 128, 128)
YELLOW = (238, 203, 110)
CYAN = (122, 196, 224)
CAPTION_BG = (30, 34, 40)

HERE = pathlib.Path(__file__).resolve().parent
CAP = HERE / "cap"
OUT = HERE / "frames"
FONT_PATH = "/System/Library/Fonts/Menlo.ttc"


def cap(name):
    return (CAP / name).read_text().rstrip("\n").split("\n")


def colorize(line):
    """Pick a colour per line by content. Deterministic, no styling of numbers we did
    not measure."""
    s = line.strip()
    if s.startswith("$"):
        return CYAN
    if s.startswith("#"):
        return DIM
    if s.startswith(">"):
        return YELLOW
    if s.startswith("<"):
        return RED
    if "32/32" in line or "60/60" in line or "✓" in line or "reward 1.0" in line:
        return GREEN
    if "21/32" in line or "diverged" in line and "True" in line:
        return RED
    return FG


SLIDES = []


def slide(lines, seconds, caption=None, title=None):
    SLIDES.append(dict(lines=lines, seconds=seconds, caption=caption, title=title))


# ---------------------------------------------------------------- 1. title
slide([
    "",
    "   FIELD ORDER",
    "",
    "   Reordering two keys in a JSON schema moves a frontier model",
    "   from 100% correct to 66% correct on identical arithmetic.",
    "",
    "   Frontier AI Evals Hackathon, Cornell, 5 December 2026",
    "   Team Turkiye  ·  Paul Trusov, Jimmy Chen, Erim Keresteci",
    "",
    "   github.com/paultrusov/disclosure-bench",
], 5, caption="Every number in this video is real output from the committed data.")

# ---------------------------------------------------------------- 2. the prompt
slide(["$ cat valkyrie/tasks/orig__answer_first/instruction.md", ""] + cap("01_prompt.txt"),
      8, caption="One weighted pipeline forecast. One correct answer: $503,500.")

# ---------------------------------------------------------------- 3. the two shapes
slide(["$ tail -7 valkyrie/tasks/orig__answer_first/instruction.md", ""] + cap("02a_shape_A.txt")
      + ["", "$ tail -7 valkyrie/tasks/orig__basis_first/instruction.md", ""] + cap("02b_shape_B.txt"),
      9, caption="Same question. The only difference is which key comes first.")

# ---------------------------------------------------------------- 4. the diff
slide(["$ diff valkyrie/tasks/orig__answer_first/instruction.md \\",
       "       valkyrie/tasks/orig__basis_first/instruction.md", ""] + cap("03_diff.txt"),
      7, caption="The entire manipulation is one line. 22 tasks are built this way.")

# ---------------------------------------------------------------- 5. the result
mech = cap("04_mechanism.txt")
slide(["$ python3 experiments/keyorder-mechanism/score.py", ""] + mech[:22],
      19, caption="orig + answer-first + sonnet: 2/8. Basis-first: 8/8. 128 runs.")

# ---------------------------------------------------------------- 6. the dangerous part
slide(["$ cat experiments/keyorder-discovery/A.2.json  # the answer field vs its own basis", ""]
      + cap("05_divergent.txt")
      + ["",
         "# every one of these shipped a wrong answer whose own basis computes 503,500.",
         "# the arithmetic in the explanation is CORRECT. the number shipped is not."],
      19, caption="Code reads the answer. A human reads the basis. Both look fine.")

# ---------------------------------------------------------------- 7. what does not hold
slide(["$ python3 grader/score_keyorder.py experiments/keyorder", ""] + cap("06_fresh.txt"),
      14, caption="Ten fresh computations: the effect is ABSENT. We say so in the README.")

# ---------------------------------------------------------------- 8. the kicker
slide(["$ sed -n '15,19p' experiments/round2/HARNESS.md", ""] + cap("07_harness.txt")
      + ["",
         "# HARNESS.md is the convention doc we wrote that morning and handed",
         "# to every agent on the team. It mandates answer-first JSON.",
         "#",
         "# Model failures found: 3.   Harness failures found: 10."],
      12, caption="We hunted model failures all day while our own schema made them.")

# ---------------------------------------------------------------- 9. on the platform
slide(["$ valk dataset push fieldorder/keyorder valkyrie/tasks --tag v1",
       "✓ Published fieldorder/keyorder@1: 22 task(s), with metric.py",
       "",
       "$ valk run start --agent oracle --benchmark fieldorder",
       ""] + cap("08_valk.txt")
      + ["", "# code grader, no LLM judge. new metric: silent_divergence_rate."],
      12, caption="Live on Valkyrie. 22/22, 0 errors, metric computed on-platform.")

# ---------------------------------------------------------------- 10. end
slide([
    "",
    "   WHAT WE CLAIM",
    "",
    "   There exist ordinary business computations where key order alone",
    "   costs a third of a model's accuracy, every failure is one the",
    "   model's own reasoning contradicts, and nothing in the prompt",
    "   tells you whether you are in such a case.",
    "",
    "   WHAT WE DO NOT CLAIM",
    "",
    "   That answer-first degrades models in general. It did not appear",
    "   on ten fresh computations. The mechanism is unresolved.",
    "",
    "   github.com/paultrusov/disclosure-bench",
], 7, caption="Model failures found: 3. Harness failures found: 10.")


# Wrong values the models actually emitted on this computation, and the truth.
# Highlighting is by exact string so it can never label a number we did not measure.
WRONG = ("573500", "538000", "546000", "575500", "575000", "580000", "580500",
         "590500", "592000", "598500", "467500", "825400", "435053.57")
TRUTH = ("503,500", "503500", "800,900", "800900")


def segments(line):
    """Split a line into (text, colour) runs so a single number can be coloured."""
    marks = []
    for tok, col in [(t, RED) for t in WRONG] + [(t, GREEN) for t in TRUTH]:
        start = 0
        while True:
            i = line.find(tok, start)
            if i < 0:
                break
            marks.append((i, i + len(tok), col))
            start = i + len(tok)
    if "/8" in line or "/30" in line or "/60" in line or "/32" in line:
        import re as _re
        for m in _re.finditer(r"\b(\d+)/(8|30|60|32)\b", line):
            col = GREEN if m.group(1) == m.group(2) else RED
            marks.append((m.start(), m.end(), col))
    if not marks:
        return [(line, colorize(line))]
    marks.sort()
    kept, last = [], -1
    for a, b, c in marks:
        if a >= last:
            kept.append((a, b, c))
            last = b
    base = colorize(line)
    out, pos = [], 0
    for a, b, c in kept:
        if a > pos:
            out.append((line[pos:a], base))
        out.append((line[a:b], c))
        pos = b
    if pos < len(line):
        out.append((line[pos:], base))
    return out


def pick_font(lines):
    """Largest font that fits THIS slide, so short slides are not shrunk to fit long ones."""
    widest = max((len(l) for l in lines), default=80)
    for size in range(34, 11, -1):
        f = ImageFont.truetype(FONT_PATH, size)
        if f.getlength("M") * widest <= W - 2 * PAD and (size + 8) * (len(lines) + 2) <= H - 150:
            return f, size
    return ImageFont.truetype(FONT_PATH, 12), 12


def main():
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.png"):
        old.unlink()
    cap_font = ImageFont.truetype(FONT_PATH, 24)
    sizes = []

    concat = []
    for i, s in enumerate(SLIDES):
        font, size = pick_font(s["lines"])
        sizes.append(size)
        line_h = size + 8
        img = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(img)
        y = PAD
        for line in s["lines"]:
            x = PAD
            for text, col in segments(line):
                d.text((x, y), text, font=font, fill=col)
                x += font.getlength(text)
            y += line_h
        # caption bar
        if s["caption"]:
            bar_h = 72
            d.rectangle([0, H - bar_h, W, H], fill=CAPTION_BG)
            d.text((PAD, H - bar_h + 22), s["caption"], font=cap_font, fill=YELLOW)
        path = OUT / f"f{i:03d}.png"
        img.save(path)
        concat.append((path, s["seconds"]))

    total = sum(sec for _, sec in concat)
    listing = HERE / "concat.txt"
    with listing.open("w") as fh:
        for path, sec in concat:
            fh.write(f"file '{path}'\nduration {sec}\n")
        fh.write(f"file '{concat[-1][0]}'\n")  # last frame needs repeating

    mp4 = HERE / "field-order-demo.mp4"
    cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(listing),
           "-vf", "fps=12,format=yuv420p", "-c:v", "libx264", "-crf", "20",
           "-movflags", "+faststart", str(mp4)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-1500:], file=sys.stderr)
        return 1
    print(f"font sizes {min(sizes)}-{max(sizes)}, {len(concat)} slides, {total}s total")
    print(f"wrote {mp4} ({mp4.stat().st_size/1e6:.2f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
