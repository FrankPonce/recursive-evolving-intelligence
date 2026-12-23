#!/bin/bash
# COND-1 + COVER measurement (docs/research/cover-1.md section 5). Python reference backend, v7, 10 s.
# Material: SM-0 dev v2 (repo) and the 592-task integer-list dev screen (archive: data/dev/S[0-3][AB]-io.json).
# Run from the archive's repo root.  Usage: bash experiments/SM-1/verda_cover.sh smoke|full
#   smoke  about 2 min: 3 SM tasks and 8 regression tasks x 5 arms at 2 s
#   full   5 arms x (55 SM + 592 regression) = 3235 solves, about 5 CPU-h; on 32 vCPUs about 12 min
set -e
X=experiments/SM-1; O=results/cover; mkdir -p $O
W=$(nproc); python3 --version > $O/env-$1.txt; lscpu | grep 'Model name' >> $O/env-$1.txt
(git rev-parse HEAD 2>/dev/null || echo archive-no-git) >> $O/env-$1.txt
ls data/dev/S0A-io.json data/dev/S3B-io.json > /dev/null
ARMS=B1+M2r+W2,B1+M2r+C+W2,B1+M2r+Cs+W2,B1+M2r+V+W2,B1+M2r+CV+W2
if [ "$1" = smoke ]; then
  python3 -I $X/screen.py $O/smoke_sm --arms $ARMS --secs 2 --workers 8 \
    --only SM0-D1-symparity2-T,SM0-D3-reset3-T,SM0-D3-reset3-C1 > $O/smoke.log 2>&1
  python3 -I $X/screen.py $O/smoke_reg --io data/dev --glob 'S[0-3][AB]-io.json' --arms $ARMS --secs 2 \
    --stride 74 --workers 8 >> $O/smoke.log 2>&1
  cat $O/smoke_*/*.error 2>/dev/null && exit 1 || true
  echo "SM rows: $(cat $O/smoke_sm/rows-w*.jsonl | grep -c '"task"') (expect 15); regression rows: $(cat $O/smoke_reg/rows-w*.jsonl | grep -c '"task"') (expect 40)"
elif [ "$1" = full ]; then
  python3 -I $X/screen.py $O/sm --arms $ARMS --workers $W > $O/full.log 2>&1
  python3 -I $X/screen.py $O/reg --io data/dev --glob 'S[0-3][AB]-io.json' --arms $ARMS --workers $W >> $O/full.log 2>&1
  cat $O/*/*.error 2>/dev/null || true
  python3 -I $X/read_cover.py $O/sm $O/reg $O/cover.json > $O/read.log 2>&1 || true
  tail -n 30 $O/cover.json
else
  echo "usage: smoke|full"; exit 2
fi
