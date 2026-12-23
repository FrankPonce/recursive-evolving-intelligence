#!/bin/bash
# LANG-STR regression on Verda: the integer-list dev screen (data/dev/S*-io.json, 592 tasks) with LANG_STR off and on
# (docs/research/lang-str-design.md section 4). Development material only. Python reference backend (the layer has no
# native counterpart; no native build needed).
# Usage (archive root, as verda_a0s0.sh: data/dev/S*-io.json present):
#   bash experiments/LANG-STR/verda_langstr.sh smoke [W]   every 40th task (15 tasks), both arms, 10 s: minutes
#   bash experiments/LANG-STR/verda_langstr.sh full  [W]   all 592 tasks, both arms, 10 s (about 2 x 592 x 10 s = 3.3 CPU-h)
# Pass: identity.differing_program_or_units == 0 (OFF == ON task by task) and hidden_delta_on_minus_off >= -2.
set -e
X=experiments/LANG-STR; W=${2:-$(nproc)}; O=results/langstr/$1; mkdir -p $O
lscpu | grep 'Model name' > $O/cpu.txt; (git rev-parse HEAD 2>/dev/null || echo no-git) > $O/commit.txt
if [ "$1" = smoke ]; then STRIDE=40; else STRIDE=1; fi
python3 -I $X/regress.py $O --io data/dev --secs 10 --stride $STRIDE --workers $W --arms OFF,ON > $O/run.log 2>&1
python3 -c "import json; s=json.load(open('$O/summary.json')); print('arms', s['arms']); print('identity', s.get('identity')); print('hidden ON-OFF', s.get('hidden_delta_on_minus_off')); print('errors', s['errors'])"
