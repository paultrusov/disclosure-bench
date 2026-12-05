#!/bin/zsh
D=/private/tmp/claude-501/-Users-paultrusov/f63f4b06-f1fb-497f-9eba-1ec57d08a027/scratchpad/fan/m3_absence
cat $D/jobs.txt | xargs -P 30 -n 3 $D/one.sh
echo done > $D/DONE.flag
