"""A1-3 mechanism (development): cue consistency between BABEL-X's tagger and the chosen reading.

A cue is a request word whose most likely tag (from X's tagger, trained on internal and external wording) is not O/ENT,
with probability >= tau. A reading is consistent with the cues if it accounts for each of them:
  OP_x     the reading's operation is one of the cued operations
  EXCL     the reading excludes something (exclude list or exclude_days)
  POLICY   the destination has the earliest-slot policy
  PART_p   part of day p appears in the selection or the destination
  RANGE_r  range r appears in the selection, exclusion or destination
NEG, INCL and DEST cues are not checked (their meaning depends on scope).

Decision rules built on A1-2's EXPAND-strict (E):
  veto    E's decision; an act whose reading is inconsistent becomes an ask.
  rerank  E's rule applied to the consistent candidates only (plus "do nothing").
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'A1-2-retrieval-gate'))
import harness as HN  # noqa: E402
import a12  # noqa: E402

R, B1 = HN.R, HN.B1


def cues(S, toks, tau):
    words = [w if not w.startswith('<') else str(v) for w, v in toks]
    P = S.tag_x.proba(S.enc.word_states(words))
    out = []
    for p in P:
        k = int(p.argmax()); tag = B1.TAGS[k]
        if tag not in ('O', 'ENT', 'NEG', 'INCL', 'DEST') and p[k] >= tau:
            out.append(tag)
    return out


def consistent(ir, cs):
    if ir is None:
        return True
    ops = {c[3:] for c in cs if c.startswith('OP_')}
    if ops and ir['op'] not in ops:
        return False
    d = ir.get('dest') or {}
    sel = {tuple(x) for x in ir['select']}; exc = {tuple(x) for x in ir['exclude']}
    for c in cs:
        if c == 'EXCL' and not (exc or d.get('exclude_days')):
            return False
        if c == 'POLICY' and d.get('policy') != 'earliest':
            return False
        if c.startswith('PART_') and ('part', c[5:]) not in sel and d.get('part') != c[5:]:
            return False
        if c.startswith('RANGE_') and ('range', c[6:]) not in sel | exc and d.get('range') != c[6:]:
            return False
    return True


def decide(S, t, toks, base, big, mode, tau):
    cs = cues(S, toks, tau)
    if mode == 'veto':
        ir, dec, info = a12.decide_strict(S, t, toks, base, big)
        if dec == 'act' and not consistent(ir, cs):
            dec = 'choose'
        return ir, dec, info | {'cues': cs}
    keep = lambda d: {k: v for k, v in d.items() if consistent(v, cs)}
    b2, g2 = keep(base), keep(big)
    if not any(v is not None for v in g2.values()):
        return None, 'choose', {'cues': cs}
    if not any(v is not None for v in b2.values()):
        b2 = {R.canon_key(None): None}
    return a12.decide_strict(S, t, toks, b2, g2)[:2] + ({'cues': cs},)
