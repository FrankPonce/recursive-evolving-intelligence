"""ARENA-1 adapter for CrossBeam and LambdaBeam. Runs in THEIR environment (Python 3.8), never on the owner's laptop, and
imports no REI code. Their source is used unmodified: this file calls their own model set-up and `synthesis.synthesize`
with the settings of their published evaluation scripts:
  crossbeam   iclr2022/bustle_experiments.sh  (UniqueRandomizer sampling, beam 10, max_search_weight 20, max_num_inputs 3)
  lambdabeam  run_lambdabeam.sh + eval_config.py  (UniqueRandomizer sampling, beam 10, restarts every 6 s or 30 s)
CrossBeam programs are run on new inputs by walking the solution's expression tree with CrossBeam's own operations.
LambdaBeam programs go through its own `simplify` and `run_program`, as its evaluate_held_out.py does.
"""
import argparse
import os
import sys
import timeit
import types


class Beam(object):
    def __init__(self, a):
        # Python 3.8's own pickle module is what the pickle5 backport provides; their files import it by that name.
        try:
            import pickle5  # noqa: F401
        except ImportError:
            import pickle
            sys.modules['pickle5'] = pickle
        sys.path.insert(0, a.repo); os.chdir(a.repo)
        import torch
        torch.set_num_threads(a.threads)
        self.torch, self.a, self.last = torch, a, None
        self.device = 'cuda:0' if a.device == 'cuda' else 'cpu'
        if a.device == 'cuda':
            assert torch.cuda.is_available(), 'no usable GPU'
        getattr(self, '_load_' + a.system)()
        self.model = self.model.to(self.device)
        self.warm()

    def _load_crossbeam(self):
        from absl import flags
        from crossbeam.experiment import run_crossbeam as rc
        from crossbeam.algorithm import synthesis
        from crossbeam.dsl import task, value
        flags.FLAGS(['arena', '--seed=%d' % self.a.seed, '--domain=bustle', '--model_type=char', '--max_num_inputs=3',
                     '--max_search_weight=20', '--beam_size=10', '--num_proc=1', '--do_test=True', '--use_ur=True',
                     '--io_encoder=bustle_sig', '--value_encoder=bustle_sig', '--encode_weight=True'])
        F = flags.FLAGS
        rc.set_global_seed(F.seed)                                   # same order as their main()
        self.domain = rc.domains.get_domain(F.domain)
        self.model = rc.init_model(F, self.domain, F.model_type)
        self.model.load_state_dict(self.torch.load(self.a.checkpoint, map_location='cpu'))
        self.seed_fn, self.synthesis, self.Task, self.value = rc.set_global_seed, synthesis, task.Task, value
        self.kw = dict(max_weight=F.max_search_weight, k=F.beam_size, is_training=False, is_stochastic=False,
                       random_beam=False, use_ur=True, masking=F.type_masking, static_weight=F.static_weight)

    def _load_lambdabeam(self):
        import importlib.util
        from absl import flags
        from lambdabeam.common import configs_all
        from lambdabeam.experiment import run_lambdabeam as rl
        from lambdabeam.algorithm import synthesis
        from lambdabeam.dsl import task, deepcoder_utils
        flags.FLAGS(['arena'])
        spec = importlib.util.spec_from_file_location('eval_config', os.path.join(self.a.repo, 'eval_config.py'))
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        c = configs_all.get_config(); c.update(m.get_config()); c.seed = self.a.seed
        rl.set_global_seed(c.seed)
        self.domain = rl.domains.get_domain(c.domain)
        self.model = rl.init_model(c, self.domain, c.model_type)
        self.model.load_state_dict(self.torch.load(self.a.checkpoint, map_location='cpu')['model'])
        self.seed_fn, self.synthesis, self.Task, self.utils = rl.set_global_seed, synthesis, task.Task, deepcoder_utils
        self.kw = dict(max_weight=c.max_search_weight, k=c.beam_size, is_training=False, is_stochastic=False,
                       random_beam=False, use_ur=True, masking=c.type_masking, static_weight=c.static_weight,
                       temperature=c.temperature, restarts_timeout=self.a.restarts)

    def warm(self):
        """one short unscored solve so that GPU start-up is outside the clock, then the seed is set again"""
        if self.a.system == 'crossbeam':
            self.solve([['ab c'], ['d ef']], ['zq1', 'zq2'], 1.0)
        else:
            self.solve([[[3, 1, 2]], [[5, 4]]], [[77, 1, 5], [91]], 1.0)
        self.seed_fn(self.a.seed); self.last = None

    def hello(self):
        t = self.torch
        return {'system': self.a.system, 'seed': self.a.seed, 'device': self.device, 'threads': t.get_num_threads(),
                'gpu': t.cuda.get_device_name(0) if self.a.device == 'cuda' else None, 'torch': t.__version__,
                'cuda': t.version.cuda, 'gpu_kernels': t.cuda.get_arch_list() if self.a.device == 'cuda' else None,
                'python': sys.version.split()[0], 'settings': {k: v for k, v in self.kw.items()},
                'pickle5': 'stdlib pickle' if sys.modules['pickle5'].__name__ == 'pickle' else 'package',
                'ops': ['reset', 'solve', 'apply', 'resources']}

    def reset(self):
        self.last = None                                             # no state between tasks except the random stream,
        return {'ok': True}                                          # exactly as in their own evaluation loop

    def solve(self, inputs, outputs, limit, max_values=None):
        self.last = None; n = len(inputs[0])
        names = ['var_%d' % i for i in range(n)] if self.a.system == 'crossbeam' else ['x%d' % (i + 1) for i in range(n)]
        task = self.Task({k: [row[i] for row in inputs] for i, k in enumerate(names)}, list(outputs), solution=None)
        t0 = timeit.default_timer()
        with self.torch.no_grad():
            out, _, stats = self.synthesis.synthesize(task, self.domain, self.model, device=self.device, timeout=limit,
                                                      max_values_explored=max_values, **self.kw)
        s = timeit.default_timer() - t0
        r = {'found': out is not None, 'solve_s': round(s, 4),
             'info': {'candidates': stats.get('total_num_values_explored', stats['num_values_explored'])}}
        if out is not None:
            r['program'] = out.expression(); self.last = (out, names)
        return r

    def apply(self, inputs):
        out, names = self.last; res = []
        for row in inputs:
            env = dict(zip(names, row))
            try:
                if self.a.system == 'crossbeam':
                    v = self._walk(out, env)
                else:
                    prog = self.utils.simplify(out.expression())
                    v = self.utils.run_program(prog, {k: [x] for k, x in env.items()})[0]
                res.append({'v': v})
            except Exception as e:  # noqa: BLE001
                res.append({'e': type(e).__name__})
        return {'outputs': res}

    def _walk(self, v, env):
        if isinstance(v, self.value.InputValue): return env[v.name]
        if isinstance(v, self.value.ConstantValue): return v.constant
        return v.operation.apply_single([self._walk(x, env) for x in v.arg_values])

    def resources(self):
        if self.a.device != 'cuda': return {}
        return {'gpu_peak_mb': round(self.torch.cuda.max_memory_allocated() / 2.0 ** 20, 1)}


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--system', choices=['crossbeam', 'lambdabeam'], required=True)
    ap.add_argument('--repo', required=True); ap.add_argument('--checkpoint', required=True)
    ap.add_argument('--seed', type=int, default=1); ap.add_argument('--device', choices=['cuda', 'cpu'], default='cuda')
    ap.add_argument('--threads', type=int, default=1)
    ap.add_argument('--restarts', type=float, default=None, help='lambdabeam: 6 (hand-written tasks) or 30 (generated)')
    a = ap.parse_args()
    a.repo = os.path.abspath(a.repo); a.checkpoint = os.path.abspath(a.checkpoint)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import wire
    wire.serve(Beam(a))
