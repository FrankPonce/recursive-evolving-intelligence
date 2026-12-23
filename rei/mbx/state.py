"""Persistent adaptive state of ONE REI's controller (learning contract §10).

Plain integers, strings and lists only, so a pickle round trip, a canonical JSON export and a SHA-256 hash are all
exact. The state belongs to the controller instance that owns it (never a module-level singleton). The hash covers
everything a future decision can depend on, and is the 6th component of the experiments' exam fingerprint.
"""
from __future__ import annotations

import copy
import hashlib
import json
from dataclasses import asdict, dataclass, field

from rei.mbx.config import MBXConfig
from rei.mbx.rng import RNG_VERSION, SplitMix64

STATE_VERSION = 'mbx-state-1'


class IncompatibleState(ValueError):
    pass


@dataclass
class MBXState:
    versions: dict
    projection_checksum: str
    scorer: dict
    rng_state: int
    decision_seq: int = 0
    step: int = 0
    history: list = field(default_factory=list)            # [[accepted, via, slot_used], ...] oldest first
    memory_counters: dict = field(default_factory=dict)    # ref -> [act, use, recall_reuse, cost_sum, cost_n, fail_n]
    pending: dict = field(default_factory=dict)            # decision_id -> pending record (empty between tasks)
    state_version: str = STATE_VERSION
    rng_version: str = RNG_VERSION

    @classmethod
    def initial(cls, config: MBXConfig, projection_checksum: str, scorer_state: dict) -> 'MBXState':
        return cls(versions=config.versions(), projection_checksum=projection_checksum, scorer=scorer_state,
                   rng_state=SplitMix64(config.exploration_seed).export())

    def export(self) -> dict:
        return copy.deepcopy(asdict(self))

    def canonical(self) -> str:
        return json.dumps(self.export(), sort_keys=True, separators=(',', ':'))

    def hash(self) -> str:
        return hashlib.sha256(self.canonical().encode()).hexdigest()

    @classmethod
    def load(cls, data: dict, config: MBXConfig, projection_checksum: str) -> 'MBXState':
        data = copy.deepcopy(data)
        if data.get('state_version') != STATE_VERSION or data.get('rng_version') != RNG_VERSION:
            raise IncompatibleState('state or RNG version differs')
        if data.get('versions') != config.versions():
            raise IncompatibleState(f"versions differ: {data.get('versions')} vs {config.versions()}")
        if data.get('projection_checksum') != projection_checksum:
            raise IncompatibleState('projection checksum differs')
        return cls(**data)
