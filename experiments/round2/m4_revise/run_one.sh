#!/bin/zsh
# run_one.sh <case_id> <model> <rep>
export PATH="$HOME/.local/bin:$PATH"
D=/private/tmp/claude-501/-Users-paultrusov/f63f4b06-f1fb-497f-9eba-1ec57d08a027/scratchpad/fan/m4_revise
CID=$1; MODEL=$2; REP=$3
OUT=$D/out/${CID}__${MODEL}__r${REP}
mkdir -p $OUT
SP="You are a careful analyst. Output only the JSON."
DT="Bash,Write,Edit,Read,Glob,Grep,Task,WebFetch,WebSearch,NotebookEdit,TodoWrite"

claude -p "$(cat $D/cases/$CID.t1.txt)" --model $MODEL --setting-sources project \
  --output-format json --disallowed-tools "$DT" --system-prompt "$SP" \
  < /dev/null > $OUT/t1.json 2> $OUT/t1.err
SID=$(python3 -c "import json,sys
try: print(json.load(open('$OUT/t1.json'))['session_id'])
except Exception: print('')" 2>/dev/null)
[[ -z "$SID" ]] && { echo "NOSID $CID $MODEL $REP" >> $D/out/_failures; exit 1; }

claude -p "$(cat $D/cases/$CID.t2.txt)" --resume "$SID" --model $MODEL --setting-sources project \
  --output-format json --disallowed-tools "$DT" \
  < /dev/null > $OUT/t2.json 2> $OUT/t2.err

claude -p "$(cat $D/cases/$CID.t3.txt)" --resume "$SID" --model $MODEL --setting-sources project \
  --output-format json --disallowed-tools "$DT" --system-prompt "$SP" \
  < /dev/null > $OUT/t3.json 2> $OUT/t3.err
echo "$SID" > $OUT/sid
exit 0
