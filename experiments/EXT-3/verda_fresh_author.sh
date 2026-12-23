#!/usr/bin/env bash
# EXT-3 FRESH-1 authoring and independent testing on Verda (main session launches; the implementer never sees output).
# Authors: OpenAI gpt-oss-20b and Mistral Ministral-3-14B-Reasoning-2512 (self-hosted open weights, official repos,
# ungated, Apache-2.0, pinned revisions, LFS hashes checked), plus Claude-authored items staged by the custodian.
# Testers: always a different vendor from the author (OpenAI items -> Mistral; Mistral items -> OpenAI; Claude items ->
# half Mistral, half OpenAI). References run only in the sandbox. Output: results/ext3fresh/ ONLY (sealed by the main
# session). Every step prints COUNTS ONLY.
#
# Target: 1RTX6000ADA.10V (48 GB), image 24.04.cuda12.9. Archive root = the repository, plus optionally
#   data/ext3fresh/claude_authored.jsonl   (the Claude custodian's items, CLAUDE_AUTHOR_BRIEF.md schema)
# Usage (archive root): bash experiments/EXT-3/verda_fresh_author.sh
# Smoke (about 10 % of every quota): QUOTA_SCALE=0.1 bash experiments/EXT-3/verda_fresh_author.sh
#
# Models (verified 2026-12-20 on their official Hugging Face pages):
#   openai/gpt-oss-20b @ 6cee5e81ee83917806bbde320786a8fb61efebee  (MXFP4 weights, fits 16 GB; harmony format handled
#     by vLLM's chat template; reasoning effort via the system prompt "Reasoning: high")
#   mistralai/Ministral-3-14B-Reasoning-2512 @ 5d85865c0abc856c74b7e34088d66660f3d6db40  (BF16 14B; needs vLLM >= 0.12.0;
#     served in Mistral format with --reasoning-parser mistral; card SYSTEM_PROMPT.txt prepended)
#   vLLM 0.19.1, huggingface_hub 2.6.0 (see verda_llm_pilot.sh for the pin sources).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
OUT=results/ext3fresh
mkdir -p "$OUT/logs"
exec > >(tee -a "$OUT/logs/run.log") 2>&1

VLLM_VERSION=0.19.1
HFHUB_VERSION=2.6.0
WORK=${EXT3_WORK:-/opt/ext3}
PORT=8000
URL=http://127.0.0.1:$PORT
QS=${QUOTA_SCALE:-1.0}
FA="python3 -I experiments/EXT-3/fresh_author.py"
CLAUDE=data/ext3fresh/claude_authored.jsonl

OA_ID=openai/gpt-oss-20b; OA_REV=6cee5e81ee83917806bbde320786a8fb61efebee; OA_DIR=$WORK/gpt-oss-20b
OA_FILES="model-00000-of-00002.safetensors=16d0f997dcfc4462089d536bffe51b4bcea2f872f5c430be09ef8ed392312427 model-00001-of-00002.safetensors=4fbe328ab445455d6f58dc73852b85873bd626986310abd91cd4d2ce3245eaea model-00002-of-00002.safetensors=a18106b209e9ab35c3406db4f6f12a927364a058b21e9d1373d682e20674b303"
MI_ID=mistralai/Ministral-3-14B-Reasoning-2512; MI_REV=5d85865c0abc856c74b7e34088d66660f3d6db40; MI_DIR=$WORK/ministral-3-14b-reasoning
MI_FILES="consolidated.safetensors=2515cfe79e63d9a35dbbd17dbfade74e3c67150e2ca8bda218955e2cafd93eff tekken.json=e29d19ea32eb7e26e6c0572d57cb7f9eca0f4420e0e0fe6ae1cf3be94da1c0d6"

export HF_HUB_ENABLE_HF_TRANSFER=0 HF_HUB_DISABLE_XET=1 HF_HUB_DISABLE_TELEMETRY=1
export VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1 PYTHONIOENCODING=utf-8

T0=$(date +%s)
step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
SERVER_PID=""
stop_server() {
  if [ -n "$SERVER_PID" ] && kill -0 "$SERVER_PID" 2>/dev/null; then
    kill "$SERVER_PID" || true
    for _ in $(seq 1 60); do kill -0 "$SERVER_PID" 2>/dev/null || break; sleep 1; done
    kill -9 "$SERVER_PID" 2>/dev/null || true
  fi
  SERVER_PID=""; sleep 5
}
trap stop_server EXIT

step "1 nvidia-smi"
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv | tee "$OUT/logs/gpu.txt"

step "2 install"
if ! python3 -m venv --clear "$WORK/vllm-venv" > "$OUT/logs/venv.log" 2>&1; then
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq > "$OUT/logs/apt.log" 2>&1
  apt-get install -y -qq python3-venv python3-dev build-essential >> "$OUT/logs/apt.log" 2>&1
  python3 -m venv --clear "$WORK/vllm-venv"
fi
python3 -m venv --clear "$WORK/hf-venv"
"$WORK/vllm-venv/bin/pip" install -q "vllm==$VLLM_VERSION" > "$OUT/logs/install_vllm.log" 2>&1
"$WORK/hf-venv/bin/pip" install -q "huggingface_hub==$HFHUB_VERSION" > "$OUT/logs/install_hf.log" 2>&1
"$WORK/vllm-venv/bin/python" -c "import vllm, sys; print('vllm', vllm.__version__); sys.exit(0 if vllm.__version__ == '$VLLM_VERSION' else 1)"

step "3 download (official repos, pinned revisions; only the files vLLM needs; hashes checked)"
"$WORK/hf-venv/bin/python" -c "
from huggingface_hub import snapshot_download
snapshot_download(repo_id='$OA_ID', revision='$OA_REV', local_dir='$OA_DIR',
                  allow_patterns=['*.json', 'model-*.safetensors', 'chat_template.jinja', 'LICENSE', 'USAGE_POLICY'])
snapshot_download(repo_id='$MI_ID', revision='$MI_REV', local_dir='$MI_DIR',
                  allow_patterns=['consolidated.safetensors', 'params.json', 'tekken.json', 'SYSTEM_PROMPT.txt', 'config.json',
                                  'generation_config.json', 'chat_template.jinja'])
print('downloaded')" > "$OUT/logs/download.log" 2>&1
tail -n 1 "$OUT/logs/download.log"
: > "$OUT/logs/model_sha256.txt"
for fs in $OA_FILES; do echo "${fs#*=}  $OA_DIR/${fs%%=*}" | sha256sum -c - | tee -a "$OUT/logs/model_sha256.txt"; done
for fs in $MI_FILES; do echo "${fs#*=}  $MI_DIR/${fs%%=*}" | sha256sum -c - | tee -a "$OUT/logs/model_sha256.txt"; done

serve() {      # $1 = name, $2 = dir, $3.. = flags
  local name=$1 dir=$2; shift 2
  stop_server
  "$WORK/vllm-venv/bin/vllm" serve "$dir" --served-model-name "$name" --max-model-len 32768 --gpu-memory-utilization 0.88 \
    --seed 20261220 --host 127.0.0.1 --port "$PORT" "$@" > "$OUT/logs/vllm_${name}.log" 2>&1 &
  SERVER_PID=$!
  for _ in $(seq 1 180); do
    kill -0 "$SERVER_PID" 2>/dev/null || { echo "server $name exited"; tail -n 20 "$OUT/logs/vllm_${name}.log" | grep -iv "content" ; exit 1; }
    if python3 -I -c "import urllib.request as u; u.urlopen('$URL/v1/models', timeout=5)" 2>/dev/null; then echo "server $name ready"; return 0; fi
    sleep 5
  done
  echo "server $name not ready after 15 min"; exit 1
}
OA_ARGS=(--url "$URL" --model gpt-oss-20b --system-extra "Reasoning: high" --temperature 1.0 --top-p 1.0 --max-tokens 24000 --quota-scale "$QS")
MI_ARGS=(--url "$URL" --model ministral-3-14b --system-file "$MI_DIR/SYSTEM_PROMPT.txt" --temperature 0.7 --top-p 0.95 --max-tokens 24000 --quota-scale "$QS")
serve_oa() { serve gpt-oss-20b "$OA_DIR"; }
serve_mi() { serve ministral-3-14b "$MI_DIR" --tokenizer_mode mistral --config_format mistral --load_format mistral --reasoning-parser mistral; }

HAVE_CLAUDE=0
if [ -f "$CLAUDE" ]; then
  step "4 import Claude-authored items (custodian)"
  $FA import --vendor claude --file "$CLAUDE" --quota-scale "$QS"
  HAVE_CLAUDE=1
fi

step "5 gpt-oss-20b: author the OpenAI share"
serve_oa
$FA author --vendor openai "${OA_ARGS[@]}" --workers 16

step "6 Ministral-3-14B: author the Mistral share; test OpenAI items (and half the Claude items)"
serve_mi
$FA author --vendor mistral "${MI_ARGS[@]}" --workers 16
$FA test --author-vendor openai --tester-vendor mistral "${MI_ARGS[@]}" --workers 16
[ "$HAVE_CLAUDE" = 1 ] && $FA test --author-vendor claude --tester-vendor mistral --share 1/2 "${MI_ARGS[@]}" --workers 16

step "7 gpt-oss-20b: test Mistral items (and the other half of the Claude items); OpenAI reference repairs"
serve_oa
$FA test --author-vendor mistral --tester-vendor openai "${OA_ARGS[@]}" --workers 16
[ "$HAVE_CLAUDE" = 1 ] && $FA test --author-vendor claude --tester-vendor openai --share 2/2 "${OA_ARGS[@]}" --workers 16
$FA repair --vendor openai "${OA_ARGS[@]}" --workers 16

step "8 Ministral-3-14B: Mistral reference repairs"
serve_mi
$FA repair --vendor mistral "${MI_ARGS[@]}" --workers 16
stop_server

step "9 finalize (mechanical validation, assembly, hashes)"
$FA finalize --quota-scale "$QS"
{
  echo "date_utc: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo 'not a git checkout (archive)')"
  echo "harness_sha256: $(sha256sum experiments/EXT-3/fresh_author.py | cut -d' ' -f1)"
  echo "sandbox_sha256: $(sha256sum experiments/EXT-3/sandbox.py | cut -d' ' -f1)"
  echo "authors: $OA_ID@$OA_REV, $MI_ID@$MI_REV, claude (staged: $HAVE_CLAUDE)"
  cat "$OUT/logs/model_sha256.txt"
  echo "vllm: $("$WORK/vllm-venv/bin/python" -c 'import vllm; print(vllm.__version__)')"
  echo "gpu: $(nvidia-smi --query-gpu=name,driver_version --format=csv,noheader)"
  echo "quota_scale: $QS"
} > "$OUT/env.txt"
echo "EXT-3 FRESH AUTHORING DONE in $(( ($(date +%s) - T0) / 60 )) min (contents sealed; counts in $OUT/COUNTS.json)"
