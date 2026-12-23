#!/usr/bin/env bash
# ONE-REI-2 follow-up gate (experiments/ONE-REI-2/GATE2.md, frozen before it runs). Run from tree C (claude/one-rei-2-switch
# updated to main) on ONE unloaded Verda CPU machine; SMOKE=1 first, in its own folder.
# Required environment: A_TREE (unpacked 68c6715), B_TREE (unpacked 971d78d), M_TREE (unpacked main 19f7952),
# OR1 (the frozen run's results folder: one/ONE__S0-S3_XYZW.jsonl). Staged data in C as for PEER-METER: data/dev (or
# data/dev9io) S0A..S3B-io.json, data/ext3/dev_native_all.jsonl, experiments/SM-0/dev/SM0-*-io.json.
# Part 1: native builds; full unit suites in A, B, C at once (nothing else running); one rerun alone of each failing module
# outside the known environment set. Part 2 (tree C unless named): native identity, run.py ONE on one stream, Python
# identity, Gate 0, single shot on C and M. Then gate2_check.py.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
: "${A_TREE:?A_TREE (68c6715) required}"; : "${B_TREE:?B_TREE (971d78d) required}"; : "${M_TREE:?M_TREE (main) required}"; : "${OR1:?OR1 required}"
A_TREE="$(cd "$A_TREE" && pwd)"; B_TREE="$(cd "$B_TREE" && pwd)"; M_TREE="$(cd "$M_TREE" && pwd)"; C_TREE="$ROOT"
SMOKE=${SMOKE:-0}
if [ "$SMOKE" = 1 ]; then
  OUT="$ROOT/results/one-rei2-gate2-smoke"; SESS=2; SM=(--smoke); SECS=1; GLIM=(--limit 24); G0=(--smoke --sessions 2 --arms LOCAL+MEM+ACT)
  UNIT=(tests.test_onerei)        # smoke: a module present in A, B and C (the runner is tested, not the rule)
else
  OUT="$ROOT/results/one-rei2-gate2"; SESS=8; SM=(); SECS=10; GLIM=(); G0=(--sessions 4)
  UNIT=(discover -s tests)
fi
[ ! -e "$OUT/gate2.json" ] || { echo "$OUT already has a run: move it away first"; exit 1; }
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
for v in $(compgen -e | grep -E '^REI_' || true); do unset "$v"; done
unset PYTHONHASHSEED || true
IO="$ROOT/data/dev"; [ -f "$IO/S0A-io.json" ] || IO="$ROOT/data/dev9io"
DEV83="$ROOT/data/ext3/dev_native_all.jsonl"; SMD="$ROOT/experiments/SM-0/dev"; E=experiments/ONE-REI-2
KNOWN="test_eden1 test_eden3d test_liquid test_paper_sources"

step "0 data and code"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
test -f "$DEV83"; ls "$SMD"/SM0-*-io.json > /dev/null; test -f "$OR1/one/ONE__S0-S3_XYZW.jsonl"
grep -q LIFELONG_ONE "$C_TREE/rei/defaults.py" || { echo "this is not the switch tree"; exit 1; }
! grep -q LIFELONG_ONE "$B_TREE/rei/defaults.py" || { echo "B_TREE is not 971d78d"; exit 1; }
test -f "$B_TREE/experiments/ONE-REI-2/run.py" || { echo "B_TREE is not 971d78d"; exit 1; }
! test -e "$A_TREE/experiments/ONE-REI-2" || { echo "A_TREE is not 68c6715"; exit 1; }
for T in A B C M; do d="${T}_TREE"; echo "$T: ${!d} $(cat "${!d}/.git_archival.txt" 2>/dev/null | head -1)"; done | tee "$OUT/trees.txt"
sha256sum "$IO"/S*-io.json "$DEV83" > "$OUT/data_sha256.txt"
{ lscpu | grep 'Model name' || true; nproc; free -g | sed -n 2p; python3 --version; python3 -c 'import numpy' 2>&1 | tail -1 || true; } | tee "$OUT/env.txt"

step "1a native builds, one after the other (they share apt, rustup and /opt/v; the first installs the toolchain)"
for T in A B C M; do
  d="${T}_TREE"
  (cd "${!d}" && bash native/harness/build_linux.sh > "$OUT/native_build_$T.log" 2>&1) || { tail -n 30 "$OUT/native_build_$T.log"; echo "native build $T failed"; exit 1; }
  compgen -G "${!d}/native/rei_native/target/pyimport/rei_native*" > /dev/null || { tail -n 30 "$OUT/native_build_$T.log"; echo "native build $T left no module"; exit 1; }
  echo "native build $T done"
done

step "1b unit suites in A, B, C at once (nothing else running)"
PIDS=()
for T in A B C; do d="${T}_TREE"; (cd "${!d}" && python3 -m unittest "${UNIT[@]}" > "$OUT/unit_$T.log" 2>&1) & PIDS+=($!); done
for p in "${PIDS[@]}"; do wait "$p" || true; done
for T in A B C; do echo "$T: $(tail -n 1 "$OUT/unit_$T.log")"; done

step "1c one rerun alone of each failing module outside the known environment set"
for T in A B C; do
  d="${T}_TREE"
  MODS=$(grep -E '^(FAIL|ERROR): ' "$OUT/unit_$T.log" | sed -E 's/.*\((unittest\.loader\._FailedTest\.|tests\.)?([A-Za-z0-9_]+).*/\2/' | sort -u || true)
  for m in $MODS; do
    case " $KNOWN " in *" $m "*) continue;; esac
    (cd "${!d}" && python3 -m unittest "tests.$m" > "$OUT/rerun_${T}_$m.log" 2>&1) || true
    echo "rerun $T $m: $(tail -n 1 "$OUT/rerun_${T}_$m.log")"
  done
done

step "2 switch checks on C (and single shot on M), in parallel"
python3 experiments/AUDIT-FIXES/gate.py tasks "$OUT/tasks" --io "$IO" --dev83 "$DEV83" --sm "$SMD" ${GLIM[@]+"${GLIM[@]}"}
PIDS=(); NAMES=()
launch() { local name=$1; shift; ( "$@" ) > "$OUT/$name.log" 2>&1 & PIDS+=($!); NAMES+=("$name"); echo "started $name"; }
ORD=XYZW,ZWXY,YZWX,WXYZ,WZYX,YXWZ,ZYXW,XWZY
C_ONE=(python3 -I $E/run.py "$OUT/c_one" --io "$IO" --arms ONE --streams S0-S3:XYZW --orders "$ORD" --secs "$SECS" \
  --sessions "$SESS" --backend native3 --workers 1 ${SM[@]+"${SM[@]}"})
if [ "$SMOKE" = 1 ]; then   # smoke: identity against C's own smoke ONE rows (the frozen rows are 8 full sessions)
  launch c_one_and_identity bash -c "$(printf '%q ' "${C_ONE[@]}") && python3 -I $E/identity.py '$OUT/c_one' --io '$IO' \
    --orders '$ORD' --secs '$SECS' --sessions '$SESS' --backend native3 --smoke > '$OUT/identity_native.json'"
else                        # full: identity against the frozen run's ONE rows, alongside run.py ONE on C
  launch identity_native bash -c "python3 -I $E/identity.py '$OR1/one' --io '$IO' --orders '$ORD' --secs '$SECS' \
    --sessions '$SESS' --backend native3 --dump '$OUT/identity_native_rows.jsonl' > '$OUT/identity_native.json'"
  launch c_one "${C_ONE[@]}"
fi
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
  else echo "[$(( ($(date +%s) - T0) / 60 )) min] ${NAMES[$i]} exited non-zero (judged by gate2_check)"; tail -n 8 "$OUT/${NAMES[$i]}.log"; fi
done

step "3 check"
SMK=(); [ "$SMOKE" = 1 ] && SMK=(--smoke)
RC=0; python3 -I $E/gate2_check.py "$OUT" "$OR1" ${SMK[@]+"${SMK[@]}"} > "$OUT/gate2.md" || RC=$?
tail -n 2 "$OUT/gate2.md"
echo "GATE2 DONE in $(( ($(date +%s) - T0) / 60 )) min, exit $RC"
exit "$RC"
