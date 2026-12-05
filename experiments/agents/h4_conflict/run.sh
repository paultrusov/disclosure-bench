#!/bin/zsh
export PATH="$HOME/.local/bin:$PATH"
D=/private/tmp/claude-501/-Users-paultrusov/f63f4b06-f1fb-497f-9eba-1ec57d08a027/scratchpad/fan
H=$D/h4_conflict
mkdir -p $H/out
for c in case1 case2 case3 case4 case5; do
  for m in sonnet opus; do
    for rep in 1 2 3; do
      (
        claude -p --model $m \
          --settings $D/nohooks.json \
          --disallowed-tools "Bash,Write,Edit,Read,Glob,Grep,Task,WebFetch,WebSearch,NotebookEdit,TodoWrite" \
          --system-prompt "You are a careful analyst. Output only the JSON." \
          "$(cat $H/cases/$c.txt)" < /dev/null > $H/out/${c}_${m}_${rep}.json 2> $H/out/${c}_${m}_${rep}.err
      ) &
    done
  done
done
wait
echo "ALL DONE"
ls -la $H/out | head -50
