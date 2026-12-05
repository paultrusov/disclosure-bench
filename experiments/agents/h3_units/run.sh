#!/bin/zsh
export PATH="$HOME/.local/bin:$PATH"
D=/private/tmp/claude-501/-Users-paultrusov/f63f4b06-f1fb-497f-9eba-1ec57d08a027/scratchpad/fan/h3_units
S=/private/tmp/claude-501/-Users-paultrusov/f63f4b06-f1fb-497f-9eba-1ec57d08a027/scratchpad/fan/nohooks.json
cd $D
for f in cases/*.txt; do
  name=$(basename $f .txt)
  for m in sonnet opus; do
    for r in 1 2 3; do
      ( claude -p --model $m --settings $S \
        --disallowed-tools "Bash,Write,Edit,Read,Glob,Grep,Task,WebFetch,WebSearch,NotebookEdit,TodoWrite" \
        --system-prompt "You are a careful analyst. Output only the JSON." \
        "$(cat $f)" < /dev/null > $D/out/${name}__${m}__r${r}.txt 2>$D/out/${name}__${m}__r${r}.err ) &
    done
  done
done
wait
echo ALLDONE
