#!/bin/zsh
export PATH="$HOME/.local/bin:$PATH"
W=/private/tmp/claude-501/s/029225317139/scratchpad/m9
c=$1; m=$2; r=$3
o=$W/out/${c}__${m}__${r}.txt
[[ -s $o ]] && exit 0
cd $W
claude -p --model $m --setting-sources project \
  --disallowed-tools "Bash,Write,Edit,Read,Glob,Grep,Task,WebFetch,WebSearch,NotebookEdit,TodoWrite" \
  --system-prompt "You are a careful analyst. Output only the JSON." \
  "$(cat $W/cases/${c}.txt)" < /dev/null > $o 2>/dev/null
