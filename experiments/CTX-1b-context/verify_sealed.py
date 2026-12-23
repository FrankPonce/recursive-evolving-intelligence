"""Blind check of the sealed CTX-1b material: the 16 io files exist and their SHA-256 prefixes match PLAN.md. Hashes only;
the files are never parsed or printed."""
import hashlib, sys
EXPECTED = {'F0A': '5a75c52a87845f6b', 'F0B': 'fde1c15c59ca985e', 'F1A': '062f47aec6ccf9b7', 'F1B': '1a3ad87329cfb4f6',
            'F2A': 'e0959df50bd710b2', 'F2B': '3b1b26c33efbaf23', 'F3A': '612d03b5e3a0c431', 'F3B': 'f1c9dd065a30c00c',
            'F4A': '9c4eeb9c1aae8bce', 'F4B': '64c520d4712cf954', 'F5A': 'c91aee01f89ccf8c', 'F5B': 'a7db5b7aff0978cb',
            'F6A': 'eeb4b9e5be57d31d', 'F6B': '49c84f1e7d7e0335', 'F7A': '6dd45a77cb411def', 'F7B': 'fec7c8b82dd0eeae'}
d = sys.argv[1]; bad = [n for n, h in EXPECTED.items() if hashlib.sha256(open(f'{d}/{n}-io.json', 'rb').read()).hexdigest()[:16] != h]
print({'files': len(EXPECTED), 'hash mismatches': bad}); sys.exit(1 if bad else 0)
