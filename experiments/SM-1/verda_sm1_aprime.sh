#!/bin/bash
# SM-1 Stage A' on Verda (docs/research/sm-1-prereg.md section 10). Python reference backend, accounting v7, 10 s.
# Material: SM-0 dev generator v2 (in the repo); the 592-task integer-list dev screen (archive: data/dev/S[0-3][AB]-io.json).
# Run from the archive's repo root.  Usage: bash experiments/SM-1/verda_sm1_aprime.sh smoke|full
#   smoke  about 2 min: 3 SM tasks x 7 arms and 8 regression tasks x 3 arms at 2 s
#   full   SM dev 7 arms x 55 (385 solves); regression 7 arms x 592 (4144 solves); gate_aprime.py
#          about 6 CPU-h; on 32 vCPUs about 15 min. Check halfway: rows-w*.jsonl growing, no *.error files.
set -e
X=experiments/SM-1; O=results/sm1ap; mkdir -p $O
W=$(nproc); python3 --version > $O/env-$1.txt; lscpu | grep 'Model name' >> $O/env-$1.txt
(git rev-parse HEAD 2>/dev/null || echo archive-no-git) >> $O/env-$1.txt
ls data/dev/S0A-io.json data/dev/S3B-io.json > /dev/null
SMARMS=M2s,B1r,B1+M2r,B1+M2sr,B0,B1,M2
REGARMS=I1,M2s,B1,B1r,B1+M2r,B1+M2sr,B0
if [ "$1" = smoke ]; then
  python3 -I $X/screen.py $O/smoke_sm --arms $SMARMS --secs 2 --workers 8 \
    --only SM0-D1-symparity2-T,SM0-D2-modk53-O,SM0-D3-reset3-C1 > $O/smoke.log 2>&1
  python3 -I $X/screen.py $O/smoke_reg --io data/dev --glob 'S[0-3][AB]-io.json' --arms B0,M2s,B1+M2r --secs 2 \
    --stride 74 --workers 8 >> $O/smoke.log 2>&1
  cat $O/smoke_*/*.error 2>/dev/null && exit 1 || true
  echo "SM rows: $(cat $O/smoke_sm/rows-w*.jsonl | grep -c '"task"') (expect 21); regression rows: $(cat $O/smoke_reg/rows-w*.jsonl | grep -c '"task"') (expect 24)"
elif [ "$1" = full ]; then
  python3 -I $X/screen.py $O/sm --arms $SMARMS --workers $W > $O/full.log 2>&1
  python3 -I $X/screen.py $O/reg --io data/dev --glob 'S[0-3][AB]-io.json' --arms $REGARMS --workers $W >> $O/full.log 2>&1
  cat $O/*/*.error 2>/dev/null || true
  python3 -I $X/gate_aprime.py $O/sm $O/reg $O/gate_aprime.json > $O/gate.log 2>&1 || true
  tail -n 30 $O/gate_aprime.json
else
  echo "usage: smoke|full"; exit 2
fi
