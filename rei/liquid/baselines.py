"""LIQUID-1 baselines for object permanence, on the same per-object sequences and the same information as the networks.

  geometric    EDEN-1's mechanism (rei/inhabit.py): the belief stays at the last sighting and is carried by the scene's
               measured motion (the rigid fit, the object itself excluded); when the fit is ill-conditioned, by REI's
               self-motion model (a turn rate learned from earlier turns, minus the felt speed times elapsed ticks)
  constvel     the same carry plus a constant velocity estimated from the last two sightings (in the ego frame of the
               last sighting, rotated with the scene)
  last_seen    no carry at all (the position at the last sighting)
predict(seq, k_end, span, method) -> [fwd, right] in mm for frame k_end with the object's observations hidden on frames
(k_end - span, k_end] (the inputs a network sees for the same event).
"""
from __future__ import annotations

import math

from rei.liquid.features import SCALE, apply


def _turn_rate(seq, upto):
    v = []
    for k in range(1, upto + 1):
        x, T = seq['x'][k], seq['T'][k]
        steps = x[11] * 16                                # features: turn steps / 16 at index 11
        if T is not None and x[8] and steps and abs(T[1][0]) + abs(T[1][1]) < 400:
            v.append(-T[0] / steps)
    if len(v) < 3:
        return None
    v.sort()
    return v[len(v) // 2]


def _motion(seq, k, rate):
    """The scene's motion from frame k-1 to k: the measured fit, else the self-motion prediction."""
    T = seq['T'][k]
    if T is not None:
        return T
    x, xp = seq['x'][k], seq['x'][k - 1]
    dt = seq['ticks'][k] - seq['ticks'][k - 1]
    th = -(rate or 2 * math.pi / 256) * x[11] * 16 if x[8] else 0.0
    f = (xp[5] + x[5]) / 2 * 500 * dt
    r = (xp[6] + x[6]) / 2 * 500 * dt
    return (th, (-f, -r))


def _last_seen(seq, upto):
    return next((k for k in range(upto, -1, -1) if seq['seen'][k]), None)


def predict(seq, k_end, span, method='geometric'):
    hide_from = k_end - span + 1
    j = _last_seen(seq, hide_from - 1)
    if j is None:
        return [0.0, 0.0]
    p = [seq['y'][j][0] * SCALE, seq['y'][j][1] * SCALE]
    if method == 'last_seen':
        return p
    rate = _turn_rate(seq, k_end)
    v = [0.0, 0.0]
    if method == 'constvel':
        j2 = _last_seen(seq, j - 1)
        if j2 is not None:
            q = [seq['y'][j2][0] * SCALE, seq['y'][j2][1] * SCALE]
            for k in range(j2 + 1, j + 1):
                q = apply(_motion(seq, k, rate), q)
            dtt = seq['ticks'][j] - seq['ticks'][j2]
            if dtt > 0:
                v = [(p[0] - q[0]) / dtt, (p[1] - q[1]) / dtt]
    for k in range(j + 1, k_end + 1):
        T = _motion(seq, k, rate)
        p = apply(T, p)
        if method == 'constvel':
            c, s = math.cos(T[0]), math.sin(T[0])
            v = [v[0] * c - v[1] * s, v[0] * s + v[1] * c]
            dt = seq['ticks'][k] - seq['ticks'][k - 1]
            p = [p[0] + v[0] * dt, p[1] + v[1] * dt]
    return p
