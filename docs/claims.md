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

### ID-3. Does MLMD with `pb_mace_v2` reproduce the AIMD first-shell structure of cubo-puro, cubo222 and interface-1? (withdrawn)
- Withdrawn 2026-12-13, unread: no MLMD RDF of v2 was read. Its first-peak window
  fails on 7 of 26 AIMD pairs (journal 2026-12-09; fix: ADR-0019) and v2 is not the
  production model (ADR-0020). The rule, with the ADR-0019 window, is read on A3 in ID-10.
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

### ID-6. Does MLMD with the v3 model stay stable on the ID-3 systems? (withdrawn)
- Withdrawn 2026-12-13, before any run (ADR-0020): model v3 is stage 2, epoch 392
  (`docs/mace-v3.md`, Results); its head-`Default` log RMSE_F, 114.69 meV/Å, is above G1's
  80.82, so v3 is not used in the slab. ID-10 applies this protocol and G1, G2 to A3.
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

### ID-7. Does the water of the thick PB(100) slab, 3×3 (17.5 Å per side), reach bulk behaviour, and from which distance D? (withdrawn)
- Withdrawn 2026-12-14, before any water quantity was computed (owner: "ok, cancela o
  11785271", then "ok, segue com os passos sem job"). Replica 1 of the 3×3 (job 11785271)
  became unstable at about 11 ps. Two framework Na collapsed onto each other, the
  temperature spiked and the framework broke up. The job's UNSTABLE test (lost atoms,
  non-finite values) did not catch it. The job was cancelled at 20.1 ps and replica 2
  never started. The rule needs both replicas from 20 to 60 ps, so it cannot be applied.
  This is not a "no" on the water. ID-11 examines the cause; any new slab claim comes
  after it. Jobs 11785272–11785274 (`water-bulk`, thick-1x1, train-1x1) ended with 2 of 2
  replicas DONE; this claim does not use them.
- Rule, fixed before any MLMD of this system (2026-12-02, `docs/slab-thick.md`; owner: "sim,
  prossiga", closing C5): the ID-5 rule with `slab100-thick-3x3` (3699 atoms,
  30.261 × 30.261 × 50.295 Å) in place of the 4×4. Both replicas, first 20 ps discarded;
  central band d ∈ [12.5, 17.5] Å from the outermost Fe plane; inconclusive if the block
  error of the band's mean O density exceeds 1% of ρ_ref (0.03330 Å⁻³); yes if the band's
  mean ρ_O is within ±2% of ρ_ref, |⟨cos θ⟩| ≤ 2 block errors in every 1 Å window, and the
  band's O–O RDF has r1 within 0.05 Å and n1 within 5% of the `water-bulk` MLMD; no
  otherwise. D reported (every 1 Å window beyond it within ±5% in density and within noise
  in orientation).
- Model: A3 (ADR-0020), its float32 LAMMPS export, only if ID-10 is yes; `water-bulk`
  with the same model and dtype. Changed 2026-12-13, before any run; it was v3 (ADR-0018),
  if ID-6 was yes and G1, G2 passed.
- Numbers: pending
- Reading: pending
- Limits: NVT at the training-water density; one build (seed 20261129); 2 replicas; 3×3
  lateral size (lateral convergence not tested); float32.
- Evidence: `results/mlmd-a3-f32-slab100-thick-3x3/` (`rep1/log.lammps`, thermo block;
  `slurm-11785271.out`); Na distances: ID-11.
- Method: `docs/slab-thick.md` (analysis `src/slab_water.py`); `docs/mace-v3.md`, C5.
  Jobs: 11785271 (3×3), 11785272 (`water-bulk`); reported only: 11785273
  (`slab100-thick-1x1`), 11785274 (`slab100-train-1x1`). Cost: pending

### ID-8. Does the multihead replay (C1) keep v3b's validation force RMSE above v1's, and is the model stable on interface-1 without it? (final: Q1 yes; Q2 withdrawn)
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
- Numbers (meV/Å; R at the epoch given):

  | Run | R(·, 120) | R(·, 150) | RMSE_E, meV/atom | MAE_F |
  |---|---|---|---|---|
  | v1 | 107.59 (119) | 99.83 (149) | 3.21 | 41.45 |
  | v3b | 116.80 (118) | 116.45 (145) | 5.63 | 35.27 |
  | A2 | 93.92 (119) | 86.51 (149) | 1.72 | 28.21 |

  - G = 16.62 (reprinted); f = (116.45 − 86.51) / 16.62 = 1.80.
  - Reported only: RMSE_E (log) and MAE_F (`_train.txt`) at the R(·, 150) epoch; A2
    10.14 min per epoch.
- Reading:
  - Q1 **yes**: f ≥ 2/3. f > 1: A2 is also 13.32 meV/Å below v1.
  - Q2 not run: withdrawn 2026-12-13 (ADR-0020), so A1 is not run.
- Limits:
  - one seed per run; 150 epochs (v1 was still falling there);
  - unequal optimizer steps per epoch: v3b 5777 (replay included), v1 and A2 1277;
  - v1 differs from A2 in four factors (foundation, E0s, scheduler, loss), so "no" on Q1
    does not tell which of them matters (ID-9 tests the loss);
  - Q2: one system, 5 replicas of 5.5 ps; reproduction, not transfer.
- Evidence: `results/mace-{v1,v3b-s1,a2}-train/`; `python3 src/training_log.py --head
  Default --epochs 120,150 results/mace-{v1,v3b-s1,a2}-train/MACE_models/*.log`. MAE_F:
  the runs' `_train.txt` (> 1 MiB, not registered; sha256 in `docs/v3-ablations.md`).
- Method: `docs/v3-ablations.md`. Jobs: 11778646 (A2); references 11745412 (v1),
  11767081 (v3b). Cost: `scripts/cost_ledger.py sum --jobs 11778646`

### ID-9. Without replay, does v3b's Huber force loss keep the validation force RMSE above v1's, and is a model trained with the MSE loss stable on interface-1? (final, inconclusive)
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
- Numbers (meV/Å; R at the epoch given):

  | Run | R(·, 120) | R(·, 150) | RMSE_E, meV/atom | MAE_F | q95_F |
  |---|---|---|---|---|---|
  | A2 (Huber) | 93.92 (119) | 86.51 (149) | 1.72 | 28.21 | 84.62 |
  | A3 (MSE) | 79.05 (117) | 78.42 (146) | 4.37 | 31.62 | 98.69 |

  - R(A2, 150) − R(A3, 150) = 8.09; g = 8.09 / 16.62 = 0.49.
  - Reported only: RMSE_E (log), MAE_F and q95_F (`_train.txt`) at the R(·, 150) epoch;
    A3 10.10 min per epoch.
- Reading:
  - Q3 **inconclusive**: 5.54 < 8.09 < 11.08.
  - The stability part is not triggered (Q3 is not yes). A3's stability is tested by ID-10
    (ADR-0020).
  - As the Huber hypothesis expects, A2's MAE_F is at or below A3's (reported only).
- Limits:
  - one seed per run; 150 epochs (v1 was still falling there);
  - read without replay only: MACE imposes `universal` in multihead mode, so replay with
    the MSE loss is not tested;
  - each run's epoch is picked by its own validation loss (Huber for A2, MSE for A3), as
    MACE keeps its model;
  - stability: one system, 5 replicas of 5.5 ps; reproduction, not transfer.
- Evidence: `results/mace-{a2,a3}-train/`; `python3 src/training_log.py --head Default
  --epochs 120,150 results/mace-{a2,a3}-train/MACE_models/*.log`. MAE_F, q95_F: the runs'
  `_train.txt` (> 1 MiB, not registered; sha256 in `docs/v3-ablations.md`).
- Method: `docs/v3-ablations.md`. Jobs: 11778646 (A2), 11778647 (A3). Cost:
  `scripts/cost_ledger.py sum --jobs 11778646,11778647`

### ID-10. Is A3 fit for the production MLMD: stable on the ID-3 systems, within G1 and G2, and with the AIMD first shells of the framework and the water? (final: yes)
- Rule, fixed 2026-12-13 before any A3 job (`docs/a3-validation.md`; ADR-0020, owner
  "aprovo"; verdict rule: "ok. aprovo."):
  - Model: `runs/pb_mace_a3/MACE_models/pb_mace_a3.model` (sha256 `8cedec19…07c26`), float64
    LAMMPS export; MLMD by the ID-3 protocol (`configs/mlmd/pb_mace_a3_rdf.json`: only the
    model differs from v2's).
  - Stability over the 15 replicas: **S-yes** 0 UNSTABLE, **S-no** 2 or more,
    **S-inconclusive** exactly 1.
  - G1: all-atom force RMSE on `valid.xyz` ≤ 80.82 meV/Å (conversion check first: within
    0.1% of the log's 78.420). G2: r_Na ≤ 0.5 (ID-4 method).
  - RDF groups: the ID-3 rule with the ADR-0019 window.
  - **yes** (A3 goes to the slab, ID-7) if S-yes, G1 and G2 pass, and no framework or water
    group of the three systems is no; **no** otherwise (the owner decides, ADR-0020). Na
    groups and inconclusive groups are reported and do not block.
- Numbers (2026-12-13):
  - LAMMPS = MACE: PASS on the 3 systems.
  - G1: all-atom RMSE_F 78.420 meV/Å, equal to the log's 78.420.
  - G2: r_Na 0.329, A_Na 122.9 < B_Na 319.5 meV/Å.
  - Stability: 15 of 15 replicas DONE (rc 0, no lost atoms, no non-finite values), 0
    UNSTABLE.
  - RDF groups (`verdicts.tsv`):

    | System | Framework | Water | Na |
    |---|---|---|---|
    | cubo-puro | yes | (none) | inconclusive |
    | cubo222 | yes | inconclusive | no |
    | interface-1 | yes | inconclusive | no |

  - Water inconclusive from cubo222 N-H r1, O-O r1 and n1, and interface-1 Fe3-O r1, N-H
    r1 and n1: every |Δ| is within its tolerance, |Δ| + 2σ is not.
  - Na no from cubo222 Na-O n1 (AIMD 0.0756, MLMD 0.0102, tolerance 0.0038) and
    interface-1 Na-N r1 (AIMD 2.687, MLMD 2.9205 Å, tolerance 0.05 Å).
- Reading: S-yes; G1 passes; G2 passes; framework yes on the three systems, water
  inconclusive on cubo222 and interface-1, so no framework or water group is no. **ID-10 is
  yes: A3 goes to the slab (ID-7).** Na (no on cubo222 and interface-1) is reported and
  does not gate.
- Limits: reproduction, not transfer (the AIMD frames are in the training set); 5 replicas
  of AIMD length per system; G1 is not independent of A3's choice (same split); Na does not
  gate (AIMD Na reference with the grid error, ID-3 limit 7); one training seed. Water
  is inconclusive on both water systems: its first shell is not refuted, not shown to
  match, at 5 replicas.
- Added 2026-12-14 (the reading above is unchanged): stability was tested only on the
  ID-3 systems. On the 3×3 slab (ID-7, float32 export), a replica became unstable at
  about 11 ps after two framework Na collapsed (ID-7, withdrawn); ID-11 examines it.
- Evidence: `results/mlmd-a3-check/` (`check.tsv`), `results/pb-mace-a3-valid/`
  (`errors/errors.tsv`, row `all`), `results/na-model-check-a3/`
  (`analysis/verdict.json`), `results/mlmd-a3-{cubo-puro,cubo222,interface-1}/`
  (`rep*/log.lammps`), `results/mlmd-a3-compare/` (`column -t -s$'\t'
  results/mlmd-a3-compare/verdicts.tsv`; per pair: `compare.tsv`).
- Method: `docs/a3-validation.md`. Jobs: 11784921, 11784929, 11784933; MLMD 11784930,
  11784931, 11784932. Cost: `scripts/cost_ledger.py sum --jobs
  11784921,11784929,11784933,11784930,11784931,11784932`

### ID-11. In the 3×3 slab frame 0.1 ps before its Na-Na collapse, does A3 let the two Na come closer than 2 Å without an energy barrier? (final: yes)
- Rule, fixed 2026-12-14 before the evaluation (`docs/a3-na-na.md`; owner: "ok, segue com
  os passos sem job", on the agent's proposal with these windows and thresholds):
  - Frame: `runs/mlmd-a3-f32-slab100-thick-3x3/rep1/traj.xyz`, frame 109 (step 10900).
    Na pair 2732 and 3550 (0-based; LAMMPS ids 2733 and 3551), at 2.24 ± 0.01 Å (checked
    at build). Config: `configs/na_pair_scan/a3_3x3_rep1_f109.json`.
  - Scan: the two Na move symmetrically about their midpoint along the line joining
    them, every other atom fixed; d = 1.0–4.0 Å in steps of 0.1 Å, plus the unmodified
    frame.
  - Model: A3 float64 (`pb_mace_a3.model`, sha256 `8cedec19…07c26`), evaluated by
    `mace_eval_configs` through `scripts/prep_mace_eval.py`.
  - ΔE_min = min over 1.0 ≤ d ≤ 2.0 Å of E(d) − E(2.5 Å). **yes** (no short-range
    barrier) if ΔE_min ≤ 0.5 eV; **no** if ΔE_min ≥ 2.0 eV; **inconclusive** otherwise.
  - Reported only: F_sep(d); the nearest other atom per d; E(orig) − E(2.5 Å); the
    Na-Na, Na-C and Na-N minima in `train.xyz` and in the ID-7 runs. The minima were
    seen in session diagnostics before this rule was fixed.
- Numbers (2026-12-15, `analysis/verdict.json`, `analysis/scan.tsv`):
  - ΔE_min = −0.361 eV at d = 2.0 Å (11 points in the window; E(2.5 Å) = −1169974.8317 eV).
  - Reported only:
    - E(d) − E(2.5 Å): +0.307 eV at 1.9 Å, +1.988 at 1.8, +26.29 at 1.5, +226.0 at
      1.0 Å; the lowest point of the scan is −0.851 eV at 2.2 Å;
    - E(orig, d 2.2420 Å) − E(2.5 Å) = −0.859 eV;
    - from 2.5 to 4.0 Å, E rises by 10.78 eV; F_sep is −6.44 eV/Å at 2.5 Å and
      −8.75 eV/Å at 2.8 Å (it pulls the pair together);
    - nearest other atom: C at 2.13–2.25 Å for d 2.0–2.5 Å; N for d ≥ 2.9 Å, at 2.167 Å
      when d = 4.0 Å.
- Reading: ΔE_min = −0.361 eV ≤ 0.5 eV. **ID-11 is yes: in this environment A3 (float64)
  lets the two Na come to 2.0 Å with no barrier, which is enough to explain the collapse
  without the float32 export.** Reported, not part of the verdict: the profile has a well
  near 2.2 Å and rises steeply only below about 1.9 Å. The rise from 2.5 to 4.0 Å is not
  separated from the Na-N contacts that the rigid path creates (N at 2.167 Å at d = 4.0 Å,
  the training minimum is 2.17 Å).
- Limits: one frame and one pair. The path is rigid, with no relaxation of the
  environment, so a yes is robust and a no does not prove stability. The float64 Python
  model is evaluated, not the float32 LAMMPS export the MD used. No DFT reference, so the
  true Na-Na energy at these distances is not known. The rigid path does not reproduce
  frame 110 (1.28 Å; +77.8 eV at 1.3 Å on this path).
- Evidence: `results/na-pair-scan-a3-cpu2/` (`analysis/verdict.json`,
  `analysis/scan.tsv`); scan build: `results/na-pair-scan-a3-3x3-f109/`; Na minima:
  `results/na-distance-reports-a3/`.
- Method: `docs/a3-na-na.md` (`src/na_pair_scan.py`). Jobs: 11787440; 11785980 and
  11785985 failed before any energy (GPU memory; model load on CPU). Cost:
  `scripts/cost_ledger.py sum --jobs 11785980,11785985,11787440`

### ID-12. Does MLMD with A4 reproduce the AIMD first shells of the framework and the water on cubo-puro, cubo222 and interface-1? (final: yes)
- Rule, fixed 2026-12-15 before A4 is trained (`docs/directed-cycle-1.md`, decision 6;
  owner: "ok, aprovado"); simplified 2026-12-21 under ADR-0027 before any A4 result was
  read (agent's proposal, journal 2026-12-18 sdumont; owner: "ok, aprovo a proposta do
  ID-12"):
  - Model: A4, A3's protocol (`configs/mace/pb_mace_a3.yaml`) on `consolidado-dc1`
    (`docs/directed-cycle-1.md`, §3–4). The sha256 of the model and of the dataset are
    recorded here before any A4 MLMD job. Float64 LAMMPS export; MLMD by
    `configs/mlmd/pb_mace_a3_rdf.json` with only the model changed.
  - Compared: the RDF groups of A4's MLMD against the AIMD RDFs
    (`results/aimd-rdf-reference/`), by the ID-3 rule with the ADR-0019 window.
  - **yes** if no framework or water group of the three systems is no; **no** otherwise.
  - Reported only: stability over the 15 replicas (as ID-10); G1 (all-atom force RMSE on
    the `consolidado` `valid.xyz` frames, against A3's bar of 80.82 meV/Å; the `dc1`
    validation frames apart); G2 (r_Na ≤ 0.5, ID-4 method); Na groups and inconclusive
    groups; A4 against A3 on the `consolidado` test (ID-1 metrics).
- Versions (recorded 2026-12-18, before A4 is trained): dataset `consolidado-dc1`,
  `train.xyz` `3f16dbba2b573defbefba26827f6311b2a1d5c398a7b3ccba5b61345d23d9693`,
  `valid.xyz` `dd1cdcf44ebf9e51711e3b20453a26af20ec39f8bd9f04412617b8f14a89f76c`
  (`docs/directed-cycle-1.md` §3). Model (recorded 2026-12-23, before any A4 MLMD job;
  training 11792460, epoch 135): `pb_mace_a4.model`
  `23440d59d21a7fdfb34aaa06d04e6b17ce25be0fd5caf8655389e6deb447e4fe`; LAMMPS exports:
  float64 `58a4c72155306f69d334d2ce6f6b421d549d53f2400da9fe110892f3aca6c25e`,
  float32 `072777d67070d39521b3eaec40c827160af59c7e63bd0071b3c9bfcea415e674`.
- Numbers (2026-12-29): 15 of 15 replicas DONE, 0 UNSTABLE. Framework yes on the three
  systems; water inconclusive on cubo222 and interface-1; Na inconclusive (cubo-puro), no
  (cubo222, interface-1). Interface-1 N-H n1: AIMD 0.1893, MLMD 0.2024, |Δ| 0.0131 above
  the tolerance 0.0095, inconclusive by 2σ (σ 0.0061). G1, G2 and the test errors: not run.
- Reading: no framework or water group is no, so ID-12 is yes. Water is not shown to match.
- Limits: as ID-10; one training seed.
- Evidence: `results/mlmd-a4-{cubo-puro,cubo222,interface-1}/`, `results/mlmd-a4-compare/`
- Method: `docs/directed-cycle-1.md` (§4–5), `docs/a3-validation.md`. Jobs: 11798278
  (cubo-puro), 11798279 (cubo222), 11798280 (interface-1), submitted 2026-12-23.
  Cost: `scripts/cost_ledger.py sum --jobs 11798278,11798279,11798280`

### ID-13. Does A4, with no restraint, run the 3×3 slab for 20 ps with no Na-Na collapse and no framework breakup? (final: yes)
- Rule, fixed 2026-12-15 before A4 is trained (`docs/directed-cycle-1.md`, decision 6;
  owner: "ok, aprovado"; breakup margin: "ok, aplica e commita"); changed 2026-12-21
  before any A4 MLMD (owner: "junte o ID-13 à produção de 2×60 ps"):
  - Run in parallel with ID-12 (owner 2026-12-21).
  - Model: A4's float32 LAMMPS export, as A3 on the 3×3 (C5); no float32 check before
    the run (ADR-0027 item 2).
  - System and protocol: `slab100-thick-3x3` of `configs/mlmd/pb_mace_a4_slab_f32.json`
    (ID-7's start: `data/slab100-thick/slab.xyz` replicated 3×3×1; 350 K, 1 fs, frames
    every 0.1 ps; seeds 7001, 7002; no restraint): the frames with t ≤ 20 ps of both
    replicas of the 2 × 60 ps production run (ID-14).
  - Detector: `src/coverage_screen.py traj` on every frame of both replicas, against A3's
    training minima (`results/coverage-screen-a3/train.tsv`).
  - Framework breakup: a pair Fe-Fe, Fe-C, Fe-N, C-C, C-N or N-N below 0.9 × its A3
    training minimum.
  - **yes** if, in every frame of both replicas, Na-Na ≥ 2.5 Å and there is no framework
    breakup; **no** otherwise, including a replica that stops early because of the model
    (lost atoms, non-finite values); **inconclusive** only if a replica does not reach
    20 ps for a reason other than the model (job failure, time limit).
  - Reported only: the coverage-screen flags (input to the next iteration, ADR-0022).
- Numbers (2027-01-01; 201 frames per replica, t ≤ 20 ps; Å):

  | Pair | rep1 min | rep2 min | Bar |
  |---|---|---|---|
  | Na-Na | 3.441 | 3.589 | 2.5 |
  | Fe-Fe | 4.702 | 4.675 | 4.124 |
  | Fe-C | 1.689 | 1.708 | 1.531 |
  | Fe-N | 1.813 | 1.806 | 1.628 |
  | C-C | 2.244 | 2.229 | 1.966 |
  | C-N | 1.107 | 1.118 | 1.003 |
  | N-N | 2.437 | 2.459 | 2.144 |

  Every framework minimum is at or above 0.993 of its training minimum. Flagged frames
  (reported only): 60 in rep1 and 41 in rep2, most of them Fe-Na (39, 11) and Fe-O (11, 22).
- Reading: no frame of either replica is below a bar, so ID-13 is yes.
- Limits: one start structure; 2 replicas of 20 ps; a geometric detector only; the bar is
  A3's training minima, not a DFT reference. A4 has an Fe-N wall
  (`results/fe-n-scan-6models/`) that this detector does not test.
- Evidence: `results/mlmd-a4-slab100-3x3-id13/` (`screen-rep{1,2}/frames.tsv`, rows with
  step ≤ 20000; the files go past 20 ps, to 60.0 ps in rep1 and 41.8 ps in rep2)
- Method: `docs/directed-cycle-1.md` (§5). Jobs: 11803193, submitted
  2026-12-29. Cost: `scripts/cost_ledger.py sum --jobs 11803193` (after the job ends)

### ID-14. Does the water of the thick PB(100) slab, 3×3, reach bulk behaviour with A4, and from which distance D? (pending)
- Rule, fixed 2026-12-21 before any A4 MLMD (owner: "junte o ID-13 à produção de 2×60
  ps"; replaces ID-7; ADR-0025 item 4):
  - Run: `configs/mlmd/pb_mace_a4_slab_f32.json` (A4 float32; `slab100-thick-3x3` and
    `water-bulk`, 2 × 60 ps, seeds 7001, 7002); analysis `src/slab_water.py`.
  - Stop test first (ADR-0025 item 1): a frame of either 3×3 replica (0–60 ps) with
    Na-Na < 2.5 Å or a framework breakup (ID-13's detector and thresholds) makes ID-14
    **inconclusive**, not a water result; its frames up to the breakup feed the next
    iteration (ADR-0025 item 3).
  - Otherwise ID-7's rule, unchanged (20 ps discarded; band 12.5–17.5 Å; ρ_ref 0.03330 Å⁻³;
    yes/no/inconclusive and D as in ID-7).
  - Read only if ID-12 is yes; if ID-12 is no, ID-14 is withdrawn unread.
- Numbers: pending
- Reading: pending
- Limits: as ID-7; one training seed.
- Evidence: pending
- Method: `docs/slab-thick.md`; `docs/directed-cycle-1.md` decision 8. Jobs: 11803193
  (3×3), 11803194 (`water-bulk`), submitted 2026-12-29. Cost: pending

### ID-15. Does MLMD with A5 reproduce the AIMD first shells of the framework and the water on cubo-puro, cubo222 and interface-1? (pending)
- Rule, fixed 2027-01-01 before any A5 MLMD (ADR-0028 item 3; owner: "ok, aplica
  o patch, registra e commita"): ID-12's rule, unchanged, with A5 in place of A4.
  - Model: A5 = A5a, by ADR-0028 item 2: no Fe-N wall at either site (11804667); A5b has
    one at both (11804573) (`results/fe-n-scan-a5/`). Training 11803178, epoch 197;
    `pb_mace_a5a.model`
    `f9cfd300d11fc57adfce759834fc2e59cc05a5b7363d86d87a44bd8dda20778f`. LAMMPS exports
    (head `Default`; recorded 2027-01-01, before any A5 MLMD job):
    float64 `f80c15b0465cad4588e00077f7a258294a8f88a9cc8655b73c3f5b49fdab2fb0`,
    float32 `1e7269c6c86643efdce312b996604aa35ca5ef9c30a1542188b1cad2ddb95a7a`.
  - Run: `configs/mlmd/pb_mace_a4_rdf.json` with only the model changed (float64 export).
- Numbers: pending
- Reading: pending
- Limits: as ID-12.
- Evidence: pending
- Method: as ID-12; `docs/decisions/0028-a5-replay-recipe.md`. Jobs: pending. Cost: pending

### ID-16. Does A5, with no restraint, run the 3×3 slab for 20 ps with no Na-Na collapse and no framework breakup? (pending)
- Rule, fixed 2027-01-01 before any A5 MLMD (ADR-0028 item 3; owner: "ok, aplica
  o patch, registra e commita"): ID-13's rule, unchanged (same detector, bars
  and A3 training minima), with A5 (ID-15's model, float32 export) in place of A4.
  - Run: `configs/mlmd/pb_mace_a4_slab_f32.json` with only the model changed; the frames
    with t ≤ 20 ps of both `slab100-thick-3x3` replicas.
- Numbers: pending
- Reading: pending
- Limits: as ID-13.
- Evidence: pending
- Method: as ID-13. Jobs: pending. Cost: pending

### ID-17. Does the water of the thick PB(100) slab, 3×3, reach bulk behaviour with A5, and from which distance D? (pending)
- Rule, fixed 2027-01-01 before any A5 MLMD (ADR-0028 item 3; owner: "ok, aplica
  o patch, registra e commita"): ID-14's rule, unchanged, with A5 in place of
  A4, on ID-16's run (2 × 60 ps, 3×3 and `water-bulk`): the stop test first, then ID-7's
  rule. Read only if ID-15 is yes.
- Numbers: pending
- Reading: pending
- Limits: as ID-14.
- Evidence: pending
- Method: as ID-14. Jobs: pending. Cost: pending
