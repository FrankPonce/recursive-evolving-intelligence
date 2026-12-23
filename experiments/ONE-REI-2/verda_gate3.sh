#!/usr/bin/env bash
# ONE-REI-2 third gate (experiments/ONE-REI-2/GATE3.md; DRAFT until frozen on main after RELATIVE-1). Run from tree C
# (claude/one-rei-2-switch merged with that main) on ONE Verda CPU machine; SMOKE=1 first, in its own folder.
# Required: M_TREE (unpacked main, the commit C was merged with). Optional: OR1 (ONE-REI-2's frozen results folder,
# one/ONE__S0-S3_XYZW.jsonl): reported comparison only; the part 2 reference is run.py ONE on this same tree. Staged data in C as for PEER-METER: data/dev (or data/dev9io),
# data/ext3/dev_native_all.jsonl, experiments/SM-0/dev/SM0-*-io.json.
# Part 1: native builds one after the other; the full unit suite in M, then in C, nothing else running; a verbose rerun
# alone of each failing module outside the known environment set. Part 2 on C (single shot also on M), in parallel:
# plain Rei() (identity.py --dump) and run.py ONE on one stream, Python identity, Gate 0, single shot. Then gate3_check.py.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
: "${M_TREE:?M_TREE (main) required}"; OR1="${OR1:-}"
M_TREE="$(cd "$M_TREE" && pwd)"; C_TREE="$ROOT"
SMOKE=${SMOKE:-0}
if [ "$SMOKE" = 1 ]; then
  OUT="$ROOT/results/one-rei2-gate3-smoke"; SESS=2; SM=(--smoke); SECS=1; GLIM=(--limit 24); G0=(--smoke --sessions 2 --arms LOCAL+MEM+ACT)
  UNIT=(tests.test_onerei)        # smoke: a module present in M and C (the runner is tested, not the rule)
else
  OUT="$ROOT/results/one-rei2-gate3"; SESS=8; SM=(); SECS=10; GLIM=(); G0=(--sessions 4)
  UNIT=(discover -s tests)
fi
[ ! -e "$OUT/gate3.json" ] || { echo "$OUT already has a run: move it away first"; exit 1; }
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
for v in $(compgen -e | grep -E '^REI_' || true); do unset "$v"; done
unset PYTHONHASHSEED || true
IO="$ROOT/data/dev"; [ -f "$IO/S0A-io.json" ] || IO="$ROOT/data/dev9io"
DEV83="$ROOT/data/ext3/dev_native_all.jsonl"; SMD="$ROOT/experiments/SM-0/dev"; E=experiments/ONE-REI-2

step "0 data and code"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
test -f "$DEV83"; ls "$SMD"/SM0-*-io.json > /dev/null
[ -z "$OR1" ] || test -f "$OR1/one/ONE__S0-S3_XYZW.jsonl"
grep -q LIFELONG_ONE "$C_TREE/rei/defaults.py" || { echo "this is not the switch tree"; exit 1; }
! grep -q LIFELONG_ONE "$M_TREE/rei/defaults.py" || { echo "M_TREE has the switch: it must be main"; exit 1; }
for T in M C; do d="${T}_TREE"; echo "$T: ${!d} $(cat "${!d}/.git_archival.txt" 2>/dev/null | head -1)"; done | tee "$OUT/trees.txt"
sha256sum "$IO"/S*-io.json "$DEV83" > "$OUT/data_sha256.txt"
# numpy for test_eden1 / test_eden3d / test_liquid (apt first, as the native build does; pip as a fallback)
python3 -c 'import numpy' 2>/dev/null || { export DEBIAN_FRONTEND=noninteractive; apt-get install -y -qq python3-numpy > /dev/null 2>&1 \
  || python3 -m pip install -q numpy > /dev/null 2>&1 || python3 -m pip install -q --break-system-packages numpy > /dev/null 2>&1 || true; }
# the known environment set, decided here and read by gate3_check.py: what this machine lacks, nothing else
KNOWN=""
python3 -c 'import numpy' 2>/dev/null || KNOWN="test_eden1 test_eden3d test_liquid"
for T in M C; do d="${T}_TREE"; git -C "${!d}" rev-parse --is-inside-work-tree > /dev/null 2>&1 || { KNOWN="$KNOWN test_paper_sources"; break; }; done
echo "$KNOWN" | tr ' ' '\n' | sed '/^$/d' > "$OUT/known_env.txt"
{ lscpu | grep 'Model name' || true; nproc; free -g | sed -n 2p; python3 --version; python3 -c 'import numpy; print("numpy", numpy.__version__)' 2>&1 | tail -1 || true
  echo "known environment set: ${KNOWN:-none}"; } | tee "$OUT/env.txt"

step "1a native builds, one after the other"
for T in M C; do
  d="${T}_TREE"
  (cd "${!d}" && bash native/harness/build_linux.sh > "$OUT/native_build_$T.log" 2>&1) || { tail -n 30 "$OUT/native_build_$T.log"; echo "native build $T failed"; exit 1; }
  compgen -G "${!d}/native/rei_native/target/pyimport/rei_native*" > /dev/null || { tail -n 30 "$OUT/native_build_$T.log"; echo "native build $T left no module"; exit 1; }
  echo "native build $T done"
done

step "1b unit suites, M then C, nothing else running"
for T in M C; do d="${T}_TREE"; (cd "${!d}" && python3 -m unittest "${UNIT[@]}" > "$OUT/unit_$T.log" 2>&1) || true; echo "$T: $(tail -n 1 "$OUT/unit_$T.log")"; done

step "1c verbose rerun alone of each failing module outside the known environment set"
for T in M C; do
  d="${T}_TREE"
  MODS=$(grep -E '^(FAIL|ERROR): ' "$OUT/unit_$T.log" | sed -E 's/.*\((unittest\.loader\._FailedTest\.|tests\.)?([A-Za-z0-9_]+).*/\2/' | sort -u || true)
  for m in $MODS; do
    case " $KNOWN " in *" $m "*) continue;; esac
    (cd "${!d}" && python3 -m unittest -v "tests.$m" > "$OUT/rerun_${T}_$m.log" 2>&1) || true
    echo "rerun $T $m: $(tail -n 1 "$OUT/rerun_${T}_$m.log")"
  done
done

step "2 switch checks on C (and single shot on M), in parallel"
python3 experiments/AUDIT-FIXES/gate.py tasks "$OUT/tasks" --io "$IO" --dev83 "$DEV83" --sm "$SMD" ${GLIM[@]+"${GLIM[@]}"}
PIDS=(); NAMES=()
launch() { local name=$1; shift; ( "$@" ) > "$OUT/$name.log" 2>&1 & PIDS+=($!); NAMES+=("$name"); echo "started $name"; }
ORD=XYZW,ZWXY,YZWX,WXYZ,WZYX,YXWZ,ZYXW,XWZY
REF1="${OR1:+$OR1/one}"; REF1="${REF1:-$OUT/c_one}"   # identity.py's own comparison is reported only; the check uses the dump
launch identity_native bash -c "python3 -I $E/identity.py '$REF1' --io '$IO' --orders '$ORD' --secs '$SECS' --sessions '$SESS' \
  --backend native3 ${SM[*]+${SM[*]}} --dump '$OUT/identity_native_rows.jsonl' > '$OUT/identity_native.json' || true"
launch c_one python3 -I $E/run.py "$OUT/c_one" --io "$IO" --arms ONE --streams S0-S3:XYZW --orders "$ORD" --secs "$SECS" \
  --sessions "$SESS" --backend native3 --workers 1 ${SM[@]+"${SM[@]}"}
launch python_identity bash -c "python3 -I $E/run.py '$OUT/py_one' --io '$IO' --arms ONE --streams S0-S3:XYZW --orders XYZW \
  --secs 1 --sessions 3 --backend python --workers 1 --smoke && python3 -I $E/identity.py '$OUT/py_one' --io '$IO' --orders XYZW \
  --secs 1 --sessions 3 --backend python --smoke > '$OUT/identity_python.json'"
launch gate0 python3 -I experiments/GATE-0-determinism/gate0.py "$OUT/gate0" --workers 8 --io "$IO" --backend native3 "${G0[@]}"
launch ss_C python3 experiments/AUDIT-FIXES/unpinned.py "$C_TREE" "$OUT/ss_C" --tasks "$OUT/tasks/all.jsonl" --arms NEW+ALL+M2r+W2 \
  --budget "work:$SECS" --backend native3 --workers 8 --no-compile
launch ss_M python3 experiments/AUDIT-FIXES/unpinned.py "$M_TREE" "$OUT/ss_M" --tasks "$OUT/tasks/all.jsonl" --arms NEW+ALL+M2r+W2 \
  --budget "work:$SECS" --backend native3 --workers 8 --no-compile
for i in "${!PIDS[@]}"; do      # explicit PIDs: the tee above never exits by itself
  if wait "${PIDS[$i]}"; then echo "[$(( ($(date +%s) - T0) / 60 )) min] ${NAMES[$i]} done"
  else echo "[$(( ($(date +%s) - T0) / 60 )) min] ${NAMES[$i]} exited non-zero (judged by gate3_check)"; tail -n 8 "$OUT/${NAMES[$i]}.log"; fi
done

step "3 check"
SMK=(); [ "$SMOKE" = 1 ] && SMK=(--smoke)
RC=0; python3 -I $E/gate3_check.py "$OUT" "${OR1:-none}" ${SMK[@]+"${SMK[@]}"} > "$OUT/gate3.md" || RC=$?
tail -n 2 "$OUT/gate3.md"
echo "GATE3 DONE in $(( ($(date +%s) - T0) / 60 )) min, exit $RC"
exit "$RC"
