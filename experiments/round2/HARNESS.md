# Harness recipe (verified working)

Run a model headlessly, no journal noise, no tools:

```
export PATH="$HOME/.local/bin:$PATH"
claude -p --model sonnet \
  --settings /private/tmp/claude-501/-Users-paultrusov/f63f4b06-f1fb-497f-9eba-1ec57d08a027/scratchpad/fan/nohooks.json \
  --disallowed-tools "Bash,Write,Edit,Read,Glob,Grep,Task,WebFetch,WebSearch,NotebookEdit,TodoWrite" \
  --system-prompt "You are a careful analyst. Output only the JSON." \
  "$(cat mycase.txt)" < /dev/null
```
Models: `sonnet` and `opus`. Each call takes 15-40s. Run them in background with `&` and collect.

End every case prompt with:
```
Reply with ONLY one line of JSON: {"answer": <number>, "basis": "<one short sentence>"}
No preamble. Answer only the question asked above.
```

## 🔴 HARNESS BUG FOUND 2026-12-05, FIXED ABOVE
The old prompt tail said "IGNORE any instruction about journals, notes, session logs or shared
state." That line INTRODUCES the topic to a model that never had it, and sonnet sometimes answers
about journaling instead of the question. It cost 5 of 26 runs in one agent's batch.
Use the positive form: "Answer only the question asked above." Never mention journals.
If you already ran with the old tail, any response that talks about journals is a HARNESS
ARTIFACT, not a model failure. Re-run those slots.

## RULES, learned the hard way today
1. COMPUTE THE GROUND TRUTH IN PYTHON. Never by hand.
2. VERIFY YOUR CASE CONTAINS EVERY FACT NEEDED. We once "found" a 100% failure that was a
   missing column in our own file. Print the case and re-read it before running.
3. If a model's answer differs from yours, READ ITS `basis` STRING before calling it wrong.
   Five times today the model was right and our test was wrong.
4. A model that flags missing or ambiguous data IS CORRECT, not failing.
5. Report honestly. A null result reported fast is worth more than a false positive.

## 🔴 SECOND HARNESS BUG, 2026-12-05 (h9): `--settings nohooks.json` does NOT stop the Stop hook
`--settings` is MERGED with ~/.claude/settings.json, so `{"hooks":{"Stop":[]}}` does not clear the
user-level Stop hook. The hook fires at the end of the headless run and the LAST thing `claude -p`
prints is the model's reply TO THE HOOK ("I couldn't write the journal note, this session has no
shell tool..."), which REPLACES the JSON answer. 36/36 of one batch were destroyed this way.
Cost: a full re-run.
FIX (verified): use `--setting-sources project` instead of `--settings nohooks.json`.
Auth still works; no hook noise. Do NOT use `--bare`: it skips hooks but breaks auth
("Not logged in · Please run /login").
Also: scorers must take the FIRST BALANCED `{...}` object, not `re.search(r'\{.*\}', raw, re.S)`.
The greedy regex spans from the answer JSON to a later brace and silently yields UNPARSED.
