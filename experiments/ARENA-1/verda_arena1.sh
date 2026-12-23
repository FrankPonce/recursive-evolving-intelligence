#!/usr/bin/env bash
# ARENA-1 on Verda (the main session launches). ARENA_MODE=smoke (default) | full.
#   smoke  made-up tasks only: installs, checks isolation, runs both systems, prints SMOKE PASS or FAIL. Under one hour.
#   full   the frozen comparison of PLAN.md on CrossBeam's 127 string tasks. In stages, each stops the job if it fails:
#          frozen files match -> made-up tasks pass -> published score reproduced (3 h cap) -> REI and CrossBeam timed.
# Machine: one GPU, at least 4 physical cores, Ubuntu 24.04, run as root (RTX 6000 Ada first choice).
# Downloads from outside: CrossBeam's source at the pinned commit WITHOUT its checkpoints, ONE checkpoint (86.8 MB, checked
# against its git blob id), uv, Python 3.8, PyTorch, torch-scatter, numpy, absl-py, tqdm.
# Isolation: every CrossBeam process runs as user `arena`, with an empty environment and no network, and cannot read REI.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
MODE=${ARENA_MODE:-smoke}; case "$MODE" in smoke|full) ;; *) echo "ARENA_MODE must be smoke or full"; exit 2;; esac
X=experiments/ARENA-1; OUT=results/arena1-$MODE; [ -e "$OUT" ] && { echo "$OUT exists; not touched"; exit 2; }; mkdir -p "$OUT/runs"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
[ "$(id -u)" = 0 ] || { echo "run as root (needed to drop privileges and network)"; exit 2; }
CB_SHA=c43cb523fa9887513fb18bf088eb588f3fec5835
CKPT_PATH=trained_models/bustle/vw-bustle_sig-vsize/model-best-valid.ckpt
CKPT_BLOB=08d3cffed5d32544060e5a1bb444d24838d8bee5
A=/opt/arena; PY=$A/env/bin/python

step "1 machine"
{ echo "repo_commit: $(cat COMMIT 2>/dev/null || git rev-parse HEAD 2>/dev/null || echo archive)"; date -u; lscpu | grep -E 'Model name|^CPU\(s\)|Thread|Core'; free -g | head -2
  nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv; python3 --version; } | tee "$OUT/env.txt"
sha256sum $X/*.py $X/*.sh > "$OUT/code_sha256.txt"
if [ "$MODE" = full ]; then sha256sum -c --quiet $X/FREEZE.sha256 || { echo "STOP: files differ from the freeze"; exit 1; }
  echo "freeze ok: $(wc -l < $X/FREEZE.sha256) files, manifest $(sha256sum < $X/FREEZE.sha256 | cut -c1-64)" | tee -a "$OUT/env.txt"; fi
read -r C1 C2 C3 C4 C5 < <(python3 -I -c "
import sys; sys.path.insert(0, '.')
from rei import bench
c = bench.physical_cpus(bench.topology()); c = c[1:] + c[:1]
assert len(c) >= 4, 'at least 4 physical cores needed'
print(*(c * 2)[:5])")
echo "cores: timed $C1 (REI) and $C2 (CrossBeam); reproduction also $C3 $C4 $C5" | tee -a "$OUT/env.txt"

step "2 REI native build"
timeout 1200 bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 20 "$OUT/native_build.log"; exit 1; }
python3 -I -c "import sys; sys.path.insert(0, 'native/rei_native/target/pyimport'); import rei_native; print('rei_native ok')"
python3 -I -c "
import json, sys; sys.path.insert(0, '.')
from rei import runinfo
r = runinfo.static(); json.dump(r, open(sys.argv[1], 'w'), indent=1); print('REI commit', r['code'], 'native matches its sources:', r['native']['matches_tree'])
assert r['native']['matches_tree']" "$OUT/rei_runinfo.json"
python3 -m unittest tests.test_arena1

step "3 CrossBeam source, checkpoint, environment"
id arena > /dev/null 2>&1 || useradd --system --shell /usr/sbin/nologin --no-create-home arena
mkdir -p $A/code
git clone -q --filter=blob:none --no-checkout https://github.com/google-research/crossbeam.git $A/crossbeam
git -C $A/crossbeam sparse-checkout set --no-cone '/crossbeam/**/*.py' '/crossbeam/data/sygus/*.json' '/crossbeam/data/new/*.json' /LICENSE
git -C $A/crossbeam -c advice.detachedHead=false checkout -q $CB_SHA
[ "$(git -C $A/crossbeam rev-parse HEAD)" = $CB_SHA ]
if find $A/crossbeam -path '*/.git' -prune -o \( -name '*.ckpt' -o -name '*.pkl' \) -print | grep -q .; then echo "unexpected pickle in the source tree"; exit 1; fi
curl -sSfL --retry 3 -o $A/model.ckpt "https://raw.githubusercontent.com/google-research/crossbeam/$CB_SHA/$CKPT_PATH"
python3 -I $X/inspect_ckpt.py $A/model.ckpt $CKPT_BLOB | tee "$OUT/checkpoint.txt"
/opt/v/bin/pip install -q uv
export UV_PYTHON_INSTALL_DIR=$A/python
make_env() {  # $1 torch, $2 its index, $3 torch-scatter, $4 its wheel page
  rm -rf $A/env; /opt/v/bin/uv venv -q --python 3.8 $A/env
  /opt/v/bin/uv pip install -q --python $PY "setuptools==59.5.0" "numpy==1.22.4" "absl-py==1.0.0" "tqdm==4.64.0"
  /opt/v/bin/uv pip install -q --python $PY "torch==$1" --find-links "$2"
  /opt/v/bin/uv pip install -q --python $PY "torch-scatter==$3" --find-links "$4" --no-build
}
# everything outside runs through this: no network, user arena, empty environment, no way to regain privileges
OUTSIDE=(unshare -n setpriv --reuid arena --regid arena --clear-groups --no-new-privs env -i -C / PATH=/usr/bin:/bin HOME=/nonexistent
         LC_ALL=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=0)
gpu_test() { "${OUTSIDE[@]}" $PY -c "
import torch, torch_scatter
x = torch.randn(512, 512).cuda(); y = (x @ x).softmax(-1)
s = torch_scatter.scatter_add(y, torch.zeros(512, dtype=torch.long).cuda(), dim=0)
l = torch.nn.LSTM(64, 64).cuda()(torch.randn(3, 2, 64).cuda())[0]
assert torch.isfinite(s).all() and torch.isfinite(l).all() and abs(float(s.sum()) - 512) < 1
print('gpu ok', torch.__version__, torch.cuda.get_device_name(0), torch.cuda.get_arch_list())"; }
cp $X/wire.py $X/adapter_beam.py $A/code/
ENVNAME=published
make_env 1.10.2+cu113 https://download.pytorch.org/whl/cu113/torch_stable.html 2.0.9 https://data.pyg.org/whl/torch-1.10.0+cu113.html
chmod -R a+rX $A; nvidia-modprobe -u -c=0 2>/dev/null || true
if ! timeout 300 bash -c "$(declare -p OUTSIDE PY); $(declare -f gpu_test); gpu_test"; then
  echo "PyTorch 1.10.2 does not work on this GPU: using 2.1.2+cu118 (DISCLOSE)"; ENVNAME=newer-torch
  make_env 2.1.2+cu118 https://download.pytorch.org/whl/torch_stable.html 2.1.2+pt21cu118 https://data.pyg.org/whl/torch-2.1.0+cu118.html
  chmod -R a+rX $A; timeout 300 bash -c "$(declare -p OUTSIDE PY); $(declare -f gpu_test); gpu_test"
fi
echo "crossbeam_env: $ENVNAME" | tee -a "$OUT/env.txt"; /opt/v/bin/uv pip freeze --python $PY | tee "$OUT/crossbeam_freeze.txt"

step "4 isolation"
chmod 700 "$ROOT"
"${OUTSIDE[@]}" $PY - "$ROOT" <<'PYEOF'
import os, socket, sys
assert os.getuid() != 0
for host in (('1.1.1.1', 443), ('8.8.8.8', 53)):
    try: socket.create_connection(host, 3)
    except OSError: pass
    else: sys.exit('network is reachable')
try: os.listdir(sys.argv[1])
except PermissionError: pass
else: sys.exit('REI directory is readable')
left = set(os.environ) - {'PATH', 'HOME', 'LC_ALL', 'PYTHONDONTWRITEBYTECODE', 'OMP_NUM_THREADS', 'CUDA_VISIBLE_DEVICES', 'LC_CTYPE'}
assert not left, left
print('isolation ok: no network, user', os.getuid(), ', REI not readable, environment empty')
PYEOF

nvidia-smi --query-gpu=timestamp,utilization.gpu,memory.used,power.draw --format=csv,noheader -l 5 > "$OUT/gpu_samples.csv" 2>/dev/null & SMI=$!
trap 'kill $SMI 2>/dev/null || true' EXIT
# run NAME CORE SYSTEM(rei|gpu|cpu) SEED -- arena.py options
run() {
  local name=$1 core=$2 sys=$3 seed=$4; shift 5; local cmd
  if [ "$sys" = rei ]; then cmd=(taskset -c "$core" env -i PATH=/usr/bin:/bin HOME=/root LC_ALL=C.UTF-8 python3 -I "$ROOT/$X/adapter_rei.py")
  else local dev=cuda; [ "$sys" = cpu ] && dev=cpu
    cmd=(taskset -c "$core" "${OUTSIDE[@]}" $PY $A/code/adapter_beam.py --system crossbeam --repo $A/crossbeam --checkpoint $A/model.ckpt --seed "$seed" --device $dev); fi
  timeout "${CAP:-4h}" python3 -I $X/arena.py "$RUNS/$name.jsonl" --label "$name" "$@" -- "${cmd[@]}" && echo "done $name $(tail -n 1 "$RUNS/$name.jsonl")" \
    || { echo "RUN FAILED $name"; tail -n 15 "$RUNS/$name.stderr.log" || true; return 1; }
}

made_up() {  # both systems on the made-up tasks; the smoke run, and the first stage of the full run
  step "made-up tasks"
  S="--tasks $X/smoke/strings-visible.jsonl --hidden $X/smoke/strings-hidden.jsonl"; L="--tasks $X/smoke/lists-visible.jsonl --hidden $X/smoke/lists-hidden.jsonl"
  P=()
  { run rei-strings "$C1" rei 0 -- $S --limit 30; run rei-lists "$C1" rei 0 -- $L --limit 10; } & P+=($!)
  { run cbgpu-strings "$C2" gpu 1 -- $S --limit 30; run cbgpu-capped "$C2" gpu 1 -- $S --limit 600 --max-values 2000; run cbcpu-strings "$C2" cpu 1 -- $S --limit 30; } & P+=($!)
  RC=0; for p in "${P[@]}"; do wait "$p" || RC=1; done
  step "verdict on the made-up tasks"
  python3 -I $X/analyze.py smoke "$RUNS" || RC=1
  return $RC
}

if [ "$MODE" = smoke ]; then
  RUNS=$OUT/runs; RC=0; made_up || RC=1
  echo "ARENA-1 SMOKE finished in $(( ($(date +%s) - T0) / 60 )) min, status $RC"; exit $RC
fi

RUNS=$OUT/precheck; mkdir -p "$RUNS"
made_up || { echo "STOP: the made-up tasks failed; no benchmark task has been run"; exit 1; }
RUNS=$OUT/runs
step "5 benchmark tasks (counts only)"
python3 -I $X/prepare_tasks.py crossbeam $A/crossbeam /root/arena1_tasks
( cd /root/arena1_tasks && sha256sum ./*.jsonl ) | tee "$OUT/tasks_sha256.txt"
TK="--tasks /root/arena1_tasks/visible.jsonl --hidden /root/arena1_tasks/hidden.jsonl"
step "6 reproduction of CrossBeam's published result (50,000 candidates; five seeds share the GPU; not timed)"
P=(); i=0
for core in $C1 $C2 $C3 $C4 $C5; do i=$((i + 1)); seed=$i
  { CAP=2h run repro-sygus-s$seed "$core" gpu $seed -- $TK --set sygus --limit 600 --max-values 50000 && CAP=1h run repro-new-s$seed "$core" gpu $seed -- $TK --set new --limit 600 --max-values 50000; } & P+=($!)
done
RC=0; for p in "${P[@]}"; do wait "$p" || RC=1; done
[ $RC = 0 ] || { echo "STOP: a reproduction run failed or passed its time cap; REI has not been run on the benchmark"; exit 1; }
python3 -I $X/analyze.py repro "$OUT/runs" || { echo "STOP: published result not reproduced; REI has not been run on the benchmark"; exit 1; }
for k in 0 1 2; do
  step "7 timed round $k: REI 30 s beside CrossBeam GPU 60 s (read at every limit), each on its own core"
  run rei-30-r$k "$C1" rei 0 -- $TK --limit 30 --replicate $k & P1=$!
  run cbgpu-60-r$k "$C2" gpu $((k + 1)) -- $TK --limit 60 --replicate $k & P2=$!
  wait $P1; wait $P2
done
step "8 REI's other limits beside CrossBeam on one CPU core"
{ for s in 1 3 10 60; do run rei-$s-r0 "$C1" rei 0 -- $TK --limit $s; done; } & P1=$!
run cbcpu-60-r0 "$C2" cpu 1 -- $TK --limit 60 & P2=$!
wait $P1; wait $P2
step "9 verdict"
python3 -I $X/analyze.py full "$OUT/runs" | tee "$OUT/verdict.txt"
echo "ARENA-1 FULL DONE in $(( ($(date +%s) - T0) / 60 )) min"
