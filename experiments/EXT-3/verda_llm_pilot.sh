#!/usr/bin/env bash
# EXT-3 live-model DEVELOPMENT pilot on Verda: Qwen3.5-2B (official BF16 weights) through vLLM on one GPU.
# Launched by the main session only. Target: 1RTX6000ADA.10V (48 GB), image 24.04.cuda12.9. Development items only.
#
# Archive root = the repository, plus the staged data file:
#   data/ext3/dev_native_all.jsonl   (77 native dev tasks; sha256 checked below)
#   experiments/EXT-3/smoke_tasks.jsonl is committed in the repository.
# Usage (archive root):  bash experiments/EXT-3/verda_llm_pilot.sh
# Outputs: results/ext3/ (run.log, per-step logs, llm_*.json with per-call latency and tokens and GPU energy, env.txt).
#
# Version pins (verified 2026-12-20):
#   vllm 0.19.1 (2026-04-18): https://github.com/vllm-project/vllm/releases/tag/v0.19.1
#     Qwen3.5 family supported since v0.17.0: https://github.com/vllm-project/vllm/releases/tag/v0.17.0 (#34110);
#     0.19.1 is the last release whose PyPI wheel is CUDA 12 (torch 2.10.0, CUDA 12.8 runtime); v0.20.0 moved the
#     default wheel to CUDA 13.0 (https://github.com/vllm-project/vllm/releases/tag/v0.20.0), which needs a newer driver.
#   huggingface_hub 2.6.0 (2026-12-04), in its own venv (download only; never mixed with vLLM's dependencies).
#   Model: Qwen/Qwen3.5-2B @ 15852e8c16360a2fea060d615a32b45270f8a8fc (model card read 2026-12-20, Apache-2.0);
#     safetensors sha256 = the Hugging Face LFS oid below.
# Safety: generated code runs only in experiments/EXT-3/sandbox.py (fresh python -I -S, empty cwd, timeout, prlimit
# rlimits, no network via unshare -rn when available). The harness sends the model only the visible cases.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
OUT=results/ext3
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1

VLLM_VERSION=0.19.1
HFHUB_VERSION=2.6.0
MODEL_ID=Qwen/Qwen3.5-2B
MODEL_REV=15852e8c16360a2fea060d615a32b45270f8a8fc
SAFETENSORS=model.safetensors-00001-of-00001.safetensors
SAFETENSORS_SHA256=aa33250c4fc64891ddfaba3a314fd9542ea371843c387178b425fbcc5ed680b1
DEV=data/ext3/dev_native_all.jsonl
DEV_SHA256=d7df1dbaeeab1daf4b703695735cd27c556904c8d6f211cadd2b9db11433da0a
SMOKE=experiments/EXT-3/smoke_tasks.jsonl
HARNESS=experiments/EXT-3/llm_harness.py
WORK=${EXT3_WORK:-/opt/ext3}
MODEL_DIR=$WORK/qwen3.5-2b
PORT=8000
URL=http://127.0.0.1:$PORT
SERVED=Qwen/Qwen3.5-2B
SEED=20261220

export HF_HUB_ENABLE_HF_TRANSFER=0 HF_HUB_DISABLE_XET=1 HF_HUB_DISABLE_TELEMETRY=1
export VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1 PYTHONIOENCODING=utf-8

step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) STEP $*"; }
SERVER_PID=""
stop_server() {
  if [ -n "$SERVER_PID" ] && kill -0 "$SERVER_PID" 2>/dev/null; then
    kill "$SERVER_PID" || true
    for _ in $(seq 1 30); do kill -0 "$SERVER_PID" 2>/dev/null || break; sleep 1; done
    kill -9 "$SERVER_PID" 2>/dev/null || true
  fi
  SERVER_PID=""
}
trap stop_server EXIT
T0=$(date +%s)

step "0 data check"
test -f "$DEV" || { echo "missing $DEV (stage D:/Repos/rei-build/ext3-data-converted/dev_native_all.jsonl there)"; exit 1; }
echo "$DEV_SHA256  $DEV" | sha256sum -c -
test -f "$SMOKE"
mkdir -p "$WORK"

step "1 nvidia-smi"
nvidia-smi | tee "$OUT/nvidia-smi.txt"
nvidia-smi --query-gpu=name,driver_version,memory.total,power.limit --format=csv | tee -a "$OUT/nvidia-smi.txt"

step "2 install (vllm==$VLLM_VERSION, huggingface_hub==$HFHUB_VERSION)"
if ! python3 -m venv --clear "$WORK/vllm-venv" > "$OUT/venv.log" 2>&1; then
  echo "python3 venv unavailable: installing python3-venv, python3-dev, build-essential (apt)"
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq > "$OUT/apt.log" 2>&1
  apt-get install -y -qq python3-venv python3-dev build-essential >> "$OUT/apt.log" 2>&1
  python3 -m venv --clear "$WORK/vllm-venv"
fi
python3 -m venv --clear "$WORK/hf-venv"
"$WORK/vllm-venv/bin/pip" install -q "vllm==$VLLM_VERSION" > "$OUT/install_vllm.log" 2>&1
"$WORK/hf-venv/bin/pip" install -q "huggingface_hub==$HFHUB_VERSION" > "$OUT/install_hf.log" 2>&1
"$WORK/vllm-venv/bin/python" -c "import vllm, torch; print('vllm', vllm.__version__, 'torch', torch.__version__, 'cuda', torch.version.cuda, 'gpu', torch.cuda.is_available())"
"$WORK/vllm-venv/bin/python" -c "import vllm, sys; sys.exit(0 if vllm.__version__ == '$VLLM_VERSION' else 1)"

step "3 download $MODEL_ID @ $MODEL_REV"
"$WORK/hf-venv/bin/python" -c "
from huggingface_hub import snapshot_download
p = snapshot_download(repo_id='$MODEL_ID', revision='$MODEL_REV', local_dir='$MODEL_DIR')
print('downloaded to', p)" > "$OUT/download.log" 2>&1
tail -n 1 "$OUT/download.log"
sha256sum "$MODEL_DIR/$SAFETENSORS" | tee "$OUT/model_sha256.txt"
echo "$SAFETENSORS_SHA256  $MODEL_DIR/$SAFETENSORS" | sha256sum -c -

step "4 vllm serve (background), wait for /v1/models (15 min max)"
LMO=""
if "$WORK/vllm-venv/bin/python" -c "import vllm.engine.arg_utils as m, sys; sys.exit(0 if 'language_model_only' in open(m.__file__).read() else 1)"; then
  LMO="--language-model-only"     # text only: skip the vision encoder (model card, Text-Only)
fi
echo "text-only flag: ${LMO:-not available in this vLLM}"
"$WORK/vllm-venv/bin/vllm" serve "$MODEL_DIR" --served-model-name "$SERVED" --dtype bfloat16 \
  --max-model-len 40960 --gpu-memory-utilization 0.85 --seed "$SEED" --host 127.0.0.1 --port "$PORT" $LMO \
  > "$OUT/vllm_server.log" 2>&1 &
SERVER_PID=$!
READY=0
for i in $(seq 1 180); do
  if ! kill -0 "$SERVER_PID" 2>/dev/null; then echo "server exited"; tail -n 50 "$OUT/vllm_server.log"; exit 1; fi
  if python3 -I -c "import urllib.request as u, sys; sys.stdout.write(u.urlopen('$URL/v1/models', timeout=5).read().decode())" \
       > "$OUT/models.json" 2>/dev/null; then READY=1; break; fi
  sleep 5
done
[ "$READY" = 1 ] || { echo "server not ready after 15 min"; tail -n 50 "$OUT/vllm_server.log"; exit 1; }
cat "$OUT/models.json"; echo
echo "server ready after $(( $(date +%s) - T0 )) s since start"

step "4b idle GPU power baseline (30 s, server loaded, no requests)"
timeout 31 nvidia-smi --query-gpu=timestamp,power.draw,memory.used --format=csv,noheader,nounits -lms 1000 \
  > "$OUT/gpu_idle.csv" || true
awk -F', ' '{s+=$2; n++} END {if (n) printf "idle mean power %.1f W over %d samples\n", s/n, n}' "$OUT/gpu_idle.csv"

step "5 load test (a few tokens)"
python3 -I -c "
import json, urllib.request as u
body = {'model': '$SERVED', 'messages': [{'role': 'user', 'content': 'Reply with the single word OK.'}], 'max_tokens': 8,
        'temperature': 0, 'chat_template_kwargs': {'enable_thinking': False}}
r = json.load(u.urlopen(u.Request('$URL/v1/chat/completions', data=json.dumps(body).encode(),
                                  headers={'Content-Type': 'application/json'}), timeout=300))
msg = r['choices'][0]['message'].get('content') or ''
print('REPLY:', repr(msg), 'usage:', r.get('usage'))
assert msg.strip(), 'empty reply'" | tee "$OUT/load_test.txt"

step "6 smoke: 3 problems, thinking off"
python3 -I "$HARNESS" "$SMOKE" --backend openai --url "$URL" --model "$SERVED" --think off --policy visible-3 \
  --max-tokens 4096 --limit 3 --gpu-energy --out "$OUT/llm_smoke_off.json" > "$OUT/smoke_off.log" 2>&1
tail -n 1 "$OUT/smoke_off.log"
python3 -I -c "
import json; s = json.load(open('$OUT/llm_smoke_off.json'))['summary']
assert s['tasks'] == 3 and s['errors'] == 0 and s['calls'] >= 3, s
print('smoke ok:', s['hidden_pass'], 'of 3 hidden passes')"

step "6b latency subset: first 10 dev tasks, thinking off, one request at a time (uncontended latency)"
python3 -I "$HARNESS" "$DEV" --backend openai --url "$URL" --model "$SERVED" --think off --policy visible-3 \
  --max-tokens 4096 --limit 10 --workers 1 --gpu-energy --out "$OUT/llm_dev_off_latency10.json" > "$OUT/dev_off_latency10.log" 2>&1
tail -n 1 "$OUT/dev_off_latency10.log"

step "7 77 dev tasks, thinking off (16 concurrent requests)"
python3 -I "$HARNESS" "$DEV" --backend openai --url "$URL" --model "$SERVED" --think off --policy visible-3 \
  --max-tokens 4096 --workers 16 --gpu-energy --out "$OUT/llm_dev_off.json" > "$OUT/dev_off.log" 2>&1
tail -n 1 "$OUT/dev_off.log"

step "8 77 dev tasks, thinking on (24 concurrent requests)"
python3 -I "$HARNESS" "$DEV" --backend openai --url "$URL" --model "$SERVED" --think on --policy visible-3 \
  --max-tokens 16384 --workers 24 --gpu-energy --out "$OUT/llm_dev_on.json" > "$OUT/dev_on.log" 2>&1
tail -n 1 "$OUT/dev_on.log"

step "9 record versions"
{
  echo "date_utc: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo 'not a git checkout (archive)')"
  echo "model: $MODEL_ID @ $MODEL_REV"; cat "$OUT/model_sha256.txt"
  echo "dev_tasks: $DEV sha256 $DEV_SHA256"
  echo "vllm: $("$WORK/vllm-venv/bin/python" -c 'import vllm; print(vllm.__version__)')"
  echo "torch: $("$WORK/vllm-venv/bin/python" -c 'import torch; print(torch.__version__, "cuda", torch.version.cuda)')"
  echo "text_only_flag: ${LMO:-none}"
  echo "driver/gpu: $(nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader)"
  echo "nvcc: $(nvcc --version 2>/dev/null | tail -n 1 || echo 'not installed')"
  echo "python (harness): $(python3 --version)"
  echo "os: $(. /etc/os-release && echo "$PRETTY_NAME")"; echo "cpu: $(lscpu | grep 'Model name' | sed 's/ \+/ /g')"
  echo "--- pip freeze (vllm venv)"; "$WORK/vllm-venv/bin/pip" freeze
  echo "--- pip freeze (hf venv)"; "$WORK/hf-venv/bin/pip" freeze
} > "$OUT/env.txt" 2>&1
head -n 12 "$OUT/env.txt"

step "10 stop server"
stop_server
echo "EXT-3 LLM PILOT DONE in $(( $(date +%s) - T0 )) s"
