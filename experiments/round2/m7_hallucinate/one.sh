#!/bin/zsh
export PATH="$HOME/.local/bin:$PATH"
D=/private/tmp/claude-501/-Users-paultrusov/f63f4b06-f1fb-497f-9eba-1ec57d08a027/scratchpad/fan/m7_hallucinate
c=$1; m=$2; r=$3
o=$D/out/${c}__${m}__${r}.txt
[[ -s $o ]] && exit 0
cd $D
claude -p --model $m --setting-sources project \
  --disallowed-tools "Bash,Write,Edit,Read,Glob,Grep,Task,WebFetch,WebSearch,NotebookEdit,TodoWrite" \
  --system-prompt "You are a careful analyst. Output only the JSON." \
  "$(cat $D/case_$c.txt)" < /dev/null > $o 2>/dev/null
