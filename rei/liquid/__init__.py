"""LIQUID-1: liquid (closed-form continuous-time) recurrent networks as REI's temporal perception subsystem.

A focused experiment (Astra's LIQUID-1 directive, 2026-12-21): it complements the symbolic engine and replaces nothing
unless a frozen rule says so. P0 + P1 here: temporal perception and object permanence from the egocentric object
percept schema that EDEN-1 already emits (rei/inhabit.py), environment-independent.

    streams.py     observation streams: EDEN-1's planet (REI's own exploration) and a controlled kinematic world that
                   emits the same percept schema (moving objects, occluders, irregular intervals, noisy self-motion)
    features.py    per-object sequences: visibility, relative position, elapsed time, proprioception, previous action,
                   REI's own scene-motion estimate; targets = REI's own later observations; occlusion events
    baselines.py   EDEN-1's geometric object permanence, constant velocity, static carry
    cfc_np.py      the CfC cell in plain numpy (CPU runtime; weights exported by experiments/LIQUID-1/train.py)
Training is offline (PyTorch, experiments/LIQUID-1/train.py); nothing in REI's solver imports this package.
"""
