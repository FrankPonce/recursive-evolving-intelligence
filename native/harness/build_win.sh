#!/bin/bash
# Build rei_native on the owner's Windows machine (Git Bash): maturin against Python 3.12 (plain cargo would pick
# Python 3.7 through PATH), then unpack the wheel into native/rei_native/target/pyimport, where rei/native_enum.py
# loads it. Running Python processes keep the .pyd locked: stop them before installing a new build.
set -e
PY=${PY:-C:/Users/frank/AppData/Local/Programs/Python/Python312/python.exe}
export PYO3_PYTHON=$PY
cd "$(dirname "$0")/../rei_native"
"$PY" -m maturin build --release -o dist -i "$PY" 2>&1 | grep -E "^error|^warning|Built" -A8
mkdir -p target/pyimport
"$PY" -c "import zipfile, glob; zipfile.ZipFile(sorted(glob.glob('dist/*.whl'))[-1]).extractall('target/pyimport')"
echo "installed into native/rei_native/target/pyimport"
