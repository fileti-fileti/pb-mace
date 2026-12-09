# v3 ablations: does the replay cost v3 its force accuracy? (A2, A1)

**Status: draft, 2026-12-08 (SDumont).** Plan: owner, 2026-12-06, "ok. para esse plano,
vamos esperar" (journal 2026-12-06, Decisions). The reading rule below is fixed on
2026-12-08, before any ablation run. Claim: `docs/claims.md` ID-8 (pending).

## Question
- v3b (ADR-0018, `docs/mace-v3.md`) changed four things against v1 at once:
  - multihead replay (C1);
  - the foundation, MP-0b3 medium with ZBL (C2);
  - `estimated` E0s (C3);
  - `scheduler_patience` 10 (C4). It never acted: the LR stayed 2e-4 for all 200 epochs
    (checkpoint of epoch 196).
- At equal epochs, its validation force RMSE stays near 116 meV/Å while v1's keeps falling,
  but its force MAE is lower than v1's (References below; journal 2026-12-06).
- **Q1 (A2).** Is the replay (C1) what keeps v3b's validation force RMSE above v1's?
- **Q2 (A2).** Without the replay, does the model still run stable MLMD on interface-1?
  There, v2 lost 3 of 5 replicas and v3b at epoch 71 lost none.
- **A1**, only if A2 is not stable: does a weaker replay (`weight_pt_head` 0.1) keep the
  stability and recover the accuracy?

## Design
- Each run changes one factor against `configs/mace/pb_mace_v3b.yaml`:

  | Run | Config | Change against v3b | Epochs |
  |---|---|---|---|
  | A2 | `configs/mace/pb_mace_a2.yaml` | no replay: `multiheads_finetuning: False`, replay keys removed | 150 |
  | A1 | `configs/mace/pb_mace_a1.yaml`, written only if A1 is triggered | `weight_pt_head: 0.1` | 150 |

- **Kept from v3b:**
  - data and split (`data/consolidado` train/valid) and keys;
  - the foundation, MP-0b3 medium with ZBL;
  - `E0s: "estimated"`. The estimate depends only on the foundation and the training data,
    so A2 must log the same head-`Default` E0s as v3b (a smoke check);
  - loss and weights, lr 2e-4, EMA 0.99, batch 2, amsgrad, float64, seed 1, r_max 6.0;
  - `scheduler_patience` 10 and `patience` 40.
- **Element table.** In naive mode MACE takes it from the data ([1, 6, 7, 8, 11, 26]).
  v3b's table also holds the replay elements, but our elements start from the same
  foundation weights.
- **References** (existing runs, no new training):
  - v1 (`runs/pb_mace_v1/`): naive, MP small without ZBL, `average` E0s, scheduler
    defaults;
  - v3b stage 1 (`runs/pb_mace_v3b/`, job 11767081).
- **Fair comparison.**
  - Same data, seed and hardware (1 V100, `sequana_gpu`).
  - Only the validation split is used; the test split is not evaluated.
  - **Not equal: optimizer steps per epoch.** v3b's epoch also holds the 9000 replay
    training configurations: 5777 gradient updates per epoch (1 155 400 over 200 epochs,
    its log). v1 and A2 get 1277 (255 400 over 200 epochs, v1's log: 2554 configurations at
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

  - The gap is G = R(v3b, 150) − R(v1, 150) = 16.61 meV/Å.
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
- **Reported only:**
  - R(·, 120);
  - RMSE_E per atom at the read epochs, and MAE_F from `_train.txt`;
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
  - **A2 S-yes and Q1 no:** the replay is not the cause. The next suspects are the E0s
    (`estimated`, rank 3 of 6) and the foundation, for a next ablation in a new doc. A1 is
    not run.
  - **A2 S-yes and Q1 inconclusive:** reported; the owner decides.
  - No outcome changes v3, ID-6, G1, G2 or the stage-2 rule.
- **Limits:**
  - one seed per run;
  - 150 epochs, and v1 was still falling there;
  - the optimizer steps per epoch are not equal (Design);
  - v1 differs from A2 in three factors (foundation, E0s, scheduler), so a "no" on Q1 does
    not tell which of them matters;
  - stability is tested on one system with 5 replicas of 5.5 ps, and the interface-1 AIMD
    frames are in the training set (reproduction, not transfer).

## How to run
1. Commit with the configs and this doc, so the work tree is clean.
2. **A2 smoke** (toy job; ask first): one epoch.
   - `python3 scripts/prep_mace_train.py configs/mace/pb_mace_a2.yaml --partition
     sequana_gpu_dev --exclude sdumont8042 --name pb_mace_a2-smoke --epochs 1 --time
     00:20:00`, then `cd runs/pb_mace_a2-smoke && sbatch job.sbatch`.
   - Expected time: ~5 min per epoch (v3b's 21 min over 11 554 configurations, scaled to
     2554) plus ~7 min of setup. If it does not fit, run on `sequana_gpu` with a short
     `--time` (asked).
   - It must show:
     - one head, `Default`;
     - head-`Default` E0s equal to v3b's (`Atomic Energies used` in both logs);
     - an initial head-`Default` evaluation equal to v3b's (RMSE_E per atom 10.55 meV,
       RMSE_F 357.69 meV/Å): same foundation and E0s, so a difference is reported before the
       full run;
     - the time per epoch, which sets the full `--time`;
     - `pair_repulsion_fn` in the saved model.
3. **A2** (ask first): `prep_mace_train.py configs/mace/pb_mace_a2.yaml --partition
   sequana_gpu --exclude sdumont8042 --time <from the smoke>`.
4. **Register** the MACE logs: A2, v1 and v3b stage 1. Then `src/training_log.py`, then Q1.
5. **Q2**, one job each, asked first: conversion check, LAMMPS = MACE, then MLMD, as steps
   1–3 of the epoch-71 preview, with a `configs/mlmd/` file that changes only the model.

## Results
- None yet.
