# 0028. A5 training recipe: A4's protocol plus multihead replay, two arms (10000 and 1000 replay samples), chosen by the Fe-N scan
- Status: Accepted. Amends the freeze of [0020](0020-a3-single-candidate.md) (Decision,
  item 2) for A5 only: the replay track (v3's protocol, ADR-0018) is reopened on
  `consolidado-dc1`. A1 stays frozen.
- Date: 2026-12-24. Decided by: owner (Eudes Fileti), proposed by the agent. Process:
  training protocol (ADR-0013, items 1–2).

## Context
- A4 (`configs/mace/pb_mace_a4.yaml`, job 11792460) is A3's protocol on `consolidado-dc1`:
  MP-0b3 medium + ZBL, naive fine-tuning (no replay), weighted (MSE) loss. Its train
  RMSE_F is 349.2 meV/Å; without four frames it is 62.8 (A3: 62.7)
  (`docs/directed-cycle-1.md`, Results, test 3).
- In those frames the error sits on one N-bound Fe and its shell. The Fe-N breathing scan
  (test 4, `results/fe-n-scan-6models/`, two sites) finds an **Fe-N wall** (|F| > 20 eV/Å
  on the Fe or its six N, growing to ~1000 eV/Å) in A2, A3, A4 and v2, and none in MP-0b3
  and v3b_s2.
  - The wall goes with the lack of replay. It does not go with the loss (A2 is Huber) or
    with the foundation (v2 is MP-0 small).
  - Limits: one model per recipe, two sites, DFT only at δ = 0.
- The walled sites were in A4's training set, so more frames without replay may not
  remove the wall.
- The replay costs force accuracy. v3 (replay, 10000 samples) has a head-`Default` valid
  RMSE_F of 115.93 meV/Å at epoch 196 and 114.69 at epoch 392 (`docs/mace-v3.md`); A3 has
  78.42 (ADR-0020). Under ADR-0027, G1 is reported only.
- MACE code (agent's reading, 2026-12-24, of the MACE 0.3.15 installed on neumann,
  `/opt/ohpc/pub/apps/lammps/LAMMPS-30Mar2026-py39-env/lib/python3.9/site-packages/mace`;
  its git revision is unknown; SDumont runs 0.3.15-46-g667eee4):
  - Multihead mode replaces the configured loss with `universal` (Huber, δ 0.01)
    (`cli/run_train.py:367`; `:383` in SDumont's build, `docs/v3-ablations.md`). Replay
    with the MSE loss would need a patch.
  - `weight_pt_head` only sets `config_weight` on the replay frames
    (`cli/fine_tuning_select.py:485`), which becomes the batch `weight`. `UniversalLoss`
    (`modules/loss.py:391`) reads only the per-property `energy_weight`, `forces_weight`
    and `stress_weight`, never `weight`. `weight` is read only by the metrics
    (`tools/train.py:632–638`, `filter_nonzero_weight`).
  - So in this copy `weight_pt_head` does not change the training: A1 (ADR-0020,
    `weight_pt_head` 0.1) would have trained as v3b. Not checked in SDumont's build. It is
    not needed here: both arms keep 1.0.
  - Replay selection (`filter_type_pt: combinations`, `subselect_pt: random`):
    `data/replay/mp_traj_combined.xyz` has 1066 configurations with only H, C, N, O, Na and
    Fe (34,724 atoms; `docs/mace-v3.md`).
    - With `num_samples_pt` above 1066, all 1066 are kept and padded with random
      configurations of other elements (v3: 8934).
    - Below 1066, a random subset of the 1066 is taken, with no padding
      (`cli/fine_tuning_select.py`, subsampling, lines 443–476).

## Decision
1. A5 is trained in two arms, in parallel, on SDumont (`sequana_gpu`, 1 V100,
   `--time 4-00:00:00`). Each arm is A4's config plus v3b's offline multihead replay:
   - `configs/mace/pb_mace_a5a.yaml`: `num_samples_pt` 10000, as v3b (all 1066 plus 8934
     padding);
   - `configs/mace/pb_mace_a5b.yaml`: `num_samples_pt` 1000 (1000 of the 1066, no
     padding).
   - Shared by both arms:
     - data `consolidado-dc1`; foundation MP-0b3 medium + ZBL; `E0s: estimated`;
     - the replay keys of `pb_mace_v3b.yaml`: `pt_train_file: mp` with the offline cache,
       `filter_type_pt: combinations`, `subselect_pt: random`, `atomic_numbers`,
       `weight_pt_head` 1.0, `force_mh_ft_lr: True`;
     - loss `universal` with `huber_delta` 0.01, written out (what multihead mode runs);
     - A4's weights, lr, batch, EMA, seed 1, r_max, float64, `patience` 40,
       `scheduler_patience` 10;
     - `max_num_epochs` 200 (v3's stage 1).
2. Choice, fixed before either arm is trained (a test, ADR-0027 item 4).
   - The Fe-N scan of `configs/fe_n_scan/a4_outliers.json` (both sites, δ −0.10 to
     +0.10 Å) runs on each arm's model, with test 4's reading: a wall is |F| > 20 eV/Å on
     the Fe or its six N at some δ.
   - A5 = A5b if it has no wall at either site.
   - Otherwise A5 = A5a, if A5a has none.
   - Otherwise there is no A5 by replay, and the owner decides.
3. A5 gets new claims with the rules of ID-12, ID-13 and, after the stop test, ID-14, with
   only the model changed. They are written in `docs/claims.md` before any A5 MLMD job.
   A3 stays the production model until A4 or A5 passes its claims (ADR-0022).

## Owner's approval and agent's check
- Owner, 2026-12-24: "ok, aprovo a receita; escreve o ADR e os configs". This approved
  two arms (`weight_pt_head` 1.0 and 0.1), 200 epochs, and the choice by the Fe-N scan.
- The agent then found that `weight_pt_head` does not reach the Huber loss (Context).
  Owner: "ok, troca para num_samples_pt 1000 e escreve o ADR".
- Agent's justification:
  - The replay is the only factor that separated the walled models from the wall-free
    ones. With 10000 samples it removes the wall (v3b_s2) but costs accuracy.
  - The 1000-sample arm keeps the replay of our six elements and drops the padding with
    other chemistry, so it shows which part of the replay removes the wall.
  - Running both arms in parallel saves one queue wait (A4 waited 44 h) and, if A5b
    fails, one training.
- Agent's check:
  - A5a and A5b differ only in `num_samples_pt`. A5 differs from A4 in the replay and in
    the loss (Huber, forced). The loss alone does not explain the wall (A2).
  - The selection in SDumont's build is confirmed by the logs:
    - A5b's log should print "Subselecting 1000 from filtered 1066";
    - A5a's should print the padding line ("selecting 8934 random configurations").
  - Expected cost (not measured):
    - A5a: about v3's 21.65 min per epoch, so 200 epochs in about 72 h, plus the final
      metrics (48 min in v3's stage 1).
    - A5b: its replay holds at most 34,724 atoms, so close to A4's 10.5 min per epoch.

## Consequences
- ADR-0020's freeze stays for A1, v4, A2 and v3's checks. The replay is reopened for A5
  only.
- Submission is ask-first (ADR-0005); the owner decides whether before or after §4b
  (`docs/directed-cycle-1.md`) is read.
- The Fe-N scans run on `sequana_gpu_dev`, one at a time (1 submitted job per user).
- If A4 passes ID-12 and ID-13 first, the owner decides whether A5 is still read.
