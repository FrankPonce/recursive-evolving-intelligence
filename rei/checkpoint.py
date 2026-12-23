"""EDEN-1 P3: portable, versioned, transactional checkpoints of an organism + its world at one tick, with a single-writer
lock on the canonical lineage (environment-independent: parts are JSON values supplied by the host).

    store = Store(root)
    with store.writer('canonical'):                      # exactly one writer per lineage (a lock file, O_EXCL)
        store.save('canonical', tick, {'world': ..., 'mind': ..., 'life': ...}, meta={...})
    tick, parts, manifest = store.load('canonical')      # newest intact checkpoint (hashes verified; falls back)
    store.fork('canonical', 'try-1')                     # experimental fork: a copy under forks/, never the canonical
    store.export('canonical', 'ckpt.zip'); store.import_('ckpt.zip', 'forks/restored')

Layout: root/<lineage>/ckpt/<tick:012d>/{<part>.json, manifest.json}, root/<lineage>/CURRENT (the newest tick),
root/<lineage>/WRITER.lock. A checkpoint is written into a temporary directory, flushed, then renamed into place and
CURRENT is replaced atomically, so a crash leaves either the old or the new checkpoint, never a mix. Forks live under
root/forks/<name>; writing a lineage needs its writer lock, and a fork's writer can never write 'canonical'.
"""
import contextlib
import hashlib
import json
import os
import shutil
import socket
import time
import zipfile
from pathlib import Path

VERSION = 1
KEEP = 5


def _dump(x): return json.dumps(x, sort_keys=True, separators=(',', ':'))


def _alive(pid):
    if pid == os.getpid():
        return True
    if os.name == 'nt':
        import ctypes
        h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)        # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        code = ctypes.c_ulong()
        ok = ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(code)); ctypes.windll.kernel32.CloseHandle(h)
        return bool(ok) and code.value == 259                              # STILL_ACTIVE
    try:
        os.kill(pid, 0); return True
    except OSError:
        return False


class LockHeld(RuntimeError):
    pass


class Store:
    def __init__(self, root):
        self.root = Path(root); self.root.mkdir(parents=True, exist_ok=True); self.held = set()

    def path(self, lineage):
        return self.root / lineage

    # ---- single writer ---------------------------------------------------------------------------------------------
    @contextlib.contextmanager
    def writer(self, lineage):
        p = self.path(lineage); p.mkdir(parents=True, exist_ok=True); lock = p / 'WRITER.lock'
        for _ in range(2):
            try:
                fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                break
            except FileExistsError:
                try:
                    info = json.loads(lock.read_text(encoding='utf-8'))
                except (OSError, ValueError):
                    info = {}
                if info.get('host') == socket.gethostname() and not _alive(int(info.get('pid', -1))):
                    lock.unlink(missing_ok=True)                           # a stale lock of a dead process here
                    continue
                raise LockHeld(f'{lineage} is written by {info}')
        else:
            raise LockHeld(f'{lineage}: could not take the writer lock')
        os.write(fd, _dump({'pid': os.getpid(), 'host': socket.gethostname(), 'since': time.time()}).encode()); os.close(fd)
        self.held.add(lineage)
        try:
            yield self
        finally:
            self.held.discard(lineage); lock.unlink(missing_ok=True)

    # ---- save / load ---------------------------------------------------------------------------------------------
    def save(self, lineage, tick, parts, meta=None):
        if lineage not in self.held:
            raise LockHeld(f'not the writer of {lineage}')
        ck = self.path(lineage) / 'ckpt'; ck.mkdir(parents=True, exist_ok=True)
        tmp = ck / f'.tmp-{tick:012d}-{os.getpid()}'
        if tmp.exists():
            shutil.rmtree(tmp)
        tmp.mkdir()
        hashes = {}
        for name, value in parts.items():
            data = _dump(value).encode('utf-8'); hashes[name] = hashlib.sha256(data).hexdigest()
            with open(tmp / f'{name}.json', 'wb') as f:
                f.write(data); f.flush(); os.fsync(f.fileno())
        man = {'version': VERSION, 'lineage': lineage, 'tick': tick, 'created': time.time(), 'parts': hashes, 'meta': meta or {}}
        with open(tmp / 'manifest.json', 'wb') as f:
            f.write(_dump(man).encode()); f.flush(); os.fsync(f.fileno())
        final = ck / f'{tick:012d}'
        if final.exists():
            shutil.rmtree(final)
        os.replace(tmp, final)
        cur = self.path(lineage) / 'CURRENT.tmp'
        cur.write_text(str(tick), encoding='utf-8'); os.replace(cur, self.path(lineage) / 'CURRENT')
        for old in self.ticks(lineage)[:-KEEP]:
            shutil.rmtree(ck / f'{old:012d}', ignore_errors=True)
        return final

    def ticks(self, lineage):
        ck = self.path(lineage) / 'ckpt'
        return sorted(int(p.name) for p in ck.iterdir() if p.is_dir() and p.name.isdigit()) if ck.exists() else []

    def load(self, lineage, tick=None):
        """The newest intact checkpoint (or `tick`): (tick, parts, manifest). Corrupt ones are skipped (recovery)."""
        cands = [tick] if tick is not None else self.ticks(lineage)[::-1]
        for t in cands:
            d = self.path(lineage) / 'ckpt' / f'{t:012d}'
            try:
                man = json.loads((d / 'manifest.json').read_text(encoding='utf-8'))
                if man.get('version') != VERSION:
                    continue
                parts = {}
                for name, h in man['parts'].items():
                    data = (d / f'{name}.json').read_bytes()
                    if hashlib.sha256(data).hexdigest() != h:
                        raise ValueError(f'hash mismatch in {name}')
                    parts[name] = json.loads(data)
                return t, parts, man
            except (OSError, ValueError, KeyError):
                continue
        return None

    # ---- forks and portability -------------------------------------------------------------------------------
    def fork(self, src, name, tick=None):
        got = self.load(src, tick)
        if got is None:
            raise ValueError(f'no checkpoint in {src}')
        t, parts, man = got; dst = f'forks/{name}'
        with self.writer(dst):
            self.save(dst, t, parts, meta={**man['meta'], 'forked_from': {'lineage': src, 'tick': t}})
        return dst

    def export(self, lineage, path, tick=None):
        got = self.load(lineage, tick)
        if got is None:
            raise ValueError(f'no checkpoint in {lineage}')
        t = got[0]; d = self.path(lineage) / 'ckpt' / f'{t:012d}'
        with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
            for f in sorted(d.iterdir()):
                z.write(f, f.name)
        return t

    def import_(self, path, lineage):
        with zipfile.ZipFile(path) as z:
            man = json.loads(z.read('manifest.json'))
            parts = {n: json.loads(z.read(f'{n}.json')) for n in man['parts']}
        for n, h in man['parts'].items():
            if hashlib.sha256(_dump(parts[n]).encode('utf-8')).hexdigest() != h:
                raise ValueError(f'hash mismatch in {n}')
        with self.writer(lineage):
            self.save(lineage, man['tick'], parts, meta={**man['meta'], 'imported_from': str(path)})
        return man['tick']
