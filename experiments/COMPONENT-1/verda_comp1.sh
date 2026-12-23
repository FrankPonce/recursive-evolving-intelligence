#!/usr/bin/env bash
# COMPONENT-1 (experiments/COMPONENT-1/PLAN.md, frozen with it). One job, two stages: stage 1 static (kill condition 1;
# the job stops if it kills), stage 2 the chain on LESSONS-3's spent 80 with three arms. The main session launches on
# Verda (8 vCPU); SMOKE=1 first (stage 1 on one toy step, then stage 2 on the builder's toys).
#   MATERIAL=the staged directory of the 80 (as for ls3c). WORKERS=N optional (results unchanged under work budgets).
# Commit only: stage1/{static-summary.json,static.jsonl,targets.json} stage2/{summary.json,rows.jsonl} env.txt
#   data_sha256.txt unit.log run.log (ids, flags, counts)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
SMOKE=${SMOKE:-0}
if [ "$SMOKE" = 1 ]; then OUT="$ROOT/results/component-1-smoke"; MAT="${MATERIAL:-experiments/LESSONS-3/toys}"; export SMOKE=1
else OUT="$ROOT/results/component-1"; : "${MATERIAL:?set MATERIAL to the staged directory of the 80}"; MAT="$MATERIAL"; fi
[ ! -e "$OUT" ] || { echo "$OUT exists (one run)"; exit 1; }
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
for v in $(compgen -e | grep -E '^REI_' || true); do unset "$v"; done
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name' || true; nproc; python3 --version; echo "material: $MAT"; } > "$OUT/env.txt"
(cd "$MAT" && find . -type f \( -name '*.json' -o -name '*.py' \) -print0 | sort -z | xargs -0 sha256sum) > "$OUT/data_sha256.txt"
C="experiments/COMPONENT-1"

step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
python3 -m unittest tests.test_piece_first tests.test_component1 tests.test_diag6 tests.test_lessons3 tests.test_lessons_h tests.test_store_types tests.test_provenance > "$OUT/unit.log" 2>&1 || { tail -n 30 "$OUT/unit.log"; exit 1; }
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
W="${WORKERS:-$W}"; echo "workers: $W"

if [ "$SMOKE" != 1 ]; then
  step "2a stage 1: one real target first"
  python3 $C/comp1_static.py run --material "$MAT" --out "$OUT/stage1_first" --workers 1 --first > "$OUT/stage1_first.log" 2>&1 \
    || { echo "FIRST TARGET HOLDS NO MEASUREMENT: $(grep -E '^harness fault' "$OUT/stage1_first.log" | tail -n 1)"; exit 1; }
  echo "first target measured: $(head -c 300 "$OUT/stage1_first/static.jsonl")"
  step "2 stage 1: the 17 steps (kill condition 1)"
  RC=0; python3 $C/comp1_static.py run --material "$MAT" --out "$OUT/stage1" --workers "$W" > "$OUT/stage1.log" 2>&1 || RC=$?
  tail -n 2 "$OUT/stage1.log"
  if [ "$RC" = 3 ]; then echo "KILLED by condition 1: stage 2 does not run"; exit 0; fi
  [ "$RC" = 0 ] || { echo "FAILED: stage 1 (exit $RC)"; exit 1; }
  TG=(--targets "$OUT/stage1/targets.json")
else
  step "2 smoke: stage 1 on a toy step (its summary and files are written as in the real run)"
  python3 $C/comp1_static.py run --material "$MAT" --out "$OUT/stage1" --workers 1 --toy > "$OUT/stage1.log" 2>&1 \
    || { echo "FAILED: smoke stage 1: $(grep -E '^[A-Za-z_.]+(Error|Exception)' "$OUT/stage1.log" | tail -n 1 | cut -d: -f1) $(grep -E '^harness fault' "$OUT/stage1.log" | tail -n 1)"; exit 1; }
  tail -n 1 "$OUT/stage1.log" | cut -c1-300
  TG=(--targets "$OUT/stage1/targets.json")
fi

step "3 stage 2: three arms on every concept"
python3 $C/comp1.py run --material "$MAT" --out "$OUT/stage2" --workers "$W" ${TG[@]+"${TG[@]}"} > "$OUT/stage2.log" 2>&1 \
  || { echo "FAILED: stage 2: $(grep -E '^[A-Za-z_.]+(Error|Exception)' "$OUT/stage2.log" | tail -n 1 | cut -d: -f1) $(grep -E '^harness fault' "$OUT/stage2.log" | tail -n 1)"; exit 1; }
tail -n 1 "$OUT/stage2.log" | tee "$OUT/summary.log"
if [ "$SMOKE" = 1 ]; then
  python3 -I -c "import json,sys; s=json.load(open('$OUT/stage2/summary.json')); b=s.get('SEEDED+H+PIECES',{}).get('pre_pieces',0); c=s.get('SEEDED+H+PIECES+LEVEL3',{}).get('pre_level3',0); print('smoke: piece-first attempts', b, 'level-3 attempts', c); sys.exit(0 if b and c else 3)"
fi
echo "done in $(( ($(date +%s) - T0) / 60 )) min"
