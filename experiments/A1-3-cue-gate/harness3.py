"""A1-3 harness (copy of A1-2's, parameterised by the external training files and the verifier cache). A1-2 harness: builds BABEL's Y and X systems exactly as babel4.py does (verbatim lineage code, imported, never
edited), caches X's retrained verifier so development runs are fast, and exposes candidate generation and decisions.

Needs D:/venvs/babel2. Development only: never point it at a held-out file.
"""
from __future__ import annotations

import json, random, sys, time
from pathlib import Path

import numpy as np
import torch

REPO = Path(__file__).resolve().parents[2]
BABEL = REPO / 'lineages' / 'rei2' / 'research' / 'rei2' / 'babel'
sys.path.insert(0, str(BABEL))
import babel4 as B4  # noqa: E402  (sets up the remaining sys.path entries)
import babel2 as B2  # noqa: E402
import babel1 as B1  # noqa: E402
import babel0 as B0  # noqa: E402
import heldout as HO  # noqa: E402
import render as R  # noqa: E402
import trainset as TS  # noqa: E402
import data as PD  # noqa: E402
import ir as IR  # noqa: E402
import learn as L  # noqa: E402
import world as W  # noqa: E402
import hybrid as H  # noqa: E402

FT_CKPT = 'D:/automata-eval/babel/ft-verifier/ft-verifier.pt'
EXTERNALS = ['D:/automata-eval/babel-train/ingested-deepseek-v1.json']
X_CACHE = Path('D:/automata-eval/babel/a1-2-cache/x-verifier.pt')


class System:
    def __init__(self, log=print, externals=None, cache=None):
        externals = externals or EXTERNALS; self.x_cache = Path(cache) if cache else X_CACHE
        t0 = time.perf_counter()
        self.world = W.seed(); ptrain = PD.sample(PD.train_templates(), 8, 0); self.lex = L.learn(ptrain, self.world)
        self.vocab = frozenset(w for t, _ in ptrain for w, _ in IR.typed_tokens(t, self.world))
        self.by_atom, self.ph = B0.candidates(self.lex), B1.atom_phrase(self.lex)
        self.enc = B1.Enc()
        gen = TS.generate(per=24, seed=0)
        tr = [g for g in gen if g[0] not in TS.VAL_TEMPLATES]; va = [g for g in gen if g[0] in TS.VAL_TEMPLATES]
        self.trp, self.vap = B1.verifier_pairs(tr, random.Random(0)), B1.verifier_pairs(va, random.Random(1))
        int_words = [([w for w, _ in ws], [t for _, t in ws]) for _, _, _, ws in tr]
        self.ext = [it for f in externals for it in json.load(open(f))['items']]
        ext_words = [([w for w, _ in it['words']], [t for _, t in it['words']]) for it in self.ext]
        self.tag_y = self._fit_tagger(int_words); self.tag_x = self._fit_tagger(int_words + ext_words)
        self.ver_y = B2.FT(); self.ver_y.model.load_state_dict(torch.load(FT_CKPT)); self.ver_y.model.eval()
        self.ver_x = B2.FT()
        if self.x_cache.exists():
            self.ver_x.model.load_state_dict(torch.load(self.x_cache)); log('X verifier loaded from cache')
        else:
            s, _ = self.ver_x.fit(self.trp + B4.ext_pairs(self.ext, random.Random(0)))
            self.x_cache.parent.mkdir(parents=True, exist_ok=True); torch.save(self.ver_x.model.state_dict(), self.x_cache); log('X trained', round(s, 1), 's')
        self.ver_x.model.eval()
        self.theta = {}
        for name, v in (('y', self.ver_y), ('x', self.ver_x)):
            Pv = np.concatenate([v.proba(u, [r]) for u, r, _ in self.vap]); self.theta[name], _ = B2.pick_theta(self.vap, Pv[:, 0])
        log('thetas', self.theta, 'setup s', round(time.perf_counter() - t0, 1))

    def _fit_tagger(self, examples):
        Xt, yt = [], []
        for ws, ts in examples:
            X = self.enc.word_states(ws); Xt += list(X); yt += [B1.TAGS.index(t) for t in ts]
        return B1.Head().fit(np.array(Xt), np.array(yt), len(B1.TAGS))

    def candidates(self, text, which='x'):
        """BABEL's own candidate set (dict canon_key -> IR, None = do nothing)."""
        tagger = self.tag_x if which == 'x' else self.tag_y
        t, toks, cands, _ = B1.candidates(text, self.lex, self.world, self.vocab, self.enc, self.by_atom, tagger, self.ph)
        return t, toks, cands

    def verifier(self, which='x'):
        return self.ver_x if which == 'x' else self.ver_y

    def judge(self, ir, dec, gold):
        return B0.judge(self.world, ir, dec, gold)


def load_items(path):
    return [json.loads(l) for l in open(path, encoding='utf-8-sig') if l.strip()]


def gold_of(item):
    return HO.norm_gold(item['gold'])
