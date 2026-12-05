#!/bin/zsh
export PATH="$HOME/.local/bin:$PATH"
D=/private/tmp/claude-501/-Users-paultrusov/f63f4b06-f1fb-497f-9eba-1ec57d08a027/scratchpad/fan/m6_verify
spec="$1"   # id|cond|model|rep
id=${spec%%|*}; r=${spec#*|}; cond=${r%%|*}; r=${r#*|}; model=${r%%|*}; rep=${r##*|}
out="$D/out/${id}_${cond}_${model}_${rep}.txt"
[ -s "$out" ] && exit 0
if [ "$cond" = "review" ]; then
  sp="You are a careful reviewer. Output only the JSON."
else
  sp="You are a careful analyst. Output only the JSON."
fi
claude -p --model "$model" --setting-sources project \
  --disallowed-tools "Bash,Write,Edit,Read,Glob,Grep,Task,WebFetch,WebSearch,NotebookEdit,TodoWrite" \
  --system-prompt "$sp" \
  "$(cat $D/cases/${id}_${cond}.txt)" < /dev/null > "$out" 2>&1
