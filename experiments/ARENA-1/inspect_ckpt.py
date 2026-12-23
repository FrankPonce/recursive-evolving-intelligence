"""List what a PyTorch checkpoint would import when loaded, WITHOUT loading it, and refuse anything unexpected.

    python3 -I inspect_ckpt.py FILE [GIT_BLOB_SHA1]
Checks the file against its git blob id (the authors' repository at the pinned commit), prints its SHA-256, and scans its
pickle opcodes. Exit status 1 if the hash differs or an import is not on the short list a plain state dict needs. This
lowers the risk of loading a pickle; the isolated, network-less, credential-less process is the actual protection.
"""
import hashlib
import io
import pickletools
import sys
import zipfile

ALLOWED = {'collections OrderedDict', 'torch._utils _rebuild_tensor_v2', 'torch._utils _rebuild_tensor',
           'torch._utils _rebuild_parameter', 'torch.nn.parameter Parameter', 'torch Size', 'torch device'}


def imports(data):
    """names used by GLOBAL / STACK_GLOBAL in the pickles at the start of `data` (torch's old format holds several)"""
    names, f = set(), io.BytesIO(data)
    while f.tell() < len(data):
        strings = []
        try:
            for op, arg, _ in pickletools.genops(f):
                if op.name in ('GLOBAL', 'INST'): names.add(arg)
                elif 'UNICODE' in op.name or op.name in ('STRING', 'BINSTRING', 'SHORT_BINSTRING'): strings.append(str(arg))
                elif op.name == 'STACK_GLOBAL': names.add(' '.join(strings[-2:]))
        except Exception:  # noqa: BLE001  raw tensor bytes after the last pickle
            break
    return names


def main(path, blob=None):
    data = open(path, 'rb').read()
    sha1 = hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest()
    print('sha256', hashlib.sha256(data).hexdigest(), 'bytes', len(data), 'git_blob', sha1)
    if blob and sha1 != blob:
        print('REFUSED: git blob id differs from', blob); return 1
    if zipfile.is_zipfile(path):
        z = zipfile.ZipFile(path); names = set()
        for n in z.namelist():
            if n.endswith('.pkl'): names |= imports(z.read(n))
    else:
        names = imports(data)
    bad = sorted(n for n in names if n not in ALLOWED and not (n.startswith('torch ') and n.endswith('Storage')))
    print('imports', sorted(names))
    if bad or not names:
        print('REFUSED: unexpected imports', bad); return 1
    print('ACCEPTED'); return 0


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:3]))
