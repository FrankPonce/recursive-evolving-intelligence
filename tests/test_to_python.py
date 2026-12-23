"""rei/to_python.py: tables equal the live kernel's; compiled programs behave exactly like cosmos.execute (small
differential run); the differential harness detects a planted bug; generated modules are standalone."""
import io
import tempfile
import unittest
import contextlib
import runpy
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rei import to_python as TP  # noqa: E402

DIFF = ROOT / 'experiments' / 'EXT-3' / 'to_python_diff.py'


def _run_diff(args):
    mod = runpy.run_path(str(DIFF), run_name='notmain')
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = mod['main'](args)
    return rc, buf.getvalue()


class ToPythonTest(unittest.TestCase):
    def test_tables_match_kernel(self):
        assert TP.check_tables() == []

    def test_differential_small(self):
        # under REI's default limits (seq-8192, accounting v8) and under legacy-256 (v7): compiled = kernel
        from rei import limits
        try:
            for prof in ('seq-8192', 'legacy-256'):
                rc, out = _run_diff(['--programs', '250', '--inputs', '6', '--enum-tasks', '1', '--seed', '7', '--limits', prof])
                assert rc == 0, (prof, out)
        finally:
            limits.apply(limits.REI_DEFAULT)

    def test_seq_8192_long_sequences(self):
        # seq-8192 specifics: 8,192-element values, the concat/flatten pre-checks, v8's element charges on the fuel
        from rei import limits
        from rei import engine, bench  # noqa: F401  (engine: exnihilo on the path)
        from exnihilo import cosmos
        limits.apply('seq-8192')
        try:
            progs = [['reverse', ['input']], ['concat', ['input'], ['input']], ['flatten', ['pair', ['input'], ['input']]],
                     ['sum', ['h_map', ['d_mul', ['input'], ['d_k3', ['input']]], ['input']]]]
            deep = ['input']
            for _ in range(12): deep = ['reverse', deep]
            progs.append(deep)                                     # 12 x (1 + 256) visits on 8,192 items: within fuel
            deep2 = ['input']
            for _ in range(40): deep2 = ['d_tail', deep2] if _ % 2 else ['reverse', deep2]
            progs.append(deep2)                                    # beyond MAX_NODES / fuel: the same error both sides
            xs = [list(range(n)) for n in (10, 300, 4096, 4097, 8192, 8193)]
            with bench._search_contexts():                       # the 'own' profile's context
                for p in progs:
                    fn = TP.load(TP.compile_program(p, 'own', {}))
                    for x in xs:
                        try: k = ('ok', repr(cosmos.execute(p, x, {})))
                        except ValueError as e: k = ('err', str(e))
                        try: c = ('ok', repr(fn(x)))
                        except ValueError as e: c = ('err', str(e))
                        assert k == c, (p[0], len(x), k[:1], c[:1], k[1][:60], c[1][:60])
        finally:
            limits.apply(limits.REI_DEFAULT)

    def test_planted_bug_is_detected(self):
        src = TP.RUNTIME
        try:
            TP.RUNTIME = src.replace("return x[:max(0, n)] if n", "return x[:max(0, n + 1)] if n")
            TP.BLOCKS, TP.BLOCK_ORDER = TP._parse_blocks(TP.RUNTIME)
            rc, out = _run_diff(['--programs', '400', '--inputs', '8', '--enum-tasks', '0', '--seed', '7'])
            assert rc == 1, out
        finally:
            TP.RUNTIME = src
            TP.BLOCKS, TP.BLOCK_ORDER = TP._parse_blocks(src)

    def test_standalone_module(self):
        tmp_path = Path(tempfile.mkdtemp())
        lib = {'d_lab12cd34': ['reverse', ['d_tail', ['input']]]}
        prog = ['concat', ['d_lab12cd34', ['input']], ['h_map', ['d_mul', ['input'], ['d_k2', ['input']]], ['input']]]
        code = TP.compile_program(prog, 'reibest', lib)
        f = tmp_path / 'm.py'
        f.write_text(code + '\nimport json, sys\nprint(json.dumps(rei_program(json.loads(sys.argv[1]))))\n')
        out = subprocess.run([sys.executable, '-I', str(f), '[3, 1, 2]'], capture_output=True, text=True, timeout=60)
        assert out.returncode == 0, out.stderr
        assert out.stdout.strip() == '[2, 1, 6, 2, 4]'
        assert 'exnihilo' not in code and 'import rei' not in code

    def test_profile_for(self):
        assert TP.profile_for('deduce') == 'own' and TP.profile_for('bidir') == 'own'
        assert TP.profile_for('macfac-v1') == 'reibest' and TP.profile_for('decompose-v1') == 'reibest'


if __name__ == '__main__':
    unittest.main()
