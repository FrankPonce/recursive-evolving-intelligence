"""MBXController: the bounded, inspectable decision interface (specification §15; learning contract §6-7, §10-13).

One controller instance belongs to one REI. It returns decisions about memories already in the eligible pool; the
symbolic runtime validates and executes them. MBX-A1 decides ONE slot: the top three CTX memories are anchors, the
fourth comes from shortlist ranks 3..N-1 (zero-indexed):

    baseline(a) = 1 - rank(a)/(N-1)
    learned(a)  = q_util(a)                        if support(a) >= support_min     (prior_mode 'gate')
                = q_util(a) * s/(s + support_half)                                  (prior_mode 'support')
    score(a)    = baseline(a) + alpha * learned(a);   greedy = argmax (ties: rank, then reference)

Every decision states its complete `activation_set` (anchors + learned slot; every candidate when forced), so the
runtime never reconstructs it. Learning mode: epsilon-greedy (exact-probability Bernoulli on the exploration stream).
Exam mode: greedy and read-only (no RNG draw, no counter, no pending record, no state change). Every learning-mode
decision is registered and must be resolved exactly once by `observe`, solved or not. Only executed learned decisions
(source 'greedy' or 'explore' whose selected memory was actually installed) update the scorer; an unsuccessful attempt
with the selected memory installed DOES update it (activation and execution happened; participation did not).

Paths: scorers that need no features (B0 ACT, B1 random, B2 frequency) take the minimal deployment path unless
`config.diagnostic_features` asks for the shared-interface development path; `decision.path` records which. Every
expensive step is preflighted with its exact operation count (budget.py): running out of controller budget or task
allowance mid-decision yields a fallback to ACT's fourth memory, resolved without learning.
"""
from __future__ import annotations

from fractions import Fraction

from rei.mbx import credit
from rei.mbx import features as F
from rei.mbx.budget import ControllerBudgetExceeded, Ledger
from rei.mbx.compartments.activation import support_weight
from rei.mbx.config import MBXConfig
from rei.mbx.fixedpoint import Q, q12, rank_score, rhaz
from rei.mbx.rng import SplitMix64, derive_seed
from rei.mbx.state import MBXState
from rei.mbx.telemetry import Telemetry
from rei.mbx.types import CognitiveDecision, LearnerTask, digest


def make_scorer(config, st):
    if config.scorer == 'mbx':
        from rei.mbx.compartments.activation import SparseActivationScorer as S
    elif config.scorer == 'act':
        from rei.mbx.baselines.similarity import SimilarityScorer as S
    elif config.scorer == 'random':
        from rei.mbx.baselines.similarity import RandomSlotScorer as S
    elif config.scorer == 'frequency':
        from rei.mbx.baselines.frequency import FrequencyScorer as S
    elif config.scorer == 'knn':
        from rei.mbx.baselines.knn import KNNScorer as S
    elif config.scorer == 'linucb':
        from rei.mbx.baselines.linucb import LinUCBScorer as S
    elif config.scorer == 'dense':
        from rei.mbx.baselines.dense import DenseScorer as S
    else:
        raise ValueError(config.scorer)
    if st is None:
        st = S.initial_state(config)
    return S(config, st)


class MBXController:
    COMPARTMENT = 'activation'

    def __init__(self, config: MBXConfig = None, state: dict = None, telemetry: Telemetry = None):
        self.config = config or MBXConfig()
        if self.config.target == 'adv' and self.config.scorer in ('knn', 'linucb', 'frequency', 'act', 'random'):
            raise ValueError(f'ADV target is not defined for scorer {self.config.scorer}')
        if state is None:
            self.scorer = make_scorer(self.config, None)
            self.state = MBXState.initial(self.config, self.scorer.checksum(), self.scorer.st)
        else:
            probe = make_scorer(self.config, None)          # regenerates the projection to verify its checksum
            self.state = MBXState.load(state, self.config, probe.checksum())
            self.scorer = make_scorer(self.config, self.state.scorer)
            self.state.scorer = self.scorer.st
        self.telemetry = telemetry or Telemetry()

    # ---- state ------------------------------------------------------------------------------------------------------
    def export_state(self) -> dict:
        return self.state.export()

    def state_hash(self) -> str:
        return self.state.hash()

    def pending_count(self) -> int:
        return len(self.state.pending)

    def _counters(self, ref):
        c = self.state.memory_counters.get(ref)
        return tuple(c) if c else (0, 0, 0, 0, 0, 0)

    # ---- decision ---------------------------------------------------------------------------------------------------
    def choose_activation(self, task: LearnerTask, candidates, anchors=None, budget=None, mode='learn',
                          reasoning=None) -> CognitiveDecision:
        """candidates: the CTX shortlist (Candidate objects in CTX order, ranks 0..N-1). anchors default to the first
        `config.anchors` of them; the learned slot chooses among the rest. budget: controller units allowed."""
        assert mode in ('learn', 'exam'), mode
        assert isinstance(task, LearnerTask), 'MBX receives only the learner-facing task view'
        cfg = self.config
        cands = list(candidates)[:cfg.shortlist]
        anchors = tuple(cands[:cfg.anchors]) if anchors is None else tuple(anchors)
        anchor_refs = tuple(a.ref for a in anchors)
        eligible = [c for c in cands if c.ref not in set(anchor_refs)]
        obs_digest = digest(['decision', task.digest(), [c.ref for c in cands], list(anchor_refs)])
        if len(cands) <= cfg.slots or not eligible:
            return CognitiveDecision(f'forced-{obs_digest[:16]}', self.COMPARTMENT, mode, 'forced',
                                     tuple(c.ref for c in eligible), anchor_refs, None, None, False, None,
                                     observation_digest=obs_digest, activation_set=tuple(c.ref for c in cands),
                                     path='forced')
        features = self.scorer.needs_features or cfg.diagnostic_features
        path = 'shared-interface' if (features and not self.scorer.needs_features) else 'deployment'
        ledger = Ledger(limit=budget)
        act_fourth = eligible[0]
        predicted, scored, fallback, ctx, v_pred = [], [], None, None, None
        try:
            if not task.cases:
                raise ValueError('empty observation')
            counters = [self._counters(c.ref) for c in eligible]
            if features:
                hist = self.state.history[-cfg.history_window:]
                ledger.spend('mbx_features', F.task_cost(task))
                tb = F.task_block(task)
                cb = F.context_block(task, anchors, len(eligible), reasoning, hist, cfg.slots)
                x_shared = F.to_vector(tb, cb)
                xs = []
                for c, cn in zip(eligible, counters):
                    ledger.spend('mbx_features', F.candidate_cost(task, c, anchors))
                    xs.append(F.to_vector(tb, cb, F.memory_block(c.record, cn), F.relation_block(task, c, anchors)))
            else:
                x_shared, xs = None, [None] * len(eligible)
            self.scorer.mode = mode                      # scorers with built-in optimism must be greedy in exams
            if self.scorer.needs_features:
                ctx = self.scorer.prepare(x_shared, ledger)
                results = self.scorer.score_all(ctx, xs, ledger, counters)
                v_pred = self.scorer.value(ctx) if (cfg.target == 'adv' or cfg.rule == 'contrastive') else None
            else:
                results = self.scorer.score_all(None, xs, ledger, counters)
            for c, x, (q_util, q_use, sup, aux) in zip(eligible, xs, results):
                if cfg.prior_mode == 'gate':
                    learned = q_util if sup >= cfg.support_min else 0
                else:
                    learned = rhaz(q_util * support_weight(sup, cfg.support_half), Q)
                base = q12(rank_score(c.shortlist_rank, c.shortlist_size))
                score = base + rhaz(cfg.alpha[0] * learned, cfg.alpha[1])
                scored.append((score, c, aux))
                predicted.append((c.ref, q_util, q_use, sup, score))
            ledger.spend('mbx_rank', len(scored))
        except ControllerBudgetExceeded:
            fallback = 'budget'
        except ValueError as e:
            fallback = f'invalid: {e}'
        if fallback is None:
            greedy = max(scored, key=lambda t: (t[0], -t[1].shortlist_rank, _neg(t[1].ref)))[1]
        else:
            greedy, v_pred = act_fourth, None
        selected, explored, prop = greedy, False, None
        M = len(eligible)
        if fallback is not None:
            source, prop = 'fallback', (1, 1)
        elif cfg.scorer == 'random':
            source, explored = 'explore', True
            if mode == 'learn':
                rng = SplitMix64(self.state.rng_state)
                selected = eligible[rng.uniform(M)]
                self.state.rng_state = rng.export()
            else:                                   # read-only, deterministic per observation
                selected = eligible[SplitMix64(derive_seed('exam-random', obs_digest)).uniform(M)]
            prop = (1, M)
        elif mode == 'learn' and cfg.scorer != 'act':      # B0 (historical ACT) never explores
            rng = SplitMix64(self.state.rng_state)
            e_num, e_den = cfg.epsilon
            if e_num and rng.bernoulli(e_num, e_den):
                selected = eligible[rng.uniform(M)]
                explored = True
            self.state.rng_state = rng.export()
            source = 'explore' if explored else 'greedy'
            if selected is greedy:
                prop = (e_den * M - e_num * M + e_num, e_den * M)        # 1 - eps + eps/M
            else:
                prop = (e_num, e_den * M)                                # eps/M
        else:
            source, prop = 'greedy', (1, 1)
        if mode == 'learn':
            self.state.decision_seq += 1
            did = f'd{self.state.decision_seq}'
            sel = next((t for t in scored if t[1] is selected), None)
            self.state.pending[did] = {
                'source': source, 'selected': selected.ref, 'op_name': selected.record.op_name,
                'ctx': self.scorer.persist_ctx(ctx) if (fallback is None and ctx is not None) else None,
                'aux': sel[2] if sel else None, 'v_pred': v_pred}
            if cfg.rule == 'contrastive' and fallback is None:
                self.state.pending[did]['codes_all'] = [t[2] for t in scored]
                self.state.pending[did]['sel_idx'] = [t[1] for t in scored].index(selected)
        else:
            did = f'exam-{obs_digest[:16]}'
        dec = CognitiveDecision(did, self.COMPARTMENT, mode, source, tuple(c.ref for c in eligible), anchor_refs,
                                greedy.ref, selected.ref, explored, prop, tuple(predicted), fallback,
                                ledger.items(), obs_digest, activation_set=anchor_refs + (selected.ref,), path=path)
        self.telemetry.emit('decision', decision=dec)
        return dec

    # ---- feedback ---------------------------------------------------------------------------------------------------
    def observe(self, decision: CognitiveDecision, outcome, learning_enabled=True) -> str:
        """Resolve a learning-mode decision exactly once. Returns a status string (for telemetry and tests)."""
        if decision.source == 'forced':
            return 'forced: nothing to resolve'
        if decision.mode == 'exam':
            if learning_enabled:
                raise ValueError('exams are read-only: an exam decision cannot be learned from')
            return 'exam: ignored'
        if outcome.decision_id != decision.decision_id:
            raise ValueError('outcome does not belong to this decision')
        p = self.state.pending.pop(decision.decision_id, None)
        if p is None:
            raise KeyError(f'decision {decision.decision_id} is unknown or already resolved')
        if not learning_enabled:
            return 'resolved: learning disabled'
        if not outcome.available:
            return 'resolved: outcome unavailable'
        executed = outcome.executed_ref
        used = executed is not None and executed == p['selected'] and p['op_name'] in outcome.solution_dependencies
        if executed is not None:
            c = self.state.memory_counters.setdefault(executed, [0, 0, 0, 0, 0, 0])
            c[0] += 1
            c[1] += int(used)
        self.state.history.append([bool(outcome.accepted), outcome.via, bool(used)])
        del self.state.history[:-self.config.history_window]
        self.state.step += 1
        if p['source'] not in ('greedy', 'explore'):
            return 'resolved: fallback (no update)'
        if executed != p['selected']:
            return 'resolved: selected action not executed (no update)'
        if self.config.scorer in ('act', 'random', 'frequency'):
            return 'resolved: non-learning scorer'
        reward = credit.raw_reward(outcome, self.config.work_penalty)
        targets = {'use': credit.use_target(p['op_name'], outcome)}
        if self.config.rule == 'contrastive':
            # Development-only (contract §18): the value head (the action-independent baseline) and the use head learn
            # from every executed decision; the utility weights learn ONLY from uniform-exploration draws, by the
            # contrastive rule, against the baseline predicted at decision time. Unselected candidates are not
            # failures: the update encodes a relative preference, never an invented outcome.
            ledger = Ledger()
            targets['value'] = credit.to_target(reward)
            self.scorer.learn(p['ctx'], p['aux'], targets, ledger)
            if p['source'] != 'explore':
                return 'resolved: baseline and use heads only (greedy decision; no contrastive update)'
            adv = credit.to_target(reward - Fraction(p['v_pred'] or 0, Q))
            self.scorer.learn_contrastive(p['codes_all'], p['sel_idx'], adv, ledger)
            self.telemetry.emit('learn', decision_id=decision.decision_id, adv=adv, work=ledger.items())
            return 'resolved: updated (contrastive)'
        tgt = self.config.target
        if tgt == 'raw':
            targets['util'] = credit.to_target(reward)
        elif tgt == 'adv':
            targets['util'] = credit.to_target(reward - Fraction(p['v_pred'], Q))
            targets['value'] = credit.to_target(reward)
        elif tgt == 'cf':
            targets['util'] = (credit.to_target(reward - Fraction(outcome.cf_baseline_reward))
                               if outcome.cf_baseline_reward is not None else None)
        ledger = Ledger()
        self.scorer.learn(p['ctx'], p['aux'], targets, ledger)
        self.telemetry.emit('learn', decision_id=decision.decision_id, targets=targets, work=ledger.items())
        return 'resolved: updated'

    def observe_recall(self, ref, exact_hit=False, cost=None, failed=False, learning_enabled=True):
        """Observable recall statistics for a memory (learning mode only; exams must not call this)."""
        if not learning_enabled:
            return
        c = self.state.memory_counters.setdefault(ref, [0, 0, 0, 0, 0, 0])
        c[2] += int(bool(exact_hit))
        if cost is not None:
            c[3] += int(cost); c[4] += 1; c[5] += int(bool(failed))


def _neg(ref):
    """Tie-break key preferring the lexicographically smallest reference under max()."""
    return tuple(-ord(ch) for ch in ref)
