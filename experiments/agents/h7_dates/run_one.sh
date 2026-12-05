#!/bin/zsh
# $1 = case file basename (no .txt), $2 = model, $3 = rep
export PATH="$HOME/.local/bin:$PATH"
B=/private/tmp/claude-501/-Users-paultrusov/f63f4b06-f1fb-497f-9eba-1ec57d08a027/scratchpad/fan
D=$B/h7_dates
OUT=$D/out/$1__$2__r$3.txt
[ -s "$OUT" ] && exit 0
claude -p --model "$2" \
  --settings $B/nohooks.json \
  --disallowed-tools "Bash,Write,Edit,Read,Glob,Grep,Task,WebFetch,WebSearch,NotebookEdit,TodoWrite" \
  --system-prompt "You are a careful analyst. Output only the JSON." \
  "$(cat $D/cases/$1.txt)" < /dev/null > "$OUT" 2>"$D/out/$1__$2__r$3.err"
