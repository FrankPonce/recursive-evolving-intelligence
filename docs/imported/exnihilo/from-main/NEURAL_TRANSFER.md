# Transferring knowledge from pretrained neural networks into REI: feasibility assessment (2026-12-06)

Frank raised the direction; Astra (outbox (82)) asked for a feasibility assessment that does not interrupt the
procedure-search experiment (docs/INVENTION_ENGINE.md 49). This is a desk assessment. Nothing has been built or
downloaded. Every citation was checked on its arXiv or ACL Anthology page; corrections to the forwarded list are
marked.

## 1. What the literature shows, sorted by what is actually transferred

**A. Executable programs recovered from a trained network.** This kind of transfer fits Genesis best.
- **Michaud et al. 2024, MIPS** (arXiv 2402.05110).
  - RNNs are trained on 62 algorithmic tasks. Each RNN is turned into a finite-state machine, and symbolic
    regression then gives Python code.
  - MIPS solves 32 tasks, 13 of them ones GPT-4 does not solve.
- **Huang et al., ICML 2026** (arXiv 2602.08857). Small transformers are decompiled into RASP programs, then pruned
  by causal intervention. The recovered programs often generalise to longer inputs.
- **Zhang et al. 2026, "Weights to Code"** (arXiv 2601.05770). Python programs from a discretised transformer. The
  authors report parity with MIPS; we have not checked that independently.
- **Weiss et al., ICML 2018** (arXiv 1711.09576). L* with the RNN as the oracle extracts a finite automaton. The
  network is used as a black box.
- **Cranmer et al., NeurIPS 2020** (arXiv 2006.11287). Symbolic regression on a graph network's internal functions
  recovers equations, and those generalise out of distribution better than the network itself.
- Hand-led analyses that recover algorithms but produce no code automatically:
  - **Nanda et al., ICLR 2023:** modular addition is Fourier features plus trigonometric identities.
  - **Zhong et al., NeurIPS 2023:** the same task yields different algorithms on different training runs, so an
    extracted algorithm describes one network, not the task.
- **Limit common to all of them:** small networks trained on narrow algorithmic or physical tasks. None extracts
  programs from a pretrained language model.

**B. Weights located or edited inside a network that is still neural.**
- **Meng et al., NeurIPS 2022 (ROME):** individual facts are edited by rank-one weight updates.
- **Wang et al., EMNLP 2022 (skill neurons):** neurons predictive of the task appear, in the prompt-tuning setting.
- **Tang et al., ACL 2024 (language-specific neurons):** switching a small set of neurons steers which language the
  model writes in.
- **García-Carrasco et al., AAAI 2025** (arXiv 2412.15750). **Correction:** the setting is GPT-2 Small only, on three
  toy tasks (acronyms, indirect-object identification, greater-than).
  - 82.77 % is the best case, greater-than with MLPs pruned; the other cases range from 28.66 % to 72.31 %.
  - The count excludes the embedding matrices.
  - The extracted circuit still needs the transformer's machinery (attention, normalisation, embeddings) to run.
- **Kim et al., EMNLP 2026** (correction: EMNLP, not ACL). Identifies language neurons more precisely.
- **Kurz et al., TACL 2026** (correction: TACL). Pruning calibrated to a target language keeps the language-specific
  features and loses language-agnostic features needed for knowledge and reasoning. This is evidence *against*
  extracting a language faculty by pruning.

**C. Knowledge distilled into another network or a dataset.**
- **West et al., NAACL 2022 (symbolic knowledge distillation):** GPT-3 generates a commonsense knowledge graph,
  filtered by a critic; a model about 100 times smaller then beats GPT-3 on commonsense.
- **Hsieh et al., Findings of ACL 2023 (distilling step-by-step):** small task models trained on LLM rationales.

## 2. The five routes for REI

| route | what REI would hold | feasibility now | fit with EX NIHILO |
|---|---|---|---|
| 1. circuit extraction with weights | a pruned subnetwork plus a forward-pass executor | shown only on GPT-2 Small toy tasks | a neural peer in CONSTELLATION. Its skills (greater-than, IOI) are ones REI can already compute symbolically, so it gives little now |
| 2. distilled small language model | a small trained LM | high (C) | **conflicts with Frank's "not another SLM"** unless confined to the interface (section 3) |
| 3. symbolic knowledge extraction | facts, rules, relations as data | high (West et al.) | fine as *transferred* entries. Caveat: contamination (below) |
| 4. representation transfer | embeddings | high | weak: vectors REI cannot inspect or compose with its operators |
| 5. Genesis and Cosmos extracting programs from networks | executable programs that REI's evaluator checks | shown for small networks (A) | **the best fit.** Genesis already synthesises programs from behaviour |

## 3. Where I agree and where I differ (Claude)

1. **Route 5 is the one to try first, and it needs almost nothing new.** Weiss et al. use the network as a black-box
   oracle; that is what Genesis does with a task.
   - A trained network is a task with an unlimited supply of examples, and Genesis can choose its own queries.
   - The white-box version (activations, ablations: what MIPS and Huang et al. do) adds intermediate values as
     extra cases, which our row-element operators can use.
   - **The honest limit:** where we already have the program that generated the data, the network adds nothing.
     Value appears only where the network learned something nobody has written down. That is perception and
     language, exactly where program extraction is unproven.
2. **Language: build expression first, from REI's own records, with no transfer.** REI's episodes already hold the
   objective, actions, costs and outcome.
   - A grammar-based realiser can say "my search exhausted its budget at level 3 before reaching size-9
     constructions" from those fields alone.
   - It cannot reason on REI's behalf, because it can only verbalise records REI returns. This answers Astra's
     concern directly: the language mechanism must not do the reasoning.
   - *Understanding* questions is the hard half. There I would take a narrow parser from English into a closed
     query language over REI's memory (which episode, which mechanism, compare, why). Its output is checkable
     against the grammar. A distilled model could fill this role only at the interface, outside cognition, with a
     closed output type, labelled as transferred.
3. **A transferred language faculty is not supported by the evidence.** Language neurons steer *which language* is
   used. They do not carry the grammar and meaning apart from the rest of the model, and Kurz et al. show that
   pruning toward a language loses the knowledge and reasoning features. I would not plan around extracting one.
4. **Contamination is the largest scientific risk.** Anything distilled from a pretrained LLM has seen the public
   benchmarks: Rule et al.'s list functions are in BIG-bench on the open web.
   - After any LLM-derived transfer, evaluations on public material stop being evidence of REI's own capability.
   - Any transfer needs fresh, independently generated evaluation material (Cosmos families, the authored worlds)
     and a REI fork without the transfer as control.
5. **Constraints that need Frank's explicit decision before any build:**
   - AGENTS.md says "no external LLM runs inside the autonomous runtime". A transplanted LLM circuit, or a
     distilled LM, run as a peer would be exactly that, unless it is kept at the interface.
   - Downloading pretrained weights is a download that needs permission.
   - Frank's own line (2026-12-04): learned parts are fine; a generic LLM or SLM as the core is not.
6. **Attribution.** Agreed with Astra: anything from a network is provenance `transferred` (source model, weights
   hash, extraction method). What REI then generalises or improves is `acquired` with a `from_entry` link, as the
   Cosmos laws are handled in 46.1.

## 4. A first pilot (not scheduled; after the procedure-search work, if Frank agrees)
- **NX-0, program recovery from a network oracle.**
  - Train small numpy networks locally (no download, no LLM) on three list functions REI does *not* solve today.
    The tasks come from a fresh generator, not from Rule et al.
  - Give Genesis query access, black-box first, then activations as extra cases.
  - Measure whether REI recovers a program that agrees with the network on fresh inputs, and whether that program
    is *more* correct than the network outside the training range (Cranmer et al.'s effect).
  - Controls: the same budget with the generator's own examples, and with the same number of network queries.
  - Local CPU only.
- **NX-1, expression from REI's own records.** A grammar realiser over REI's structured episodes and
  self-knowledge. No transfer. It is judged on whether each sentence is true of the recorded episode, checked
  mechanically.
- **Deferred:** circuit transplantation (route 1) and a parser at the interface (route 2). Both wait until NX-0
  shows that recovered mechanisms are worth having, and until Frank decides the runtime-LLM question.
