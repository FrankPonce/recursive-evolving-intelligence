"""EXT-3 custody step: download the pinned benchmark files OUTSIDE the repository and record SHA-256 (2026-12-20).

Run only with the main session's approval (downloads). Writes DIR/<source>/... and DIR/MANIFEST.json. Never fetches the
BIG-bench list_functions README (its worked examples are development-only items, and the implementer does not read it).
Re-running verifies existing files against the manifest instead of downloading again.

    python -I experiments/EXT-3/fetch_data.py D:/Repos/rei-build/ext3-data [--only mbppplus,humanevalplus,lcb,list_functions]
"""
import argparse
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

BIGBENCH = 'ead529883f0c5ae137d30132d491ebf0a7d17d70'
LCB = '0fe84c3912ea0c4d4a78037083943e8f0c4dd505'
MBPPP = 'b2d74c91837c3f2a20c1299ae98133cbe7cfa077'
HEP = 'd32357cf319e50e9c8d8dab5ea876c72b0fd321b'
SOURCES = {
    # HF copies: their `test` field holds the reference inputs AND outputs as literals, so nothing shipped is executed
    'mbppplus': [('test-00000-of-00001-d5781c9c51e02795.parquet',
                  f'https://huggingface.co/datasets/evalplus/mbppplus/resolve/{MBPPP}/data/test-00000-of-00001-d5781c9c51e02795.parquet', 1129135)],
    'humanevalplus': [('test-00000-of-00001-5973903632b82d40.parquet',
                       f'https://huggingface.co/datasets/evalplus/humanevalplus/resolve/{HEP}/data/test-00000-of-00001-5973903632b82d40.parquet', 2902210)],
    'lcb': [('test6.jsonl', f'https://huggingface.co/datasets/livecodebench/code_generation_lite/resolve/{LCB}/test6.jsonl', 134303240)],
}
UA = {'User-Agent': 'ext3-custody/1.0'}


def get(url, dest, expect=None):
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers=UA)
    h = hashlib.sha256(); n = 0
    with urllib.request.urlopen(req, timeout=600) as r, open(dest.with_suffix(dest.suffix + '.part'), 'wb') as f:
        while True:
            b = r.read(1 << 20)
            if not b: break
            f.write(b); h.update(b); n += len(b)
    if expect is not None and n != expect:
        raise RuntimeError(f'{url}: {n} bytes, expected {expect}')
    dest.with_suffix(dest.suffix + '.part').replace(dest)
    return h.hexdigest(), n


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument('dir'); ap.add_argument('--only', default='mbppplus,humanevalplus,lcb,list_functions')
    a = ap.parse_args(argv)
    root = Path(a.dir); root.mkdir(parents=True, exist_ok=True)
    mpath = root / 'MANIFEST.json'
    man = json.loads(mpath.read_text()) if mpath.exists() else {'files': {}}
    for src in a.only.split(','):
        if src == 'list_functions':
            api = f'https://api.github.com/repos/google/BIG-bench/contents/bigbench/benchmark_tasks/list_functions?ref={BIGBENCH}'
            with urllib.request.urlopen(urllib.request.Request(api, headers=UA), timeout=60) as r:
                subs = sorted(x['name'] for x in json.loads(r.read()) if x['type'] == 'dir' and x['name'][:1] == 'c' and x['name'][1:].isdigit())
            files = [(f'{s}/task.json', f'https://raw.githubusercontent.com/google/BIG-bench/{BIGBENCH}/bigbench/benchmark_tasks/list_functions/{s}/task.json', None) for s in subs]
        else:
            files = SOURCES[src]
        for name, url, size in files:
            rel = f'{src}/{name}'; dest = root / src / name
            if rel in man['files'] and dest.exists():
                if sha(dest) != man['files'][rel]['sha256']: raise RuntimeError(f'{rel}: hash changed')
                continue
            h, n = get(url, dest, size)
            man['files'][rel] = {'url': url, 'sha256': h, 'bytes': n}
            mpath.write_text(json.dumps(man, indent=1, sort_keys=True))
        print(src, 'ok', sum(1 for k in man['files'] if k.startswith(src + '/')), 'files', flush=True)
    tree = hashlib.sha256(json.dumps(sorted((k, v['sha256']) for k, v in man['files'].items())).encode()).hexdigest()
    man['tree_sha256'] = tree; mpath.write_text(json.dumps(man, indent=1, sort_keys=True))
    print('tree sha256', tree)
    return 0


if __name__ == '__main__':
    sys.exit(main())
