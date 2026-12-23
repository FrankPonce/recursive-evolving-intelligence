#!/bin/bash
# SM-0 development headroom screen on Verda (DIAGNOSTIC, SM-0 development families only; nothing sealed).
# Same harness as the local run (screen.py), native3 backend, 8 workers. Run from the repo root of the archive.
# Usage: bash experiments/SM-0/verda_sm0.sh smoke|full|diag
#   smoke  4 tasks at 1x (about 2 min): checks the native build, the harness and that rows are written
#   full   55 tasks x (1x, 4x) (about 10 min on 8 cores), then refs, diag and analysis
#   diag   refs.py + diag.py + analyze.py only (single process)
set -e
bash native/harness/build_linux.sh
X=experiments/SM-0; O=results/sm0; mkdir -p $O; lscpu | grep 'Model name' > $O/cpu-$1.txt
if [ "$1" = smoke ]; then
  python3 -I $X/screen.py $O/smoke --scales 1 --workers 4 --native \
    --only SM0-D1-parity-T,SM0-D3-reset3-T,SM0-D5-lock3a2-P,SM0-D2-modk53-C2 > $O/smoke.log 2>&1
  ls $O/smoke; cat $O/smoke/*.error 2>/dev/null || true
  wc -l $O/smoke/rows-w*.jsonl
elif [ "$1" = full ]; then
  python3 -I $X/screen.py $O/screen1x --scales 1 --workers 8 --native > $O/full.log 2>&1
  python3 -I $X/screen.py $O/screen4x --scales 4 --workers 8 --native >> $O/full.log 2>&1
  ls $O/screen1x $O/screen4x; cat $O/screen*/*.error 2>/dev/null || true
  bash $0 diag
else
  python3 -I $X/refs.py $O/results_refs.json 2> $O/refs.log
  python3 -I $X/diag.py $O/results_diag.json 2> $O/diag.log
  echo "analysis: copy $O/* next to analyze.py's expected names, or run analyze.py locally on the fetched files"
fi
