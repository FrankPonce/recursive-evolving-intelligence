"""A generic perception interface for REI (environment-independent).

A visual observation is a dict:
    {'kind': 'image', 'rgb': bytes (H rows of W RGB8 pixels, top row first), 'width': W, 'height': H,
     'timestamp': int (the environment's clock), 'source': str, 'id': int,
     'hfov_deg': float (optional: horizontal field of view of a pinhole camera),
     'depth': optional bytes / list, 'regions': optional [{'id': token, 'box': [x0, y0, x1, y1]}]}
An environment may supply regions itself (e.g. the bounds of UI elements on a phone screen); a 3D world with a pinhole
camera may instead let REI project its structured object percepts into the image (`project`). Actions and outcomes
travel on REI's usual channel (verbs out, observations in), so a visual learner sees only frames, regions and outcomes.
"""
import math

import numpy as np


def pixels(obs):
    """The frame as an H x W x 3 uint8 array."""
    return np.frombuffer(obs['rgb'], dtype=np.uint8).reshape(obs['height'], obs['width'], 3)


def project(obs, percept):
    """Image box [x0, y0, x1, y1] of an egocentric object percept {'at': [fwd, right, up] mm from the eye, 'radius',
    'height'} for a pinhole camera at the eye looking along fwd (hfov_deg wide), or None if it is not in front."""
    f, r, u = percept['at'][:3]
    if f <= 0 or 'hfov_deg' not in obs:
        return None
    W, H = obs['width'], obs['height']
    fx = (W / 2) / math.tan(math.radians(obs['hfov_deg']) / 2)
    cx, cy = W / 2 + fx * r / f, H / 2 - fx * u / f
    hw, hh = fx * percept['radius'] / f, fx * percept['height'] / 2 / f
    box = [cx - hw, cy - hh, cx + hw, cy + hh]
    if box[2] < 0 or box[0] >= W or box[3] < 0 or box[1] >= H:
        return None
    return [round(v, 1) for v in box]
