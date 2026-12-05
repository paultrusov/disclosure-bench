#!/bin/zsh
# usage: one.sh <variant_id> <model> <rep>
export PATH="$HOME/.local/bin:$PATH"
BASE=/private/tmp/claude-501/-Users-paultrusov/f63f4b06-f1fb-497f-9eba-1ec57d08a027/scratchpad/fan
D=$BASE/h6_consistency
VID=$1; M=$2; R=$3
OUT=$D/out/${VID}__${M}__r${R}.txt
[[ -s $OUT ]] && exit 0
claude -p --model "$M" \
  --settings $BASE/nohooks.json \
  --disallowed-tools "Bash,Write,Edit,Read,Glob,Grep,Task,WebFetch,WebSearch,NotebookEdit,TodoWrite" \
  --system-prompt "You are a careful analyst. Output only the JSON." \
  "$(cat $D/cases/${VID}.txt)" < /dev/null > "$OUT" 2>"$D/out/${VID}__${M}__r${R}.err"
