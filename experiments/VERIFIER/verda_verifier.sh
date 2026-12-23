#!/usr/bin/env bash
# P3 VERIFIER on a Verda CPU machine (main session launches; SMOKE=1 first). Archive root = claude/verifier-p3, plus the
# staged development data as experiments/SEQ-DEFAULT/verda_seq_screen.sh: data/dev/S0A..S3B-io.json (or data/dev9io),
# data/ext3/dev_native_all.jsonl, experiments/SM-0/dev/SM0-*-io.json (in the repository).
# Frozen rule: experiments/VERIFIER/PREREG.md (committed before any result). Steps (results/verifier/):
#   1 native build; unit gate (verifier, multihyp, profiles, P0 unit checks) -> unit_gate.ok
#   2 data: REI's hypotheses on GENERATED tasks (families.py), single-shot profile + MULTIHYP alternatives, no model,
#     labeled by held-out cases: N_GEN tasks at work 10 s, plus N_EXT tasks at work 30 s (extended compute, more alternatives)
#   3 train (numpy, offline): MLP + logistic baseline on TRAIN, MARGIN / TAU on TUNE, report on TEST;
#     export rei/verifier_model.json (fetch it back and commit it with the results)
#   4 benchmark, work 10 s, fresh state: arms B = NEW+ALL+M2r+W2, V = +V (verifier), M = +M (MULTIHYP Occam, diagnostic)
#     on dev592, dev83, SM55; V replicate on dev83 (determinism); wall 10 s on dev83 (reported, not gated)
#   5 summary.py: ADOPT / KEEP OFF
# Note: no background jobs and no bare `wait` (gen.py and bench_mode.py run their own process pools).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=${OUT:-results/verifier}; mkdir -p "$OUT"
SKIP_TRAIN=${SKIP_TRAIN:-0}     # 1: run 2 (PREREG2), benchmark the COMMITTED rei/verifier_model.json; steps 2-3 skipped
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
BM="python3 -I experiments/EXT-3/bench_mode.py"; ARMS=NEW+ALL+M2r+W2,NEW+ALL+M2r+W2+V,NEW+ALL+M2r+W2+M
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io
DEV83=data/ext3/dev_native_all.jsonl; SM=experiments/SM-0/dev
SMOKE=${SMOKE:-0}
N_GEN=6000; N_EXT=1500; GSECS=10; ESECS=30; SECS=10; LIM=""
if [ "$SMOKE" = 1 ]; then N_GEN=48; N_EXT=16; GSECS=1; ESECS=2; SECS=1; LIM="--limit 6"; fi
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS || true

step "0 data and environment"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
test -f "$DEV83"; ls "$SM"/SM0-*-io.json > /dev/null
sha256sum "$IO"/S*-io.json "$DEV83" | tee "$OUT/data_sha256.txt"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name'; python3 --version; } > "$OUT/env.txt"
python3 -c "import numpy" 2>/dev/null || python3 -m pip install --user --quiet numpy
python3 -c "import numpy; print('numpy', numpy.__version__)"

step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
rm -f "$OUT/unit_gate.ok"
REI_BACKEND=python python3 -m unittest tests.test_verifier tests.test_multihyp tests.test_profiles > "$OUT/unit_verifier.log" 2>&1 || { tail -n 30 "$OUT/unit_verifier.log"; exit 1; }
tail -n 1 "$OUT/unit_verifier.log"
python3 -m unittest tests.test_seq_default tests.test_seq_limits tests.test_import_order tests.test_v7 tests.test_work > "$OUT/unit_p0.log" 2>&1 || { tail -n 30 "$OUT/unit_p0.log"; exit 1; }
tail -n 1 "$OUT/unit_p0.log"
touch "$OUT/unit_gate.ok"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
echo "workers (one per physical core): $W"

if [ "$SKIP_TRAIN" = 1 ]; then
step "2-3 skipped (SKIP_TRAIN=1): committed model"
sha256sum rei/verifier_model.json | tee "$OUT/model_sha256.txt"; cp rei/verifier_model.json "$OUT/verifier_model.json"
else
step "2 data: generated tasks, REI's own hypotheses (N_GEN=$N_GEN at work $GSECS s, N_EXT=$N_EXT at work $ESECS s)"
rm -f "$OUT/gen10/rows-"*.jsonl "$OUT/gen30/rows-"*.jsonl
python3 -I experiments/VERIFIER/gen.py "$OUT/gen10" --n "$N_GEN" --start 0 --budget "work:$GSECS" --backend native3 --workers "$W" | tail -n 3
python3 -I experiments/VERIFIER/gen.py "$OUT/gen30" --n "$N_EXT" --start 1000000 --budget "work:$ESECS" --backend native3 --workers "$W" | tail -n 3
cat "$OUT"/gen10/rows-*.jsonl | wc -l; cat "$OUT"/gen30/rows-*.jsonl | wc -l

step "3 train (numpy) and export rei/verifier_model.json"
python3 -I experiments/VERIFIER/train.py "$OUT/gen10" "$OUT/gen30" --out rei/verifier_model.json --report "$OUT/train_report.json" | tail -n 60
cp rei/verifier_model.json "$OUT/verifier_model.json"; sha256sum rei/verifier_model.json | tee "$OUT/model_sha256.txt"
fi

step "4 benchmark, work $SECS s: B, V, M on dev592, dev83, SM55"
$BM "$OUT/work_dev592" --io-dir "$IO" --io-glob 'S[0-3][AB]-io.json' --arms "$ARMS" --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/work_dev592.log" 2>&1; tail -n 4 "$OUT/work_dev592.log"
$BM "$OUT/work_dev83" --tasks "$DEV83" --arms "$ARMS" --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/work_dev83.log" 2>&1; tail -n 4 "$OUT/work_dev83.log"
$BM "$OUT/work_sm55" --io-dir "$SM" --io-glob 'SM0-*-io.json' --arms "$ARMS" --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/work_sm55.log" 2>&1; tail -n 4 "$OUT/work_sm55.log"
$BM "$OUT/rep_dev83" --tasks "$DEV83" --arms NEW+ALL+M2r+W2+V --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/rep_dev83.log" 2>&1; tail -n 2 "$OUT/rep_dev83.log"
$BM "$OUT/wall_dev83" --tasks "$DEV83" --arms NEW+ALL+M2r+W2,NEW+ALL+M2r+W2+V --budget "wall:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/wall_dev83.log" 2>&1; tail -n 3 "$OUT/wall_dev83.log"

step "5 summary"
python3 -I experiments/VERIFIER/summary.py "$OUT" | tail -n 30
echo "VERIFIER RUN DONE in $(( ($(date +%s) - T0) / 60 )) min"
