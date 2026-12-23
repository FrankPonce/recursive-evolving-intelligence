"""EDEN-1 P1: a persistent, headless life for an organism in an environment (environment-independent host).

    life = Life.start(store, 'canonical', env, mind)             # or Life.resume(store, 'canonical', EnvCls, MindCls)
    life.run(acts=1000, cpu=0.25)                                 # no viewer needed; checkpoints every `every` acts
The env provides observe() / act(verb, **args) / state() / from_state(s) (and optionally spectator(), owner commands);
the mind provides step(obs) -> (verb, args, by), a `journal` list it fills, context(), to_state() / from_state(s).

Every journal line carries `by`: 'agent' (REI chose it), 'taught' (a taught skill executing REI's choice), 'scripted'
(the world or the owner). Journal lines use the Observatory schema name ('rei-observe-v1') and its event kinds.
CPU budget: after each act the host sleeps so that process CPU time / wall time stays at or below `cpu` (0 < cpu <= 1).
Recovery: the journal's byte length is stored in every checkpoint; on resume the journal is cut back to it, so the
journal and the restored state agree (acts after the last checkpoint are lived again, deterministically).
"""
import json
import queue
import threading
import time
from pathlib import Path


class Life:
    def __init__(self, store, lineage, env, mind, every=50, eye=None, frame_sink=None):
        self.store, self.lineage, self.env, self.mind, self.every = store, lineage, env, mind, every
        self.eye = eye                          # optional camera: capture(timestamp) -> generic visual observation
        self.frame_sink = frame_sink            # optional: called with (frame, decision) when the mind consumed a frame
        self.frames = 0
        self.acts = 0
        self.obs = None
        self.commands = queue.Queue()           # owner commands, applied between acts (single writer: this loop)
        self.journal_path = store.path(lineage) / 'journal.jsonl'
        self.recent = []                        # last events (for viewers)
        self.lock = threading.RLock()      # viewers read under it; the loop holds it for a whole act
        self.stop = threading.Event()
        self.writer_cm = None
        self.cpu_used = 0.0
        self.seq = 0                            # viewer sequence number of journal lines (this process)

    # ---- start / resume -------------------------------------------------------------------------------------------
    @classmethod
    def start(cls, store, lineage, env, mind, every=50):
        life = cls(store, lineage, env, mind, every)
        life._take_writer()
        life.journal_path.parent.mkdir(parents=True, exist_ok=True)
        life.journal_path.write_text('', encoding='utf-8')
        life._write({'kind': 'EPISODE_STARTED', 'by': 'scripted', 'outputs': {'lineage': lineage, 'fresh': True}})
        life.checkpoint()
        return life

    @classmethod
    def resume(cls, store, lineage, env_cls, mind_cls, every=50):
        got = store.load(lineage)
        if got is None:
            raise ValueError(f'nothing to resume in {lineage}')
        tick, parts, man = got
        life = cls(store, lineage, env_cls.from_state(parts['world']), mind_cls.from_state(parts['mind']), every)
        life._take_writer()
        life.acts = parts['life']['acts']; life.obs = parts['life']['obs']
        jl = parts['life']['journal_bytes']
        if life.journal_path.exists():
            with open(life.journal_path, 'r+b') as f:
                f.truncate(jl)
        life._write({'kind': 'EPISODE_STARTED', 'by': 'scripted', 'outputs': {'lineage': lineage, 'resumed_tick': tick,
                                                                               'acts': life.acts}})
        return life

    def _take_writer(self):
        self.writer_cm = self.store.writer(self.lineage); self.writer_cm.__enter__()

    def close(self):
        if self.writer_cm is not None:
            self.writer_cm.__exit__(None, None, None); self.writer_cm = None

    # ---- journal -------------------------------------------------------------------------------------------------
    def _write(self, e):
        e.setdefault('schema', 'rei-observe-v1'); e.setdefault('acts', self.acts)
        with open(self.journal_path, 'a', encoding='utf-8', newline='\n') as f:
            f.write(json.dumps(e, default=str, separators=(',', ':')) + '\n')
        with self.lock:
            self.seq += 1
            self.recent.append({**e, 'seq': self.seq}); del self.recent[:-300]

    # ---- the loop ------------------------------------------------------------------------------------------------
    def step(self):
        fr = None
        if self.eye is not None and self.obs is not None and self.mind.wants_frame():
            fr = self.eye.capture(self.obs.get('tick'))     # event-driven: a frame only at a decision, no lock held
            if fr is not None:                              # (the world cannot advance meanwhile: only this loop steps it)
                self.obs = {**self.obs, 'vision': fr}; self.frames += 1
        with self.lock:
            self._step()
        if fr is not None and self.frame_sink is not None and (self.mind.decision or {}).get('frame_id') == fr['id']:
            self.frame_sink(fr, self.mind.decision)

    def _step(self):
        while not self.commands.empty():                     # owner commands: scripted world edits
            cmd = self.commands.get()
            try:
                out = getattr(self.env, cmd['cmd'])(**cmd.get('args', {}))
                self._write({'kind': 'OWNER_COMMAND', 'by': 'scripted', 'inputs': cmd, 'outputs': {'result': out}})
            except Exception as ex:  # noqa: BLE001
                self._write({'kind': 'OWNER_COMMAND', 'by': 'scripted', 'inputs': cmd, 'outputs': {'error': repr(ex)}})
        if self.obs is None:
            self.obs = self.env.observe()
        verb, args, by = self.mind.step(self.obs)
        for e in self.mind.journal:
            self._write(e)
        self.mind.journal.clear()
        self._write({'kind': 'ACT', 'by': by, 'tick': self.obs.get('tick'), 'verb': verb, 'args': args,
                     'activity': (self.mind.activity or {}).get('kind'), 'target': (self.mind.activity or {}).get('target'),
                     'chosen_by': (self.mind.activity or {}).get('by')})
        self.obs = self.env.act(verb, **args)
        self.acts += 1
        if isinstance(self.obs, dict):
            self.obs.pop('vision', None)
        if self.acts % self.every == 0:
            self.checkpoint()

    def run(self, acts=None, cpu=1.0):
        with self.mind.context():
            n = 0
            while not self.stop.is_set() and (acts is None or n < acts):
                c0, w0 = time.process_time(), time.perf_counter()
                self.step(); n += 1
                c = time.process_time() - c0; self.cpu_used += c
                w = time.perf_counter() - w0
                if cpu < 1.0:                                 # keep the duty cycle at or under the budget
                    time.sleep(max(0.0, c / cpu - w))
        self.checkpoint()

    # ---- persistence ---------------------------------------------------------------------------------------------
    def checkpoint(self):
        jb = self.journal_path.stat().st_size if self.journal_path.exists() else 0
        tick = self.env.state()['world']['tick'] if isinstance(self.env.state().get('world'), dict) else self.acts
        obs = {k: v for k, v in self.obs.items() if k != 'vision'} if isinstance(self.obs, dict) else self.obs
        self.store.save(self.lineage, tick, {'world': self.env.state(), 'mind': self.mind.to_state(),
                                             'life': {'acts': self.acts, 'obs': obs, 'journal_bytes': jb}},
                        meta={'acts': self.acts})

    def status(self):
        m = self.mind; a = m.activity or {}
        return {'acts': self.acts, 'tick': (self.obs or {}).get('tick'), 'activity': {k: a.get(k) for k in
                ('kind', 'target', 'phase', 'by', 'why', 'value', 'result', 'terms')}, 'stats': m.stats,
                'cpu_s': round(self.cpu_used, 1), 'frames': self.frames}
