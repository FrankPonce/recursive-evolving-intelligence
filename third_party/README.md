# Third-party sources (COMPASS-1)

REI adapts algorithms and, where licenses allow, code from published program-synthesis systems. Unchanged external
implementations used as benchmark opponents or references live under third_party/<name>/; adapted production code lives
inside rei/ and names its source in a header comment. Every adaptation adds a row below when it lands.

| repository | license | pinned commit | used for | adapted into | modifications / REI contributions |
|---|---|---|---|---|---|
| https://github.com/ellisk42/ec (DreamCoder) | MIT | pin when adapted | fragment-grammar compression scoring, recognition on dreamed tasks | (VOCAB-P7, DREAM-2) | |
| https://github.com/google-research/crossbeam | Apache-2.0 | c43cb523fa9887513fb18bf088eb588f3fec5835 | learned operand selection, UniqueRandomizer sampling without replacement, on-policy trace training | rei/neuro_c2.py (NEURO-C2) | ALGORITHMS reimplemented in pure Python, no code copied: crossbeam/algorithm/synthesis.py (per-operator proposals of K argument tuples, execution, semantic deduplication, stop on target; training: missing ground-truth tuple added as the positive), algorithm/beam_search.py (sequential per-position scoring with type masks, top-k), unique_randomizer/unique_randomizer.py (trie of unsampled mass propagated upward on completion). REI's: value pool from rei/value_pool.py (native bulk export) or a Python enumerator, BUSTLE-style property-bit + encoding-equality features instead of neural embeddings, per-(operator, position) linear pointer scorer trained with numpy, work-charged scores and proposals, behavioural vs syntactic duplicate accounting, runs only after REI's ordinary solver; no CrossBeam checkpoint or dataset used |
| https://github.com/google-research/google-research/tree/master/bustle | Apache-2.0 (repository) | pin when adapted | batched intermediate-value scoring, property signatures, evaluation setup | (GUIDE-1 / NEURO-B) | |
| https://github.com/amitz25/PCCoder | MIT | pin when adapted | complete anytime beam search (progressive widening) | (MULTIHYP-2) | |
| https://github.com/mlech26l/ncps | Apache-2.0 (Copyright 2022 Mathias Lechner and Ramin Hasani) | a9f7ddd537c04477415217b09ae25cba7269260d (ncps/torch/cfc_cell.py) | CfC cell equations, default mode: lecun-tanh backbone, heads ff1 / ff2 / time_a / time_b, gate sigmoid(time_a * t + time_b), h = tanh(ff1)(1 - g) + g tanh(ff2); Xavier init | experiments/LIQUID-1/train.py (CfCCell, PyTorch, offline) and rei/liquid/cfc_np.py (numpy runtime) | Re-implemented from the published equations; no file copied. One backbone layer of the cell's width, no sparsity mask, no dropout; timespan scaled by 0.25 ticks; a linear readout to a 2D position added (LIQUID-1) |
| https://github.com/mit-drl/deepdrone | not determined (repository returned HTTP 404 on 2026-12-22) | none | read-only reference for the Robust Flight Navigation paper (Science Robotics 2023) | nothing adapted | Not available to us; nothing used |

Rules: keep copyright and license notices with any copied code; record the files or algorithms adapted and what was
changed; check model checkpoint, dataset and dependency licenses separately from the source license; the paper
distinguishes borrowed algorithms from REI's own contributions.
