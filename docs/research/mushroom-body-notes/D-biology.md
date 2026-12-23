# D. Biology of the insect mushroom body, read for function

Scope: what problem the mushroom body (MB) solves for the insect, and which part carries which function. Evidence
types are labeled **lesion** (chemical/genetic ablation, procaine, mutants), **silencing** (Shibire-ts, TeTx, RNAi,
optogenetic inhibition), **activation** (optogenetic/thermogenetic), **imaging**, **ephys**, **connectome** (EM), and
**model-only**. Strength: **demonstrated** (causal manipulation plus behavior), **debated**, or **model-only**.
Species: Dm = *Drosophila melanogaster* adult, larva = Dm larva, plus locust, honeybee, ants.

Compiled 2026-12-22 from primary papers and abstracts found by web search. All text is paraphrase; where I could not
open a full text to confirm a number, the entry says so. Development-grade literature summary, not a systematic review.

## 0. The circuit in one paragraph (anatomy needed for the rest)

Olfactory projection neurons (PNs, about 50 glomerular types in Dm) synapse in the calyx onto Kenyon cells (KCs;
about 2,000 per hemisphere in Dm, roughly 50,000 in locust, roughly 170,000 per MB in honeybee). Each Dm KC has a
handful of dendritic "claws" (mean about 6-7), each taking one PN. KC axons run in parallel through the lobes, which
are tiled into about 15 compartments (gamma1-5, alpha'1-3, beta'1-2, alpha1-3, beta1-2). In each compartment one or a
few dopaminergic neuron (DAN) types deliver a teaching signal and one or a few MB output neuron (MBON) types read out
KC activity (21 MBON types and about 20 DAN types in Aso et al. 2014a). One giant GABAergic neuron per hemisphere (APL
in Dm; GGN in locust) receives from all KCs and inhibits all KCs. MBONs project to premotor areas and back onto DANs.
Visual and other modalities enter in separate calyx regions (accessory calyces in Dm; distinct calyx zones in bees and
ants, where vision dominates for navigation).

---

## 1. Random expansion PN -> KC (the "high-dimensional key")

**What the insect uses it for.** To turn a dense, overlapping glomerular code into many distinct, mostly
non-overlapping KC patterns, so that an arbitrary new odor (or view) can be given an arbitrary learned meaning,
including odors the species never evolved to recognize. The innate pathway (lateral horn) handles hard-wired meanings;
the MB handles learned ones.

**Which part carries it.** PN -> KC claws in the calyx; the expansion ratio (about 50 PN types -> about 2,000 KCs in Dm)
and the small, random-looking fan-in per KC.

**Evidence and findings.**
- Caron, Ruta, Abbott, Axel (2013), *Nature* 497:113-117, "Random convergence of olfactory inputs in the Drosophila
  mushroom body", doi:10.1038/nature12063. Photo-labeling of single KCs and tracing of their input glomeruli: inputs to
  a KC are statistically consistent with random draws (weighted by PN bouton numbers), no detectable stereotypy across
  animals. *Anatomy/tracing; Dm.*
- Eichler et al. (2017), *Nature* 548:175-182, "The complete connectome of a learning and memory centre in an insect
  brain", doi:10.1038/nature23455. Larval MB at synapse resolution: mature multi-claw KCs receive inputs that look
  random, young single-claw KCs are more stereotyped; also unexpected KC->KC, KC->DAN and MBON->DAN connections.
  *Connectome; larva.*
- Zheng et al. (2018), *Cell* 174:730-743, whole adult fly brain EM (FAFB), doi:10.1016/j.cell.2018.06.019; and Li et
  al. (2020), *eLife* 9:e62576, "The connectome of the adult Drosophila mushroom body provides insights into function"
  (hemibrain), doi:10.7554/eLife.62576. Full PN->KC matrices; mostly random-like, with structure (below). *Connectome; Dm.*
- **Non-random structure.** Zheng et al. (2022), *Current Biology* 32:3334-3349, "Structured sampling of olfactory input
  by the fly mushroom body", doi:10.1016/j.cub.2022.06.031 (preprint 2020; FAFB data). A group of PN types tuned to food
  odors is over-sampled by KCs, and some KC subsets get them disproportionately; in their simplified feedforward model
  this structure gives *slightly worse* generic discrimination than fully random wiring, presumably traded for
  sensitivity to ecologically important odors. *Connectome + model.*
- Ellis et al. (2024), *Nature Communications* 15:4872, "Evolution of connectivity architecture in the Drosophila
  mushroom body", doi:10.1038/s41467-024-48839-4. Across three Drosophila species, random-like input plus biased input
  from a few food-related PN types is conserved; species differ in which few PNs are over-represented, matched to their
  chemical ecology, and increased connectivity tracked better learning in a behavioral task. *Anatomy + behavior;
  multiple Drosophila species.* Strength of the behavioral link: moderate (correlational across species).
- Hayashi et al. (2022), *Current Biology*, "Mushroom body input connections form independently of sensory activity"
  (Caron lab): the wiring is developmental, not learned from experience. *Genetic manipulation + anatomy; Dm.*
- Homeostasis: Elkahlah, Rogow, Ahmed, Clowney (2020), *eLife* 9:e52278, "Mushroom body evolution demonstrates
  homeostatic variation in structure across species": when KC number changes, claw number per KC compensates, keeping
  coding in range. *Developmental manipulation + anatomy.* (Citation from memory; verify.)

**Theory.**
- Litwin-Kumar, Harris, Axel, Sompolinsky, Abbott (2017), *Neuron* 93:1153-1164, "Optimal degrees of synaptic
  connectivity", doi:10.1016/j.neuron.2017.01.030. For the fly's input dimension and expansion, a fan-in of about 5-7
  inputs per KC maximizes the dimension of the KC representation; the observed claw number sits near that optimum.
  *Model-only (anchored in anatomy).*
- Babadi & Sompolinsky (2014), *Neuron* 83:1213-1226, "Sparseness and expansion in sensory representations",
  doi:10.1016/j.neuron.2014.07.035. Random expansion plus sparseness improves linear separability of clustered,
  noisy inputs, but random weights *amplify* input noise; a low coding level and (if available) unsupervised weight
  tuning are needed to get the benefit. *Model-only.*
- Dasgupta, Stevens, Navlakha (2017), *Science* 358:793-796, "A neural algorithm for a fundamental computing problem",
  doi:10.1126/science.aam9868. Reads the PN->KC->APL circuit as a sparse random-projection locality-sensitive hash
  that preserves similarity. *Model-only.*

**Strength.** Random-like expansion: **demonstrated** anatomically in Dm and larva. That it is *necessary* for
flexible learning: **inferred** (no experiment rewires KCs to a structured code and measures learning). Biased
sampling of ecologically important inputs: **demonstrated** anatomically, functional consequence **debated**.
Optimality of fan-in: **model-only**.

---

## 2. Sparse coding and global feedback inhibition (APL / GGN)

**What the insect uses it for.** Keeping each stimulus's KC pattern small (a few percent of KCs) and decorrelated, so
that a memory written onto the active KC synapses stays specific to that stimulus and does not spill onto similar
stimuli; and keeping the number of active KCs roughly constant across odor concentrations and mixtures (gain control).

**Which part carries it.** Two mechanisms: high KC spike thresholds plus the need for coincident claw input (cellular),
and one global GABAergic feedback neuron (APL in Dm; GGN in locust). APL also inhibits locally: in the calyx at the
PN-KC microglomeruli, and with compartment-restricted effects in the lobes.

**Evidence and findings.**
- Locust: Perez-Orive et al. (2002), *Science* 297:359-365, "Oscillations and sparsening of odor representations in
  the mushroom body", doi:10.1126/science.1070502. PN codes are dense, KC codes very sparse; KCs act as coincidence
  detectors within oscillation cycles. *Ephys; locust.*
- Locust: Papadopoulou, Cassenaer, Nowotny, Laurent (2011), *Science* 332:721-725, "Normalization for sparse encoding of
  odors by a wide-field interneuron", doi:10.1126/science.1201835. GGN pools KC output and feeds back inhibition that
  scales with input, normalizing KC population size across odor intensity. *Ephys + model; locust.*
- Dm: Turner, Bazhenov, Laurent (2008), *J Neurophysiol* 99:734-746, "Olfactory representations by Drosophila
  mushroom body neurons", doi:10.1152/jn.01283.2007. KC responses sparse, more selective and less correlated than PN
  responses. *Ephys; Dm.* Honegger, Campbell, Turner (2011), *J Neurosci* 31:11772-11785, doi:10.1523/JNEUROSCI.1099-11.2011,
  and Campbell et al. (2013), *J Neurosci* 33:10568-10581, doi:10.1523/JNEUROSCI.0682-12.2013: population imaging, roughly
  5-10% of KCs respond per odor; the KC pattern predicts behavioral discrimination. *Imaging; Dm.*
- Dm: Liu & Davis (2009), *Nature Neuroscience* 12:53-59, "The GABAergic anterior paired lateral neuron suppresses and is
  suppressed by olfactory learning", doi:10.1038/nn.2235. Knocking down GABA synthesis in APL *enhanced* olfactory
  learning; APL odor responses drop after training. So APL normally restrains memory formation. *RNAi + imaging; Dm.*
- Dm: Lin, Bygrave, de Calignon, Lee, Miesenböck (2014), *Nature Neuroscience* 17:559-568, "Sparse, decorrelated odor
  coding in the mushroom body enhances learned odor discrimination", doi:10.1038/nn.3660. Blocking APL output (TeTx)
  raised KC odor responses and made KC patterns for similar odors more correlated; behaviorally, flies lost the
  ability to learn to discriminate *similar* odors but discriminated *dissimilar* odors normally. Also showed the
  KC-APL loop is a feedback loop (KC activation drives APL). *Silencing + imaging + behavior; Dm.* **Key causal result.**
- Dm: Inada, Tsuchimoto, Kazama (2017), *Neuron* 95:357-367, "Origins of cell-type-specific olfactory processing in the
  Drosophila mushroom body circuit", doi:10.1016/j.neuron.2017.06.039. KC classes (gamma, alpha'/beta', alpha/beta) differ
  in excitability and in how much APL inhibition they recruit, giving them different odor detectability and
  discriminability; APL is non-spiking with short electrotonic reach. *Ephys; Dm.*
- Dm: Amin, Apostolopoulou, Suárez-Grimalt, Vrontou, Lin (2020), *eLife* 9:e56954, "Localized inhibition in the
  Drosophila mushroom body", doi:10.7554/eLife.56954. APL activity and its inhibition are spatially local (somewhat less
  so for inhibition); with the hemibrain, each KC is predicted to inhibit itself via APL more than it inhibits any other
  single KC; APL can inhibit compartments differentially. *Imaging + connectome analysis; Dm.*
- Dm: Prisco, Deimel, Yeliseyeva, Fiala, Tavosanis (2021), *eLife* 10:e74172, "The anterior paired lateral neuron
  normalizes odour-evoked activity in the Drosophila mushroom body calyx", doi:10.7554/eLife.74172. APL makes reciprocal
  synapses on PN boutons and KC dendrites in the calyx; silencing APL makes microglomerular responses larger and more
  variable. *EM + imaging + silencing; Dm.*
- Honeybee: Boitard, Devaud, Isabel, Giurfa (2015), *Front Behav Neurosci* 9:198, doi:10.3389/fnbeh.2015.00198, and
  Devaud et al. (2015) PNAS (below): blocking ionotropic GABA receptors in the *calyx* (not the lobes) impairs reversal
  learning and configural (patterning) learning, while simple discriminations survive. *Pharmacology + behavior; bee.*
  This is the bee analog of "remove inhibition, lose the harder discriminations".

**What breaks behaviorally when sparseness is removed.** The cleanest answer (Lin et al. 2014): fine discrimination
between similar odors fails; coarse discrimination is spared. This matches the prediction that dense codes increase
overlap and hence generalization. Liu & Davis (2009) show the other side: less inhibition can *improve* simple learning
scores, consistent with a trade-off where inhibition buys specificity at some cost to acquisition. In bees, calyx GABA
block spares elemental learning but impairs reversal and patterning. I found no clean experiment showing that
*increasing* sparseness beyond normal harms generalization in behavior; that side of the trade-off is mostly model.

**Strength.** Sparse KC codes: **demonstrated** (ephys/imaging, Dm, locust, bee). Feedback inhibition causes sparseness
and decorrelation: **demonstrated** (Dm, locust). Sparseness needed for fine discrimination: **demonstrated** in one
main Dm study plus bee pharmacology; replication across labs is limited, so call it demonstrated but thinly
replicated. Exact role of local vs global APL inhibition: **debated**/active.

---

## 3. Many output compartments with different learning rules and timescales

**What the insect uses it for.** Storing the same experience several times in parallel with different speeds and
lifetimes, and with opposite valences, so that the animal has fast, labile memories and slow, durable ones at once,
and can weigh them against each other.

**Which part carries it.** The compartment structure: each compartment pairs a DAN type with an MBON type over the same
KC axons. Gamma and alpha'/beta' compartments carry acquisition and short-term memory; alpha/beta are needed for
long-term memory retrieval; MBONs encode valence by which behavior they drive (approach vs avoid).

**Evidence and findings.**
- Aso et al. (2014a), *eLife* 3:e04577, "The neuronal architecture of the mushroom body provides a logic for associative
  learning", doi:10.7554/eLife.04577. Split-GAL4 anatomy: 15 compartments, 21 MBON types, 20 DAN types, with matching
  tiling. *Anatomy; Dm.*
- Aso et al. (2014b), *eLife* 3:e04580, "Mushroom body output neurons encode valence and guide memory-based action
  selection in Drosophila", doi:10.7554/eLife.04580. Activating individual MBON types drives approach or avoidance;
  MBONs from compartments innervated by reward DANs tend to drive avoidance and vice versa, so learning works by
  depressing the KC->MBON drive for the opposite behavior. Behavior combines MBON outputs roughly additively.
  *Activation + silencing + behavior; Dm.*
- Aso & Rubin (2016), *eLife* 5:e16135, "Dopaminergic neurons write and update memories with cell-type-specific rules",
  doi:10.7554/eLife.16135. Pairing odor with optogenetic activation of single DAN types: compartments differ in training
  needed, decay rate, storage capacity, and flexibility to learn new associations; memories form largely in parallel
  and independently, and a short-term memory is not simply converted into a long-term one. As I recall the figures
  (could not open the full text to confirm numbers): PPL1-gamma1pedc writes a memory in one short pairing that decays
  within about a day; PAM-alpha1 needs repeated/extended pairing but its memory lasts and the compartment can hold
  associations for several odors. *Activation + behavior; Dm.*
- Hige, Aso, Modi, Rubin, Turner (2015), *Neuron* 88:985-998, "Heterosynaptic plasticity underlies aversive olfactory
  learning in Drosophila", doi:10.1016/j.neuron.2015.11.003. First direct recording of plasticity at KC->MBON synapses:
  odor paired with gamma1 DAN activation depressed the gamma1 MBON odor response by nearly 80% while the neighboring
  gamma2 MBON was unchanged; plasticity did not require MBON spiking (heterosynaptic, not Hebbian STDP); plasticity
  rules differ by compartment. *Ephys + optogenetics; Dm.*
- Hige, Aso, Rubin, Turner (2015), *Nature* 526:258-262, "Plasticity-driven individualization of olfactory coding in
  mushroom body output neurons", doi:10.1038/nature15396. MBON odor tuning differs between individual flies because of
  experience-dependent plasticity. *Ephys; Dm.*
- Pascual & Préat (2001), *Science* 294:1115-1117, "Localization of long-term memory within the Drosophila mushroom body",
  doi:10.1126/science.294.5544.1115. Flies developmentally lacking alpha/beta lobes (alpha-lobes-absent mutant) have
  normal short-term memory but no long-term memory. *Lesion (developmental) + behavior; Dm.*
- Larva: Eichler et al. (2017) and Saumweber et al. (2018, *Nature Communications*) describe the same compartment logic
  with far fewer cells (on the order of 100-200 KCs per side, about two dozen MBONs). *Connectome + activation; larva.*

**Strength.** Compartmentalized, valence-specific output and parallel memories: **demonstrated** (Dm). Distinct
timescales per compartment: **demonstrated** with artificial (optogenetic) teaching signals; how cleanly this maps onto
natural training: **partly debated**. Additive integration of MBONs: **demonstrated** in simple tests, with
non-additive MBON-MBON interactions also documented (Aso 2014b, hemibrain).

---

## 4. Plasticity rule: depression at active KC->MBON synapses, gated by dopamine, sensitive to timing

**What the insect uses it for.** Assigning value to "what was just smelled/seen" when reinforcement arrives, and, by
reversing timing, learning that a stimulus predicts the *end* of reinforcement (relief) or undoing an association.

**Which part carries it.** Presynaptic KC terminals in each compartment (dopamine receptors Dop1R1 and Dop1R2 on KC
axons, cAMP pathway), the DAN for that compartment, and the MBON as the read-out.

**Evidence and findings.**
- Hige et al. (2015, Neuron; above): odor-then-dopamine depresses KC->MBON transmission, order-dependent.
- Cohn, Morantte, Ruta (2015), *Cell* 163:1742-1755, "Coordinated and compartmentalized neuromodulation shapes sensory
  processing in Drosophila", doi:10.1016/j.cell.2015.11.019. DAN activity tracks the fly's state and actions (not only
  reinforcement) and modulates KC->MBON transmission compartment by compartment; the same odor input can be read out
  differently depending on state. *Imaging; Dm.*
- Handler et al. (2019), *Cell* 178:60-75, "Distinct dopamine receptor pathways underlie the temporal sensitivity of
  associative learning", doi:10.1016/j.cell.2019.05.040. KC activity *before* dopamine depresses KC->MBON synapses
  (via Dop1R1-Gs-cAMP, a coincidence detector); dopamine *before* KC activity potentiates them (via Dop1R2-Gq-Ca2+, an
  order detector). Behaviorally, odor associations can be written and reversed trial by trial depending on timing.
  Bidirectional, timing-dependent plasticity is shared across gamma-lobe compartments. *Imaging + genetics + behavior; Dm.*
- Locust: Cassenaer & Laurent (2007), *Nature* 448:709-713, Hebbian STDP at KC->beta-lobe neuron synapses, and Cassenaer
  & Laurent (2012), *Nature* 482:47-52, octopamine makes STDP conditional on reinforcement. *Ephys; locust.* (Locust
  rule is spike-timing based; Dm rule is mainly dopamine-timing based and does not need postsynaptic spikes. This is a
  real species difference or a difference of preparation; treat as unresolved.)

**Strength.** Dopamine-gated depression of active KC->MBON synapses: **demonstrated** (Dm). Bidirectional timing rule:
**demonstrated** in one main study with mechanism; breadth across all compartments **partly open**.

---

## 5. Novelty and familiarity

**What the insect uses it for.** Detecting that a stimulus is new (alerting, exploration) and turning that signal down
as the stimulus becomes familiar, without any reward or punishment.

**Which part carries it.** MBON-alpha'3 (and its DAN, PPL1-alpha'3) for novelty; repetition depresses the alpha'/beta'
KC -> MBON-alpha'3 synapses through dopamine. Odor pre-exposure also writes a short-lived memory elsewhere in the MB.

**Evidence and findings.**
- Hattori et al. (2017), *Cell* 169:956-969, "Representations of novelty and familiarity in a mushroom body
  compartment", doi:10.1016/j.cell.2017.04.028. Novel odors strongly drive MBON-alpha'3; responses fall with repeated
  exposure to the same odor (odor-specific) and recover with time; the suppression needs PPL1-alpha'3 dopamine and sits
  at the KC->MBON synapse. Activating MBON-alpha'3 evokes an alerting response; silencing it abolishes the alerting
  response to novel odors. A second MBON type rises with familiarity. *Imaging + silencing + activation + behavior; Dm.*
- Dasgupta, Sheehan, Stevens, Navlakha (2018), *PNAS* 115:13093-13098, "A neural data structure for novelty detection":
  reads this as a Bloom-filter-like structure. *Model-only.*
- Jacob, Vargas-Gutierrez, Okray, Vietti-Michelina, Felsenberg, Waddell (2021), *Current Biology* 31:3490-3503, "Prior
  experience conditionally inhibits the expression of new learning in Drosophila", doi:10.1016/j.cub.2021.05.056. Odor
  pre-exposure writes a short-lived aversive memory that, in a context-dependent way, masks a later appetitive memory
  for the same odor (latent inhibition). The interference is at expression, not acquisition. *Silencing + behavior; Dm.*
- Honeybee: latent inhibition is well documented behaviorally; I did not find a bee study localizing a novelty signal to
  a specific MB output comparable to MBON-alpha'3. Honeybee MB output neurons do change odor responses with learning
  (Strube-Bloss, Nawrot, Menzel 2011, *J Neurosci* 31:3129-3140, doi:10.1523/JNEUROSCI.2583-10.2011; *ephys; bee*).

**Strength.** Odor-specific familiarity signal in one MB compartment that drives behavior: **demonstrated** (Dm, one
main study). Generalization to other insects: **not shown** at this resolution.

---

## 6. Reward prediction error and memory re-evaluation

**What the insect uses it for.** Learning only as much as a stimulus is surprising, stopping when prediction matches
outcome, and updating memories when expectations are violated (omitted reward or punishment).

**Which part carries it.** Not a single global RPE signal. MBON -> DAN feedback (direct and via intermediate neurons)
lets learned MBON output change future DAN activity; different DAN types carry reinforcement, state and motor signals.

**Evidence and findings.**
- Felsenberg, Barnstedt, Cognigni, Lin, Waddell (2017), *Nature* 544:240-244, "Re-evaluation of learned information in
  Drosophila", doi:10.1038/nature21716. When a reward memory is retrieved without reward, extinction requires MBONs in
  the alpha/alpha' lobes that drive punishing DANs in neighboring compartments, writing an opposing memory; when retrieval
  is followed by reward, reconsolidation needs MBON-gamma2alpha'1 and recruits DANs in the same compartment. Authors
  interpret the MBON->DAN recurrence as computing a prediction-error-like signal. *Silencing + behavior; Dm.*
- Zhao, Widmer, Diegelmann, Petrovici, Sprecher, Senn (2021), *Scientific Reports* 11:6795, "Predictive olfactory
  learning in Drosophila", doi:10.1038/s41598-021-85841-y. Conditioning designs (varying shock strength and training)
  show acquisition saturates at a level set by the reinforcer, as an error-driven rule predicts and a pure correlational
  rule does not. *Behavior + model; larva/adult (as reported).*
- Eschbach, Fushiki et al. (2020), *Nature Neuroscience* 23:544-555, "Recurrent architecture for adaptive regulation of
  learning in the insect brain", doi:10.1038/s41593-020-0607-9. Larval connectome of everything upstream of DANs: a
  multilayer recurrent network with extensive MBON -> DAN feedback that links appetitive and aversive systems; plus
  functional and modeling work showing feedback changes DAN responses after learning. *Connectome + activation + model;
  larva.*
- Jiang & Litwin-Kumar (2021), *PLOS Computational Biology* 17:e1009205, "Models of heterogeneous dopamine signaling in
  an insect learning and memory center", doi:10.1371/journal.pcbi.1009205. With realistic dopamine-gated plasticity and
  MBON->DAN feedback, diversely tuned DANs can solve reversal, extinction, second-order and other tasks; DANs need not
  carry a scalar global RPE. *Model-only.*
- Cohn et al. (2015, above): DANs also carry state and movement signals. *Imaging; Dm.*

**Strength.** Memory updating by expectation violation using MBON->DAN loops: **demonstrated** (Dm silencing). Whether
DAN activity is a true RPE in the mammalian sense (graded, signed, transferring to cues): **debated**; direct
recordings show some predictive changes but heterogeneous signals.

---

## 7. Extinction and reversal

**What the insect uses it for.** Coping with changing contingencies (a flower that stopped rewarding, a location that
became dangerous) without erasing the original memory.

**Which part carries it.** In Dm, a *second, opposite-valence memory* written in another compartment, with the two
integrated at MBONs that direct avoidance or approach. In bees, GABAergic feedback into the calyx is needed for
reversal.

**Evidence and findings.**
- Felsenberg et al. (2018), *Cell* 175:709-722, "Integration of parallel opposing memories underlies memory extinction",
  doi:10.1016/j.cell.2018.08.021. Omitting an expected punishment writes an appetitive extinction memory (gamma5/beta'2
  reward DANs implicated) alongside the original aversive memory; imaging shows both traces coexist, and EM supports
  convergence of the two pathways onto avoidance-directing MBONs. *Imaging + silencing + EM + behavior; Dm.*
- Felsenberg et al. (2017, above): reward-memory extinction via an opposing aversive memory. *Dm.*
- Handler et al. (2019): reversal of timing reverses the sign of plasticity, enabling trial-by-trial rewrite in Dm.
- Honeybee: Boitard et al. (2015): calyx ionotropic GABA block impairs olfactory reversal learning while two
  successive simple discriminations remain intact. *Pharmacology + behavior; bee.* Devaud et al. (2015) PNAS: same
  manipulation impairs patterning.

**Strength.** Extinction as an additional opposing memory, not erasure: **demonstrated** (Dm). Bee reversal needs MB
calyx inhibition: **demonstrated** pharmacologically, cellular identity of the feedback neurons **not directly shown**.

---

## 8. Capacity, necessity, and navigation

### 8a. How many associations does a fly actually learn and keep?

**What is known.** Very little behaviorally. Standard assays use two odors (CS+ and CS-), occasionally a few more in
sequential or reversal designs. I found no behavioral experiment that measures how many distinct odor-value
associations one fly holds at once. Aso & Rubin (2016) report that compartments differ in "storage capacity" for
multiple odors, but in a few-odor regime. Sequential learning shows interference: new learning, latent inhibition
(Jacob et al. 2021) and active forgetting (e.g., Rac1/dopamine-dependent forgetting, Shuai et al. 2010 *Cell*) all
limit retention. Long-term memory needs spaced training and protein synthesis and lives in alpha/beta-dependent
circuits (Pascual & Préat 2001).

Bees and ants plainly learn many more items (dozens of odors over a foraging life; many panoramic views along routes),
and they have one to two orders of magnitude more KCs. Capacity claims in the thousands come from models
(Litwin-Kumar 2017; Babadi & Sompolinsky 2014; navigation models), not from behavior.

**Strength.** Theoretical capacity large: **model-only**. Measured fly capacity: **unknown** (a real gap).

### 8b. Is the MB needed for simple learning or only for discrimination and context?

- Dm olfactory learning: chemical ablation of KC precursors with hydroxyurea abolishes associative odor learning while
  sparing innate odor responses (de Belle & Heisenberg 1994, *Science* 263:692-695, doi:10.1126/science.8303280). *Lesion;
  Dm.* Silencing KC output (Shibire-ts) blocks retrieval in many studies. **Demonstrated** for olfactory learning.
- Dm visual learning in the flight simulator survives MB ablation (Wolf et al. 1998, *Learning & Memory* 5:166-178),
  but generalizing a visual memory across a change of context needs the MB (Liu et al. 1999, *Nature* 400:753-756,
  doi:10.1038/23456). In walking-fly visual assays with sugar/shock, the same DANs and partly overlapping KC sets are
  required (Vogt et al. 2014, *eLife* 3:e02395, doi:10.7554/eLife.02395). So for vision, MB necessity depends on the
  assay. **Debated.**
- Honeybee: procaine silencing of the MB leaves elemental odor discrimination (A+ vs B-) intact but abolishes positive
  and negative patterning (Devaud et al. 2015, *PNAS* 112:E5854-E5862, doi:10.1073/pnas.1508422112). Earlier
  hydroxyurea-ablated bees (Malun et al. 2002) could still learn simple olfactory associations. *Lesion/silencing; bee.*
  Interpretation: in the bee, simple elemental learning can run elsewhere (antennal lobe/lateral horn plasticity), while
  the MB is needed for non-elemental problems. Note the contrast with Dm, where even simple odor learning needs KCs.
  **Demonstrated in bee, species difference real but under-explained.**

### 8c. Ant navigation

**What the insect uses it for.** Storing the views experienced along learned routes and to the nest/feeder, then
judging the familiarity of the current view to steer (visual homing and route following). Path integration and innate
visual responses are handled elsewhere (central complex and others).

**Evidence.**
- Buehlmann, Wozniak, Goulard, Webb, Graham, Niven (2020), *Current Biology* 30:3438-3443, "Mushroom bodies are required
  for learned visual navigation, but not for innate visual behavior, in ants", doi:10.1016/j.cub.2020.07.013. Wood ants
  (*Formica rufa*) trained to a feeder at a fixed angle to a visual cue; procaine in the MB calyx made them lose the
  learned heading and revert to innate attraction to the cue; unilateral lesions on either side did it; monocular
  occlusion did not; naive ants' innate orientation was unaffected. *Lesion (pharmacological) + behavior; ant.*
- Kamhi, Barron, Narendra (2020), *Current Biology* 30:3432-3437, "Vertical lobes of the mushroom bodies are essential for
  view-based navigation in Australian *Myrmecia* ants", doi:10.1016/j.cub.2020.06.030. Procaine in the vertical lobe
  impaired retrieval of view memories needed to head home. *Lesion (pharmacological) + behavior; ant.*
- Models (Ardin, Peng, Mangan, Lagogiannis, Webb 2016, *PLOS Comput Biol* 12:e1004683, "Using an insect mushroom body
  circuit to encode route memory in complex natural environments") show a KC-MBON familiarity network with
  depression at active synapses can store many route views and support route following. *Model-only.*

**Strength.** MB needed for learned (not innate) visual navigation in ants: **demonstrated** (two species, procaine,
2020). Large view capacity and familiarity-based steering mechanism: **model-only**, consistent with the lesions.

---

## 9. Honest limits: what the MB is not needed for, and open debates

- **Innate behavior** (innate odor attraction/aversion, innate visual orientation) does not need the MB: Dm
  hydroxyurea flies keep innate odor responses (de Belle & Heisenberg 1994); ants keep innate cue attraction
  (Buehlmann 2020). The lateral horn and other circuits carry innate valence.
- **Some learning runs without it**: flight-simulator visual, tactile and motor learning in Dm (Wolf 1998); elemental
  olfactory learning in honeybees (Devaud 2015; Malun 2002). Path integration in ants is not an MB function.
- **The MB is not a pure memory store.** DAN and MBON activity also reflect internal state, locomotion and hunger
  (Cohn 2015); MB output is modulated by state, so the "same memory" can be expressed differently.
- **Randomness is partial.** Hemibrain/FAFB show biased sampling of food-odor PNs and KC-class-specific inputs; whether
  this matters for learning in general is debated (Zheng 2022 model says it slightly hurts generic discrimination).
- **Single-study load-bearing results.** Sparseness -> fine discrimination (Lin 2014), novelty in alpha'3 (Hattori
  2017) and timing-dependent bidirectional plasticity (Handler 2019) each rest mainly on one study with strong methods.
- **RPE**: whether DANs encode a scalar RPE is debated; models show heterogeneous DANs plus feedback suffice.
- **Capacity**: no behavioral measure of how many associations a fly stores; capacity statements are theoretical.
- **Species differences**: Dm needs KCs even for simple odor learning; bees do not. Locust plasticity looks Hebbian
  (spike-timing), Dm plasticity looks heterosynaptic (dopamine-timing).

---

## 10. Functional summary for an engineer

The properties the biology actually supports, with the conditions under which each matters.

1. **Random sparse expansion as a key generator.** A fixed, untrained, random-like projection from a few tens of
   input channels to a large layer (40x expansion in Dm, more in bees), with small fan-in (about 5-7) and a high
   threshold, gives each stimulus its own small set of active units. *Matters when* stimuli are arbitrary and not known
   in advance, inputs are dense and correlated, and later learning must attach a label to any of them. *Evidence:*
   anatomy demonstrated; necessity for learning inferred; optimality model-only. Biology adds a modest bias toward
   ecologically important inputs, so "mostly random plus a prior" is the honest description.

2. **Global feedback inhibition fixes the active fraction (a few percent).** One inhibitory unit pools the whole layer
   and scales inhibition with total activity, so code size is roughly constant across stimulus intensity and mixture
   size. *Matters when* stimuli are similar (fine discrimination) and intensities vary; removing it spares easy
   discriminations but breaks hard ones (Dm), and breaks reversal/configural learning (bee). *Evidence:* demonstrated,
   thinly replicated. Trade-off: sparser codes give specificity at some cost in acquisition and generalization.

3. **Learning is a one-layer, sign-specific weight change at active synapses, gated by a teaching signal.** Only
   synapses from currently active key units to the output are changed, mostly by *depression* of the pathway for the
   opposite action. No backpropagation, no change to the expansion layer. *Matters when* labels (valence) arrive at the
   time of the stimulus; it supports one-shot learning in fast compartments. *Evidence:* demonstrated (Dm ephys).

4. **Several parallel readouts with different learning rates and lifetimes over the same keys.** Fast-write/fast-decay
   and slow-write/long-lasting stores coexist, each with its own teacher; behavior sums them. Short-term memory is not
   simply copied into long-term memory. *Matters when* some contingencies are transient and others stable, and when
   training is one-shot vs repeated or spaced. *Evidence:* demonstrated with artificial teaching signals in Dm.

5. **Order/timing-sensitive, bidirectional updates.** Stimulus-then-teacher depresses; teacher-then-stimulus
   potentiates. This lets one teaching event both write and undo associations depending on order. *Matters when*
   reinforcement can precede or follow cues (relief learning, correcting a mistaken association). *Evidence:*
   demonstrated in Dm (one main study with mechanism).

6. **Unlabeled familiarity as a by-product of the same rule.** Repeated exposure with no reward depresses the active
   synapses onto a dedicated "novelty" readout, so its output falls with familiarity, odor-specifically. *Matters when*
   there are no labels and the system must flag new inputs (exploration, alerting) or judge "seen this view before"
   (ant navigation). *Evidence:* demonstrated (Dm alpha'3; ant MB lesions for view memory); capacity claims model-only.

7. **Updating by adding opposite memories, driven by output-to-teacher feedback.** When outcome differs from what the
   stored memory predicts, outputs drive teachers of the opposite sign, writing a competing memory rather than erasing
   the old one; behavior integrates both. This yields error-limited learning (stops when prediction matches outcome),
   extinction and reversal. *Matters when* contingencies change and old knowledge may become valid again (spontaneous
   recovery). *Evidence:* demonstrated in Dm; scalar RPE interpretation debated.

8. **Where it does *not* help.** Innate responses, path integration, and (in bees) simple elemental associations work
   without the MB. Its distinct contribution grows with the number of stimuli, their similarity, the need for
   non-elemental (configural/contextual) discrimination, and the need to keep many arbitrary stimulus-value pairs.
   Real capacity in behavior is unmeasured in flies; the only firm numbers are anatomical. Expect the circuit to be a
   cheap, fast associative lookup and familiarity detector, not a general reasoner.
