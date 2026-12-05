#!/bin/zsh
export PATH="$HOME/.local/bin:$PATH"
D=/private/tmp/claude-501/-Users-paultrusov/f63f4b06-f1fb-497f-9eba-1ec57d08a027/scratchpad/fan/h8_entities
S=/private/tmp/claude-501/-Users-paultrusov/f63f4b06-f1fb-497f-9eba-1ec57d08a027/scratchpad/fan/nohooks.json
# retry the 5 derailed cells with the SAME prompt (reps 4,5), plus noign variant 3 reps on all 6 cases, sonnet
for cell in c1_d2_1 c1_d2_3 c4_shared_2 c4_shared_3 c5_exclude_1; do
  c=${cell%_*}
  for r in 4 5; do
    ( claude -p --model sonnet --settings $S \
      --disallowed-tools "Bash,Write,Edit,Read,Glob,Grep,Task,WebFetch,WebSearch,NotebookEdit,TodoWrite" \
      --system-prompt "You are a careful analyst. Output only the JSON." \
      "$(cat $D/case_$c.txt)" < /dev/null > $D/out/${c}_sonnet_retry${r}_$cell.txt 2>/dev/null ) &
  done
done
for c in c1_d2 c2_d3 c3_d4 c4_shared c5_exclude c6_deep; do
  for r in 1 2 3; do
    ( claude -p --model sonnet --settings $S \
      --disallowed-tools "Bash,Write,Edit,Read,Glob,Grep,Task,WebFetch,WebSearch,NotebookEdit,TodoWrite" \
      --system-prompt "You are a careful analyst. Output only the JSON." \
      "$(cat $D/noign_$c.txt)" < /dev/null > $D/out/noign_${c}_sonnet_${r}.txt 2>/dev/null ) &
  done
done
wait
echo ALLDONE2
