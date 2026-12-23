"""EX-0 — shared executable capability contract between Cosmos and Genesis (first implementation, 2026-12-01).

Spec: docs/EX_NIHILO_LOOP.md §2. A capability is bounded JSON data, never code. Identity is the sha256 of its canonical
kind + implementation, so the same artifact has the same id wherever it was produced. Nothing is admitted on the
producer's word: the receiver RE-EXECUTES the behavioural contract with its own executor for that kind, and an
artifact can never validate itself (validator != origin). Every admission is logged; rollback removes by id and reports
which admitted capabilities depended on the removed one.

Identity (capability_id) covers only kind + implementation: producer, validation evidence and costs can change without
changing identity. Limits of this version: the resource limit is checked AFTER re-execution (no preemption), so
executors must bound themselves (Cosmos `execute` does) unless sandbox=True (killable subprocess); cycles are refused
by an explicit graph check, also on re-admission of an id with new dependencies; nothing here yet shows that a transferred capability helps the receiver learn (that is the next test).

Kinds with executors so far (each executor is supplied by the receiving side, not by the artifact):
  transformation  Genesis/Cosmos program on a value        executor(impl, probe) -> output
  strategy        MS1 controller: features -> schedule      executor(impl, features) -> chosen schedule
  macro           RS1 compound action: world state -> state executor(impl, state) -> resulting state (or failure)

    cap = capability('macro', impl, origin='cosmos:rs1', probes=[...], executor=run_macro, ...)
    reg = Registry({'macro': run_macro}); reg.admit(cap, validator='genesis'); reg.rollback(cap['capability_id'])
"""
import hashlib
import json
import multiprocessing as mp
import time

# Kinds are an open vocabulary: a receiver admits only kinds it has an executor for, so adding a kind never means
# executing an artifact it cannot interpret. Listed: kinds anticipated by the design (Astra, 2026-12-01).
KINDS = ('transformation', 'strategy', 'macro', 'element-function', 'predicate', 'codebook', 'environment',
         'relation', 'law', 'representation', 'instrument', 'generator', 'world', 'witness')
ORIGINS = ('cosmos', 'genesis', 'teacher', 'human')
MAX_BYTES = 64_000
MAX_CONTRACT_BYTES = 256_000  # whole contract (probes, evidence, metadata), not just the implementation


def canon(x): return json.dumps(x, sort_keys=True, separators=(',', ':'), allow_nan=False)


def sha(x): return hashlib.sha256(canon(x).encode()).hexdigest()


def _sandboxed(q, executor, impl, probes): q.put(_outputs(executor, impl, probes))


def _bounded_outputs(executor, impl, probes, seconds):
    """Run the contract in a separate process and KILL it at the deadline (genuine preemption). The executor must be
    picklable (module-level). Returns None on timeout."""
    ctx = mp.get_context('spawn'); q = ctx.Queue(); pr = ctx.Process(target=_sandboxed, args=(q, executor, impl, probes))
    pr.start(); pr.join(seconds)
    if pr.is_alive(): pr.kill(); pr.join(); return None
    try: return q.get(timeout=5)
    except Exception: return None


def _outputs(executor, impl, probes):
    out = []
    for p in probes:
        try: out.append({'ok': True, 'value': executor(impl, p)})
        except Exception as e:  # failure on a probe is part of the behaviour, recorded by type only
            out.append({'ok': False, 'error': type(e).__name__})
    return out


def capability(kind, implementation, origin, probes, executor, input_types=(), output_type=None, preconditions=None,
               dependencies=(), lineage=(), execution_cost=None, acquisition_cost=None, limitations=(), evidence=(),
               substrate=None):
    """Build a contract. The producer runs its own executor once to record the behaviour hash on the probes; the
    receiver must reproduce it before admission."""
    if kind not in KINDS: raise ValueError(f'unknown kind {kind}')
    if origin.split(':')[0] not in ORIGINS: raise ValueError(f'unknown origin {origin}')
    if len(canon(implementation)) > MAX_BYTES: raise ValueError('implementation too large')
    cap = {'capability_id': sha({'kind': kind, 'implementation': implementation}), 'kind': kind, 'origin': origin,
           'substrate': substrate, 'input_types': list(input_types), 'output_type': output_type, 'implementation': implementation,
           'preconditions': preconditions, 'dependencies': list(dependencies), 'lineage': list(lineage),
           'execution_cost': execution_cost or {}, 'acquisition_cost': acquisition_cost or {},
           'behavioral_contract': {'probes': list(probes), 'outputs_sha256': sha(_outputs(executor, implementation, probes))},
           'validation_evidence': list(evidence), 'limitations': list(limitations)}
    if len(canon(cap)) > MAX_CONTRACT_BYTES: raise ValueError('contract too large')
    return cap


class Registry:
    """A receiver's admitted capabilities. Executors belong to the receiver.

    executors   {kind: callable}
    substrates  {kind: substrate id the receiver's executor implements}; a capability declaring another substrate is
                refused (incompatible substrate). Bumping a substrate makes earlier admissions STALE (see stale()).
    max_probe_seconds  wall-clock cap on re-executing the whole contract; over-budget artifacts are refused.
    preconditions  {kind: checker(preconditions, input) -> bool}; a capability that declares preconditions is refused
                unless the receiver can check them, and use() refuses inputs that violate them.
    validators  {kind: validator(capability) -> (ok, info)}: the receiver's OWN tests (its own probes, invariants),
                independent of producer-supplied probes; evidence records which kind of validation happened.
    sandbox     True: re-execute the contract in a killable subprocess (genuine preemption at max_probe_seconds).
    """
    def __init__(self, executors, substrates=None, max_probe_seconds=5.0, preconditions=None, validators=None, sandbox=False):
        self.executors = dict(executors); self.substrates = dict(substrates or {}); self.max_probe_seconds = max_probe_seconds
        self.preconditions = dict(preconditions or {}); self.validators = dict(validators or {}); self.sandbox = sandbox
        self.admitted = {}; self.log = []

    def _cycle(self, cid, deps):
        """True if admitting cid with deps would close a dependency cycle. Covers RE-admission of an existing id with new
        dependencies, which the 'dependencies already admitted' rule alone does not (found by Astra)."""
        graph = {k: list(c['dependencies']) for k, c in self.admitted.items()}; graph[cid] = list(deps)
        stack = list(deps); seen = set()
        while stack:
            x = stack.pop()
            if x == cid: return True
            if x not in seen: seen.add(x); stack += graph.get(x, [])
        return False

    def check(self, cap, validator, revalidating=False):
        """revalidating=True skips the declared-substrate match: after a receiver upgrade, behaviour decides."""
        if cap.get('capability_id') != sha({'kind': cap['kind'], 'implementation': cap['implementation']}):
            return False, 'identity mismatch (implementation altered)'
        if validator.split(':')[0] == cap['origin'].split(':')[0]:
            return False, 'self-validation refused (validator is the origin)'
        if cap['kind'] not in self.executors: return False, f"no executor for kind {cap['kind']}"
        want = self.substrates.get(cap['kind'])
        if not revalidating and cap.get('substrate') is not None and want is not None and cap['substrate'] != want:
            return False, f"incompatible substrate {cap['substrate']} (receiver runs {want})"
        if cap['capability_id'] in cap['dependencies']: return False, 'depends on itself'
        if len(canon(cap)) > MAX_CONTRACT_BYTES: return False, 'contract too large'
        missing = [d for d in cap['dependencies'] if d not in self.admitted]
        if missing: return False, f'missing dependencies {missing}'
        if self._cycle(cap['capability_id'], cap['dependencies']): return False, 'dependency cycle'
        if cap.get('preconditions') is not None and cap['kind'] not in self.preconditions:
            return False, 'preconditions declared but receiver cannot enforce them'
        t0 = time.perf_counter(); ex = self.executors[cap['kind']]; probes = cap['behavioral_contract']['probes']
        if self.sandbox:
            outs = _bounded_outputs(ex, cap['implementation'], probes, self.max_probe_seconds)
            if outs is None: return False, 'resource limit: contract re-execution killed at deadline'
        else: outs = _outputs(ex, cap['implementation'], probes)
        if time.perf_counter() - t0 > self.max_probe_seconds: return False, 'resource limit: contract re-execution over budget'
        if sha(outs) != cap['behavioral_contract']['outputs_sha256']: return False, 'behaviour differs on re-execution'
        if cap['kind'] in self.validators:
            ok, why = self.validators[cap['kind']](cap)
            if not ok: return False, f'receiver validation failed: {why}'
        return True, round(time.perf_counter() - t0, 4)

    def use(self, cid, x):
        """Execute an admitted capability on x, enforcing its declared preconditions."""
        c = self.admitted[cid]
        if c.get('preconditions') is not None and not self.preconditions[c['kind']](c['preconditions'], x):
            raise ValueError('precondition violated')
        return self.executors[c['kind']](c['implementation'], x)

    def admit(self, cap, validator):
        ok, info = self.check(cap, validator)
        entry = {'event': 'admit' if ok else 'reject', 'capability_id': cap.get('capability_id'), 'validator': validator, 'info': info}
        self.log.append(entry)
        if ok:
            c = json.loads(canon(cap))
            c['validation_evidence'].append({'by': f're-execution:{validator}', 'result': 'behaviour reproduced', 'seconds': info,
                                             'substrate': self.substrates.get(c['kind']),
                                             'scope': 'producer probes + receiver tests' if c['kind'] in self.validators else 'producer probes only'})
            self.admitted[c['capability_id']] = c
        return ok, info

    def stale(self):
        """Admitted capabilities whose last validation ran on a different receiver substrate than the current one."""
        return sorted(k for k, c in self.admitted.items()
                      if c['validation_evidence'][-1].get('substrate') != self.substrates.get(c['kind']))

    def revalidate(self, validator):
        """Re-run every stale contract on the current substrate; roll back (with dependents) those that fail."""
        removed = []
        for k in self.stale():
            if k not in self.admitted: continue
            c = self.admitted.pop(k); ok, info = self.check(c, validator, revalidating=True); self.admitted[k] = c
            if ok: c['validation_evidence'].append({'by': f're-execution:{validator}', 'result': 'revalidated', 'seconds': info,
                                                    'substrate': self.substrates.get(c['kind'])})
            else: removed += self.rollback(k, reason=f'revalidation failed: {info}')
        return removed

    def withdraw(self, cid, reason):
        """Producer- or receiver-initiated withdrawal: same transitive removal as rollback, logged with a reason."""
        return self.rollback(cid, reason=f'withdrawn: {reason}')

    def rollback(self, cid, reason=None):
        """Remove a capability and everything that (transitively) depends on it. Returns the removed ids."""
        gone = set(); stack = [cid]
        while stack:
            x = stack.pop()
            if x in self.admitted and x not in gone:
                gone.add(x); stack += [k for k, c in self.admitted.items() if x in c['dependencies']]
        for x in gone: del self.admitted[x]
        self.log.append({'event': 'rollback', 'capability_id': cid, 'removed': sorted(gone), 'reason': reason}); return sorted(gone)
