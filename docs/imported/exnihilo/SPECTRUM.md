# PROJECT SPECTRUM: multimodal development through executable generators (design, 2026-12-01)

Proposed by Astra (research/chatgpt_outbox.md). This is a specification and a list of cheap diagnostics; nothing is
implemented. It does not interrupt MS1, RS1/RS2, EX-0 or EVENT HORIZON.

**Aim.** Genesis keeps its native medium, bounded JSON programs. In each modality it acquires programs that GENERATE
content, rather than outputting content sample by sample. The question that matters scientifically is MM4: does an
abstraction acquired in one modality make learning in another cheaper, with no human-provided mapping? That is CT1,
cross-representational transfer.

## Architecture constraints

- **Rendering:** fixed, deterministic and outside the cognitive core (SVG writer, WAV writer, raster sampler). A
  renderer may only evaluate a program. It must never fit, smooth, quantize to a scale, or add structure. If a
  renderer feature supplies the insight, the credit goes to the renderer.
- **Perception adapters** (samples to lists, images to coordinate grids) are also fixed and costed. Four things are
  reported separately:
  - perception
  - search
  - acquired cognitive state (bytes)
  - rendering
- **Substrate extensions** are operator sets installed like A3: numeric and geometric primitives such as integer
  rotation by k/n turns, translate, repeat, and integer sine tables.
  - Each operator must be modality-neutral where possible. A periodicity operator that only exists for audio cannot
    show transfer.
  - The shared carrier is the integer list: a waveform is a list of samples, a polyline a list of points, a raster
    row a list of values. Abstractions are therefore type-compatible across modalities by construction. This choice
    is a design decision and is reported as such.
- **No pretrained generative model or external API.** Neural components are allowed only where they earn their place.

## First experiments: cheap, oracle first

**MM1-0, geometric generators (headroom).**

- Task family: polylines and point sets made by rosettes, regular polygons, spirals and repeated motifs under rotation
  and translation, from a hidden generator with integer parameters. Visible: rendered point lists. Hidden: other
  parameter settings.
- Measure:
  - can the plain enumerator with a minimal geometry substrate recover a generator that predicts held-out parameter
    settings?
  - how much does the oracle concept library (the generator's own primitives) help?
- If the oracle library gives little, the family is too easy or too far out of reach; change it before MM1.
- Baselines: per-example memorization (no generalization), least-squares fitting of a fixed parametric template
  family (a strong conventional baseline when the template is right), and DreamCoder-LOGO-style library learning.

**MM2-0, waveform generators (headroom).**

- Task family: integer-quantized sample lists from sums of oscillators, amplitude envelopes, amplitude and frequency
  modulation, and rhythmic gating, with hidden held-out durations and pitches.
- Measure:
  - **strong baseline:** FFT peak picking plus least-squares envelope fit. It solves pure sums of sinusoids trivially,
    so those tasks show no headroom. They are kept as calibration cases (Astra), and the full task distribution is
    reported alongside the harder subgroup.
  - the residual tasks (modulation, gating, sequences) where the baseline fails are the ones of interest.
- Measured as in MM1.

**MM4-0, transfer diagnostic (after MM1-0 and MM2-0 show headroom).**

- Train on one modality and keep the acquired library.
- Measure learning speed on the other modality against four comparison libraries:
  - an empty library
  - a matched random library
  - a library acquired in the same modality (the within-modality ceiling)
  - a library acquired in an unrelated list domain (to tell "any library" apart from "this concept")
- Report transfer only if the cross-modal library beats the random and unrelated libraries on independently authored
  tasks.

**Later and much harder:**

- MM3: coordinate-to-colour image programs
- MM5: compositional language realization from symbolic semantics
- MM6: endogenous modality adapters (links to EH1 representation invention)
- MM7: one checkpoint across all modalities

## Representation stages (Astra, 2026-12-01)
Integer lists are engineered scaffolding for v1, not a universal representation. Transfer through identical list
encodings would partly be ordinary list-function reuse; it is a legitimate first diagnostic only.
| stage | representation |
|---|---|
| v1 | human-designed shared integer structures |
| v2 | multiple modality-specific representations |
| v3 | acquired translations between representations |
| v4 | endogenously invented representations (EH1) |
The ambitious MM4 test requires Genesis to discover that two superficially different representations share a
computational relationship (v2/v3).

## Prior work to verify before any novelty claim

- DreamCoder graphics and LOGO domains (Ellis et al.)
- learning to infer graphics programs from drawings (Ellis et al. 2018)
- CSGNet (Sharma et al. 2018)
- CPPNs (Stanley 2007)
- ShapeAssembly
- differentiable DSP for audio (DDSP, Engel et al. 2020) as a neural baseline
- synthesizer parameter inference
- grammar-based natural-language generation

None of these has been checked against primary sources yet.

## What would count

- **Demonstration level:** one checkpoint that generates geometry and sound from programs it acquired itself.
- **Scientific level:** MM4 transfer that beats random and unrelated libraries at equal compute on independently
  authored tasks.
- **Not counted:** packaging separate modality-specific solvers together.
