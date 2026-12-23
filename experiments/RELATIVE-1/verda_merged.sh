#!/usr/bin/env bash
# RELATIVE-1, after ADOPT: does the merged tree with the switch on BY DEFAULT give the judged run's rows? (no environment variable set)
# the 724 single shot, one lifelong stream (compared afterwards with ss_on_* and life_ON of the judged run), then the unit suite alone.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"; OUT="$ROOT/results/relative-1-merged"; mkdir -p "$OUT"
unset REI_RELATIVE REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_LIMITS REI_LIB_BOUND REI_BACKEND || true
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 40 "$OUT/native_build.log"; exit 1; }
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)"); echo "workers $W"
bm() { local n=$1; shift; python3 -I experiments/EXT-3/bench_mode.py "$OUT/$n" "$@" --arms NEW+ALL+M2r+W2 --budget work:10 --backend native3 --workers "$W" > "$OUT/$n.log" 2>&1; echo "$n: $(tail -n 1 "$OUT/$n.log" | cut -c1-200)"; }
bm ss_dev592 --io-dir data/dev --io-glob 'S[0-3][AB]-io.json'
bm ss_dev83 --tasks data/ext3/dev_native_all.jsonl
bm ss_sm55 --io-dir experiments/SM-0/dev --io-glob 'SM0-*-io.json'
python3 -I experiments/MBX-A0-S0-diagnostics/cascade.py "$OUT/life" run --arms FIXED --io data/dev --sets DEV --streams S0-S3:XYZW \
  --orders XYZW,ZWXY,YZWX,WXYZ,WZYX,YXWZ,ZYXW,XWZY --backend native3 --secs 10 --sessions 8 --workers "$W" > "$OUT/life.log" 2>&1
echo "life: $(tail -n 1 "$OUT/life.log" | cut -c1-200)"
mkdir -p "$OUT/unit"; ls tests/test_*.py | sed 's#/#.#; s#\.py$##' > "$OUT/modules.txt"
one() { if timeout 1500 python3 -m unittest "$1" > "$2/$1.log" 2>&1; then echo "ok $1"; else echo "FAIL $1"; fi; }; export -f one
xargs -P 4 -I{} bash -c "one {} '$OUT/unit'" < "$OUT/modules.txt" > "$OUT/unit.txt"
grep FAIL "$OUT/unit.txt" | cut -d' ' -f2 > "$OUT/again.txt" || true
while read -r m; do echo "alone: $(one "$m" "$OUT/unit")"; done < "$OUT/again.txt" | tee "$OUT/unit_alone.txt"
echo "modules $(wc -l < "$OUT/modules.txt"), failed beside others $(wc -l < "$OUT/again.txt"), failed alone $(grep -c 'FAIL' "$OUT/unit_alone.txt" || true)"
echo MERGED-CHECK DONE
