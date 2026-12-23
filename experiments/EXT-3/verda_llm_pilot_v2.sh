#!/usr/bin/env bash
# EXT-3 live-model development run v2 on Verda (main session launches). Development items only.
# Implements the approved pilot review (2026-12-20):
#   * corrected protocol: bounded retry history (harness --history bounded), raw responses kept (--save-responses),
#     per-call outcome taxonomy, explicit card sampling (vLLM applies no model-side defaults: no generation_config);
#   * token caps compared on dev: thinking off 4,096 vs 8,192; thinking on 16,384 vs 32,768 (card recommendation);
#   * model controls: Qwen3.5-0.8B, Qwen3.5-2B (primary), Qwen3.5-4B, thinking on and off;
#   * quantized 2B deployment arm: vLLM on-the-fly FP8 weight quantization of the OFFICIAL weights (--quantization fp8);
#     no third-party re-quantization;
#   * optional Phase-2 packed tasks (if staged).
# The original pilot (verda_llm_pilot.sh, results/verda/) is kept unchanged as the record.
#
# Target: 1RTX6000ADA.10V (48 GB), image 24.04.cuda12.9. Archive root = the repository plus:
#   data/ext3/dev_native_all.jsonl   sha256 d7df1dba... (same file as the pilot)
#   data/ext3/dev_p2_nonlf.jsonl     sha256 ecb1b15d... (optional: 31 Phase-2 dev tasks, packed / kernel-scalar)
# Usage (archive root): bash experiments/EXT-3/verda_llm_pilot_v2.sh
# Arms run in priority order; no new arm starts after START_LIMIT_MIN minutes (default 95), so a 120-minute deadline
# holds. A model server that fails to start skips its arms (logged) instead of aborting the run.
# Pins and their sources: see verda_llm_pilot.sh (vllm 0.19.1, huggingface_hub 2.6.0).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
OUT=results/ext3v2
mkdir -p "$OUT" "$OUT/responses"
exec > >(tee -a "$OUT/run.log") 2>&1

VLLM_VERSION=0.19.1
HFHUB_VERSION=2.6.0
DEV=data/ext3/dev_native_all.jsonl
DEV_SHA256=d7df1dbaeeab1daf4b703695735cd27c556904c8d6f211cadd2b9db11433da0a
DEVP2=data/ext3/dev_p2_nonlf.jsonl
DEVP2_SHA256=ecb1b15d73d0510d2e58ccecfca9e869c995b306ba55fb7a1a0090a17610ca46
HARNESS=experiments/EXT-3/llm_harness.py
WORK=${EXT3_WORK:-/opt/ext3}
START_LIMIT_MIN=${START_LIMIT_MIN:-95}
PORT=8000
URL=http://127.0.0.1:$PORT
SEED=20261220

# model id | revision | "file=sha256 ..." (official Qwen repos; LFS oids verified 2026-12-20)
M08="Qwen/Qwen3.5-0.8B|2fc06364715b967f1860aea9cf38778875588b17|model.safetensors-00001-of-00001.safetensors=04b1c301231dd422b8860db31311ab2721511346a32cb1e079c4c4e5f1fe4696"
M2="Qwen/Qwen3.5-2B|15852e8c16360a2fea060d615a32b45270f8a8fc|model.safetensors-00001-of-00001.safetensors=aa33250c4fc64891ddfaba3a314fd9542ea371843c387178b425fbcc5ed680b1"
M4="Qwen/Qwen3.5-4B|851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a|model.safetensors-00001-of-00002.safetensors=26a93f066e1916adb13453dae5a0c707c0fbc71299ed98779571a907b8e74c61 model.safetensors-00002-of-00002.safetensors=cb544bd9bfae93dc59b0f22b292f5933573854a7f9b97835c67060d7d910e188"

export HF_HUB_ENABLE_HF_TRANSFER=0 HF_HUB_DISABLE_XET=1 HF_HUB_DISABLE_TELEMETRY=1
export VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1 PYTHONIOENCODING=utf-8

step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
T0=$(date +%s)
SERVER_PID=""
stop_server() {
  if [ -n "$SERVER_PID" ] && kill -0 "$SERVER_PID" 2>/dev/null; then
    kill "$SERVER_PID" || true
    for _ in $(seq 1 60); do kill -0 "$SERVER_PID" 2>/dev/null || break; sleep 1; done
    kill -9 "$SERVER_PID" 2>/dev/null || true
  fi
  SERVER_PID=""
  sleep 5
}
trap stop_server EXIT
time_left() { [ $(( ($(date +%s) - T0) / 60 )) -lt "$START_LIMIT_MIN" ]; }

step "0 data check"
echo "$DEV_SHA256  $DEV" | sha256sum -c -
HAVE_P2=0
if [ -f "$DEVP2" ]; then echo "$DEVP2_SHA256  $DEVP2" | sha256sum -c - && HAVE_P2=1; fi
echo "phase-2 tasks staged: $HAVE_P2"
mkdir -p "$WORK"

step "1 nvidia-smi"
nvidia-smi | tee "$OUT/nvidia-smi.txt"

step "2 install"
if ! python3 -m venv --clear "$WORK/vllm-venv" > "$OUT/venv.log" 2>&1; then
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq > "$OUT/apt.log" 2>&1
  apt-get install -y -qq python3-venv python3-dev build-essential >> "$OUT/apt.log" 2>&1
  python3 -m venv --clear "$WORK/vllm-venv"
fi
python3 -m venv --clear "$WORK/hf-venv"
"$WORK/vllm-venv/bin/pip" install -q "vllm==$VLLM_VERSION" > "$OUT/install_vllm.log" 2>&1
"$WORK/hf-venv/bin/pip" install -q "huggingface_hub==$HFHUB_VERSION" > "$OUT/install_hf.log" 2>&1
"$WORK/vllm-venv/bin/python" -c "import vllm, sys; print('vllm', vllm.__version__); sys.exit(0 if vllm.__version__ == '$VLLM_VERSION' else 1)"
LMO=""
if "$WORK/vllm-venv/bin/python" -c "import vllm.engine.arg_utils as m, sys; sys.exit(0 if 'language_model_only' in open(m.__file__).read() else 1)"; then LMO="--language-model-only"; fi

download() {   # $1 = spec
  local id rev files dir
  IFS='|' read -r id rev files <<< "$1"
  dir="$WORK/$(basename "$id")"
  "$WORK/hf-venv/bin/python" -c "
from huggingface_hub import snapshot_download
print(snapshot_download(repo_id='$id', revision='$rev', local_dir='$dir'))" >> "$OUT/download.log" 2>&1
  for fs in $files; do
    echo "${fs#*=}  $dir/${fs%%=*}" | sha256sum -c - | tee -a "$OUT/model_sha256.txt"
  done
}

step "3 download (official Qwen repos, pinned revisions, hash-checked)"
download "$M2"; download "$M08"; download "$M4"

serve() {      # $1 = spec, $2 = served name, $3.. = extra flags; returns 1 if not ready in 15 min
  local id rev files dir
  IFS='|' read -r id rev files <<< "$1"; shift
  local name=$1; shift
  dir="$WORK/$(basename "$id")"
  stop_server
  "$WORK/vllm-venv/bin/vllm" serve "$dir" --served-model-name "$name" --dtype bfloat16 --max-model-len 40960 \
    --gpu-memory-utilization 0.85 --seed "$SEED" --host 127.0.0.1 --port "$PORT" $LMO "$@" \
    > "$OUT/vllm_server_${name//\//_}.log" 2>&1 &
  SERVER_PID=$!
  for _ in $(seq 1 180); do
    kill -0 "$SERVER_PID" 2>/dev/null || { echo "server $name exited"; tail -n 30 "$OUT/vllm_server_${name//\//_}.log"; SERVER_PID=""; return 1; }
    if python3 -I -c "import urllib.request as u; u.urlopen('$URL/v1/models', timeout=5)" 2>/dev/null; then
      echo "server $name ready"; return 0; fi
    sleep 5
  done
  echo "server $name not ready after 15 min"; stop_server; return 1
}

idle() {       # $1 = tag
  timeout 31 nvidia-smi --query-gpu=timestamp,power.draw,memory.used --format=csv,noheader,nounits -lms 1000 \
    > "$OUT/gpu_idle_$1.csv" || true
  awk -F', ' '{s+=$2; n++} END {if (n) printf "idle mean power %.1f W (%d samples)\n", s/n, n}' "$OUT/gpu_idle_$1.csv"
}

arm() {        # $1 = arm name, $2 = served model, $3 = think, $4 = max tokens, $5 = workers, $6 = tasks, $7.. = extra
  local name=$1 model=$2 think=$3 maxt=$4 workers=$5 tasks=$6; shift 6
  if ! time_left; then echo "SKIP arm $name: start limit ${START_LIMIT_MIN} min reached"; return 0; fi
  step "arm $name ($model, think $think, max_tokens $maxt, workers $workers)"
  python3 -I "$HARNESS" "$tasks" --backend openai --url "$URL" --model "$model" --think "$think" --policy visible-3 \
    --max-tokens "$maxt" --workers "$workers" --history bounded --gpu-energy \
    --save-responses "$OUT/responses/$name.jsonl" --out "$OUT/llm_$name.json" "$@" > "$OUT/$name.log" 2>&1 \
    || echo "arm $name FAILED (see $OUT/$name.log)"
  tail -n 1 "$OUT/$name.log"
}

step "4 Qwen3.5-2B BF16 (primary)"
if serve "$M2" "Qwen/Qwen3.5-2B"; then
  idle q2b
  python3 -I -c "
import json, urllib.request as u
b = {'model': 'Qwen/Qwen3.5-2B', 'messages': [{'role': 'user', 'content': 'Reply with the single word OK.'}], 'max_tokens': 8,
     'temperature': 0, 'chat_template_kwargs': {'enable_thinking': False}}
r = json.load(u.urlopen(u.Request('$URL/v1/chat/completions', data=json.dumps(b).encode(), headers={'Content-Type': 'application/json'}), timeout=300))
print('REPLY:', repr(r['choices'][0]['message'].get('content')))" | tee "$OUT/load_test.txt"
  arm q2b_off_8k   Qwen/Qwen3.5-2B off 8192  16 "$DEV"
  arm q2b_on_32k   Qwen/Qwen3.5-2B on  32768 24 "$DEV"
  arm q2b_off_4k   Qwen/Qwen3.5-2B off 4096  16 "$DEV"
  arm q2b_on_16k   Qwen/Qwen3.5-2B on  16384 24 "$DEV"
  arm q2b_off_8k_latency10 Qwen/Qwen3.5-2B off 8192 1 "$DEV" --limit 10
  if [ "$HAVE_P2" = 1 ]; then
    arm q2b_on_32k_p2  Qwen/Qwen3.5-2B on  32768 24 "$DEVP2"
    arm q2b_off_8k_p2  Qwen/Qwen3.5-2B off 8192  16 "$DEVP2"
  fi
fi

step "5 Qwen3.5-0.8B BF16 (smaller control)"
if time_left && serve "$M08" "Qwen/Qwen3.5-0.8B"; then
  idle q08b
  arm q08b_off_8k Qwen/Qwen3.5-0.8B off 8192  16 "$DEV"
  arm q08b_on_32k Qwen/Qwen3.5-0.8B on  32768 24 "$DEV"
fi

step "6 Qwen3.5-4B BF16 (larger control)"
if time_left && serve "$M4" "Qwen/Qwen3.5-4B"; then
  idle q4b
  arm q4b_off_8k Qwen/Qwen3.5-4B off 8192  16 "$DEV"
  arm q4b_on_32k Qwen/Qwen3.5-4B on  32768 24 "$DEV"
fi

step "7 Qwen3.5-2B FP8 (quantized deployment arm: on-the-fly FP8 of the official weights)"
if time_left && serve "$M2" "Qwen/Qwen3.5-2B-fp8" --quantization fp8; then
  idle q2bfp8
  arm q2bfp8_off_8k Qwen/Qwen3.5-2B-fp8 off 8192  16 "$DEV"
  arm q2bfp8_on_32k Qwen/Qwen3.5-2B-fp8 on  32768 24 "$DEV"
fi

step "8 record versions"
{
  echo "date_utc: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo 'not a git checkout (archive)')"
  cat "$OUT/model_sha256.txt"
  echo "dev_tasks: $DEV $DEV_SHA256; phase2 staged: $HAVE_P2"
  echo "vllm: $("$WORK/vllm-venv/bin/python" -c 'import vllm; print(vllm.__version__)')"
  echo "torch: $("$WORK/vllm-venv/bin/python" -c 'import torch; print(torch.__version__, "cuda", torch.version.cuda)')"
  echo "text_only_flag: ${LMO:-none}"
  echo "driver/gpu: $(nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader)"
  echo "python (harness): $(python3 --version)"; echo "os: $(. /etc/os-release && echo "$PRETTY_NAME")"
  echo "cpu: $(lscpu | grep 'Model name' | head -n 1 | sed 's/ \+/ /g')"
  echo "--- pip freeze (vllm venv)"; "$WORK/vllm-venv/bin/pip" freeze
} > "$OUT/env.txt" 2>&1

step "9 stop server"
stop_server
echo "EXT-3 LLM RUN v2 DONE in $(( ($(date +%s) - T0) / 60 )) min"
