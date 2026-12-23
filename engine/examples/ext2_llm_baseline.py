"""EXT-2 language-model baseline (PREREG_EXT2.md): the EXT-1 protocol (research/ext1_baselines.md) unchanged, on EXT-2
round 2's tasks. Same prompt, temperature 0, seed 5804, up to 3 attempts with feedback on visible failures, AST-whitelisted
code in a separate process; hidden cases only score. Task files are checked against results/ext2-material/round2/hashes.json.

  python examples/ext2_llm_baseline.py OUT_DIR --model qwen3:4b [--part evaluation] [--workers 8] [--limit N]
"""
import argparse
import hashlib
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
import ext1_llm_baseline as B  # noqa: E402

DATA = ROOT / 'data' / 'ext2'; HASHES = ROOT / 'results' / 'ext2-material' / 'round2' / 'hashes.json'


def verify(part, ids):
    want = json.loads(HASHES.read_text())
    bad = [i for i in ids if hashlib.sha256((DATA / part / f'{i}.json').read_bytes()).hexdigest() != want.get(f'{part}/{i}.json')]
    if bad: sys.exit(f'EXT-2 files differ from the recorded hashes: {bad[:5]}')


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--model', required=True)
    ap.add_argument('--part', default='evaluation', choices=('evaluation', 'calibration')); ap.add_argument('--limit', type=int, default=None)
    ap.add_argument('--workers', type=int, default=1); a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite')
    ids = sorted(p.stem for p in (DATA / a.part).glob('*.json'))[:a.limit]; verify(a.part, ids); rows = []

    def one(tid):
        t = json.loads((DATA / a.part / f'{tid}.json').read_text()); w0 = time.time()
        try: code, tokens, attempts = B.solve(a.model, t)
        except Exception: code, tokens, attempts = None, 0, 0

        def ok(cases):
            got = B.run_code(code, [c['input'] for c in cases]) if code and B.safe(code) else None
            return got is not None and all(g[0] == 'ok' and json.dumps(g[1]) == json.dumps(c['output']) for g, c in zip(got, cases))
        vis_ok, hid_ok = ok(t['visible']), ok(t['hidden'])
        return {'task': tid, 'hidden_valid': vis_ok and hid_ok, 'visible_only': vis_ok and not hid_ok, 'attempts': attempts, 'tokens': tokens,
                'wall': round(time.time() - w0, 1), 'code': code}
    with (out / 'rows.jsonl').open('w') as f, ThreadPoolExecutor(a.workers) as ex:
        for fut in as_completed([ex.submit(one, tid) for tid in ids]):
            r = fut.result(); rows.append(r); f.write(json.dumps(r) + '\n'); f.flush(); print(r['task'], r['hidden_valid'], r['attempts'], r['wall'], flush=True)
    summ = {'protocol': 'PREREG_EXT2.md (EXT-1 LLM protocol unchanged)', 'model': a.model, 'part': a.part, 'tasks': len(ids),
            'hidden_valid': sum(r['hidden_valid'] for r in rows), 'visible_only': sum(r['visible_only'] for r in rows),
            'wall_total_s': round(sum(r['wall'] for r in rows), 1), 'tokens_total': sum(r['tokens'] for r in rows),
            'solved': sorted(r['task'] for r in rows if r['hidden_valid'])}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); print(json.dumps({k: v for k, v in summ.items() if k != 'solved'}, indent=1))


if __name__ == '__main__':
    main()
