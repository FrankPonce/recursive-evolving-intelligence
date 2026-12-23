#!/bin/bash
# Build rei_native on a fresh Ubuntu machine (Verda): packages (retrying while the boot-time updater holds the apt lock),
# rustup, maturin, the wheel, unpacked into native/rei_native/target/pyimport.
set -e
export DEBIAN_FRONTEND=noninteractive
for i in $(seq 1 60); do
  apt-get update -qq > /dev/null 2>&1 && apt-get install -y -qq python3-venv python3-dev build-essential curl > /dev/null 2>&1 && break
  sleep 10
done
curl -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal > /dev/null 2>&1
. "$HOME/.cargo/env"
python3 -m venv /opt/v && /opt/v/bin/pip install -q "maturin>=1.7,<2"
cd native/rei_native
/opt/v/bin/maturin build --release -o dist -i /opt/v/bin/python 2>&1 | tail -1
mkdir -p target/pyimport && cd target/pyimport
python3 -c "import zipfile, glob; zipfile.ZipFile(glob.glob('../../dist/*.whl')[0]).extractall('.')"
