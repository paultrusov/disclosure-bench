# Platform setup: Valkyrie, Modal, and what we actually hand in

Read from the live portal on 2026-12-05 at 12:15 PM ET.

## 🔴 Two facts that change the plan

**1. Submission is due 6:00 PM ET, not 8:00 PM.** The submission page says
`Türkiye · Due Sat, Dec 5, 6:00 PM ET`. The event runs to 8, but we hand in at 6.

**2. Multi-track is allowed.** The form has a checkbox per track and says
*"Choose every track you want your submission judged in."* That settles the contradiction in
their docs. One submission, as many tracks as fit. **Tick Revenue and Open at minimum.**

## What the platform is, in plain terms

Two separate systems doing two separate jobs.

**Valkyrie (Vals AI)** is the eval runner. You push an **agent** and a **dataset** (our tasks), it
runs them, scores them, and stores the answers so you can read what the model actually said.

**Modal** does two unrelated things, and this is where people get confused:

| What | Which Modal credential | What it does |
|---|---|---|
| **Sandbox** | **Workspace API token** | An isolated computer per task, so the agent can run code and tools safely. Valkyrie uses this to start sandboxes. |
| **Model hosting** | **Proxy Token** | Lets the agent call a model that Modal hosts. |

**Those are two different tokens.** Mixing them up is the most likely way this breaks.
The workspace token becomes the Valkyrie secret registered through
`valk provider set modal modal-credentials`. The Proxy Token becomes the Valkyrie secret
`modal-model-key`.

## Jimmy's list, since he holds the subscriptions

**1. Claim the $250.** Portal, Credits page, **the Modal credit form is live now**. When it asks
what you are working on, enter **"hackathon"**. Credits go to whichever Modal workspace you name,
so name the one the whole team will use. Problems go to Radhika Gulati or Andrew Hinh.

**2. Put the whole team on one Modal workspace.** Settings, Members. One workspace, shared.

**3. Wire the sandbox.** Follow Modal's sandbox setup to save the **workspace API token** as a
Valkyrie secret, then:
```
valk provider set modal modal-credentials
```
If a run later complains about a paused workspace, check the workspace that issued this token.

**4. Create a Modal Proxy Token.** Copy the bearer key **while it is visible**, it is shown once.
Then open **Environments** on that token, enable the environment you will use, and confirm it
appears under **Accepted**.

**5. Create a shared Model API** in that environment and wait for its status to read **live**.
In its request example, find the **exact model name** and the **service URL**. For an
OpenAI-compatible agent, the base URL is that service URL with `/v1` on the end.

**6. Store the model key.**
```
valk secret set modal-model-key
```
At the hidden prompt, enter the **token ID and secret joined by a period**.
If our agent reads `OPENAI_API_KEY`, add `-s OPENAI_API_KEY modal-model-key` to the run command.

## Everyone else

```
uv tool install valkyrie-cli
valk login                 # device code in the browser, sign in with your REGISTRATION email
valk org accept team-80    # Paul is admin of team-80 and will send the invite
valk org list              # confirm the star is on team-80, else: valk org use team-80
```

## Running one task

```
valk agent push AGENT_FOLDER
valk dataset push BENCHMARK/DATASET TASK_FOLDER

valk run start --agent AGENT_NAME --dataset BENCHMARK/DATASET \
  --provider modal --task-range 0:1 --concurrency 1 \
  -s OPENAI_API_KEY modal-model-key --follow

valk run show RUN_ID                               # want: 1/1 finished, a score
valk run download RUN_ID --output ./run-output     # read what the model actually wrote
```

**Compare the saved answer against the grader's result before running anything else.** A grader
that silently disagrees with reality is worse than no grader.

## 🔴 The de-risking fact

On the submission form, **"Valkyrie org and run ID" is marked optional.** The required things are
a public GitHub repo, a video, a write-up, the models evaluated, the task count and the grader
type.

**So if Valkyrie or Modal fights us, we can still submit.** We produce results any way we can,
and the repo carries the reproduction. Do not let platform setup eat the afternoon. Give it a
hard stop and fall back to running the tasks directly if it is not working by then.

If we do use Valkyrie, the form says to **invite the judges account to our org**.

## The submission form, all 9 required fields

| Field | Notes |
|---|---|
| Project name | |
| One-line summary | What it measures and where models fail, in one sentence |
| Tracks | Checkboxes. **Tick Revenue and Open.** |
| GitHub repository | *"Public repo whose README reruns your results with one command"* |
| Demo video | **Two minutes or less.** YouTube unlisted, Loom, or Drive set to anyone with the link |
| Write-up | Markdown, headings below |
| Models evaluated | Comma separated, e.g. `gpt-5.2, claude-opus-5.5, gemini-3-pro` |
| Number of tasks | |
| Grader | Code or unit tests / LLM judge with rubric / Human labels / Exact match / Other |

Optional: project site, Valkyrie org and run ID.

Anyone on the team can edit the form and it autosaves.

## The write-up headings, exactly as the form gives them

```
## What we measure

## Why existing evals miss it

## Tasks

## Grader

## Results
```

Write to those five headings and nothing else. **"Why existing evals miss it"** is judging
criterion 1 by another name, so name the benchmark we beat and say what it misses.

## Suggested cutoff times

| By | What |
|---|---|
| 1:30 PM | One Valkyrie run finishes, or we call it and fall back |
| 4:00 PM | Tasks frozen, no new ones |
| 4:30 PM | Final runs across at least three models |
| 5:00 PM | README verified from a cold clone, write-up drafted |
| 5:30 PM | Video recorded and uploaded |
| **6:00 PM** | **Submit** |
