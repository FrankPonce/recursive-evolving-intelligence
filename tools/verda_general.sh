#!/usr/bin/env bash
# The "general" scoreboard (tools/general_board.py) on one tree, or on two with a comparison. Run from the root of the tree that holds this file.
#   DATA=dir bash tools/verda_general.sh                                      this tree
#   DATA=dir TREE_A=../old TREE_B=. ENV_B="REI_TYPES=1 REI_TYPES_DECIMALS=1" bash tools/verda_general.sh      B against A
#   DATA=dir AGAINST=earlier/out/A bash tools/verda_general.sh                this tree against a saved run (its rows.jsonl)
# DATA holds public-dev.json, types1-A.json, types1-B.json. OUT (default results/general) must be new. WORKERS 8, SECS 10.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"
DATA="${DATA:-data/general}"; OUT="${OUT:-results/general}"; TREE_A="${TREE_A:-$ROOT}"; TREE_B="${TREE_B:-}"; AGAINST="${AGAINST:-}"
[ ! -e "$OUT" ] || { echo "$OUT exists"; exit 1; }
for f in public-dev.json types1-A.json types1-B.json; do test -f "$DATA/$f" || { echo "missing $DATA/$f"; exit 1; }; done
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
for v in $(compgen -e | grep -E '^REI_' || true); do unset "$v"; done
export OMP_NUM_THREADS=1 PYTHONIOENCODING=utf-8
export DEBIAN_FRONTEND=noninteractive
for i in $(seq 1 60); do                      # the boot-time updater may hold the apt lock
  python3 -c 'import numpy' 2>/dev/null && break
  { apt-get update -qq && apt-get install -y -qq python3-numpy; } > "$OUT/numpy.log" 2>&1 || sleep 10
done
python3 -c 'import numpy'
one() {   # NAME TREE ENV
  local tree; tree="$(cd "$2" && pwd)"; echo; echo "=== $1: $(cat "$tree/.git_archival.txt" 2>/dev/null | head -n 1 || true) $3"
  (cd "$tree" && bash native/harness/build_linux.sh) > "$OUT/build_$1.log" 2>&1 || { tail -n 30 "$OUT/build_$1.log"; exit 1; }
  # shellcheck disable=SC2086
  env $3 python3 -I tools/general_board.py toy "$OUT/toy_$1" --tree "$tree" --workers 8 > "$OUT/toy_$1.log" 2>&1 || { tail -n 30 "$OUT/toy_$1.log"; exit 1; }
  tail -n 1 "$OUT/toy_$1.log"
  # shellcheck disable=SC2086
  env $3 python3 -I tools/general_board.py run "$OUT/$1" --data "$DATA" --tree "$tree" --secs "${SECS:-10}" --workers "${WORKERS:-8}"
}
one A "$TREE_A" "${ENV_A:-}"
if [ -n "$TREE_B" ]; then one B "$TREE_B" "${ENV_B:-}"; echo; echo "=== B against A"; python3 -I tools/general_board.py compare "$OUT/A" "$OUT/B"; fi
if [ -n "$AGAINST" ]; then echo; echo "=== this run against $AGAINST"; python3 -I tools/general_board.py compare "$AGAINST" "$OUT/A"; fi
echo "done"
