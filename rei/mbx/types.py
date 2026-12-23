"""Typed, immutable, versioned observations and events (learning contract §1-2).

The learner-facing task view is built by an ALLOW-LIST: only the (input, output) pairs of `task['cases']`. Hidden
cases, ids, family labels, levels and reference solutions cannot reach MBX because no constructor reads them.
Values are deep-frozen (lists become tuples) so an observation cannot be mutated after it is built.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Optional

SCHEMA_VERSION = 'mbx-types-1'
FAIL = None            # a candidate output that failed to execute


def freeze(v):
    if isinstance(v, list) or isinstance(v, tuple):
        return tuple(freeze(e) for e in v)
    if isinstance(v, dict):
        return tuple(sorted((str(k), freeze(x)) for k, x in v.items()))
    return v


def thaw(v):
    """Frozen value back to REI's list form (for predicates that compare with REI's own representation)."""
    if isinstance(v, tuple):
        return [thaw(e) for e in v]
    return v


def canon(v) -> str:
    """Canonical text of a value (lists and tuples alike; booleans distinct from integers)."""
    return json.dumps(thaw(v), sort_keys=True, separators=(',', ':'), allow_nan=False)


def digest(obj) -> str:
    return hashlib.sha256(json.dumps(_plain(obj), sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def _plain(o):
    if isinstance(o, Fraction):
        return ['frac', o.numerator, o.denominator]
    if isinstance(o, (list, tuple)):
        return [_plain(e) for e in o]
    if isinstance(o, (frozenset, set)):
        return sorted(_plain(e) for e in o)
    if isinstance(o, dict):
        return {str(k): _plain(v) for k, v in o.items()}
    if hasattr(o, '__dataclass_fields__'):
        return {k: _plain(getattr(o, k)) for k in o.__dataclass_fields__}
    return o


def executable_identity(program, deps=()) -> str:
    """Dependency-complete executable identity: SHA-256 of the canonical program AND every private dependency body
    (sorted by name). Two memories with the same program text but different dependency definitions differ."""
    deps = tuple(sorted((str(n), b) for n, b in (deps.items() if isinstance(deps, dict) else deps)))
    return 'x' + digest(['exec', canon(program), [[n, canon(b)] for n, b in deps]])[:31]


@dataclass(frozen=True)
class LearnerTask:
    """The only view of a task MBX ever receives: its visible (input, output) pairs."""
    cases: tuple
    schema_version: str = SCHEMA_VERSION

    @classmethod
    def from_task(cls, task) -> 'LearnerTask':
        return cls(tuple((freeze(c['input']), freeze(c['output'])) for c in task['cases']))

    def digest(self) -> str:
        return digest(['task', [[canon(x), canon(y)] for x, y in self.cases]])


@dataclass(frozen=True)
class MemoryRecord:
    """A stored, dependency-complete memory as MBX may see it. `ref` is its dependency-complete executable identity
    (`executable_identity`), used for lookup, per-memory statistics, logging and tie-breaking only: no feature depends
    on it. `ctx_id` is CTX's historical store id (logging only). `op_name` is the operator name the memory has when
    activated (CTX: 'd_m' + ctx id[:10])."""
    ref: str
    op_name: str
    program: tuple
    deps: tuple = ()                      # ((name, body), ...) sorted by name
    cases: tuple = ()                     # origin (input, output) pairs (visible cases it was verified on)
    via: Optional[str] = None
    age_steps: Optional[int] = None       # logical experience steps since storage (None: unknown)
    sessions_since: Optional[int] = None
    same_session: Optional[bool] = None   # stored in the current session (boundary signal only, never identity)
    ctx_id: Optional[str] = None

    @classmethod
    def from_ctx_entry(cls, e, op_name=None, **kw) -> 'MemoryRecord':
        """From a rei/context.py store entry (id, program, deps, cases, via). The reference is the dependency-complete
        executable identity, NOT CTX's id (which hashes the program text alone)."""
        program = freeze(e['program'])
        deps = tuple(sorted((n, freeze(b)) for n, b in e.get('deps', {}).items()))
        return cls(ref=executable_identity(program, deps), op_name=op_name or ('d_m' + e['id'][:10]), program=program,
                   deps=deps, cases=tuple((freeze(c['input']), freeze(c['output'])) for c in e.get('cases', [])),
                   via=e.get('via'), ctx_id=e['id'], **kw)


@dataclass(frozen=True)
class Candidate:
    """One recall candidate: the memory plus what recall ALREADY computed for this task (no new executions)."""
    record: MemoryRecord
    outputs: tuple                        # one value per visible case, FAIL (None) if execution failed
    ctx_score: float                      # CTX's historical float similarity score (its ranking is unchanged)
    shortlist_rank: int                   # zero-indexed rank in the top-N shortlist (CTX order)
    shortlist_size: int
    scope_rank: Optional[int] = None
    scope_size: Optional[int] = None
    exec_cost_visible: Optional[int] = None   # charged visits_logical of recall's runs on these inputs (if known)

    @property
    def ref(self):
        return self.record.ref


@dataclass(frozen=True)
class ReasoningObservation:
    budget_left: Optional[Fraction] = None    # fraction of the task allowance remaining after recall
    n_searchable: Optional[int] = None
    n_private: Optional[int] = None
    session_position: Optional[int] = None    # learning-phase tasks so far in this session
    sessions_elapsed: Optional[int] = None


@dataclass(frozen=True)
class CognitiveDecision:
    decision_id: str
    compartment: str
    mode: str                                 # 'learn' | 'exam'
    source: str                               # 'greedy' (executed learned/greedy choice), 'explore', 'fallback', 'forced'
    candidate_refs: tuple
    anchors: tuple
    greedy_ref: Optional[str]
    selected_ref: Optional[str]
    explored: bool
    propensity: Optional[tuple]               # (num, den) probability of the selected action
    predicted: tuple = ()                     # ((ref, q_util, q_use, support, score), ...) in candidate order
    fallback_reason: Optional[str] = None
    decision_work: tuple = ()                 # ((counter, units), ...)
    observation_digest: str = ''
    activation_set: tuple = ()                # EVERY memory to activate (anchors + learned slot; all, when forced)
    path: str = ''                            # 'deployment' (minimal path) or 'shared-interface' (diagnostic features)
    schema_version: str = SCHEMA_VERSION

    @property
    def learnable(self) -> bool:
        return self.mode == 'learn' and self.source in ('greedy', 'explore')


@dataclass(frozen=True)
class CognitiveOutcome:
    decision_id: str
    executed_ref: Optional[str]               # the fourth-slot memory actually installed
    available: bool = True                    # False: infrastructure error, invalid state or missing feedback
    accepted: bool = False                    # a visible-valid program was accepted
    solution_dependencies: frozenset = field(default_factory=frozenset)   # operator names called, transitively
    work_consumed: Fraction = Fraction(0)
    allowance: Fraction = Fraction(1)
    via: Optional[str] = None
    cf_baseline_reward: Optional[Fraction] = None   # development-only CF diagnostic (matched branch, ACT's fourth)
    evidence_source: str = 'visible'
