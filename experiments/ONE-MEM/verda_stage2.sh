#!/usr/bin/env bash
# ONE-MEM STAGE 2 (experiments/ONE-MEM/STAGE2.md, frozen before it runs). Spent F material, custodian-staged: the developer
# never opens it. The main session launches it on a Verda CPU machine (8 vCPU is enough); SMOKE=1 first, in its own folder.
# Archive root = the frozen commit. Required: FIO = folder with F0A..F7B-io.json (16 files), staged by MBX.
# Steps: 0 data and code; 1 native build; 2 unit tests as in the rerun (the four modules alone, every module in its own
# process; the job stops on failure); 3 in parallel: ONE-MEM and ONE on F0-F3:XYZW and F4-F7:XYZW, and the ONE-MEM
# determinism rerun of F0-F3:XYZW; 4 the stage 2 verdict.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
: "${FIO:?FIO (folder with F0A..F7B-io.json, staged by MBX) required}"
SMOKE=${SMOKE:-0}
if [ "$SMOKE" = 1 ]; then
  OUT="$ROOT/results/one-mem-stage2-smoke"; SECS=1; SESS=2; SM=(--smoke); LIMIT=(3)
else
  OUT="$ROOT/results/one-mem-stage2"; SECS=10; SESS=8; SM=(); LIMIT=()
fi
ORDERS="XYZW"; STREAMS="F0-F3:XYZW,F4-F7:XYZW"; DET="F0-F3:XYZW"
FIRST=(test_native_run test_seq_limits test_to_python test_work)
[ ! -e "$OUT/verdict.md" ] && [ ! -e "$OUT/runs" ] || { echo "$OUT already has a run: move it away first"; exit 1; }
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
for v in $(compgen -e | grep -E '^REI_' || true); do unset "$v"; done
unset PYTHONHASHSEED || true
IO="$(cd "$FIO" && pwd)"
E=experiments/ONE-MEM

step "0 data and code"
for f in 0 1 2 3 4 5 6 7; do for x in A B; do test -f "$IO/F$f$x-io.json" || { echo "missing F$f$x-io.json in FIO"; exit 1; }; done; done
grep -q "REI_ONE_MEMORY" rei/onerei.py || { echo "this tree has no ONE+MEMORY switch"; exit 1; }
grep -q "def run_guarded" rei/onerei_memory.py || { echo "this tree lacks the overshoot fix"; exit 1; }
sha256sum "$IO"/F*-io.json > "$OUT/data_sha256.txt"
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
launch runs python3 -I $E/stage2_run.py "$OUT/runs" --io "$IO" --arms ONE-MEM --streams "$STREAMS" --orders "$ORDERS" \
  --backend native3 --secs "$SECS" --sessions "$SESS" --workers 2 ${SM[@]+"${SM[@]}"}
launch one python3 -I $E/stage2_run.py "$OUT/one" --io "$IO" --arms ONE --streams "$STREAMS" --orders "$ORDERS" \
  --backend native3 --secs "$SECS" --sessions "$SESS" --workers 2 ${SM[@]+"${SM[@]}"}
launch det python3 -I $E/stage2_run.py "$OUT/det" --io "$IO" --arms ONE-MEM --streams "$DET" --orders "$ORDERS" \
  --backend native3 --secs "$SECS" --sessions "$SESS" --workers 1 ${SM[@]+"${SM[@]}"}
FAILED=0
for i in "${!PIDS[@]}"; do          # explicit PIDs: the tee above never exits by itself
  if wait "${PIDS[$i]}"; then echo "[$(( ($(date +%s) - T0) / 60 )) min] ${NAMES[$i]} done"
  else echo "[$(( ($(date +%s) - T0) / 60 )) min] ${NAMES[$i]} FAILED"; tail -n 20 "$OUT/${NAMES[$i]}.log"; FAILED=1; fi
done
for r in runs one det; do grep -q ERROR "$OUT/$r.log" && { echo "$r has errors"; FAILED=1; } || true; done
[ "$FAILED" = 0 ] || { echo "a run failed: no verdict"; exit 1; }

step "4 stage 2 verdict (ONE run on this tree)"
SMK=(); [ "$SMOKE" = 1 ] && SMK=(--smoke --n-streams 2 --n-sessions "$SESS")
RC=0; python3 -I $E/stage2_verdict.py --runs "$OUT/runs" --det "$OUT/det" --ref "$OUT/one" --unit-ok "$UNIT_OK" \
  --out "$OUT/verdict.json" ${SMK[@]+"${SMK[@]}"} > "$OUT/verdict.md" || RC=$?
tail -n 3 "$OUT/verdict.md"
echo "ONE-MEM STAGE 2 DONE in $(( ($(date +%s) - T0) / 60 )) min, exit $RC"
exit "$RC"
