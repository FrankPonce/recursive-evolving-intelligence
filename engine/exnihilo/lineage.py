"""REI's canonical developmental lineage (docs/INVENTION_ENGINE.md section 32 on explore/invention-engine).

A lineage is a directory:
  checkpoints/NNNN-<hash>.json   write-once Genesis states (the hash covers the whole state, including state['rei'])
  HEAD                           the current checkpoint's file name
  history.jsonl                  append-only developmental events

REI is a Genesis organism plus one section, state['rei']. Genesis.state_hash reads fixed keys only, so organisms without
that section keep their hash. Rules enforced here:
  * every experience and acquisition names its partition; 'judging' and 'sealed' are refused (judging material never
    enters the canonical lineage);
  * an entry's provenance is 'acquired' (made by REI from its own experience), 'taught' (supplied by developers) or
    'transferred' (acquired by another lineage, e.g. an experimental fork); nothing is relabelled;
  * checkpoints are never rewritten; forks record their starting checkpoint; knowledge returns from a fork only through
    consolidate(), which states provenance; migrations keep the old checkpoint.
"""
import copy
import hashlib
import json
import time
import uuid
from pathlib import Path

from .genesis import Genesis

PROVENANCE = ('acquired', 'taught', 'transferred')
ALLOWED_PARTITIONS = ('development', 'eden', 'self-generated', 'birth')
FORBIDDEN_PARTITIONS = ('judging', 'sealed', 'hidden')
STATUS = ('provisional', 'active', 'archived')
REI_VERSION = 1


class LineageError(ValueError):
    pass


def _dump(x): return json.dumps(x, sort_keys=True, separators=(',', ':'))


def full_hash(state): return hashlib.sha256(_dump(state).encode()).hexdigest()[:16]


def _partition(p):
    if p in FORBIDDEN_PARTITIONS: raise LineageError(f'partition {p!r} may not enter the canonical lineage')
    if p not in ALLOWED_PARTITIONS: raise LineageError(f'unknown partition {p!r}')
    return p


def empty_rei(name='REI'):
    return {'version': REI_VERSION, 'identity': {'lineage_id': uuid.uuid4().hex[:12], 'name': name, 'born': round(time.time(), 1)},
            'architecture': [], 'vocabulary': {}, 'selfknowledge': {}, 'experiences': {'count': 0, 'by_partition': {}, 'observations': []},
            'hypotheses': [], 'resources': {}, 'migrations': []}


class Mind:
    """Operations on state['rei'] of a Genesis organism (a checkpoint's working copy or a fork)."""

    def __init__(self, g):
        if 'rei' not in g.state: raise LineageError('not a REI organism (no state["rei"])')
        self.g = g; self.r = g.state['rei']

    def teach(self, mechanism, version, commit, note=''):
        """A developer-supplied mechanism (architecture, not acquired knowledge)."""
        self.r['architecture'].append({'mechanism': mechanism, 'version': version, 'commit': commit, 'note': note, 'at': round(time.time(), 1)})

    def experience(self, partition, source, observations=(), outcome=None, cap=5000, objective=None, actions=None):
        """Record an experience. Every experience goes to the episodic store (written at commit; nothing is dropped).
        Active memory (deduplicated observations used by acquisition) is bounded by `cap` under an explicit retention
        rule (keep-first-v0); overflow is counted (35.1)."""
        p = _partition(partition); ex = self.r['experiences']; ex['count'] += 1; ex['by_partition'][p] = ex['by_partition'].get(p, 0) + 1
        ex.setdefault('retention', 'keep-first-v0'); seen = {_dump(o['value']) for o in ex['observations']}
        for v in observations:
            if _dump(v) in seen: continue
            if len(ex['observations']) >= cap: ex['overflow'] = ex.get('overflow', 0) + 1; continue
            ex['observations'].append({'value': v, 'source': source, 'partition': p}); seen.add(_dump(v))
        pending = self.g.__dict__.setdefault('_rei_pending_episodes', [])
        ep = {'source': source, 'partition': p, 'values': list(observations), 'outcome': outcome}
        if objective is not None: ep['objective'] = objective                 # structured episode fields (section 40)
        if actions is not None: ep['actions'] = actions
        pending.append(ep)
        if outcome is not None: self.g._log('rei-experience', partition=p, source=source, outcome=outcome)

    def add_entry(self, eid, kind, payload, provenance, partition, origin, cost=None, status='provisional'):
        """A vocabulary entry: an executable mechanism with its program/provenance/domain/costs held in `payload`."""
        if provenance not in PROVENANCE: raise LineageError(f'provenance must be one of {PROVENANCE}')
        if status not in STATUS: raise LineageError(f'status must be one of {STATUS}')
        if eid in self.r['vocabulary']: raise LineageError(f'entry {eid} exists; versions get new ids')
        self.r['vocabulary'][eid] = {'kind': kind, 'payload': payload, 'provenance': provenance, 'partition': _partition(partition), 'origin': origin,
                                     'cost': cost or {}, 'status': status, 'created': round(time.time(), 1), 'history': [['created', status]]}
        self.g._log('rei-entry', entry=eid, kind=kind, provenance=provenance, status=status)

    def set_status(self, eid, status, reason=''):
        if status not in STATUS: raise LineageError(f'status must be one of {STATUS}')
        e = self.r['vocabulary'][eid]; e['status'] = status; e['history'].append([status, reason])
        self.g._log('rei-status', entry=eid, status=status, reason=reason)

    def active(self, kind=None):
        return {k: v for k, v in self.r['vocabulary'].items() if v['status'] in ('active', 'provisional') and (kind is None or v['kind'] == kind)}

    def record(self, version='success-count-v1'):
        """Self-knowledge, one record keyed by entry id (version-specific: a new version has a new id)."""
        from .selfknowledge import Record
        d = self.r['selfknowledge']; return Record.load(d) if d else Record(version)

    def save_record(self, rec): self.r['selfknowledge'] = rec.dump()

    def spend(self, activity, cpu_seconds):
        self.r['resources'][activity] = round(self.r['resources'].get(activity, 0.0) + cpu_seconds, 3)

    def hypothesis(self, text, evidence=(), status='open'):
        self.r['hypotheses'].append({'text': text, 'evidence': list(evidence), 'status': status, 'at': round(time.time(), 1)})


class Lineage:
    def __init__(self, path):
        self.path = Path(path); self.cp = self.path / 'checkpoints'
        if not (self.path / 'HEAD').exists(): raise LineageError(f'no lineage at {self.path}')

    # ------------------------------------------------------------------ creation and reading
    @classmethod
    def birth(cls, path, genesis, name='REI', note=''):
        path = Path(path)
        if (path / 'HEAD').exists(): raise LineageError(f'a lineage already exists at {path}')
        g = genesis.fork(); g.state['rei'] = empty_rei(name); (path / 'checkpoints').mkdir(parents=True, exist_ok=True)
        lin = cls.__new__(cls); lin.path = path; lin.cp = path / 'checkpoints'
        lin._write(g, 'birth', {'note': note, 'genesis_state_hash': genesis.state_hash()}); return lin

    def head_name(self): return (self.path / 'HEAD').read_text(encoding='utf-8').strip()

    def load(self, name=None):
        name = name or self.head_name(); g = Genesis.load(str(self.cp / name))
        if full_hash(g.state) != name.split('-', 1)[1].removesuffix('.json'): raise LineageError(f'checkpoint {name} does not match its hash')
        return g

    def current(self): return self.load()

    def checkpoints(self): return sorted(p.name for p in self.cp.glob('*.json'))

    def history(self):
        p = self.path / 'history.jsonl'
        return [json.loads(l) for l in p.read_text(encoding='utf-8').splitlines()] if p.exists() else []

    # ------------------------------------------------------------------ change
    def commit(self, g, event, details=None, parent=None):
        """Write g as the next checkpoint. `parent` (the checkpoint g was loaded from) must be HEAD: no silent forks."""
        if parent is not None and parent != self.head_name(): raise LineageError('HEAD moved since this state was loaded')
        Mind(g); return self._write(g, event, details or {})

    def fork(self, name=None):
        """An experimental organism: an independent copy of a checkpoint, with its origin recorded in the copy."""
        name = name or self.head_name(); g = self.load(name).fork(); g.state['rei'] = copy.deepcopy(g.state['rei'])
        g.state['rei']['forked_from'] = {'checkpoint': name, 'lineage_id': g.state['rei']['identity']['lineage_id']}; return g

    def consolidate(self, fork, entry_ids, provenance, partition, reason):
        """Bring named vocabulary entries from a fork into the canonical lineage. Entries made by the fork itself are
        'transferred' unless the fork *is* this lineage's continuation (provenance stated by the caller and recorded)."""
        if provenance not in PROVENANCE: raise LineageError(f'provenance must be one of {PROVENANCE}')
        _partition(partition); src = Mind(fork).r['vocabulary']; parent = self.head_name(); g = self.load(); m = Mind(g)
        for eid in entry_ids:
            e = copy.deepcopy(src[eid]); _partition(e['partition'])
            m.add_entry(eid, e['kind'], e['payload'], provenance, partition, {'fork_of': fork.state['rei'].get('forked_from'), 'origin': e['origin']},
                        e['cost'], e['status'])
        return self.commit(g, 'consolidate', {'entries': list(entry_ids), 'provenance': provenance, 'reason': reason}, parent=parent)

    def migrate(self, fn, to_version, note):
        """An architecture upgrade: fn(state) -> new state. The old checkpoint stays; the change is recorded."""
        parent = self.head_name(); g = self.load(); old = full_hash(g.state); g.state = fn(copy.deepcopy(g.state))
        Mind(g).r['migrations'].append({'from_checkpoint': parent, 'from_hash': old, 'to_version': to_version, 'note': note})
        return self.commit(g, 'migrate', {'to_version': to_version, 'note': note}, parent=parent)

    def verify_episodes(self, name=None):
        """True if episodes.jsonl reproduces the count and hash chain recorded in the checkpoint (35.1)."""
        rec = Mind(self.load(name)).r.get('episodes')
        if not rec: return True
        chain = '0' * 64; n = 0; p = self.path / 'episodes.jsonl'
        if p.exists():
            for line in p.read_text(encoding='utf-8').splitlines()[:rec['count']]:
                chain = hashlib.sha256((chain + line).encode()).hexdigest(); n += 1
        return n == rec['count'] and chain == rec['chain']

    def _flush_episodes(self, g):
        pending = g.__dict__.pop('_rei_pending_episodes', [])
        r = g.state['rei']; ep = r.get('episodes')
        if ep is None:
            if not pending: return
            ep = r['episodes'] = {'count': 0, 'chain': '0' * 64, 'store': 'episodes.jsonl',
                                  'note': 'experiences before this store began are in the earlier checkpoints only'}
        p = self.path / 'episodes.jsonl'; existing = p.read_text(encoding='utf-8').splitlines() if p.exists() else []
        if len(existing) < ep['count']: raise LineageError('episodic store is missing records the checkpoint covers')
        if len(existing) > ep['count']:                 # an interrupted commit: lines written, checkpoint not; keep them apart
            extra = existing[ep['count']:]; q = self.path / f"episodes.uncommitted-{ep['count']:06d}-{int(time.time())}.jsonl"
            q.write_text(''.join(l + '\n' for l in extra), encoding='utf-8'); p.write_text(''.join(l + '\n' for l in existing[:ep['count']]), encoding='utf-8')
            g._log('rei-episodes-recovered', uncommitted_lines=len(extra), moved_to=q.name)
        with open(p, 'a', encoding='utf-8') as f:
            for e in pending:
                line = _dump({'seq': ep['count'], **e}); f.write(line + '\n')
                ep['chain'] = hashlib.sha256((ep['chain'] + line).encode()).hexdigest(); ep['count'] += 1
        ov = r['experiences'].get('overflow', 0)
        if ov: g._log('rei-memory-full', kept_only_in_episodic_store=ov, rule=r['experiences'].get('retention'))

    def _write(self, g, event, details):
        if 'rei' in g.state: self._flush_episodes(g)
        n = len(list(self.cp.glob('*.json'))); h = full_hash(g.state); name = f'{n:04d}-{h}.json'; p = self.cp / name
        if p.exists(): raise LineageError(f'{name} exists; checkpoints are write-once')
        g.save(str(p)); (self.path / 'HEAD').write_text(name + '\n', encoding='utf-8')
        with open(self.path / 'history.jsonl', 'a', encoding='utf-8') as f:
            f.write(json.dumps({'checkpoint': name, 'event': event, 'at': round(time.time(), 1), **details}, sort_keys=True) + '\n')
        return name
