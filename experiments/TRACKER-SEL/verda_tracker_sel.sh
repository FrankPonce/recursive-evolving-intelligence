#!/usr/bin/env bash
# TRACKER-SEL (next cycle item 4) on a Verda CPU machine. Main session launches; SMOKE=1 first. Archive root =
# claude/tracker-sel. Frozen rule: experiments/TRACKER-SEL/PREREG.md (committed before any number).
# LIQUID-1's saved files must be staged OUTSIDE the repository archive (never committed), at $LQ1 (default ./lq1):
#   $LQ1/data/val.pkl (66 MB), $LQ1/data/test.pkl (347 MB), $LQ1/models/metrics.json (25 KB),
#   $LQ1/models/gru.pt (91 KB), $LQ1/models/lstm.pt (90 KB), $LQ1/models/cfc-32.pt (27 KB)
# Steps (all output under results/tracker-sel[-smoke]/):
#   1 environment (numpy, torch CPU) and unit gate (tests.test_tracker_sel, tests.test_liquid)
#   2 headroom.py: regenerate per-event errors by inference (checked against LIQUID-1's metrics.json), rule 1, and the
#     selector (rule 2) only if rule 1 finds real headroom
# Sequential, no background jobs, no `wait`.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
LQ1=${LQ1:-lq1}
OUT=results/tracker-sel; [ "${SMOKE:-0}" = 1 ] && OUT=results/tracker-sel-smoke
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
SM=""; [ "${SMOKE:-0}" = 1 ] && SM="--smoke"

step "0 environment and staged LIQUID-1 files"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name'; python3 --version; nproc; } | tee "$OUT/env.txt"
for f in data/val.pkl data/test.pkl models/metrics.json models/gru.pt; do test -f "$LQ1/$f" || { echo "missing $LQ1/$f"; exit 1; }; done
sha256sum "$LQ1"/data/*.pkl "$LQ1"/models/*.pt "$LQ1"/models/metrics.json | tee "$OUT/lq1_sha256.txt"
python3 -c "import numpy" 2>/dev/null || python3 -m pip install --user --quiet numpy
python3 -c "import torch" 2>/dev/null || python3 -m pip install --user --quiet torch --index-url https://download.pytorch.org/whl/cpu
python3 -c "import numpy, torch; print('numpy', numpy.__version__, 'torch', torch.__version__)" | tee -a "$OUT/env.txt"

step "1 unit gate"
REI_BACKEND=python python3 -m unittest tests.test_tracker_sel tests.test_liquid > "$OUT/unit.log" 2>&1 || { tail -n 30 "$OUT/unit.log"; exit 1; }
tail -n 1 "$OUT/unit.log"

step "2 headroom (and selector if rule 1 passes)"
python3 -I experiments/TRACKER-SEL/headroom.py "$LQ1" "$OUT" $SM | tail -n 30
echo "TRACKER-SEL DONE in $(( ($(date +%s) - T0) / 60 )) min"
