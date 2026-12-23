#!/bin/bash
# REI-NATIVE on Linux (Verda, BENCH-CAL standard machine): build, cross-platform differential tests, pinned speed series.
# usage (from the archive root): bash native/harness/verda_job.sh FUZZ TASKS CANDS SIZES REPS
set -e
FUZZ=$1; TASKS=$2; CANDS=$3; SIZES=$4; REPS=$5
mkdir -p results/native
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq && apt-get install -y -qq python3-venv python3-dev build-essential curl > /dev/null
curl -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal > /dev/null 2>&1
. "$HOME/.cargo/env"
python3 -m venv /opt/v && /opt/v/bin/pip install -q "maturin>=1.7,<2"
(cd native/rei_native && /opt/v/bin/maturin build --release -o dist -i /opt/v/bin/python 2>&1 | tail -2 \
  && mkdir -p target/pyimport && cd target/pyimport && python3 -c "import zipfile,glob; zipfile.ZipFile(glob.glob('../../dist/*.whl')[0]).extractall('.')")
lscpu > results/native/lscpu.txt; rustc --version > results/native/toolchain.txt; python3 --version >> results/native/toolchain.txt
PIN="taskset -c 2"   # one physical core (BENCH-CAL: siblings are (2k, 2k+1))
$PIN python3 -I native/harness/diff_test.py data/trace-s0a.jsonl --fuzz "$FUZZ" --seed 23 > results/native/diff.txt 2>&1 || true
$PIN python3 -I native/harness/enum_equiv.py data/S0A-io.json data/S1A-io.json --tasks "$TASKS" --cands "$CANDS" --speed 20000 > results/native/enum.txt 2>&1 || true
$PIN python3 -I native/harness/speed_series.py results/native/speed.json --sizes "$SIZES" --reps "$REPS" > results/native/speed.txt 2>&1 || true
tail -3 results/native/diff.txt results/native/enum.txt results/native/speed.txt
