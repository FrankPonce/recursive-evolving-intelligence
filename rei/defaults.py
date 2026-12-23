"""REI's defaults: the measured winners (owner decision, 2026-12-20), with ONE switch back to the earlier defaults.

  schedule   DECOMPOSE on every solve (DEDUCE 0.1, BIDIR 0.2, FORWARD 0.2; REI-best plan macfac-v1 0.1 /
             conceptgraph-v1 0.1 / decompose-v1 0.8): cascade arm B1 (LANG-2b Stage B: 286 vs 220 exams at equal work;
             cascade-DEV: +7 learning fits at fewer units)
  storage    rei.context.STORE_TRANSLATE = True: exact translation of REI-best-only programs before storing (STORE-1:
             +4 exams, 23 later reuses, integrity verified)
  off        LANG-2b induction (rei.deduce.INDUCE), CONST-1 and COMPOSE stay off (they lost to B1 or interfered with it)

Profiles (PRIORITY 0, one integrated REI, 2026-12-20). REI runs in one of two modes, each with the stronger measured
configuration for that mode:
  lifelong     (default) the global defaults above: DECOMPOSE + STORE-1. The single-shot mechanisms are NOT on here: their
               interference in learning trajectories is unmeasured (LANG-2b I1, CONST-1, COMPOSE-1b lost to B1 in Stage B
               trajectories), until the lifelong interference check says otherwise.
  single-shot  benchmarks and exams with learning off. On top of the global defaults, for each solve:
                 schedule  DECOMPOSE_R (deduce 0.2, bidir 0.2, forward 0.2; REI-best macfac 7/60, conceptgraph 7/60,
                           decompose 46/60)   (SM-1 Stage A': B1+M2r 137 vs B1 126 on dev592, same wrong fits)
                 induce    induce_sm.SMInducer('SM2'): I1 body induction + state-machine hypotheses, ONE inducer in
                           rei.deduce.INDUCE (I1 alone is not installed separately)
                 CONST-1   const1.installed(S, A, B, C)    } EXT-3 benchmark mode NEW+ALL: 190 vs NEW 151 on dev669
                 COMPOSE   compose1.installed(S, witness, partial) (COMPOSE-1b)
                 W2        witness_deduce.installed()      (WITNESS-2 in deduce; carried forward from the SM wind-down)
                 LANG-STR  rei.solver.LANG_STR = True       (type-directed: integer tasks run the switch-off code)
ADOPTED (P0 combined screen, 2026-12-20, archive 4e81f72, v7 10 s, experiments/EXT-3/P0_RESULT.md): the single-shot
profile is the single-shot default: 216 hidden-valid / 15 wrong fits on 742 dev tasks vs NEW+ALL 198 / 14 (dev592 181 vs
170; SM 14 vs 7; dev83 21 vs 21).
CORRECTED 2026-12-22 (experiments/EXT-3/P0_ERRATUM.md): the P0 and EXT-3 counts in this docstring include 6 smoke tasks per set
counted twice; on the 724 real tasks the profile has 207 / 12 against NEW+ALL 190 / 11. The decisions stand.
KNOWN OPEN ITEM, NOT ADOPTED: the conditional extras double state-machine solves (SM 14 -> 28 with COND+MULTIHYP, 29 with
COVER+MULTIHYP), and under a 10 s wall budget on dev83 profile+COND+MULTIHYP is best with fewer wrong fits (32 / 12 vs
30 / 14). They lose only on dev592 (COND+MULTIHYP 178 vs 181; COVER+MULTIHYP 181 with 5 wrong fits vs 2), and MULTIHYP
did not remove COVER's extra wrong fits there. They stay off by the strict rule (more solves AND no more wrong fits).
ADOPTED (COVER-4, 2026-12-21, experiments/COVER-4/RESULT.md, v8 10 s, owner decision "COVER as a specialist"): the
single-shot profile includes the specialist D_COVER4 by default (DEFAULT_SPECIALISTS): rei/sm_router.py routes a task
to COVER-4 (cost-ranked conditional trees with a stability check) only from a declared type or the visible structure of
state-machine-like tasks; every other task runs the profile unchanged. Measured: routed SM 35 / 1 / 18 vs 11 / 0 / 43
(correct / wrong / unanswered); non-routed 670 / 670 rows identical; overall 231 / 13 vs 207 / 12. Benchmark arm names:
'NEW+ALL+M2r+W2' is now the profile WITH the specialist (= the former 'NEW+ALL+M2r+W2+D(COVER4)');
'NEW+ALL+M2r+W2-preCOVER4' (extra NO_SPECIALIST) reproduces the profile before COVER-4. An explicit synthesizer-slot
extra (COND, CONDs, COVER, COVERs, CV, COVER4, D_COVERs) replaces the specialist.
Single-shot extras (OFF unless named; Rei(ss_extras=(...)) or REI_SS_EXTRAS=a,b):
  COND      induce_cond.installed(): conditional bodies (d_ifn guard splits) for body synthesis (sm0 f662293; SM dev
            B1+M2r 13 -> 23; dev592 regression not yet measured)
  COVER     cover.installed(): EUSolver-style divide-and-conquer body synthesis (sm0 6a1d111; dev592 147 -> 156 but
            wrong fits 7 -> 11; SM 13 -> 22). Replaces the same synthesizer slot as COND: COND and COVER are exclusive
  CONDs     COND with induce_cond.SELECT = 'smallest' (Occam: the smallest of up to 4 fitting guard splits; sm0 5bfe215)
  COVERs    COVER with strict acceptance (COVER-3): trees with >= 2 predicates use only literals |c| <= 10 and no residue
  COVER4    COVER with COVER-4 structural regularization (cost-ranked trees + stability), universal
  D_COVERs  SPECIALIST: COVERs only on tasks the router sends to it (rei/sm_router.py: declared type or visible structure)
  D_COVER4  SPECIALIST: COVER-4 only on routed tasks; non-routed tasks run the profile unchanged
  CV        cover.installed('combined'): COND-1 first, then COVER on the remaining time (sm0 6a1d111)
            COND, CONDs, COVER and CV all replace induce.synthesize: at most one of them (SYNTH_SLOT)
  MULTIHYP  multihyp.installed(S=True): keeps producing alternatives after the first fit within the same allowance and
            returns the simplest well-supported hypothesis (transfer-0; biased dev sample: 5 of 7 wrong fits fixed)
LIFELONG = ONE REI's loop (PREPARED on claude/one-rei-2-switch for ONE-REI-2; merged only if its frozen rule passes and
the identity check experiments/ONE-REI-2/identity.py holds): a lifelong Rei without a CTX configuration solves with the
single-shot profile through rei.onerei.Learner (bounded offer, every solve in its own exam), learns into the Learner and
consolidates with it (rei/lifelong_one.py). One variable back to the earlier lifelong default: REI_LIFELONG=ll (or
LIFELONG_ONE = False, or rei.lifelong_one = False on one Rei). CTX-configured REIs (rei.context.configure: the CTX
runners, cascade.py) keep the earlier machinery; REI_LEGACY_DEFAULTS=1 runs neither.
LIFELONG MEMORY (ONE-MEM, adopted 2026-12-23): the lifelong default's Learner also keeps every visible fit as a
dependency-complete procedural memory, recalls by output resemblance (charged inside the allowance, capped at 1 of 10 s;
an exact fit answers) and activates at most 4 memories as operators in deduce, bidir, decompose-v1 and conceptgraph-v1
(rei/onerei_memory.py). REI_ONE_MEMORY=0 (or LIFELONG_MEMORY = False) gives ONE REI exactly as before; a Learner built by
a caller keeps rei.onerei.MEMORY (off unless REI_ONE_MEMORY=1), so earlier runners reproduce. Single shot is untouched.
Mode selection: Rei(mode='single-shot' | 'lifelong'); otherwise the environment variable REI_PROFILE; otherwise
'lifelong'. With the legacy switch every mode runs the legacy defaults (no mechanisms).

Sequence limits (rei/limits.py; 2026-12-21, owner directive: integrate the expanded capability): both modes run the
seq-8192 profile (sequences of 8,192 elements, accounting v8); the legacy switch selects legacy-256 (accounting v7).
REI_LIMITS=legacy-256 | seq-8192 overrides either (also inherited by spawned workers).

Peer shares (PEER-METER, experiments/PEER-METER/RESULT.md): macfac-v1 and conceptgraph-v1 stop at their share of the allowance and the
concept graph is reused between solves, uncharged (arm B; rows carry accounting 'v8+graph0'). PEER_SHARE_DEFAULT names the
arm per mode. REI_PEER_SHARE=A | B | C overrides it; REI_PEER_SHARE=0 (or set but empty) switches it off; the legacy switch runs without it.

Relative bodies in DEDUCE (RELATIVE-1, experiments/RELATIVE-1/RESULT.md): filters and maps that compare each value with one
aggregate of the list it came from; on in both modes. 246 / 9 -> 259 / 10 on the 724, lifelong 1366 / 89 -> 1518 / 113.
REI_RELATIVE=0 switches it off.

Textbook (rei/textbook.py; experiments/TEXTBOOK-1 to -3, TEXTBOOK-DEFAULT): ordinary list functions REI was taught, at most 6 per solve,
chosen from the visible cases. TEXTBOOK_DEFAULT names the placement per mode ('' = off): tried last, 259 / 10 -> 295 / 10 on the 724 in single shot, general board unchanged (first: 302 / 13, but -4 on general; docs/build-log.md); lifelong not measured. REI_TEXTBOOK=0 switches it off in every mode;
REI_TEXTBOOK=first | last puts it on in both; any other value belongs to the experiments' own harness, and the default is then off.
Build 2 (docs/build-log.md): volumes 1-4, the probe pass, second pieces and more kinds of data (rei/types1.py, REI_TYPES=0): 295 / 10 -> 300 / 10 on
the 724, general 11 / 46 -> 44 / 63. Off one by one: REI_TEXTBOOK_VOLUMES=1, REI_TEXTBOOK_PROBE=0, REI_TEXTBOOK_ADDED=0, REI_TEXTBOOK_SECOND=0.

Lessons (COMPONENT-2, experiments/COMPONENT-2/RESULT.md): a taught step (rei.lessons.learn_step) first searches programs that
call every piece kept at its own sub-steps (SEEDED+H+PIECES); 30 -> 40 of 95 concepts. REI_LESSON_PIECES=0 switches it off
(SEEDED+H); the legacy switch runs without it.

Legacy switch: set the environment variable REI_LEGACY_DEFAULTS=1 before rei.solver is imported (it is inherited by
spawned worker processes), or call apply(legacy=True) in-process. Legacy = the defaults before 2026-12-20:
DEDUCE 0.2, BIDIR 0.3, FORWARD 0.2, BESTD macfac-v1 0.25 / conceptgraph-v1 0.15 / decompose-v1 0.60,
STORE_TRANSLATE False, limits legacy-256. Every earlier experiment is reproduced with the legacy switch on.
"""
import os

LEGACY_SCHEDULE = (0.2, 0.3, 0.2, (('macfac-v1', 0.25), ('conceptgraph-v1', 0.15), ('decompose-v1', 0.60)))
NEW_SCHEDULE = (0.1, 0.2, 0.2, (('macfac-v1', 0.1), ('conceptgraph-v1', 0.1), ('decompose-v1', 0.8)))
LEGACY = os.environ.get('REI_LEGACY_DEFAULTS', '') == '1'
DECOMPOSE_R_SCHEDULE = (0.2, 0.2, 0.2, (('macfac-v1', 7 / 60), ('conceptgraph-v1', 7 / 60), ('decompose-v1', 46 / 60)))
MODES = ('lifelong', 'single-shot')
# ONE-REI-2 switch (see the docstring): 'one' = ONE REI's loop as the lifelong default, 'll' = the earlier lifelong default
_LIFELONG_ENV = os.environ.get('REI_LIFELONG', 'one')
if _LIFELONG_ENV not in ('one', 'll'):
    raise ValueError(f"REI_LIFELONG must be 'one' or 'll', not {_LIFELONG_ENV!r}")
LIFELONG_ONE = _LIFELONG_ENV == 'one'
# ONE+MEMORY in the lifelong default (experiments/ONE-MEM: rerun GOES FORWARD, net +173 against ONE on S0-S3, p 0.000122;
# adopted by the owner 2026-12-23 without the planned stage 2; eval controls got worse, -13). REI_ONE_MEMORY=0: ONE exactly.
LIFELONG_MEMORY = os.environ.get('REI_ONE_MEMORY', '1') != '0'
ENV_MODE = os.environ.get('REI_PROFILE', '')
SS_EXTRAS_ALL = ('COND', 'CONDs', 'COVER', 'COVERs', 'CV', 'COVER4', 'D_COVERs', 'D_COVER4', 'MULTIHYP', 'NO_SPECIALIST',
                 'MH2', 'MH2V', 'NO_MH2V', 'NO_TEACH', 'NC2', 'NO_NC2', 'NO_LIB_BOUND', 'NC2_OLDSEED', 'META1', 'META1V2', 'NO_META1', 'BANKT',
                 'POOLSIGN')
# LIB-BOUND in the LIFELONG default (owner decision 2026-12-21: "+30 is a lot, enough to make up for the extra bad one";
# experiments/LIB-1/RESULT-CONFIRM.md: lifelong exams 379 -> 409, learning hidden-valid 861 -> 915, wrong fits 86 -> 65,
# replicate identical, single shot identical; the one failed condition was ZYXW 51 -> 49). The version that ships:
# 1 = the confirmed mechanism (d4ab15d), 2 = single phase when the bound cut nothing (experiments/LIB-1/CONFIRM-V2.md;
# ships instead of 1 only if its frozen rule passes). Lifelong only (LIB-BOUND acts on the CTX path); never under the legacy
# switch. Off: REI_LIB_BOUND=0, the extra 'NO_LIB_BOUND' (bench arm LIFELONG-noLB), rei.lib_bound = False. Version:
# REI_LIB_BOUND=v1 | v2 overrides LIFELONG_LIB_BOUND. An explicit rei.context.LIB_BOUND (e.g. cascade --lib-bound) wins.
LIFELONG_LIB_BOUND = 1
# Specialists in the single-shot DEFAULT profile (COVER-4 RESULT, 2026-12-21): the state-machine / conditional specialist
# routed by rei/sm_router.py. An explicit synthesizer-slot extra replaces it (exclusive); 'NO_SPECIALIST' reproduces the
# profile before COVER-4 exactly; REI_LEGACY_DEFAULTS=1 runs no single-shot mechanism at all.
DEFAULT_SPECIALISTS = ('D_COVER4',)
# Multi-hypothesis selection in the single-shot DEFAULT profile (P1 CANDIDATES RESULT2, 2026-12-21; pending the confirmation
# experiments/CANDIDATES-P1/verda_confirm.sh with D_COVER4): MH2V = MULTIHYP version mh2 (source-reserved candidates,
# behavioural grouping before the cap) with the P3 verifier reranking (rerank only, never abstains). 'NO_MH2V' reproduces
# the profile without it; an explicitly requested MULTIHYP / MH2 / MH2V replaces it; REI_LEGACY_DEFAULTS=1 runs none.
DEFAULT_SELECTION = ('MH2V',)
# NEURO-C2 in the single-shot DEFAULT profile (experiments/NEURO-C2/RESULT4.md, PREREG4, 2026-12-21): the CrossBeam-style
# learned operand-selection specialist with scorer v2 (rei/neuro_c2_model.json), placement 'unused': it runs only on the
# allowance a failing ordinary solve leaves, so solved tasks are unchanged. Work 10 s 241/9 -> 243/9, wall dev83 median of
# 3 not lower. (The earlier single-run confirmation, RESULT-CONFIRM.md, is history.) 'NO_NC2' reproduces the profile
# without it (bench arm -preNC2); REI_LEGACY_DEFAULTS=1 runs no single-shot mechanism.
DEFAULT_NC2 = ('NC2',)
# META-1 v2 in the single-shot DEFAULT (experiments/META-1/PREREG3.md, pending its confirmation): MH2 is skipped only where
# P(replace) < 0.05, and a per-Rei work bank (rei/meta1.bank_installed) reinvests part of the work a skipped MH2 left in
# later solves that are still searching. 'NO_META1' reproduces the profile without it; REI_LEGACY_DEFAULTS=1 runs none.
DEFAULT_META1 = ('META1V2',)
# PEER-METER arm B in both DEFAULT profiles (experiments/PEER-METER/RESULT.md). Single shot: the frozen rule (243/9 -> 246/9).
# Lifelong: the frozen rule FAILED (1330/77 -> 1366/89, +12 wrong fits, 3 allowed); B is on there by a decision made after the
# result (owner-delegated, 2026-12-22; docs/methodology.md: score = extra right - 2 x extra wrong = +12). Per mode: '' = off.
PEER_SHARE_DEFAULT = {'single-shot': 'B', 'lifelong': 'B'}
MH_FAMILY = ('MULTIHYP', 'MH2', 'MH2V')
SYNTH_SLOT = ('COND', 'CONDs', 'COVER', 'COVERs', 'CV', 'COVER4', 'D_COVERs', 'D_COVER4')     # extras replacing induce.synthesize: at most one
SS_EXTRAS = tuple(x for x in os.environ.get('REI_SS_EXTRAS', '').split(',') if x)
_ACTIVE = [False]


def without_conceptgraph(schedule):
    """PEER-METER arm C (REI_PEER_SHARE=C): the schedule without conceptgraph-v1. Its share of the whole allowance goes to deduce
    and bidir in proportion to their present shares; every other peer keeps its own share of the allowance."""
    d, b, f, plan = schedule; rest = 1 - d - b; freed = rest * dict(plan).get('conceptgraph-v1', 0.0)
    return (d + freed * d / (d + b), b + freed * b / (d + b), f,
            tuple((p, s * rest / (rest - freed)) for p, s in plan if p != 'conceptgraph-v1'))


def _scheduled(schedule):
    from exnihilo import reasoning
    return without_conceptgraph(schedule) if reasoning.PEER_SHARE[0] == 'C' else schedule


def apply(legacy=None):
    """Install the defaults (legacy=None: from the environment switch). Returns the active profile name."""
    from rei import context, solver
    global LEGACY
    if legacy is None:
        legacy = LEGACY
    LEGACY = bool(legacy)
    d, b, f, plan = LEGACY_SCHEDULE if legacy else _scheduled(NEW_SCHEDULE)
    solver.DEDUCE, solver.BIDIR, solver.FORWARD = d, b, f
    solver.BESTD = plan
    solver.REIBEST['BESTD'] = (plan, False)
    context.STORE_TRANSLATE = not legacy
    from rei import deduce
    deduce.RELATIVE = deduce.relative_default(legacy)      # RELATIVE-1: on by default, off under the legacy switch or REI_RELATIVE=0
    from rei import limits                # sequence limits: seq-8192 (accounting v8) by default, legacy-256 under the switch
    limits.apply_default(legacy)
    return 'legacy' if legacy else 'default-2026-12-20'


def mode_of(rei=None):
    """The profile a solve runs under: 'legacy', 'lifelong' or 'single-shot'."""
    if LEGACY:
        return 'legacy'
    m = getattr(rei, 'mode', None) or ENV_MODE or 'lifelong'
    if m not in MODES:
        raise ValueError(f'unknown REI mode {m!r} (expected one of {MODES})')
    return m


def lifelong_memory():
    """True when the lifelong default's Learner keeps and uses procedural memories (rei/onerei_memory.py)"""
    return LIFELONG_MEMORY and not LEGACY


def lifelong_one(rei):
    """True when this REI's lifelong solves run ONE REI's loop (rei/lifelong_one.py): the switch is on, not legacy, the
    mode is lifelong, the REI was built with every constructor argument at its default (research configurations and
    checkpoints from before the switch keep the earlier path), no CTX configuration, no Learner of a caller driving it
    (rei/onerei.py sets _onerei_driven), and not turned off on this Rei (rei.lifelong_one = False)."""
    return (LIFELONG_ONE and not LEGACY and getattr(rei, '_default_config', False) and getattr(rei, 'ctx', None) is None
            and not getattr(rei, '_onerei_driven', False) and getattr(rei, 'lifelong_one', True) is not False
            and mode_of(rei) == 'lifelong')


def solve_ctx(rei, task=None):
    """Context for one Rei.solve: enters the single-shot profile's mechanisms (re-entrant: a nested solve, e.g.
    LANG-STR's per-task context calling solve again, runs inside the same activation). lifelong / legacy: nothing.
    `task` is used ONLY by the specialist dispatch extras (D_COVERs, D_COVER4), which route on its visible cases or an
    explicit declared type (rei/sm_router.py); every other path ignores it."""
    import contextlib
    m = mode_of(rei)
    if m == 'lifelong' and not _ACTIVE[0]:
        v = lib_bound_version(rei)
        if v:
            return _LifelongLB(v)
    if m != 'single-shot' or _ACTIVE[0]:
        return contextlib.nullcontext(m)
    extras = tuple(getattr(rei, 'ss_extras', None) or SS_EXTRAS)
    bad = [x for x in extras if x not in SS_EXTRAS_ALL]
    if not bad:
        extras = profile_extras(extras)
    if bad:
        raise ValueError(f'unknown single-shot extras {bad} (known: {SS_EXTRAS_ALL})')
    if sum(x in extras for x in SYNTH_SLOT) > 1:
        raise ValueError(f'{[x for x in extras if x in SYNTH_SLOT]} all replace induce.synthesize: choose one')
    return _single_shot(extras, task, getattr(rei, 'task_type', None))


def peer_share(rei=None):
    """The PEER-METER arm a solve of this REI runs under: an arm set on the engine (reasoning.PEER_SHARE) or in REI_PEER_SHARE
    first, then PEER_SHARE_DEFAULT of its mode; '' = off (always under the legacy switch unless set explicitly)."""
    from exnihilo import reasoning
    if reasoning.PEER_SHARE[0] or 'REI_PEER_SHARE' in os.environ:
        return reasoning.PEER_SHARE[0]
    return PEER_SHARE_DEFAULT.get(mode_of(rei), '')


class peer_ctx:
    """reasoning.PEER_SHARE for one Rei.solve (re-entrant: a nested solve keeps the outer arm); restored afterwards."""

    def __init__(self, rei):
        self.arm, self.saved = peer_share(rei), None

    def __enter__(self):
        from exnihilo import reasoning
        self.saved = reasoning.PEER_SHARE[0]; reasoning.PEER_SHARE[0] = self.arm
        return self.arm

    def __exit__(self, *a):
        from exnihilo import reasoning
        reasoning.PEER_SHARE[0] = self.saved
        return False


def lib_bound_version(rei):
    """The LIB-BOUND version the lifelong default uses for this REI (0 = off)."""
    if LEGACY or getattr(rei, 'lib_bound', None) is False:
        return 0
    env = os.environ.get('REI_LIB_BOUND', '').strip().lower()
    if env == '0':
        return 0
    if 'NO_LIB_BOUND' in tuple(getattr(rei, 'ss_extras', None) or SS_EXTRAS):
        return 0
    if env in ('v1', 'v2'):
        return int(env[1])
    return LIFELONG_LIB_BOUND


class _LifelongLB:
    """rei.context.LIB_BOUND = libbound.Config(version=v) for one lifelong solve (unless one is already set explicitly,
    e.g. by cascade's --lib-bound); restored afterwards. __enter__ returns the mode name, as solve_ctx's contexts do."""

    def __init__(self, version):
        self.version, self.saved = version, None

    def __enter__(self):
        from rei import context as CX, libbound as LB
        self.saved = CX.LIB_BOUND
        if CX.LIB_BOUND is None:
            CX.LIB_BOUND = LB.Config(version=self.version)
        return 'lifelong'

    def __exit__(self, *a):
        from rei import context as CX
        CX.LIB_BOUND = self.saved
        return False


def profile_extras(extras):
    """The single-shot profile's effective extras: the requested ones plus DEFAULT_SPECIALISTS, unless a synthesizer-slot
    extra was requested explicitly (it replaces the specialist) or 'NO_SPECIALIST' was given (the pre-COVER-4 profile)."""
    extras = tuple(x for x in extras if x not in ('NO_TEACH', 'NO_LIB_BOUND'))   # not profile mechanisms (teach_ctx, lib_bound_ctx)
    no_mh = 'NO_MH2V' in extras
    no_nc2 = 'NO_NC2' in extras
    no_meta = 'NO_META1' in extras
    extras = tuple(x for x in extras if x not in ('NO_MH2V', 'NO_NC2', 'NO_META1'))
    if 'NO_SPECIALIST' in extras:
        extras = tuple(x for x in extras if x != 'NO_SPECIALIST')
    elif not any(x in SYNTH_SLOT for x in extras):
        extras = extras + DEFAULT_SPECIALISTS
    if not no_mh and not any(x in MH_FAMILY for x in extras):     # the default selection, unless replaced or removed
        extras = extras + DEFAULT_SELECTION
    if not no_nc2 and 'NC2' not in extras:                         # the default operand-selection specialist
        extras = extras + DEFAULT_NC2
    if not no_meta and 'MH2V' in extras and not any(x in extras for x in ('META1', 'META1V2')):   # computation selection (MH2V only)
        extras = extras + DEFAULT_META1
    return extras


class _Profile:
    """ExitStack wrapper whose __enter__ returns the mode name (so `with solve_ctx(rei) as mode` works in every mode)."""
    def __init__(self, st):
        self.st = st

    def __enter__(self):
        self.st.__enter__(); return 'single-shot'

    def __exit__(self, *a):
        return self.st.__exit__(*a)


def _meta1_model(v2=False):
    from rei import meta1
    return str(meta1.MODEL_V2_PATH if v2 else meta1.MODEL_PATH)


def _single_shot(extras=(), task=None, declared=None):
    import contextlib
    from rei import compose1, const1, deduce, induce_sm, solver, witness_deduce
    st = contextlib.ExitStack()
    d, b, f, plan = _scheduled(DECOMPOSE_R_SCHEDULE)
    for attr, val in (('DEDUCE', d), ('BIDIR', b), ('FORWARD', f), ('BESTD', plan),
                      ('REIBEST', {**solver.REIBEST, 'BESTD': (plan, False)}), ('LANG_STR', True)):
        old = getattr(solver, attr); setattr(solver, attr, val); st.callback(setattr, solver, attr, old)
    old = deduce.INDUCE; deduce.INDUCE = induce_sm.SMInducer('SM2'); st.callback(setattr, deduce, 'INDUCE', old)
    if 'POOLSIGN' in extras:                    # element pools sampled on negative values too (experiments/POOL-SIGN; OFF)
        from rei import poolsign
        st.enter_context(poolsign.installed())
    st.enter_context(const1.installed(S=True, A=True, B=True, C=True))
    st.enter_context(compose1.installed(S=True, witness=True, partial=True))
    st.enter_context(witness_deduce.installed())
    if 'COND' in extras:
        from rei import induce_cond
        st.enter_context(induce_cond.installed())
    if 'CONDs' in extras:                       # COND with Occam split selection (smallest of up to 4 fitting splits)
        from rei import induce_cond
        st.enter_context(induce_cond.installed())
        old_sel = induce_cond.SELECT; induce_cond.SELECT = 'smallest'; st.callback(setattr, induce_cond, 'SELECT', old_sel)
    if 'COVER' in extras:
        from rei import cover
        st.enter_context(cover.installed())
    if 'COVERs' in extras:                      # COVER with COVER-3 strict acceptance (cover.STRICT; experiments/COVER-3)
        from rei import cover
        st.enter_context(cover.installed())
        old_strict = cover.STRICT; cover.STRICT = True; st.callback(setattr, cover, 'STRICT', old_strict)
    if 'COVER4' in extras:                      # COVER-4 structural regularization, universal (reference arm)
        from rei import cover
        st.enter_context(cover.installed())
        old_rank = cover.RANK; cover.RANK = True; st.callback(setattr, cover, 'RANK', old_rank)
    if 'D_COVERs' in extras or 'D_COVER4' in extras:     # SPECIALIST dispatch: COVER only on routed tasks
        from rei import sm_router, cover
        d = sm_router.route(task if isinstance(task, dict) else {}, declared)
        if d['route']:
            st.enter_context(cover.installed())
            if 'D_COVERs' in extras:
                old_strict = cover.STRICT; cover.STRICT = True; st.callback(setattr, cover, 'STRICT', old_strict)
            else:
                old_rank = cover.RANK; cover.RANK = True; st.callback(setattr, cover, 'RANK', old_rank)
    if 'CV' in extras:                          # COND-1 then COVER on the remaining time (cover.combined)
        from rei import cover
        st.enter_context(cover.installed('combined'))
    if sum(x in extras for x in MH_FAMILY) > 1:
        raise ValueError('MULTIHYP, MH2 and MH2V are alternative versions of one mechanism: choose one')
    if 'MULTIHYP' in extras:                    # last: its Rei._solve patch wraps every stage above (incumbent = first fit)
        from rei import multihyp
        st.enter_context(multihyp.installed(S=True))
    if 'MH2' in extras or 'MH2V' in extras:     # last as well. On routed tasks the incumbent comes from the D_COVER4
        from rei import multihyp                # specialist; MH2's conditional source swaps induce.synthesize only for
        st.enter_context(multihyp.installed(    # its own runs and restores it (every installer saves and restores)
            S=True, version='mh2', selector='verifier' if 'MH2V' in extras else 'occam',
            policy=_meta1_model('META1V2' in extras) if ('META1' in extras or 'META1V2' in extras) else None))   # META1: MH2 only when the learned policy says so
    if 'NC2' in extras:                         # NEURO-C2: outermost, placement 'unused': REI's ordinary solve (every mechanism
        from rei import neuro_c2                # above, MH2V included) runs on the FULL allowance; the learned operand-selection
        st.enter_context(neuro_c2.installed(    # specialist only uses what a failing solve leaves. Seed: per task (NC2_OLDSEED:
            S=True, placement='unused', seed='count' if 'NC2_OLDSEED' in extras else 'task'))   # the old counter, confirmation only
    if 'META1V2' in extras:                     # META-1 v2: the per-Rei work bank, outermost (it extends the allowance of a solve,
        from rei import meta1                   # NC2's leftover included; withdraws only work spent beyond the base allowance)
        st.enter_context(meta1.bank_installed(target='BANKT' in extras))   # BANKT: EFFORT-1's targeted bonus
    _ACTIVE[0] = True; st.callback(_ACTIVE.__setitem__, 0, False)
    return _Profile(st)


# ---- P4 TEACH (experiments/TEACH/RESULT.md, 2026-12-21): taught knowledge, ON by default in both profiles ----------
# The frozen rule (experiments/TEACH/PREREG.md section 4) was met in single-shot (235/9 -> 241/9 at work 10 s on
# dev592 + dev83 + SM55) and lifelong (130/8 -> 134/8 over the 8 dev592 streams). The shipped store
# (rei/knowledge/teach_store_v1.json, sha-checked against rei/knowledge/MANIFEST.json) is offered through
# rei.teach.activation: a taught entry reaches a solve only if it passes the visible-case gate (cap 4, score >= 1).
# Off: REI_LEGACY_DEFAULTS=1 (never loaded), REI_TEACH=0, Rei(taught=False), or the extra 'NO_TEACH' (any mode;
# bench arms NEW+ALL+M2r+W2-noTEACH and LIFELONG-noTEACH). Not with CTX on, a disabled library, inline abstractions,
# or a retention / activation policy other than 'all' (the measured path is the named-library select path).
TEACH_MODES = ('single-shot', 'lifelong')


def teach_enabled(rei):
    if LEGACY or os.environ.get('REI_TEACH', '') == '0' or getattr(rei, 'taught', None) is False:
        return False
    if 'NO_TEACH' in tuple(getattr(rei, 'ss_extras', None) or SS_EXTRAS):
        return False
    if not getattr(rei, 'use_library', True) or getattr(rei, 'abstraction', 'named') != 'named' or getattr(rei, 'ctx', None) is not None:
        return False
    if getattr(rei, 'retention', 'all') != 'all' or getattr(rei, 'activation', 'all') != 'all':
        return False                     # admission / activation policies replace the select path TEACH was measured on
    return mode_of(rei) in TEACH_MODES


# ---- the textbook (rei/textbook.py) ------------------------------------------------------------------------------------
TEXTBOOK_VOLUMES = '1-4'                # the volumes the picker looks at (rei/knowledge/README.md); more only after a scoreboard run
TEXTBOOK_PROBE = True                   # the probe pass over all functions (rei/textbook.py shortlist); False: the first 50 of a volume
TEXTBOOK_ADDED = 2                      # probe pass: places beside the usual 6 for functions only the probe finds; 0: it replaces the usual ones
TEXTBOOK_SECOND = 2                     # the last places of the offer, for functions that fit after another one; 0: none
TEXTBOOK_DEFAULT = {'single-shot': 'last', 'lifelong': ''}


def textbook_place(rei):
    """'first', 'last' or '' (off) for this REI's solves. 'lifelong': the solves of ONE REI's loop, whether the lifelong default or a
    caller's Learner drives it. Taught knowledge, so never with Rei(taught=False); not on the research paths TEACH leaves alone."""
    if LEGACY or getattr(rei, 'taught', None) is False or mode_of(rei) != 'single-shot': return ''
    if not getattr(rei, 'use_library', True) or getattr(rei, 'abstraction', 'named') != 'named' or getattr(rei, 'ctx', None) is not None: return ''
    if getattr(rei, 'retention', 'all') != 'all' or getattr(rei, 'activation', 'all') != 'all': return ''
    env = os.environ.get('REI_TEXTBOOK', '')
    if env: return env if env in ('first', 'last') else ''
    return TEXTBOOK_DEFAULT['lifelong' if getattr(rei, '_one_inside', False) or getattr(rei, '_onerei_driven', False) else 'single-shot']


def textbook_ctx(rei, task, seconds):
    """Context for one Rei.solve, the outermost one; a solve inside a solve gets nothing of its own."""
    from rei import scheduler, textbook
    return textbook.Off() if scheduler.ORIGINAL[0] is not None else textbook.activation(rei, task, textbook_place(rei), seconds)


def teach_ctx(rei, task):
    """Context for one Rei.solve, entered OUTSIDE solve_ctx (as measured): the default TEACH activation, or nothing."""
    import contextlib
    if not teach_enabled(rei):
        return contextlib.nullcontext()
    from rei import teach
    return teach.activation(rei, task, teach.default_store())
