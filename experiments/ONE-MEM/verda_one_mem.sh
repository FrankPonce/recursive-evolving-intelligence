#!/usr/bin/env bash
# ONE-MEM RERUN (rule as frozen in experiments/ONE-MEM/PLAN.md; changes in RERUN.md, frozen before the run). Development
# material only. The main session launches it on a Verda CPU machine (16 vCPU planned, 8 possible); SMOKE=1 first.
# Archive root = the frozen commit plus staged data: data/dev (or data/dev9io) S0A..S3B-io.json.
# Optional: LR1 = the lifelong record's results folder on 77db0c3 (one/ONE__<stream>.jsonl): reported comparison only.
# Steps: 0 data and code; 1 native build; 2 unit tests: test_native_run, test_seq_limits, test_to_python, test_work each
# alone, then every module in its own process (NATIVE-LOOKUP/suite.py; gate unit_gate_modules.py); on failure the job STOPS; 3 in parallel: ONE-MEM and ONE on the 8 streams (16 processes) and the ONE-MEM determinism rerun of S0-S3:XYZW;
# 4 verdict against the ONE run on this tree.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
LR1="${LR1:-}"
SMOKE=${SMOKE:-0}
if [ "$SMOKE" = 1 ]; then
  OUT="$ROOT/results/one-mem-rerun-smoke"; SECS=1; SESS=2; ORDERS="XYZW,ZWXY"; SM=(--smoke); NS=2; LIMIT=(3)
else
  OUT="$ROOT/results/one-mem-rerun"; SECS=10; SESS=8; ORDERS="XYZW,ZWXY,YZWX,WXYZ,WZYX,YXWZ,ZYXW,XWZY"; SM=(); NS=8; LIMIT=()
fi
STREAMS="S0-S3:${ORDERS//,/,S0-S3:}"; DET="S0-S3:XYZW"
FIRST=(test_native_run test_seq_limits test_to_python test_work)
[ ! -e "$OUT/verdict.md" ] && [ ! -e "$OUT/runs" ] || { echo "$OUT already has a run: move it away first"; exit 1; }
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
for v in $(compgen -e | grep -E '^REI_' || true); do unset "$v"; done
unset PYTHONHASHSEED || true
IO="$ROOT/data/dev"; [ -f "$IO/S0A-io.json" ] || IO="$ROOT/data/dev9io"
E=experiments/ONE-MEM

step "0 data and code"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
[ -z "$LR1" ] || test -f "$LR1/one/ONE__S0-S3_XYZW.jsonl"
grep -q "REI_ONE_MEMORY" rei/onerei.py || { echo "this tree has no ONE+MEMORY switch"; exit 1; }
grep -q "def run_guarded" rei/onerei_memory.py || { echo "this tree lacks the overshoot fix"; exit 1; }
sha256sum "$IO"/S*-io.json > "$OUT/data_sha256.txt"
{ cat .git_archival.txt 2>/dev/null || true; lscpu | grep 'Model name' || true; nproc; free -g | sed -n 2p; python3 --version; } | tee "$OUT/env.txt"

step "1 native build"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 40 "$OUT/native_build.log"; exit 1; }

step "2 unit tests (the job stops here if they fail)"
python3 -c 'import numpy' 2>/dev/null || { export DEBIAN_FRONTEND=noninteractive; apt-get install -y -qq python3-numpy > /dev/null 2>&1 \
  || python3 -m pip install -q --break-system-packages numpy > /dev/null 2>&1 || true; }
GATE_ARGS=(); python3 -c 'import numpy' 2>/dev/null || GATE_ARGS+=(--no-numpy)
git -C "$ROOT" rev-parse --is-inside-work-tree > /dev/null 2>&1 || GATE_ARGS+=(--no-git)
# 2a: the four modules om2 stopped on, each alone, first (their Rust-backed tests only mean something here)
for m in "${FIRST[@]}"; do
  python3 -m unittest "tests.$m" > "$OUT/unit_first_$m.log" 2>&1 || { tail -n 30 "$OUT/unit_first_$m.log"; echo "UNIT GATE FAILED ($m alone): no arm runs"; exit 1; }
  echo "$m alone: $(tail -n 1 "$OUT/unit_first_$m.log")"
done
# 2b: every module in its own process (experiments/NATIVE-LOOKUP/suite.py, as job nf2), then the gate
python3 -I experiments/NATIVE-LOOKUP/suite.py "$ROOT" "$OUT/unit_suite.json" "$(nproc)" ${LIMIT[@]+"${LIMIT[@]}"} > "$OUT/unit_suite.log" 2>&1 || true
tail -n 1 "$OUT/unit_suite.log"
UNIT_OK=1
python3 -I $E/unit_gate_modules.py "$OUT/unit_suite.json" ${GATE_ARGS[@]+"${GATE_ARGS[@]}"} > "$OUT/unit_gate.json" || UNIT_OK=0
if [ "$UNIT_OK" != 1 ]; then cat "$OUT/unit_gate.json"; echo "UNIT GATE FAILED: no arm runs"; exit 1; fi
echo "unit gate passed"

step "3 arms in parallel, work ${SECS} s, ${SESS} sessions"
PIDS=(); NAMES=()
launch() { local name=$1; shift; "$@" > "$OUT/$name.log" 2>&1 & PIDS+=($!); NAMES+=("$name"); echo "started $name (pid $!)"; }
launch runs python3 -I $E/run.py "$OUT/runs" --io "$IO" --arms ONE-MEM --streams "$STREAMS" --orders "$ORDERS" \
  --backend native3 --secs "$SECS" --sessions "$SESS" --workers "$NS" ${SM[@]+"${SM[@]}"}
launch one python3 -I $E/run.py "$OUT/one" --io "$IO" --arms ONE --streams "$STREAMS" --orders "$ORDERS" \
  --backend native3 --secs "$SECS" --sessions "$SESS" --workers "$NS" ${SM[@]+"${SM[@]}"}
launch det python3 -I $E/run.py "$OUT/det" --io "$IO" --arms ONE-MEM --streams "$DET" --orders "$ORDERS" \
  --backend native3 --secs "$SECS" --sessions "$SESS" --workers 1 ${SM[@]+"${SM[@]}"}
FAILED=0
for i in "${!PIDS[@]}"; do          # explicit PIDs: the tee above never exits by itself
  if wait "${PIDS[$i]}"; then echo "[$(( ($(date +%s) - T0) / 60 )) min] ${NAMES[$i]} done"
  else echo "[$(( ($(date +%s) - T0) / 60 )) min] ${NAMES[$i]} FAILED"; tail -n 20 "$OUT/${NAMES[$i]}.log"; FAILED=1; fi
done
for r in runs one det; do grep -q ERROR "$OUT/$r.log" && { echo "$r has errors"; FAILED=1; } || true; done
[ "$FAILED" = 0 ] || { echo "a run failed: no verdict"; exit 1; }

step "4 verdict (ONE reference run on this tree)"
RC=0; python3 -I $E/verdict.py --runs "$OUT/runs" --det "$OUT/det" --ref "$OUT/one" --same-tree --unit-ok "$UNIT_OK" \
  --n-streams "$NS" --n-sessions "$SESS" --out "$OUT/verdict.json" > "$OUT/verdict.md" || RC=$?
if [ -n "$LR1" ]; then                # reported only: does this tree's ONE reproduce lr1 (77db0c3)?
  python3 -I - "$OUT/one" "$LR1/one" > "$OUT/lr1_comparison.json" <<'PYEOF' || true
import json, sys, glob, os
K = ('kind', 'si', 'phase', 'task_id', 'units', 'fit', 'via', 'prog', 'hidden_ok', 'library_new')
out = {}
for p in sorted(glob.glob(os.path.join(sys.argv[1], 'ONE__*.jsonl'))):
    q = os.path.join(sys.argv[2], os.path.basename(p))
    a = [json.loads(l) for l in open(p)]; b = [json.loads(l) for l in open(q)] if os.path.exists(q) else []
    out[os.path.basename(p)] = sum(1 for x, y in zip(a, b) if {k: x.get(k) for k in K} != {k: y.get(k) for k in K}) + abs(len(a) - len(b))
print(json.dumps({'rows differing from lr1, per stream': out}, indent=1))
PYEOF
fi
tail -n 3 "$OUT/verdict.md"
echo "ONE-MEM RERUN DONE in $(( ($(date +%s) - T0) / 60 )) min, exit $RC"
exit "$RC"
