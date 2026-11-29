# Na model check: does `pb_mace_v2` average out the Na grid error of its labels?

Claim: `docs/claims.md` ID-4. Background: `docs/na-label-grid-error.md` (diagnosis) and
`docs/na-relabel.md` (q1 check).

## Question
On interface-1np frames, are the `pb_mace_v2` Na forces closer to the converged labels
(Na q9 at 2000/70) than to the legacy 700/70 labels the model was trained on?

A "yes" means the model averages out most of the Na grid (egg-box) error in its training
labels. Relabelling the dataset would then not be needed to fix the model's Na forces.

## Background
Agent's literature review, 2026-11-29. It is not a formal bibliographic check; entries
enter `docs/references.bib` only after a Crossref/arXiv check.
- The grid error depends on the atoms' absolute positions relative to the grid.
  - Models built on relative positions cannot represent it, so it acts as label noise.
  - Beck and Marsalek (arXiv:2603.20451, water in CP2K): "the models will smooth over most
    of this added noise". Their noise was small.
- In GPW, Na q9 forces converge only at very high cutoffs.
  - O'Neill et al. (arXiv:2311.01527) used 1200 Ry.
  - Hetzel and Stein (ChemPhysChem 27, e70385, 2026; MACE, aqueous NaCl) did not reach
    converged Na forces with GPW "at several thousand Ry". They recomputed a subset with
    GAPW at 2000 Ry and found a converged cutoff "critical for achieving stable MLP-based
    simulations".
- A MACE model trained long enough on noisy labels fits them, and its error against the
  clean reference grows (Lam et al., J. Chem. Phys. 165, 144116, 2026, Fig. 3).
- Whether `pb_mace_v2` averaged out or learned the Na noise is not known. This check
  measures it without new DFT.

## Design
- **Frames.** The 12 frames of the q1 check (`runs/na-q1-check`; train split,
  interface-1np, strata EQ, N3, W4, TS). All 12 q9-c2000 points pass the q1-check state
  test.
- **Labels.**
  - REF = the legacy 700/70 labels the model was trained on, verbatim from
    `consolidado/todos.xyz`.
  - C2K = Na q9 at 2000/70, from the q1-check setting q9-c2000 (job 4418).
- **Model.** `pb_mace_v2` (`runs/pb_mace_v2/MACE_models/pb_mace_v2.model` on SDumont), the
  MLMD model. It is evaluated only; nothing is trained.
- **Evaluation.** `scripts/prep_mace_eval.py`: `mace_eval_configs`, float64, 1 GPU.
- **Label error L** (REF vs C2K, no model involved), measured on neumann on 2026-11-29
  before the rule was written: Na 373.9, O 28.8, Fe 18.0, N 2.3, C 1.8, H 0.3 meV/Å.
- **Limits.**
  - These are training frames. A model that memorised its labels scores "no" here even
    if it does better on new frames, so a "yes" is the stronger statement.
  - 12 frames of one system: 96 Na atoms, 288 force components.
  - Energies are reported only.

## Reading rule (fixed 2026-11-29, before the model is evaluated)
- **Metric.** Per element, over all force components of the frames (meV/Å):
  - A = RMS(F_MACE − F_C2K);
  - B = RMS(F_MACE − F_REF);
  - L = RMS(F_REF − F_C2K);
  - r = A / L.
- **Checks.** A failure makes the check inconclusive.
  - The eval and frame files match: frame count, species, positions within 1e-6 Å.
  - L_Na ≥ 100 meV/Å, so there is a label error to remove.
- **Verdict.**
  - **yes** (the model removes most of the Na label error): r_Na ≤ 0.5 and A_Na < B_Na.
  - **no** (the model keeps most of it): r_Na ≥ 0.8.
  - **inconclusive**: otherwise.
- **Reported only.**
  - A, B, L and r for every element.
  - A, B, L and r of Na per stratum.
  - β = Σ (F_MACE − F_C2K)·(F_REF − F_C2K) / Σ |F_REF − F_C2K|² per element: 1 means the
    model follows the label error, 0 means it ignores it.
  - Per-frame energies relative to the frame mean, and D(X, Y) = max |ΔE_X − ΔE_Y| (meV)
    for the three pairs.
- **What follows.** This is a plan, not part of the verdict.
  - yes: no full relabel for the Na forces.
  - no: converged labels for a subset of Na frames, plus fine-tuning, proposed with its
    own rule.
  - inconclusive: the owner decides.

## How to run
1. On neumann, with a clean tree:
   `python3 scripts/prep_na_model_check.py runs/na-q1-check
   ~/prussian-blue/cubo/dataset/consolidado/todos.xyz data/consolidado.sha256
   data/na-model-check`
   - It writes `data/na-model-check/{frames.xyz, info.json, SHA256SUMS}`.
   - It checks the legacy checksum and, per frame, the legacy energy, the positions and the
     forces against the q1 check run.
   - Tests: `tests/test_prep_na_model_check.py`.
2. The owner copies `data/na-model-check/` to SDumont `data/`.
3. On SDumont, with a clean tree:
   `scripts/prep_mace_eval.py runs/pb_mace_v2/MACE_models/pb_mace_v2.model
   data/na-model-check/frames.xyz --name na-model-check-v2 --partition sequana_gpu_dev`
   - Ask before submitting.
4. Analysis: `python3 src/na_model_check.py runs/na-model-check-v2/eval.xyz
   data/na-model-check/frames.xyz runs/na-model-check-v2/analysis`
   - Tests: `tests/test_na_model_check.py`.

## Results
- Run 2026-11-29 on SDumont: job 11763175 (`sequana_gpu_dev`, 1 V100, float64, 192 s),
  run dir `runs/na-model-check-v2` prepared at `de60cb6` (adds `--exclude sdumont8042`,
  the `sdumont.yaml` rule for GPU jobs). Registered: `results/na-model-check-v2/`.
- Verdict by the rule: **yes** (r_Na 0.169 ≤ 0.5 and A_Na 63.0 < B_Na 364.2 meV/Å; L_Na
  373.9). Na per stratum r: EQ 0.136, N3 0.104, TS 0.223, W4 0.189; β_Na 0.040. Full
  tables in `analysis/forces.tsv` and `energies.tsv`; claim ID-4.
- Reported only: D(MACE, C2K) 105.8, D(MACE, REF) 104.7, D(REF, C2K) 21.3 meV.
