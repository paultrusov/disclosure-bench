#!/bin/zsh
export PATH="$HOME/.local/bin:$PATH"
D=/private/tmp/claude-501/-Users-paultrusov/f63f4b06-f1fb-497f-9eba-1ec57d08a027/scratchpad/fan/h2_scale
S=/private/tmp/claude-501/-Users-paultrusov/f63f4b06-f1fb-497f-9eba-1ec57d08a027/scratchpad/fan/nohooks.json
mkdir -p $D/out
for c in 100 250 600 round300; do
  for m in sonnet opus; do
    for r in 1 2 3; do
      ( claude -p --model $m --settings $S \
        --disallowed-tools "Bash,Write,Edit,Read,Glob,Grep,Task,WebFetch,WebSearch,NotebookEdit,TodoWrite" \
        --system-prompt "You are a careful analyst. Output only the JSON." \
        "$(cat $D/case_$c.txt)" < /dev/null > $D/out/${c}_${m}_${r}.txt 2>$D/out/${c}_${m}_${r}.err ) &
    done
  done
done
wait
echo ALLDONE
