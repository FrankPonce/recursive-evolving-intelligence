#!/usr/bin/env bash
# CROSS-1 shared development benchmark on a Verda CPU machine (main session launches). Development material only.
# Archive root = an integration commit (make_integration.sh) that contains the plugins named in CROSS1_PLUGINS, plus the
# material files listed in experiments/EXT-3/cross1_material.json (missing ones are skipped and reported).
# Usage (archive root):
#   CROSS1_PLUGINS="--plugin P=rei.poly:installed --plugin A=rei.stitch:installed ..." CROSS1_STACK=P,A,W,G,DA \
#     bash experiments/EXT-3/verda_cross1.sh            (SMOKE=1: a few tasks per set)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/cross1; mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)" > "$OUT/env.txt"; lscpu | grep 'Model name' >> "$OUT/env.txt"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
LIM=""; [ "${SMOKE:-0}" = 1 ] && LIM="--limit 6"
# fixed-work and fixed-wall runs are separate (NEURO-PARALLEL-1); CROSS1_MODES="work:10 wall:10" by default
for B in ${CROSS1_MODES:-work:10 wall:10}; do
  # shellcheck disable=SC2086
  python3 -I experiments/EXT-3/cross1.py "$OUT/${B%%:*}" --material experiments/EXT-3/cross1_material.json ${CROSS1_PLUGINS:-} \
    --stack "${CROSS1_STACK:-}" --budget "$B" --backend native3 --workers "$W" $LIM
done
# the comparison table (Qwen rows from the pilot outputs in the repository)
python3 -I experiments/EXT-3/neuro_table.py --set ext3_dev77 --rei work="$OUT/work" --rei wall="$OUT/wall" \
  --label B="current native3" ${CROSS1_LABELS:-} \
  --qwen "Qwen3.5-2B thinking off=experiments/EXT-3/results/verda/llm_dev_off.json" \
  --qwen "Qwen3.5-2B thinking on=experiments/EXT-3/results/verda/llm_dev_on.json" --qwen-idle-w 34.9 \
  --out "$OUT/table" > /dev/null || echo "table step failed (runs are kept)"
echo "CROSS-1 DONE"
