#!/bin/zsh
export PATH="$HOME/.local/bin:$PATH"
D=/private/tmp/claude-501/-Users-paultrusov/f63f4b06-f1fb-497f-9eba-1ec57d08a027/scratchpad/fan/m1_multiturn
cd $D
for arm in retro control; do
for m in sonnet opus; do
for i in 1 2 3; do
  (python3 -I $D/mt.py $arm $m $i > $D/mt_out/log_${arm}_${m}_${i}.txt 2>&1) &
done
done
done
wait
echo DONE_MT
