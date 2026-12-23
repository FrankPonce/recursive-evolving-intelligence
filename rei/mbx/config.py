"""MBX II configuration (development defaults; frozen with each preregistration).

All rates are exact rationals (numerator, denominator). Changing any field changes `config_digest`, which every
checkpoint records; a checkpoint is refused by a controller whose versions differ.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field

ARCHITECTURE_VERSION = 'mbx-ii-a1-1'
FEATURE_SCHEMA_VERSION = 'registry-v0.2'
PROJECTION_VERSION = 2                          # 2: group-structured connectivity in the checksum
CODE_MODES = ('topk', 'threshold', 'dense')       # topk: primary; threshold: graded APL-like; dense: ablation
TARGETS = ('raw', 'adv', 'cf')                    # utility-head target (CF: development diagnostic only)
SCORERS = ('mbx', 'act', 'random', 'frequency', 'knn', 'linucb', 'dense')
ENCODERS = ('M0', 'M1', 'M2', 'M3')               # M0 reference; M1-M3 development ablations (sparse.py)
SUPPORT_MODES = ('mean', 'specific')             # specific: exclude cells active for every candidate of the decision
PRIOR_MODES = ('gate', 'support')
RULES = ('delta', 'contrastive')                 # contrastive: development-only (learning contract §18)
CONTRASTIVE_VERSION = 'contrastive-1'                # gate: learned counts once support >= support_min; support: weight s/(s+half)


@dataclass(frozen=True)
class MBXConfig:
    scorer: str = 'mbx'
    # representation
    n_in: int = 256
    n_cells: int = 4096
    fan_in: int = 12
    k_active: int = 128
    code_mode: str = 'topk'
    signed: bool = True
    encoder: str = 'M0'
    projection_seed: int = 0x5EED_0001
    # decision
    shortlist: int = 24
    anchors: int = 3
    slots: int = 4
    alpha: tuple = (1, 2)                 # score = baseline + alpha * learned
    epsilon: tuple = (1, 5)               # exploration probability in learning mode
    support_min: int = 3                  # gate mode: support needed before learned scores count
    support_mode: str = 'mean'
    prior_mode: str = 'gate'
    support_half: int = 8                 # support mode: learned weight s / (s + support_half)
    exploration_seed: int = 0xE7_0001
    # plasticity
    eta: tuple = (1, 20)                  # 0.05
    rule: str = 'delta'
    target: str = 'raw'
    work_penalty: tuple = (1, 10)         # reward = success - 0.1 * normalized work
    # baselines
    knn_k: int = 5
    knn_capacity: int = 2048
    linucb_alpha: tuple = (1, 2)
    linucb_lambda: int = 1
    # controller budget (units; None = unlimited, i.e. the caller enforces the allowance)
    history_window: int = 20
    diagnostic_features: bool = False     # compute features even for scorers that do not use them (shared-interface
                                          # development controls); False = minimal deployment path
    extra: dict = field(default_factory=dict)

    def __post_init__(self):
        assert self.scorer in SCORERS, self.scorer
        assert self.code_mode in CODE_MODES, self.code_mode
        assert self.target in TARGETS, self.target
        assert 0 < self.k_active <= self.n_cells and 0 < self.fan_in <= self.n_in
        assert self.anchors < self.slots
        assert self.encoder in ENCODERS and self.support_mode in SUPPORT_MODES and self.prior_mode in PRIOR_MODES
        assert self.rule in RULES
        assert self.rule == 'delta' or (self.scorer in ('mbx', 'dense') and self.encoder != 'M2' and self.target == 'raw'), \
            'contrastive: mbx (M0/M1/M3) or dense, RAW reward with the value-head baseline'

    def digest(self) -> str:
        return hashlib.sha256(json.dumps(asdict(self), sort_keys=True, separators=(',', ':')).encode()).hexdigest()

    def versions(self) -> dict:
        v = {'architecture': ARCHITECTURE_VERSION, 'feature_schema': FEATURE_SCHEMA_VERSION,
             'projection': PROJECTION_VERSION, 'config': self.digest()}
        if self.rule == 'contrastive':
            v['rule'] = CONTRASTIVE_VERSION
        return v
