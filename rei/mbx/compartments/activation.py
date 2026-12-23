"""MBX-A: contextual knowledge activation, the only active compartment (Gate 2 reference implementation).

One shared sparse code per candidate (sparse.py encoders M0-M3) and heads over it:
  util   predicts the utility target (RAW, ADV or CF); the ONLY head that influences selection;
  use    predicts participation of the learned-slot memory in the accepted program; AUXILIARY in A1 (learned and
         reported, never read by a decision);
  value  V(task) on the situation code, the ADV baseline (predicted at decision time, before its own update).

Prediction (mean readout, bias 0): q = clamp(mean of w over the candidate's code K, -1, 1). Encoder M2 splits it into a
situation part and an action part: q = clamp(S + A), S = mean of w_util over the situation cells K_sit (shared by all
candidates of the decision), A = mean over the candidate's action and interaction cells. M2's update: the situation
cells move toward the target (delta_S = r - S), the action cells toward the residual (delta_A = r - S - A, with S taken
before the update). Only the selected, executed candidate is ever updated: an unselected candidate is never treated as
a failure.

Support: mean update count over the candidate's cells (`mean`), or over its cells that are NOT active for every
eligible candidate of the decision (`specific`), so that frequently active task-common cells cannot inflate it. Support
is a proxy for evidence, not calibrated confidence.
"""
from __future__ import annotations

from rei.mbx.baselines.base import Scorer
from rei.mbx.fixedpoint import Q, clamp, rhaz
from rei.mbx.plasticity import Head, bump, contrastive_sparse, predict24, support
from rei.mbx.sparse import ENCODERS


class SparseActivationScorer(Scorer):
    name = 'mbx'
    supports_adv = True

    def __init__(self, config, st):
        super().__init__(config, st)
        self.enc = ENCODERS[config.encoder](config)
        self.split = config.encoder == 'M2'
        self.heads = {n: Head(n, config.n_cells, st['w_' + n]) for n in ('util', 'use', 'value')}
        self._sync()

    @classmethod
    def initial_state(cls, config):
        z = [0] * config.n_cells
        return {'w_util': list(z), 'w_use': list(z), 'w_value': list(z), 'support': list(z), 'updates': 0,
                'w_ctr': list(z), 'ctr_updates': 0}

    def checksum(self):
        return self.enc.checksum()

    def _sync(self):
        for n, h in self.heads.items():
            self.st['w_' + n] = h.w

    def prepare(self, x_shared, ledger):
        return {'x_shared': x_shared}

    def persist_ctx(self, ctx):
        return {'K_task': list(ctx['K_task']), 'K_sit': list(ctx['K_sit'])}

    def score_all(self, ctx, xs, ledger, counters_list):
        enc = self.enc.encode(ctx['x_shared'], xs, ledger)
        ctx['K_task'], ctx['K_sit'] = enc['K_task'], enc['K_sit']
        codes = enc['codes']
        common = set.intersection(*(set(K) for K in codes)) if codes else set()
        S = self.heads['util'].predict(ctx['K_sit']) if self.split else 0
        out = []
        for K in codes:
            ledger.spend('mbx_score', 3 * len(K) + len(ctx['K_sit']))
            if self.config.rule == 'contrastive':
                q_util = predict24(self.st['w_ctr'], K)
            elif self.split:
                q_util = clamp(S + self.heads['util'].predict(K), -Q, Q)
            else:
                q_util = self.heads['util'].predict(K)
            spec = [j for j in K if j not in common] if self.config.support_mode == 'specific' else K
            out.append((q_util, self.heads['use'].predict(K), support(self.st['support'], spec), list(K)))
        return out

    def value(self, ctx):
        return self.heads['value'].predict(ctx['K_task'])

    def learn(self, ctx, aux, targets, ledger, x=None):
        K = tuple(aux or ())
        eta = self.config.eta
        n = 0
        t = targets.get('util')
        if t is not None:
            if self.split:
                Ks = tuple(ctx['K_sit'])
                S = self.heads['util'].predict(Ks)
                self.heads['util'].update(Ks, t, eta)
                self.heads['util'].update(K, clamp(t - S, -Q, Q), eta)
                n += len(Ks) + len(K)
            else:
                self.heads['util'].update(K, t, eta); n += len(K)
        if targets.get('use') is not None:
            self.heads['use'].update(K, targets['use'], eta); n += len(K)
        if targets.get('value') is not None:
            Kt = tuple(ctx['K_task'])
            self.heads['value'].update(Kt, targets['value'], eta); n += len(Kt)
        bump(self.st['support'], K)
        self.st['updates'] += 1
        self._sync()
        ledger.charge('mbx_learn', n)


    def learn_contrastive(self, codes_all, sel, adv, ledger):
        """Development-only contrastive update over the decision's eligible codes (plasticity.contrastive_sparse)."""
        n = contrastive_sparse(self.st['w_ctr'], [tuple(K) for K in codes_all], sel, adv, self.config.eta,
                               self.config.k_active)
        bump(self.st['support'], tuple(codes_all[sel]))
        self.st['ctr_updates'] += 1
        ledger.charge('mbx_learn', n)


def support_weight(s: int, half: int) -> int:
    """Q12 weight s / (s + half) for the support-dependent prior."""
    return rhaz(Q * s, s + half) if s > 0 else 0
