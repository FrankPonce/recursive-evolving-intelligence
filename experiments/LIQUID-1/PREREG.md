# LIQUID-1 P0 + P1: temporal perception and object permanence with closed-form liquid networks

Preregistration, frozen 2026-12-22, before any training or evaluation result. Directive: Astra's LIQUID-1, relayed by
the main session.

This is a focused experiment. The CfC module complements REI's symbolic engine and replaces nothing unless this rule
says so. Development material only: generated worlds, and EDEN-1's planet driven by REI herself.

## Question
Can a compact closed-form continuous-time network (CfC; Hasani et al., Nature Machine Intelligence 2022) predict where
an object REI has seen is, when she cannot see it? Specifically: after occlusion, while it moves, under irregular
observation intervals and over long absences with accumulated self-motion error. And does it do this better than:
- EDEN-1's geometric object permanence (rei/inhabit.py);
- a constant-velocity model;
- parameter-matched GRU and LSTM networks?

## Inputs (P0; environment-independent; EDEN-1's structured observations, no RGB)
Per object, per frame (rei/liquid/features.py; 16 features):
- visibility and relative position when seen;
- elapsed ticks since the previous frame;
- ticks since the object was last seen;
- proprioceptive speed;
- REI's previous action (move / turn / push / other, plus turn steps);
- REI's own scene-motion estimate: a rigid 2D fit over other objects seen in both frames, with the object itself
  excluded, as rei/inhabit.py computes it.

CfC additionally receives the elapsed time as its timespan. No simulator state is an input. The kinematic world's
"moving" label is used only to define the evaluation subset.

## Material (experiments/LIQUID-1/gen_data.py; disjoint seeds, so test layouts are unfamiliar)
Two sources, both in EDEN-1's egocentric percept schema:

| source | what it is | train | validation | test |
|---|---|---|---|---|
| kinematic world (rei/liquid/streams.py) | static and moving objects (linear, turning, bouncing); occlusion by nearer bodies; a 60-degree field of view; half the streams sampled at irregular intervals; proprioception with a per-episode bias (0.85-1.15) and noise | 800 streams of 200 frames | 120 | 240 streams of 400 frames |
| EDEN-1 planet (REI's own EDEN-1 mind exploring) | real occlusions, almost only static objects | world seeds 1-6, 300 acts | none | seeds 101-103 |

**Targets:** REI's own observations of each object.

**Events:**
- natural reappearances, where the object is seen after unseen frames; the prediction is made with that frame's
  observation hidden;
- synthetic occlusions of 5, 20 and 60 frames over spans the object was actually visible through, evaluated at the
  span's end.

**Error:** Euclidean distance in mm between the predicted and the observed relative position.

## Arms
- CfC-32, CfC-64 and CfC-128: the ncps CfCCell default mode, adapted (Apache-2.0, commit a9f7ddd), with one lecun-tanh
  backbone layer.
- GRU and LSTM, parameter-matched to CfC-64.
- Baselines: geometric (EDEN-1), constant velocity, last seen.
- Training (experiments/LIQUID-1/train.py): identical inputs and the same occlusion augmentation for every network;
  Adam; the epoch with the best validation loss is kept.
- **CfC size selection:** the CfC size with the lowest median error on VALIDATION events (ties go to the smaller). Test
  events are never used for selection.

## Frozen rule (P1 verdict; experiments/LIQUID-1/summary.py)
The selected CfC ADVANCES to P3 (integration with the reasoning machinery and the experiment selector) if and only if
ALL of the following hold on TEST events:
1. its pooled median error (kinematic + planet, natural + synthetic) is lower than both the geometric baseline's and
   the constant-velocity baseline's;
2. on the moving-object subset AND on the long-occlusion subset, its median error is lower than the better of the
   geometric and constant-velocity baselines. Long occlusion means a 60-frame synthetic span, or a natural gap of 30
   or more ticks;
3. its pooled median error is at most 1.10 times the better of the parameter-matched GRU and LSTM;
4. planet guard (where the geometric mechanism is native): its median error on planet events is at most
   max(1.10 x geometric, geometric + 50 mm);
5. runtime: the numpy CfC (rei/liquid/cfc_np.py) reproduces the trained network (max abs difference 1e-5 or less),
   runs at 1 ms or less per object-step at batch 1 on the Verda CPU, and has 50,000 or fewer parameters.

Otherwise the verdict is DO NOT ADVANCE. The results are reported as they are, and the next step is the main session's
decision.

**Reported but not gated:** medians and p90 for every condition (moving, static, long, spans 5 / 20 / 60, natural,
irregular, regular, walked 5 m or more while hidden, turned 16 or more steps while hidden, kinematic, planet); training
CPU seconds; parameters; latency at batch 1 and batch 32; parameter memory.

Total lifecycle compute is training CPU plus inference CPU per object-step. Continual adaptation (P4) is not part of
this verdict.

## Disclosures
- The kinematic world is ours, and it is simpler than the planet. Planet episodes contain almost no moving objects, so
  the moving-object claims rest on the kinematic world.
- The planet test uses 3 world seeds.
- The geometric baseline is a re-implementation of rei/inhabit.py's carry on these sequences (rei/liquid/baselines.py),
  not a call into the live mind.
