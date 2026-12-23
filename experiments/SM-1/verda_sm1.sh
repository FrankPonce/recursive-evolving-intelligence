#!/bin/bash
# SM-1 Stage A on Verda (docs/research/sm-1-prereg.md). Python reference backend (no native build needed), accounting v7.
# Material: SM-0 dev generator v2 (in the repo) and the 592-task integer-list dev screen (archive: data/dev/S[0-3][AB]-io.json).
# Run from the archive's repo root.  Usage: bash experiments/SM-1/verda_sm1.sh smoke|full
#   smoke  about 3 min: 4 SM tasks x all 8 arms at 2 s; 8 regression tasks x B0,OFF,M2 at 2 s; checks rows and errors
#   full   SM dev 8 arms x 55; regression B0,OFF,M1,M2 x 592; replicate M2 x 55 (different dealing); gate.py
#          about 4.2 CPU-h; on 32 vCPUs about 15 min. Check halfway: rows-w*.jsonl growing, no *.error files.
set -e
X=experiments/SM-1; O=results/sm1; mkdir -p $O
W=$(nproc); python3 --version > $O/env-$1.txt; lscpu | grep 'Model name' >> $O/env-$1.txt; (git rev-parse HEAD 2>/dev/null || echo afe8879-archive) >> $O/env-$1.txt
ls data/dev/S0A-io.json data/dev/S3B-io.json > /dev/null   # the regression material must be in the archive
if [ "$1" = smoke ]; then
  python3 -I $X/screen.py $O/smoke_sm --secs 2 --workers 8 \
    --only SM0-D1-symparity2-T,SM0-D2-modk53-O,SM0-D3-reset3-C1,SM0-D1-parity-P > $O/smoke.log 2>&1
  python3 -I $X/screen.py $O/smoke_reg --io data/dev --glob 'S[0-3][AB]-io.json' --arms B0,OFF,M2 --secs 2 \
    --stride 74 --workers 8 >> $O/smoke.log 2>&1
  cat $O/smoke_*/*.error 2>/dev/null && exit 1 || true
  echo "SM rows: $(cat $O/smoke_sm/rows-w*.jsonl | grep -c '"task"') (expect 32); regression rows: $(cat $O/smoke_reg/rows-w*.jsonl | grep -c '"task"') (expect 24)"
elif [ "$1" = full ]; then
  python3 -I $X/screen.py $O/sm --workers $W > $O/full.log 2>&1
  python3 -I $X/screen.py $O/reg --io data/dev --glob 'S[0-3][AB]-io.json' --arms B0,OFF,M1,M2 --workers $W >> $O/full.log 2>&1
  python3 -I $X/screen.py $O/rep --arms M2 --workers $((W > 3 ? W - 3 : 1)) >> $O/full.log 2>&1
  cat $O/*/*.error 2>/dev/null || true
  python3 -I $X/gate.py $O/sm $O/reg $O/rep $O/gate.json > $O/gate.log 2>&1 || true
  tail -n 20 $O/gate.json
else
  echo "usage: smoke|full"; exit 2
fi
