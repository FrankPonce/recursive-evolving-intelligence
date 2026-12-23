# EDEN-3D visual lesson: frozen rule (written 2026-12-21, before any result on seeds 1-12)

Task (`experiments/EDEN-3D/visual_task.py`): two stones with identical structured looks in the Grove clearing; one
painted with a ring (it chimes when touched), one with a slash. The marks exist only in images rendered by REI's own
eye (Godot 4.7.2, eden/planet3d, 256 x 256, 120 degrees, local GPU). Per seed a fresh REI: warm-up (her own scan), 6
teaching episodes with the ring on the seed's train side, 2 test episodes with the stones swapped (ring on the other
side) and fresh identities, and a fork of her mind at test time on the same 2 test set-ups with both marks covered.
Choices come from her visual learner (rei/vision.py: edge-orientation + colour encoding, logistic head on her own
outcomes, novelty 0.4) over objects fully in view; ties within 0.05 by a seeded coin.

Seeds 1-12 (24 test choices, 24 covered choices). PASS if all hold:
1. marks: the ring stone is chosen in at least 18 of 24 test episodes (binomial p ~ 0.011 against chance);
2. covered (the causal check): the ring stone is chosen in at most 17 of 24, and at least 6 fewer than with marks;
3. integrity: no exceptions, her visual memories are in every seed's checkpoint, no eye-frame timeouts.
Reported, not judged: teaching choices, frame latency, vision CPU time.

Development (not judged): seeds 101-106 found and fixed, in this order, (a) the viewer kept drawing bodies that had left
the snapshot, (b) the eye skipped a snapshot whose tick it already had although a lesson changed the world within
that tick, (c) a raw-pixel encoder that represented the stone's side more than its mark (replaced by edge-orientation
histograms + colour), (d) novelty damped by certainty, so a look never acted on was never tried (now undamped,
0.4), (e) stones partly outside the frame were candidates (now only fully visible ones). Last dev result: test 11/12,
covered 3/12.
