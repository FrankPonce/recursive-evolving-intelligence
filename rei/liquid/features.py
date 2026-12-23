"""LIQUID-1 features: per-object sequences from a stream of egocentric frames (rei/liquid/streams.py).

For every object token, one sequence over all frames from its first sighting on. Input per frame (IN_DIM floats):
    seen                     1 if the object is in this frame's percepts, else 0
    fwd, right               its relative position / 10 m when seen, else 0
    dt                       ticks since the previous frame (log1p / 2: irregular intervals)
    since                    ticks since this object was last seen (log1p / 4)
    speed                    proprioceptive forward / right speed / 500
    act                      previous action one-hot (move, turn, push, other) + turn steps / 16
    ego                      REI's own scene-motion estimate between the previous and this frame: rotation (rad),
                             translation / 1 m, and a validity flag (a rigid 2D fit over at least 3 objects seen in both
                             frames with outlier rejection, as rei/inhabit.py; 0s and flag 0 when ill-conditioned)
Target per frame: the object's observed relative position / 10 m, supervised only where it is seen.
Events (evaluation): a REAPPEARANCE is a frame where the object is seen after at least one frame unseen; the prediction
for it is made with that frame's own observation hidden. Synthetic occlusions mask a span of frames in a sequence the
object was seen in (spans of 5, 20 and 60 frames), evaluated at the span's last frame.
"""
from __future__ import annotations

import math

IN_DIM = 16
SCALE = 10_000.0


def fit(pairs):
    n = len(pairs)
    ax = sum(p[0][0] for p in pairs) / n; ay = sum(p[0][1] for p in pairs) / n
    bx = sum(p[1][0] for p in pairs) / n; by = sum(p[1][1] for p in pairs) / n
    s = c = 0.0
    for (p, q) in pairs:
        px, py, qx, qy = p[0] - ax, p[1] - ay, q[0] - bx, q[1] - by
        c += px * qx + py * qy; s += px * qy - py * qx
    th = math.atan2(s, c)
    return th, (bx - (ax * math.cos(th) - ay * math.sin(th)), by - (ax * math.sin(th) + ay * math.cos(th)))


def apply(T, p):
    th, (tx, ty) = T
    return [p[0] * math.cos(th) - p[1] * math.sin(th) + tx, p[0] * math.sin(th) + p[1] * math.cos(th) + ty]


def ego_motion(prev, cur, exclude=None):
    """Rigid fit of the scene between two frames (rei/inhabit.py's rule), or None when ill-conditioned. `exclude`: a
    token left out (an object's own motion never enters its own scene-motion estimate)."""
    a = {s['id']: s['at'][:2] for s in prev['seen']}
    pairs = [(a[s['id']], s['at'][:2]) for s in cur['seen'] if s['id'] in a and s['id'] != exclude]
    if len(pairs) < 3:
        return None
    T = fit(pairs)
    for _ in range(2):
        keep = [p for p in pairs if math.dist(apply(T, p[0]), p[1]) < 300]
        if 3 <= len(keep) < len(pairs):
            pairs = keep; T = fit(pairs)
    spread = max(math.dist(p[1], q[1]) for p in pairs for q in pairs)
    rms = math.sqrt(sum(math.dist(apply(T, p[0]), p[1]) ** 2 for p in pairs) / len(pairs))
    return None if spread < 2000 or rms > 250 else T


def frame_context(stream, exclude=None):
    """Per-frame features shared by every object except the scene-motion estimate, which leaves `exclude` out."""
    ctx = []
    for i, fr in enumerate(stream):
        prev = stream[i - 1] if i else None
        dt = fr['tick'] - prev['tick'] if prev else 1
        T = ego_motion(prev, fr, exclude) if prev else None
        v, a = fr['self']['speed'], fr.get('act') or ['wait', {}]
        oh = [a[0] == 'move', a[0] == 'turn', a[0] == 'push', a[0] not in ('move', 'turn', 'push')]
        ctx.append({'dt': dt, 'T': T,
                    'x': [math.log1p(dt) / 2, v[0] / 500, v[1] / 500, *[float(b) for b in oh],
                          (a[1].get('steps', 0) if a[0] == 'turn' else 0) / 16,
                          *(T and [T[0], T[1][0] / 1000, T[1][1] / 1000, 1.0] or [0.0, 0.0, 0.0, 0.0])]})
    return ctx


def object_sequences(stream, min_seen=4):
    """{token: {'x': [[IN_DIM]], 'y': [[2] or None], 'seen': [0/1], 'ticks': [...], 'start': frame index, 'ctx': [...]}}"""
    base = frame_context(stream)
    present = [{s['id'] for s in fr['seen']} for fr in stream]
    first, count = {}, {}
    for i, fr in enumerate(stream):
        for s in fr['seen']:
            first.setdefault(s['id'], i); count[s['id']] = count.get(s['id'], 0) + 1
    seqs = {}
    for t, i0 in first.items():
        if count[t] < min_seen:
            continue
        xs, ys, sn, last = [], [], [], None
        # the scene-motion estimate without this object (recomputed only where it was seen in both frames)
        ctx = [base[i] if i == 0 or not (t in present[i] and t in present[i - 1]) else
               frame_context(stream[i - 1:i + 1], exclude=t)[1] for i in range(len(stream))]
        for i in range(i0, len(stream)):
            fr = stream[i]
            s = next((q for q in fr['seen'] if q['id'] == t), None)
            since = 0 if s is not None else (fr['tick'] - last if last is not None else 0)
            seen = s is not None
            pos = [s['at'][0] / SCALE, s['at'][1] / SCALE] if seen else [0.0, 0.0]
            c = ctx[i]['x']
            xs.append([float(seen), *pos, c[0], math.log1p(since) / 4, *c[1:]])
            ys.append(pos if seen else None)
            sn.append(int(seen))
            if seen:
                last = fr['tick']
        seqs[t] = {'x': xs, 'y': ys, 'seen': sn, 'ticks': [stream[i]['tick'] for i in range(i0, len(stream))], 'start': i0,
                   'T': [ctx[i]['T'] for i in range(i0, len(stream))]}
    return seqs


def reappearances(seq, min_gap=1):
    """Frame indices (within the sequence) where the object is seen after >= min_gap unseen frames, with gap length."""
    out, gap = [], 0
    for k, s in enumerate(seq['seen']):
        if s:
            if gap >= min_gap and k > 0:
                out.append((k, gap))
            gap = 0
        else:
            gap += 1
    return out


def masked(seq, k_end, span):
    """A copy of the sequence's inputs with the object's observations hidden on frames (k_end - span, k_end]."""
    xs = [list(r) for r in seq['x']]
    last_tick = None
    for k in range(0, k_end + 1):
        hide = k_end - span < k <= k_end
        if hide:
            xs[k][0] = 0.0; xs[k][1] = 0.0; xs[k][2] = 0.0
            xs[k][4] = math.log1p(seq['ticks'][k] - last_tick) / 4 if last_tick is not None else 0.0
        elif seq['seen'][k]:
            last_tick = seq['ticks'][k]
    return xs
