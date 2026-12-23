#!/usr/bin/env bash
# TEXTBOOK-DEFAULT gate (rule: experiments/TEXTBOOK-DEFAULT/PLAN.md). Taught knowledge, development evidence.
# The main session launches it on Verda CPU machines with 8 vCPU (all of the same type), Ubuntu, root. Parts run on separate machines, in any order:
#   PARTS="single"  "life-today" "life-first" "life-last"  "wall-1" "wall-2" "wall-3"  "unit-first" "unit-last"
# Several parts on one machine run one after another: PARTS="life-today life-last". SMOKE=1 first (own folder), with the same PARTS.
# Archive root = the freeze commit (git archive) plus staged data, never in git:
#   data/main-tree: git archive of TODAY's main, commit 59f072c, unpacked: the reference tree (needed by single, life-today, wall-*, unit-*)
#   data/dev S0A..S3B-io.json (or data/dev9io); data/ext3/dev_native_all.jsonl (single, wall-*)
#   data/fam: the 16 files F0A-io.json .. F7B-io.json at any depth (single only; checked by hash; REI's builders never open them)
# Usage (archive root): SMOKE=1 PARTS="single" bash experiments/TEXTBOOK-DEFAULT/verda_gate.sh ; then without SMOKE=1
# Result: results/textbook-default(-smoke)/<part>/ . Collect results/ of every machine into ONE folder, then, anywhere, without a solver:
#   python3 experiments/TEXTBOOK-DEFAULT/gate.py final <folder with the nine parts>
# F tasks, their raw rows and logs stay in private-textbook-default/, removed at the end. raw/ holds programs: collect it, do not commit it.
# Exit 0: every check of the parts passed, whatever the numbers say.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"; SMOKE=${SMOKE:-0}; : "${PARTS:?PARTS lists the parts to run}"
if [ "$SMOKE" = 1 ]; then RES="$ROOT/results/textbook-default-smoke"; SECS=2; WALL=2; LIM=(--limit 32); LIFE=(--secs 1 --sessions 2 --smoke); ORDERS=XYZW,ZWXY; REP=XYZW; SLIM=(3)
else RES="$ROOT/results/textbook-default"; SECS=10; WALL=10; LIM=(); LIFE=(--secs 10 --sessions 8); ORDERS=XYZW,ZWXY,YZWX,WXYZ,WZYX,YXWZ,ZYXW,XWZY; REP=XYZW,ZWXY; SLIM=(); fi
for p in $PARTS; do
  case $p in single|life-today|life-first|life-last|wall-[123]|unit-first|unit-last) ;; *) echo "unknown part $p"; exit 1;; esac
  [ ! -e "$RES/$p" ] || { echo "$RES/$p already has a run: move it away first"; exit 1; }
done
PRIV="$ROOT/private-textbook-default"; rm -rf "$ROOT/private-textbook-default"; mkdir -p "$RES" "$PRIV"
trap 'rm -rf "$ROOT/private-textbook-default"' EXIT
LOG="$RES/run-$(echo "$PARTS" | tr ' ' '_').log"
exec > >(tee -a "$LOG") 2>&1
T0=$(date +%s); mins() { echo $(( ($(date +%s) - T0) / 60 )); }; step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(mins) min] $*"; }
for v in $(compgen -e | grep -E '^REI_' || true); do unset "$v"; done
unset PYTHONHASHSEED PYTHONPATH OMP_NUM_THREADS OMP_THREAD_LIMIT || true
E=experiments/TEXTBOOK-DEFAULT; A=experiments/AUDIT-FIXES; ARM=NEW+ALL+M2r+W2; N=$(nproc)
IO="$ROOT/data/dev"; [ -f "$IO/S0A-io.json" ] || IO="$ROOT/data/dev9io"
DEV83="$ROOT/data/ext3/dev_native_all.jsonl"; MAIN="$ROOT/data/main-tree"

step "0 data, native build, the trees, unit tests of the textbook"
needs() { case " $PARTS " in *" $1"*) return 0;; *) return 1;; esac; }
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json" || { echo "missing $IO/$s-io.json"; exit 1; }; done
test -f "$MAIN/rei/solver.py" || { echo "missing data/main-tree"; exit 1; }
grep -q 59f072c "$MAIN/.git_archival.txt" || { echo "data/main-tree is not the git archive of 59f072c"; exit 1; }
[ ! -e "$MAIN/rei/textbook.py" ] || { echo "data/main-tree already has the textbook"; exit 1; }
for d in src Cargo.toml Cargo.lock build.rs; do diff -r "$ROOT/native/rei_native/$d" "$MAIN/native/rei_native/$d" > /dev/null || { echo "native sources differ from main"; exit 1; }; done
{ cat .git_archival.txt 2>/dev/null || true; lscpu | grep 'Model name'; nproc; python3 --version; } | tee "$RES/env-$(echo "$PARTS" | tr ' ' '_').txt"
bash native/harness/build_linux.sh > "$PRIV/native_build.log" 2>&1 || { tail -n 40 "$PRIV/native_build.log"; exit 1; }
mkdir -p "$MAIN/native/rei_native/target"; rm -rf "$MAIN/native/rei_native/target/pyimport"; cp -a native/rei_native/target/pyimport "$MAIN/native/rei_native/target/"
for i in 1 2 3 4 5 6; do python3 -c 'import numpy' 2>/dev/null && break; DEBIAN_FRONTEND=noninteractive apt-get install -y -qq python3-numpy > "$PRIV/numpy.log" 2>&1 || sleep 10; done
python3 -c 'import numpy; print("numpy", numpy.__version__)' || { echo "numpy is missing"; exit 1; }
mkdir -p "$ROOT/trees"; rm -rf "$ROOT/trees/first" "$ROOT/trees/last"
for p in first last; do                                    # the trees that would ship: this one with the default on
  mkdir "$ROOT/trees/$p"; tar -C "$ROOT" --exclude=./data --exclude=./results --exclude=./trees --exclude=./private-textbook-default --exclude=./native/rei_native/target/release -cf - . | tar -C "$ROOT/trees/$p" -xf -
  mkdir -p "$ROOT/trees/$p/data"; (cd "$MAIN" && tar -cf - data) | tar -C "$ROOT/trees/$p" -xf -      # the repository's own data files
  python3 $E/gate.py flip "$ROOT/trees/$p" "$p" "$p"
done
FIRST="$ROOT/trees/first"; LAST="$ROOT/trees/last"
REI_BACKEND=native3 python3 -W ignore -m unittest tests.test_textbook_default tests.test_textbook > "$RES/unit_textbook.log" 2>&1 || { grep -E -A15 '^(FAIL|ERROR)' "$RES/unit_textbook.log" | head -n 80; echo "UNIT TESTS FAILED"; exit 1; }
tail -n 1 "$RES/unit_textbook.log"
if needs single || needs wall; then
  test -f "$DEV83" || { echo "missing $DEV83"; exit 1; }
  python3 $A/gate.py tasks "$PRIV/tasks" --io "$IO" --dev83 "$DEV83" --sm experiments/SM-0/dev ${LIM[@]+"${LIM[@]}"}
  [ "$SMOKE" = 1 ] || [ "$(wc -l < "$PRIV/tasks/all.jsonl")" = 724 ] || { echo "not the 724 development tasks"; exit 1; }
fi

declare -A SLOTS=(); USED=0; FAILED=0; CAP=$N; [ "$CAP" -ge 8 ] || CAP=8
reap() { local pid=0; wait -n -p pid "${!SLOTS[@]}" || FAILED=1; USED=$(( USED - SLOTS[$pid] )); unset "SLOTS[$pid]"; }        # named PIDs: the tee above never exits by itself
go() { local n=$1; shift; while [ "$USED" -gt 0 ] && [ $(( USED + n )) -gt "$CAP" ]; do reap; done; "$@" & SLOTS[$!]=$n; USED=$(( USED + n )); }
all() { while [ "$USED" -gt 0 ]; do reap; done; [ "$FAILED" = 0 ] || { echo "a run failed: no summary"; exit 1; }; }
run() {      # run TREE FOLDER WORKERS SEED TASKS [VARIABLE=VALUE ...]
  local t=$1 d=$2 w=$3 s=$4 f=$5; shift 5; local t0; t0=$(date +%s)
  env "$@" PYTHONHASHSEED="$s" python3 $A/unpinned.py "$t" "$d" --tasks "$f" --arms $ARM --budget "work:$SECS" --backend native3 --workers "$w" > "$d.log" 2>&1 \
    || { echo "$(basename "$d") FAILED: $(grep -oE '^[A-Za-z_.]*(Error|Exception|Interrupt)' "$d.log" | tail -n 1)"; return 1; }
  echo "[$(mins) min] $(basename "$d") in $(( $(date +%s) - t0 )) s"
}
stream() {   # stream TREE FOLDER WORKERS SEED ORDERS [VARIABLE=VALUE ...]
  local t=$1 d=$2 w=$3 s=$4 o=$5; shift 5; local t0; t0=$(date +%s)
  env "$@" PYTHONHASHSEED="$s" python3 "$t/experiments/ONE-REI-2/run.py" "$d" --io "$IO" --arms ONE --streams "S0-S3:${o//,/,S0-S3:}" --orders "$ORDERS" --backend native3 --workers "$w" "${LIFE[@]}" > "$d.log" 2>&1 \
    || { echo "$(basename "$d") FAILED"; tail -n 15 "$d.log"; return 1; }
  echo "[$(mins) min] $(basename "$d") in $(( $(date +%s) - t0 )) s"
}

RC=0
for PART in $PARTS; do
  OUT="$RES/$PART"; RAW="$OUT/raw"; mkdir -p "$RAW"; step "part $PART"
  CAP=$N; [ "$CAP" -ge 8 ] || CAP=8
  case $PART in
  single)
    python3 experiments/TEXTBOOK-2/confirm.py stage data/fam "$PRIV/f/tasks" ${LIM[@]+"${LIM[@]}"}; mkdir -p "$PRIV/f/raw"; T="$PRIV/tasks"
    go 4 run "$FIRST" "$RAW/first" 4 0 "$T/all.jsonl"
    go 4 run "$LAST" "$RAW/last" 4 0 "$T/all.jsonl"
    go 4 run "$MAIN" "$RAW/today" 4 0 "$T/all.jsonl"
    go 4 run "$FIRST" "$RAW/off" 4 0 "$T/all.jsonl" REI_TEXTBOOK=0
    go 4 run "$MAIN" "$RAW/legacy_today" 4 0 "$T/all.jsonl" REI_LEGACY_DEFAULTS=1
    go 4 run "$FIRST" "$RAW/legacy" 4 0 "$T/all.jsonl" REI_LEGACY_DEFAULTS=1
    for p in first last; do
      go 3 run "$ROOT/trees/$p" "$RAW/${p}_rev" 3 1 "$T/reversed.jsonl"
      go 2 run "$ROOT/trees/$p" "$RAW/${p}_h1" 2 2 "$T/first.jsonl"
      go 2 run "$ROOT/trees/$p" "$RAW/${p}_h2" 2 3 "$T/second.jsonl"
    done
    go 4 run "$FIRST" "$PRIV/f/raw/first" 4 0 "$PRIV/f/tasks/all.jsonl"
    go 4 run "$LAST" "$PRIV/f/raw/last" 4 0 "$PRIV/f/tasks/all.jsonl"
    go 4 run "$MAIN" "$PRIV/f/raw/today" 4 0 "$PRIV/f/tasks/all.jsonl"
    all; python3 $E/gate.py single "$OUT" "$T/all.jsonl" "$PRIV/f/tasks/all.jsonl" || RC=1;;
  life-*)
    a=${PART#life-}; W=8; CAP=10                               # the two repeated streams run beside the eight
    if [ "$a" = today ]; then go 8 stream "$MAIN" "$RAW/today" $W 0 "$ORDERS"; go 2 stream "$FIRST" "$RAW/off" 2 1 "$REP" REI_TEXTBOOK=0; R=off
    else go 8 stream "$ROOT/trees/$a" "$RAW/$a" $W 0 "$ORDERS"; go 2 stream "$ROOT/trees/$a" "$RAW/again" 2 1 "$REP"; R=again; fi
    all; python3 $E/gate.py life "$OUT" "$a" "$R:$a" || RC=1;;
  wall-*)
    W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(min(8, len(bench.physical_cpus(bench.topology())) or 1))"); echo "$W workers, one per physical core, one run at a time"
    case $PART in wall-1) L="today first last";; wall-2) L="first last today";; wall-3) L="last today first";; esac
    for a in $L; do
      case $a in today) T="$MAIN";; *) T="$ROOT/trees/$a";; esac; t0=$(date +%s)
      python3 -I "$T/experiments/EXT-3/bench_mode.py" "$RAW/$a" --tasks "$PRIV/tasks/all.jsonl" --arms $ARM --budget "wall:$WALL" --backend native3 --workers "$W" --no-compile > "$RAW/$a.log" 2>&1 || { echo "$a FAILED"; tail -n 15 "$RAW/$a.log"; exit 1; }
      echo "[$(mins) min] $a in $(( $(date +%s) - t0 )) s"
    done
    python3 $E/gate.py wall "$OUT" "$PRIV/tasks/all.jsonl" || RC=1;;
  unit-*)
    a=${PART#unit-}; python3 experiments/NATIVE-LOOKUP/suite.py "$ROOT/trees/$a" "$OUT/suite.json" "$N" ${SLIM[@]+"${SLIM[@]}"}
    python3 $E/gate.py unit "$OUT" "$a" "$MAIN" || RC=1;;
  esac
  echo "part $PART done, [$(mins) min]"
done
echo "TEXTBOOK-DEFAULT PARTS ($PARTS) DONE in $(mins) min, exit $RC"
exit "$RC"
