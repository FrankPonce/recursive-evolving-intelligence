"""Access to the imported EX NIHILO engine (engine/, a verbatim snapshot; see PROVENANCE.md).

The engine's own runners locate files relative to engine/, so this module only puts engine/ and engine/examples on
sys.path and loads REI checkpoints by name. Nothing here changes engine behaviour.
"""
import hashlib
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ENGINE = REPO / 'engine'
for p in (ENGINE, ENGINE / 'examples'):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

LINEAGE = ENGINE / 'lineage' / 'rei'
# Checkpoint 11 is the one procedure-search pilot 1 (section 49.1) and the headroom check (51.1) ran on: it was HEAD of
# lineage/rei between 2026-12-06 02:55 and 07:12 local time, which covers both runs (see docs/imported/exnihilo).
PILOT1_CHECKPOINT = '0011-f92431c6810001ee.json'


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_checkpoint(name=PILOT1_CHECKPOINT):
    """A Genesis organism from a write-once checkpoint of REI's canonical lineage (read-only use)."""
    from exnihilo.lineage import Lineage
    return Lineage(str(LINEAGE)).load(name)
