# v3 ablations: does the replay cost v3 its force accuracy? (A2, A1)

**Status: draft, 2026-12-08 (SDumont).** Plan: owner, 2026-12-06, "ok. para esse plano,
vamos esperar" (journal 2026-12-06, Decisions). The reading rule below is fixed on
2026-12-08, before any ablation run. Claim: `docs/claims.md` ID-8 (pending).
**2026-12-09** (owner "ok", before any A2 or A3 epoch was read): the A2 smoke showed that
v3b did not train with its configured loss (Design); A2 now keeps v3b's loss, and A3 with
claim ID-9 (pending) tests the loss.
**2026-12-13:** A2 and A3 read (ID-8 Q1 yes, ID-9 inconclusive); Q2, A1 and A3's
stability frozen (ADR-0020): A3 goes to ID-10 instead.

## Question
- v3b (ADR-0018, `docs/mace-v3.md`) changed four things against v1 at once:
  - multihead replay (C1);
  - the foundation, MP-0b3 medium with ZBL (C2);
  - `estimated` E0s (C3);
  - `scheduler_patience` 10 (C4). It never acted: the LR stayed 2e-4 for all 200 epochs
    (checkpoint of epoch 196).
  - And, not in its config, the loss. In multihead mode MACE replaces the configured loss
    with `universal` (`mace/cli/run_train.py:383`, MACE 0.3.15; v3b log:
    `UniversalLoss(energy_weight=1.000, forces_weight=100.000, stress_weight=0.000)`): a
    Huber loss with δ 0.01 (`huber_delta` default), where v1 and v2 had the weighted MSE.
    For force errors of ~100 meV/Å, Huber at 10 meV/Å is close to L1.
- At equal epochs, its validation force RMSE stays near 116 meV/Å while v1's keeps falling,
  but its force MAE is lower than v1's (References below; journal 2026-12-06).
- **Q1 (A2).** Is the replay (C1) what keeps v3b's validation force RMSE above v1's?
- **Q2 (A2).** Without the replay, does the model still run stable MLMD on interface-1?
  There, v2 lost 3 of 5 replicas and v3b at epoch 71 lost none.
- **A1**, only if A2 is not stable: does a weaker replay (`weight_pt_head` 0.1) keep the
  stability and recover the accuracy?
- **Q3 (A3, ID-9).** Without replay, is the Huber loss what keeps the validation force
  RMSE above v1's? It fits v3b's pattern: lower force MAE and higher force RMSE than v1,
  the excess in the worst frames (journal 2026-12-06). If yes, is A3's model stable on
  interface-1?

## Design
- A2 and A1 change one factor against `configs/mace/pb_mace_v3b.yaml`; A3 changes one
  against A2:

  | Run | Config | Change | Epochs |
  |---|---|---|---|
  | A2 | `configs/mace/pb_mace_a2.yaml` | against v3b, no replay: `multiheads_finetuning: False`, replay keys removed; `loss: universal`, `huber_delta: 0.01` set explicitly (what v3b got) | 150 |
  | A3 | `configs/mace/pb_mace_a3.yaml` | against A2, `loss: weighted` (MSE, as v1) | 150 |
  | A1 | `configs/mace/pb_mace_a1.yaml`, written only if A1 is triggered | against v3b, `weight_pt_head: 0.1` | 150 |

- **Kept from v3b:**
  - data and split (`data/consolidado` train/valid) and keys;
  - the foundation, MP-0b3 medium with ZBL;
  - `E0s: "estimated"`. The estimate depends only on the foundation and the training data,
    so A2 must log the same head-`Default` E0s as v3b (a smoke check);
  - loss `universal` (Huber, δ 0.01; A3: `weighted`) and weights (energy 1, forces 100,
    stress 0), lr 2e-4, EMA 0.99, batch 2, amsgrad, float64, seed 1, r_max 6.0.
    `force_mh_ft_lr: True` kept v3b's lr 2e-4 and EMA 0.99 (its log: param groups at
    2e-4); the log line "setting learning rate to 0.0001" is printed either way
    (`run_train.py:211`);
  - `scheduler_patience` 10 and `patience` 40.
- **Element table.** In naive mode MACE takes it from the data ([1, 6, 7, 8, 11, 26]).
  v3b's table also holds the replay elements, but our elements start from the same
  foundation weights.
- **References** (existing runs, no new training):
  - v1 (`runs/pb_mace_v1/`): naive, MP small without ZBL, `average` E0s, scheduler
    defaults, weighted (MSE) loss;
  - v3b stage 1 (`runs/pb_mace_v3b/`, job 11767081).
- **Fair comparison.**
  - Same data, seed and hardware (1 V100, `sequana_gpu`).
  - Only the validation split is used; the test split is not evaluated.
  - **Not equal: optimizer steps per epoch.** v3b's epoch also holds the 9000 replay
    training configurations: 5777 gradient updates per epoch (1 155 400 over 200 epochs,
    its log). v1, A2 and A3 get 1277 (255 400 over 200 epochs, v1's log: 2554 configurations at
    batch 2). "Equal epochs" means equal passes over our data.

## Reading rule (fixed 2026-12-08, before any ablation run)
- **Metric R(run, N).** Among the run's first N epochs (indices 0 … N−1), take the epoch
  with the lowest head-`Default` validation loss; R is that epoch's head-`Default`
  validation force RMSE (all atoms, `valid.xyz`), i.e. the model MACE holds after N epochs.
  - Source: the `Epoch k: head: Default, loss=…, RMSE_F=…` lines of the run's MACE log
    (`MACE_models/<name>_run-1.log`, < 1 MiB, so it can be registered).
  - Printed by `src/training_log.py --head Default --epochs 120,150 LOG` (test:
    `tests/test_training_log.py`), written 2026-12-09 before any A2 epoch was read; on
    the v1 and v3b logs it reprints the reference table below.
- **References** (agent's parse of the two runs' MACE logs, 2026-12-08; MAE_F from their
  `_train.txt`; the log reader reprints them before the reading). Values in meV/Å:

  | Run | R(·, 120) | R(·, 150), at epoch | MAE_F there |
  |---|---|---|---|
  | v1 | 107.59 | 99.83, at 149 | 41.45 |
  | v3b | 116.80 | 116.45, at 145 | 35.27 |

  - The gap is G = R(v3b, 150) − R(v1, 150) = 16.62 meV/Å (typo fixed 2026-12-09, before
    any A2 result: it read 16.61; the bounds below were computed with 16.62).
- **Q1 verdict**, at N = 150, with f = (R(v3b, 150) − R(A2, 150)) / G:
  - **yes** (the replay explains most of the gap): f ≥ 2/3, i.e. R(A2, 150) ≤ 105.37 meV/Å;
  - **no** (the replay does not explain it): f ≤ 1/3, i.e. R(A2, 150) ≥ 110.91 meV/Å;
  - **inconclusive**: in between (several factors matter, or noise).
  - If early stopping (patience 40) ends A2 before epoch 150, R(A2, 150) is the best of the
    epochs it ran.
  - **Why thirds.** There is one seed per run and the seed-to-seed spread is not known. A
    third of G is 5.5 meV/Å, 4.8% of R(v3b, 150), well above the 1% noise threshold of the
    stage-2 rule (`docs/mace-v3.md`, Epochs).
- **Q2 verdict**, stability, by the protocol of the epoch-71 preview (`docs/mace-v3.md`):
  - Run: A2's saved model, float64 LAMMPS export, interface-1, 5 replicas, seeds 1001–1005,
    5.5 ps, 350 K. Only the model differs from
    `configs/mlmd/pb_mace_v3b_ep71_interface1.json`.
  - First, as for the preview, the conversion check (valid eval within 0.1% of the log
    value) and LAMMPS = MACE (`prep_mlmd.py --check`).
  - **S-yes:** 0 of 5 replicas UNSTABLE (lost atoms or non-finite values). **S-no:** 2 or
    more. **S-inconclusive:** exactly 1.
- **Q3 verdict (ID-9)**, at N = 150, with g = (R(A2, 150) − R(A3, 150)) / G (G above):
  - **yes** (the loss explains most of the gap): g ≥ 2/3, i.e. R(A2, 150) − R(A3, 150) ≥
    11.08 meV/Å;
  - **no**: g ≤ 1/3, i.e. a difference ≤ 5.54 meV/Å, negative included;
  - **inconclusive**: in between.
  - Early stopping as for Q1; thirds for the reason given for Q1.
  - **Stability of A3**, only if Q3 is yes: A3's model by the Q2 protocol, read by the same
    S-yes / S-no / S-inconclusive.
- **Reported only:**
  - R(·, 120);
  - RMSE_E per atom at the read epochs, and MAE_F from `_train.txt` (the Huber hypothesis
    expects A2's MAE_F at or below A3's);
  - the per-element and per-`config_type` valid errors of A2's saved model (from the
    conversion check), next to `results/pb-mace-v2-valid/` and
    `results/pb-mace-v3b-ep71-valid/`. Non-Na elements come first, since the v3 excess sits
    in Fe, N and O;
  - time per epoch.
- **What each outcome leads to** (the agent's proposal, fixed now):
  - **A2 S-no or S-inconclusive:** run A1 (asked first). It is read by the same two rules,
    with R(A1, 150) in place of R(A2, 150).
  - **A2 S-yes and Q1 yes:** the replay costs accuracy and is not needed for stability on
    interface-1. Next, propose a v4 protocol without replay: a new ADR, its own stability
    claim on the three ID-3 systems and its own guards, all fixed before it is trained.
    A1 is not run.
  - **A2 S-yes and Q1 no:** the replay is not the cause. Q3 tests the loss; if Q3 is not
    yes either, the next suspects are the E0s (`estimated`, rank 3 of 6) and the
    foundation, for a next ablation in a new doc. A1 is not run.
  - **Q3 yes:** the Huber loss costs force RMSE; A3's stability is then run (asked). The
    agent proposes a v4 protocol from Q1, Q2, Q3 and A3's stability together (a new ADR,
    its stability claim and guards fixed before it is trained). MACE cannot combine the
    replay with the MSE loss, so that pair is not an option without patching MACE.
  - **A2 S-yes and Q1 inconclusive:** reported; the owner decides.
  - No outcome changes v3, ID-6, G1, G2 or the stage-2 rule.
- **Limits:**
  - one seed per run;
  - 150 epochs, and v1 was still falling there;
  - the optimizer steps per epoch are not equal (Design);
  - v1 differs from A2 in four factors (foundation, E0s, scheduler, loss) and from A3 in
    three, so a "no" on Q1 or Q3 does not tell which of the others matters;
  - the replay with the MSE loss is not tested (MACE imposes `universal` with the replay):
    Q1 is read with the Huber loss, Q3 without the replay;
  - stability is tested on one system with 5 replicas of 5.5 ps, and the interface-1 AIMD
    frames are in the training set (reproduction, not transfer).

## How to run
1. Commit with the configs and this doc, so the work tree is clean.
2. **Smokes** (toy jobs; ask first), on `sequana_gpu_dev` with `--max-chain 0`. The dev
   partition allows 20 min and one job at a time; the job keeps a 5-min margin and the
   setup takes ~7.5 min, so a smoke checks the setup and the time per batch, not a full
   epoch.
   - A3's smoke is the first A2 smoke, job 11778592 (2026-12-09, `runs/pb_mace_a2-smoke`,
     `loss: weighted`): one head, `Default`; E0s and initial RMSEs equal to v3b's;
     ~0.46 s per batch, i.e. ~10 min per training epoch (not the ~5 min estimated from
     v3b's 21 min scaled by configurations: v3b's replay batches are small MP
     structures). It was cut before the end of epoch 0, so no epoch value exists; its
     resubmission was refused (`AssocMaxSubmitJobLimit`). Registered in
     `results/mace-a3-smoke/`.
   - A2 (`loss: universal`): `python3 scripts/prep_mace_train.py configs/mace/pb_mace_a2.yaml
     --partition sequana_gpu_dev --exclude sdumont8042 --name pb_mace_a2-smoke2 --epochs 1
     --time 00:20:00 --max-chain 0`, then `cd runs/pb_mace_a2-smoke2 && sbatch job.sbatch`.
     Besides the list below, its log must show `UniversalLoss(energy_weight=1.000,
     forces_weight=100.000, stress_weight=0.000)` and the initial head-`Default` loss of
     v3b, 0.10781424. Ran as job 11778613 (2026-12-09): all checks pass (journal
     2026-12-09); registered in `results/mace-a2-smoke2/`.
   - Each smoke must show:
     - one head, `Default`;
     - head-`Default` E0s equal to v3b's (`Atomic Energies used` in both logs);
     - an initial head-`Default` evaluation equal to v3b's (RMSE_E per atom 10.55 meV,
       RMSE_F 357.69 meV/Å): same foundation and E0s, so a difference is reported before the
       full run;
     - the time per batch, which sets the full `--time`.
   - In each full run, the agent reads the epoch-0 checkpoint (~20 min in) for
     `pair_repulsion_fn`; if it is missing, that is reported first and the owner decides
     whether to cancel.
3. **A2 and A3** (ask first; they may run in parallel): `prep_mace_train.py
   configs/mace/pb_mace_a{2,3}.yaml --partition sequana_gpu --exclude sdumont8042 --time
   <from the smokes>`.
4. **Register** the MACE logs: A2, A3, v1 and v3b stage 1. Then `src/training_log.py`,
   then Q1 and Q3.
5. **Q2**, one job each, asked first: conversion check, LAMMPS = MACE, then MLMD, as steps
   1–3 of the epoch-71 preview, with a `configs/mlmd/` file that changes only the model.
   A3's stability the same way, only if Q3 is yes.

## Results
- **2026-12-13 (SDumont).** Jobs COMPLETED, rc 0, all 150 epochs (no early stopping):
  A2 11778646 (ended 2026-12-10 11:37), A3 11778647 (11:31). Registered logs:
  `results/mace-{v1,v3b-s1,a2,a3}-train/` (MACE log, `run_info.json`, Slurm output).
- R and RMSE_E: `python3 src/training_log.py --head Default --epochs 120,150
  results/mace-{v1,v3b-s1,a2,a3}-train/MACE_models/*.log`; the v1 and v3b lines equal the
  reference table. MAE_F and q95_F: head-`Default` eval lines of `_train.txt` at the
  R(·, 150) epoch (session-scratchpad reader). Forces in meV/Å, energy in meV/atom:

  | Run | R(·, 120) | R(·, 150) | MAE_F | q95_F | RMSE_E |
  |---|---|---|---|---|---|
  | v1 | 107.59 (119) | 99.83 (149) | 41.45 | 137.63 | 3.21 |
  | v3b | 116.80 (118) | 116.45 (145) | 35.27 | 103.33 | 5.63 |
  | A2 | 93.92 (119) | 86.51 (149) | 28.21 | 84.62 | 1.72 |
  | A3 | 79.05 (117) | 78.42 (146) | 31.62 | 98.69 | 4.37 |

  - `_train.txt` sha256 (not registered, > 1 MiB): v1 `ea33625bf3cc…`, v3b
    `c1735b65c2e7…`, A2 `85081a56d14b…`, A3 `e85880293555…`.
- **Q1 (ID-8): yes.** f = 1.80.
- **Q3 (ID-9): inconclusive.** g = 0.49 (difference 8.09).
- **Q2, A1, A3's stability:** not run; frozen by ADR-0020 (owner, 2026-12-13).
- **Reported only:**
  - Time per epoch: A2 10.14 min, A3 10.10 min ("Started training" to the last epoch
    line).
  - Per-element errors: not run, since they come from Q2's conversion check.
- **Agent's reading** (hypothesis, no claim): A3's R barely moved after epoch 120 (79.05 →
  78.42), while A2 fell 7.41 meV/Å and set its best at the last epoch, so the A2–A3
  difference may shrink with more epochs. Huber (A2) is lower in MAE_F, q95_F and RMSE_E;
  MSE (A3) is lower only in RMSE_F, i.e. in the largest errors.
