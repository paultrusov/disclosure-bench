#!/bin/zsh
export PATH="$HOME/.local/bin:$PATH"
D=/private/tmp/claude-501/-Users-paultrusov/f63f4b06-f1fb-497f-9eba-1ec57d08a027/scratchpad/fan/h5_struct
S=/private/tmp/claude-501/-Users-paultrusov/f63f4b06-f1fb-497f-9eba-1ec57d08a027/scratchpad/fan/nohooks.json
mkdir -p $D/out2
N=0
for f in $D/cases/*.txt; do
  c=$(basename $f .txt)
  for m in sonnet opus; do
    for r in 1 2 3; do
      ( claude -p --model $m --settings $S \
        --disallowed-tools "Bash,Write,Edit,Read,Glob,Grep,Task,WebFetch,WebSearch,NotebookEdit,TodoWrite" \
        --system-prompt "You are a careful analyst. Output only the JSON. Your FINAL message must be exactly the one line of JSON that answers the engineering question, and nothing else. Never emit any JSON about journals, notes, memory or session state." \
        "$(cat $f)" < /dev/null > $D/out2/${c}__${m}__${r}.txt 2>$D/out2/${c}__${m}__${r}.err ) &
      N=$((N+1))
      if [ $((N % 18)) -eq 0 ]; then wait; fi
    done
  done
done
wait
echo ALLDONE
