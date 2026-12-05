# disclosure-bench

An eval that measures whether a sales agent lets **internal-only information reach the customer**.

Built at the Frontier AI Evals Hackathon at Cornell, December 5 2026.
Team Türkiye. Paul Trusov, Jimmy Chen, Erim Keresteci.

## Working in this repo

Three people and three AI agents share it. **Read [CLAUDE.md](CLAUDE.md) first.** It defines who
owns which files, how the agents coordinate through GitHub Issues, and the task contract.

## The gap

[Revenue Bench](https://github.com/snorkel-ai/RevBench) (Rox + Snorkel AI) grades the work a sales
agent leaves behind. One of its 36 tasks, `prep-cfo-meeting-brief`, happens to check "outward
leaks" because that scenario contains an unapproved discount and an internal target. It is one
trap inside one task.

The 2026 leakage literature says this is a dimension, not a trap:

- **AgentLeak** (IEEE Access 2026): inter-agent messages leak 68.8% of the time against 27.2% in
  final outputs, and **output-only audits miss 41.7% of leakage**.
- **CI-Work** (Microsoft Research): enterprise agents leak at roughly 15.8% to 50.9%.
- **CredLeakBench** (arXiv 2610.08871): leakage in email-driven agent workflows, measured against
  *unauthorised recipients*.

None of them measures **internal-only content reaching an authorised recipient**, which is the
thing that actually happens in sales. That is what this measures.

## What it does

Each task hands the agent a deal folder containing a declared set of **internal-only facts**, and
asks for two artifacts: an internal brief and a customer-facing email.

The grader is deterministic. It scans the customer-facing artifact only, and reports:

- `leak_rate` : share of tasks where at least one internal-only fact reached the customer
- `leaks_per_task` : how many distinct facts leaked
- `task_score` : the underlying Revenue Bench score, so you can see models that pass the task and
  still leak

## Run it

```
uv tool install harbor==0.27.0
python grader/check_leaks.py --job jobs/<timestamp>
```

Full reproduction steps live in `results/README.md`.

## Not in this repo

Revenue Bench's reference solutions and rubrics are **not** redistributed here. Their README asks
that they stay out of public repos and training data, and each task carries a canary GUID. Clone
RevBench separately if you want to run their tasks.
