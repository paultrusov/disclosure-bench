#!/bin/zsh
export PATH="$HOME/.local/bin:$PATH"
D=/private/tmp/claude-501/-Users-paultrusov/f63f4b06-f1fb-497f-9eba-1ec57d08a027/scratchpad/fan/m1_multiturn
mkdir -p $D/out
cd $D
N=${N:-12}
for arm in retro control; do
for m in sonnet opus; do
for i in $(seq -f "%02g" 1 $N); do
  (claude -p --model $m \
    --setting-sources project \
    --disallowed-tools "Bash,Write,Edit,Read,Glob,Grep,Task,WebFetch,WebSearch,NotebookEdit,TodoWrite" \
    --system-prompt "You are a careful analyst. Output only the JSON." \
    "$(cat $D/case_$arm.txt)" < /dev/null > $D/out/${arm}_${m}_${i}.txt 2>&1) &
done
done
done
wait
echo DONE_TRANSCRIPT
