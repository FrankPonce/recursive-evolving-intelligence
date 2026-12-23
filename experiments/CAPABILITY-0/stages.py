"""Stage-aware operator environments for diagnostic probes (CAPABILITY-0; Astra, 2026-12-20).

Each environment is entered through the SAME context managers the solver stage uses, so a probe sees exactly the
operator tables that stage sees. Never use the union for anything but an explicitly labelled expressibility diagnostic:
no single solver stage runs with it.

Stages and where the code enters them (rei/ and engine/exnihilo/, read 2026-12-20):
  language        rei.solver.language(): process-wide (the runner enters it once); positional ops + REI extras
  deduce          language() + rei.solver.ab_ctx()                 rei/solver.py Rei._solve ('with ab_ctx()')
  bidir           language() + ab_ctx()                            rei/solver.py Rei._solve (same block)
  store           language() + ab_ctx()                            rei/context.py store (validation before storing)
  recall          language() + ab_ctx()                            rei/context.py recall / run
  consolidate     language() + ab_ctx()                            rei/solver.py candidate_counts (type filter)
  reibest:<peer>  language() + exnihilo.reasoning._context(peer, g)   reasoning.run / executor / fits (per peer)
Activated memories (rei/context.py activated) add one operator per memory to whatever environment is current; their
bodies run through context.run in that environment.

    with stage_env('deduce'):            ...
    with stage_env('reibest:decompose-v1', g=rei.g):   ...
    with stage_env('union', g=rei.g):    ...   # LABELLED DIAGNOSTIC ONLY
"""
import contextlib

AB_STAGES = ('deduce', 'bidir', 'store', 'recall', 'consolidate')


def reibest_peers():
    from rei import solver
    peers = []
    for plan, _fix in solver.REIBEST.values():
        for peer, _share in plan:
            if peer not in peers:
                peers.append(peer)
    return peers


def stage_names():
    return ['language'] + list(AB_STAGES) + [f'reibest:{p}' for p in reibest_peers()]


@contextlib.contextmanager
def stage_env(name, g=None):
    from rei.solver import ab_ctx, language
    st = contextlib.ExitStack()
    with st:
        st.enter_context(language())
        if name == 'language':
            pass
        elif name in AB_STAGES:
            st.enter_context(ab_ctx())
        elif name.startswith('reibest:'):
            from exnihilo import reasoning
            if g is None:
                raise ValueError('reibest stages need the organism g (rei.g)')
            st.enter_context(reasoning._context(name.split(':', 1)[1], g))
        elif name == 'union':                                 # LABELLED DIAGNOSTIC ONLY
            from exnihilo import cosmos, folds, numeric, typed
            st.enter_context(ab_ctx())
            if 'e_scan0' not in cosmos.HIGHER:
                st.enter_context(folds.installed())
            if 'd_div' not in cosmos.OPS:
                st.enter_context(numeric.installed())
            if 'e_map' not in cosmos.HIGHER:
                st.enter_context(typed.installed())
        else:
            raise ValueError(f'unknown stage {name}')
        yield
