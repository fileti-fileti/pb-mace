# Claims

A number that is not here is not stated. Status: final, provisional or pending; add
"negative" when the result went against the hypothesis. The rule is fixed before the
result and never changed afterwards; a changed rule makes a new claim.

```
### ID-1. <the claim, as a question or a statement> (status)
- Rule, fixed before the result: ...
- Numbers: copied from the registered files or from a report script run on them, never from memory
- Reading: what the rule says the numbers mean
- Limits: seeds, sizes, what was not tested
- Evidence: results/<name>/ and the command that prints the table
- Method: link to the doc section. Jobs: IDs. Cost: from the ledger
```

### ID-1. Test errors of the MACE model `pb_mace_v1` on the `consolidado/` test split (pending)
- Rule, fixed before the result (2026-11-17, `docs/mace-training.md`): RMSE and MAE of
  forces (meV/Å) and energy (meV/atom) on `test.xyz`, overall, per `config_type` and per
  element; descriptive, no yes/no threshold (owner's option (b)); fitness for the MLMD is
  decided by the RDF claim of `docs/rdf-mlmd-vs-aimd.md`.
- Numbers: pending
- Reading: pending
- Limits: one seed; test frames come from the same AIMD runs as the training frames
  (split by groups), so the test measures interpolation within these runs, not transfer.
  `test.xyz` has one group (11–20 frames) per config_type for 12 of the 20 types and no
  frame of cubo222, interface_aimd, interface_longa, vacancia_P1 or the TS windows
  (interface_W4aTS, _W4aTSr, _W4bTS, _W4bTSr) (`data/consolidado/frames.tsv`, checked
  2026-11-17, before the test evaluation): per-type errors are single-window estimates,
  and there is no test error for cubo222 or the interface-1 AIMD.
- Evidence: pending
- Method: `docs/mace-training.md`. Jobs: pending. Cost: pending

### ID-2. Test errors of the MACE model `pb_mace_v2` on the `consolidado/` test split (pending)
- Rule, fixed before the result (2026-11-18, `docs/mace-training.md`, pb_mace_v2): as
  ID-1: RMSE and MAE of forces (meV/Å) and energy (meV/atom) on `test.xyz`, overall, per
  `config_type` and per element; descriptive, no yes/no threshold.
- Numbers: pending
- Reading: pending
- Limits: as ID-1. v2 continues v1 (same seed and data), so v1 and v2 are not independent
  models. Which of the two goes to the MLMD is fixed by the validation loss, not by the
  test (`docs/mace-training.md`, pb_mace_v2).
- Evidence: pending
- Method: `docs/mace-training.md` (pb_mace_v2). Jobs: pending. Cost: pending

### ID-3. Does MLMD with `pb_mace_v2` reproduce the AIMD first-shell structure of cubo-puro, cubo222 and interface-1? (pending)
- Rule, fixed before any MLMD run (2026-11-19, `docs/rdf-mlmd-vs-aimd.md`; owner: "ok, no
  rascunho"; σ changed the same day, before any MLMD run, owner: "ok, faça tudo e estime a
  duracao do teste"): per pair, r1 (first-peak position; tolerance 0.05 Å) and n1
  (coordination number at the AIMD's first minimum; tolerance 5 % of the AIMD value); Δ =
  registered AIMD value − mean of 5 MLMD replicas, each as long as the AIMD; σ = s·sqrt(1
  + 1/5), s = spread of the replicas; yes if |Δ| + 2σ ≤ tolerance, no if |Δ| − 2σ >
  tolerance, otherwise inconclusive. One verdict per group (framework, water, Na) and
  system; a replica that loses atoms or gives non-finite values makes its system "no". g1
  (peak height) reported without a verdict.
- Numbers: pending
- Reading: pending
- Limits: frames of these AIMD runs are in the training set (reproduction, not transfer),
  and the MLMD starts from one of them; trajectories at 400/60, labels at 700/70; short
  AIMD (5–12 ps); σ has no floor from the AIMD's own error; CP2K grid (egg-box) error on
  Na in the labels and in the AIMD (limit 7 of the doc): Na dynamics not tested.
- Evidence: pending
- Method: `docs/rdf-mlmd-vs-aimd.md`. Model: `pb_mace_v2.model` (sha256
  0a38794dfde8bdf5de835c3a45e40b35b8bbdecbd5992c2dfb7ee57575c7f2f8), LAMMPS file
  `pb_mace_v2.model-lammps.pt` (sha256
  1bec51806daf555a8a12ff0cb0852a3507398372e3100f596dd0418c25ef45b0). Jobs: pending.
  Cost: pending

### ID-4. Are the `pb_mace_v2` Na forces closer to the converged labels (Na q9, 2000/70) than to its legacy 700/70 training labels? (final)
- Rule, fixed before the model is evaluated (2026-11-29, `docs/na-model-check.md`; owner:
  "Escreve o teste agora"): per element over the 12 q1-check frames, A = RMS(F_MACE −
  F_C2K), B = RMS(F_MACE − F_REF), L = RMS(F_REF − F_C2K), r = A / L; checks: eval and
  frame files match, L_Na ≥ 100 meV/Å; yes if r_Na ≤ 0.5 and A_Na < B_Na, no if r_Na ≥
  0.8, otherwise inconclusive.
- Numbers (`results/na-model-check-v2/analysis/forces.tsv`, `verdict.json`): checks passed
  (eval and frames match; L_Na 373.9 ≥ 100 meV/Å). Na, 288 components: A 63.0, B 364.2,
  L 373.9 meV/Å, r 0.169 (β 0.040, reported). Na per stratum, r: EQ 0.136, N3 0.104, TS
  0.223, W4 0.189. Reported only: energy D(MACE, C2K) 105.8, D(MACE, REF) 104.7, D(REF,
  C2K) 21.3 meV.
- Reading: yes (`verdict.json`: "r_Na <= 0.5 and A_Na < B_Na"): on these 12 frames the
  model's Na forces are much closer to the converged labels than to its training labels;
  it does not follow the Na grid error. The plan for "yes" in the doc (no full relabel for
  the Na forces) is the owner's decision. MD stability is not tested here (ID-3).
- Limits: 12 training frames of interface-1np (memorisation favours "no"); one model;
  forces only (energies reported without a verdict).
- Evidence: `results/na-model-check-v2/` (`analysis/*`, `run_info.json`);
  `cat results/na-model-check-v2/analysis/forces.tsv` prints the table.
- Method: `docs/na-model-check.md`. Model: `pb_mace_v2.model` (sha256
  0a38794dfde8bdf5de835c3a45e40b35b8bbdecbd5992c2dfb7ee57575c7f2f8). Jobs: 11763175
  (SDumont, `sequana_gpu_dev`, 1 V100). Cost: 192 s elapsed (ledger; SDumont cost unit
  unknown)

### ID-5. Does the water of the thick PB(100) slab (17.5 Å per side) reach bulk behaviour, and from which distance D? (withdrawn)
- Withdrawn 2026-12-02, before any run: the v3 model does not fit the 4×4 on one V100
  (`docs/mace-v3.md`, Results, C5). Replaced by ID-7, the same rule on the 3×3.
- Rule, fixed before any MLMD of these systems (2026-11-29, `docs/slab-thick.md`; owner:
  "(b) pode seguir em frente e gerar a slab"): `slab100-thick-4x4`, both replicas, first
  20 ps discarded; central band d ∈ [12.5, 17.5] Å from the outermost Fe plane;
  inconclusive if the block error of the band's mean O density exceeds 1% of ρ_ref
  (0.03330 Å⁻³); yes if the band's mean ρ_O is within ±2% of ρ_ref, |⟨cos θ⟩| ≤ 2 block
  errors in every 1 Å window, and the band's O–O RDF has r1 within 0.05 Å and n1 within 5%
  of the `water-bulk` MLMD; no otherwise. D reported (every 1 Å window beyond it within
  ±5% in density and within noise in orientation).
- Numbers: pending
- Reading: pending
- Limits: the model is not fixed yet; NVT at the training-water density; one build (seed
  20261129); 2 replicas.
- Evidence: pending
- Method: `docs/slab-thick.md`. Jobs: pending. Cost: pending

### ID-6. Does MLMD with the v3 model stay stable on the ID-3 systems? (pending)
- Rule, fixed before any v3 training (2026-11-30, `docs/mace-v3.md`, Reading rules; owner:
  "Vamos fazer tudo como recomendado", 2026-11-29):
  - Systems and protocol: the ID-3 MLMD protocol, with only the model changed to the LAMMPS
    file of our v3 head (`configs/mlmd/pb_mace_v2_rdf.json`): cubo-puro, cubo222 and
    interface-1, 5 replicas each, seeds 1001–1005, the same lengths, timesteps and thermostat.
  - Verdict: **yes** if 0 of 15 replicas lose atoms or give non-finite values; **no** if 2
    or more do; **inconclusive** if exactly 1.
  - Reported only: per element pair, the fraction of frames below the training NN range;
    the minimum distances at the Fe56 site.
- Guards for using v3 in the slab (validation split only; not part of the verdict):
  - G1: force RMSE on `valid.xyz` ≤ 80.82 meV/Å, i.e. 1.1 × v2's 73.476
    (`results/pb-mace-v2-valid/`).
  - G2: the Na model check (ID-4 method) gives r_Na ≤ 0.5.
- Numbers: pending
- Reading: pending
- Limits:
  - one seed;
  - the v3 variant (E0s A or B) is chosen by the C3 smoke-run rule of `docs/mace-v3.md`
    before the full training;
  - reproduction systems (the AIMD runs behind training frames), not the slab;
  - stability within the ID-3 lengths only (5.5–13 ps per replica).
- Evidence: pending
- Method: `docs/mace-v3.md`, ADR-0018. Jobs: pending. Cost: pending

### ID-7. Does the water of the thick PB(100) slab, 3×3 (17.5 Å per side), reach bulk behaviour, and from which distance D? (pending)
- Rule, fixed before any MLMD of this system (2026-12-02, `docs/slab-thick.md`; owner: "sim,
  prossiga", closing C5): the ID-5 rule with `slab100-thick-3x3` (3699 atoms,
  30.261 × 30.261 × 50.295 Å) in place of the 4×4. Both replicas, first 20 ps discarded;
  central band d ∈ [12.5, 17.5] Å from the outermost Fe plane; inconclusive if the block
  error of the band's mean O density exceeds 1% of ρ_ref (0.03330 Å⁻³); yes if the band's
  mean ρ_O is within ±2% of ρ_ref, |⟨cos θ⟩| ≤ 2 block errors in every 1 Å window, and the
  band's O–O RDF has r1 within 0.05 Å and n1 within 5% of the `water-bulk` MLMD; no
  otherwise. D reported (every 1 Å window beyond it within ±5% in density and within noise
  in orientation).
- Model: v3 (ADR-0018), its float32 LAMMPS export, only if ID-6 is yes and G1, G2 pass;
  `water-bulk` with the same model and dtype.
- Numbers: pending
- Reading: pending
- Limits: NVT at the training-water density; one build (seed 20261129); 2 replicas; 3×3
  lateral size (lateral convergence not tested); float32.
- Evidence: pending
- Method: `docs/slab-thick.md`; `docs/mace-v3.md`, C5. Jobs: pending. Cost: pending

### ID-8. Does the multihead replay (C1) keep v3b's validation force RMSE above v1's, and is the model stable on interface-1 without it? (pending)
- Rule, fixed before any ablation run (2026-12-08, `docs/v3-ablations.md`; plan: owner,
  2026-12-06, "ok. para esse plano, vamos esperar"):
  - A2 = `pb_mace_v3b` without replay (naive fine-tuning; same foundation, E0s, scheduler,
    data and seed), 150 epochs (`configs/mace/pb_mace_a2.yaml`).
    - Correction, 2026-12-09 (owner "ok"; before any A2 epoch was read): A2 also keeps
      v3b's loss, `universal` (Huber, δ 0.01), which MACE imposes in multihead mode
      (`mace/cli/run_train.py:383`, MACE 0.3.15); the first A2 config had `weighted`. The
      rule is unchanged.
  - R(run, N): head-`Default` validation force RMSE of the epoch with the lowest
    head-`Default` validation loss among the first N epochs (MACE log).
    G = R(v3b, 150) − R(v1, 150) = 116.45 − 99.83 = 16.62 meV/Å (logs of
    `runs/pb_mace_v{1,3b}/`; reprinted from the registered logs before the reading);
    f = (R(v3b, 150) − R(A2, 150)) / G.
  - Q1 (replay): **yes** if f ≥ 2/3 (R(A2, 150) ≤ 105.37 meV/Å); **no** if f ≤ 1/3
    (R(A2, 150) ≥ 110.91 meV/Å); otherwise **inconclusive**. (Typo fixed 2026-12-09,
    before any A2 result: G read 16.61; both bounds were computed with 16.62.)
  - Q2 (stability): A2's model on interface-1, protocol of the v3 epoch-71 preview
    (`docs/mace-v3.md`; 5 replicas, seeds 1001–1005, 5.5 ps, 350 K): **yes** if 0 of 5
    replicas lose atoms or give non-finite values; **no** if 2 or more; **inconclusive** if
    exactly 1.
  - A1 (`weight_pt_head` 0.1, otherwise v3b, 150 epochs) runs only if Q2 is not yes; it is
    read by the same rules, with R(A1, 150) in place of R(A2, 150).
- Numbers: pending
- Reading: pending
- Limits:
  - one seed per run; 150 epochs (v1 was still falling there);
  - unequal optimizer steps per epoch: v3b 5777 (replay included), v1 and A2 1277;
  - v1 differs from A2 in four factors (foundation, E0s, scheduler, loss), so "no" on Q1
    does not tell which of them matters (ID-9 tests the loss);
  - Q2: one system, 5 replicas of 5.5 ps; reproduction, not transfer.
- Evidence: pending
- Method: `docs/v3-ablations.md`. Jobs: pending. Cost: pending

### ID-9. Without replay, does v3b's Huber force loss keep the validation force RMSE above v1's, and is a model trained with the MSE loss stable on interface-1? (pending)
- Rule, fixed before any A3 run and before any A2 or A3 epoch was read (2026-12-09,
  `docs/v3-ablations.md`, Q3; owner, on the proposal: "ok, prepara os diffs"):
  - A3 = A2 (ID-8) with `loss: weighted` (MSE, as v1 and v2), 150 epochs
    (`configs/mace/pb_mace_a3.yaml`). A2 has `universal` (Huber, δ 0.01), as v3b.
  - R(run, N) and G = 16.62 meV/Å as in ID-8; g = (R(A2, 150) − R(A3, 150)) / G.
  - Q3 (loss): **yes** if g ≥ 2/3 (R(A2, 150) − R(A3, 150) ≥ 11.08 meV/Å); **no** if
    g ≤ 1/3 (difference ≤ 5.54 meV/Å, negative included); otherwise **inconclusive**.
  - Stability, only if Q3 is yes: A3's model by the ID-8 Q2 protocol (5 replicas, seeds
    1001–1005, 5.5 ps, 350 K, interface-1): **S-yes** if 0 of 5 replicas lose atoms or give
    non-finite values; **S-no** if 2 or more; **S-inconclusive** if exactly 1.
- Numbers: pending
- Reading: pending
- Limits:
  - one seed per run; 150 epochs (v1 was still falling there);
  - read without replay only: MACE imposes `universal` in multihead mode, so replay with
    the MSE loss is not tested;
  - each run's epoch is picked by its own validation loss (Huber for A2, MSE for A3), as
    MACE keeps its model;
  - stability: one system, 5 replicas of 5.5 ps; reproduction, not transfer.
- Evidence: pending
- Method: `docs/v3-ablations.md`. Jobs: pending. Cost: pending
