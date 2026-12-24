# 0020. Production model: A3 as the single candidate, one validation pass; ablations and the v3 track frozen
- Status: Accepted. Supersedes the slab clause of [0018](0018-v3-training-protocol.md).
  Single-candidate clause amended by [0022](0022-directed-cycle.md). Freeze (item 2)
  amended by [0028](0028-a5-replay-recipe.md): the replay track is reopened for A5 only.
- Date: 2026-12-13. Decided by: owner (Eudes Fileti), proposed by the agent. Process:
  training and simulation protocol (ADR-0013).

## Context
- Five MACE models are trained (v1, v2, v3, A2, A3). None has passed the project's
  validation: stable MLMD on the ID-3 systems and first-shell RDFs against AIMD.
- v2: 4 of 15 ID-3 replicas lost atoms (journal 2026-11-21).
- v3 (ADR-0018) is stage 2, epoch 392 (`docs/mace-v3.md`, Results). Its head-`Default` log
  RMSE_F, 114.69 meV/Å, is above G1's 80.82, so by its fixed rule it cannot go to the slab.
- Without the replay, the validation force RMSE falls to 86.51 (A2, Huber) and to 78.42
  meV/Å (A3, MSE). ID-8 Q1 is yes, ID-9 inconclusive (`docs/v3-ablations.md`).
- Every RDF reading waits for the first-peak window (ADR-0019).

## Decision
1. **A3 is the single candidate** for production MLMD (`configs/mace/pb_mace_a3.yaml`,
   job 11778647, `runs/pb_mace_a3/MACE_models/pb_mace_a3.model`, best epoch 146).
   - It is validated in one pass, claim ID-10 (`docs/a3-validation.md`), fixed before any
     A3 job:
     - stability on the ID-3 systems (ID-6 protocol);
     - G1 and G2 with v3's thresholds;
     - the ID-3 RDF rule with the ADR-0019 window.
   - If it passes, A3 replaces v3 in the slab (ID-7) with v3's slab setup (3×3, float32,
     C5): A3 has the same foundation and size.
2. **Frozen** (not run unless the owner reopens them):
   - A1;
   - ID-8 Q2 (A2's stability);
   - A3's stability under ID-9 (ID-10 replaces it);
   - more training of A2;
   - a v4;
   - v3's LAMMPS exports, ID-6, G1 and G2;
   - the isolated-H2O check of the E0s (neumann);
   - ID-3 on v2 (withdrawn unread).
3. **If A3 fails ID-10**, no ablation is opened in advance; the owner decides (e.g. v3 with
   G1 relaxed).

## Owner's approval and agent's check
- Owner, 2026-12-13: "aprovo". The agent's proposal had three parts:
  - A3 as the single candidate, in one validation pass;
  - the freeze;
  - the ±0.1 Å window (ADR-0019).
- Agent's justification:
  - The project's goal is the MLMD/AIMD comparison, and the training ablations were not on
    that path.
  - A3 is the only new model under the fixed G1 limit: 78.42 meV/Å by its log, a 3% margin
    (the formal G1 is the eval).
  - It needs no more training: R(A3, 120) 79.05, R(A3, 150) 78.42.
  - A2 is above G1 (86.51) and still fell at epoch 149, so it would need more training.
- Agent's check: A3's stability is unknown. Its MSE loss gives a higher RMSE_E (4.37 vs
  A2's 1.72 meV/atom). NVT structure depends on the forces, but the energies are reported.

## Consequences
- ID-3 withdrawn unread; ID-6 withdrawn before any run; ID-8 final on Q1, Q2 withdrawn;
  ID-9 final, inconclusive.
- New: `docs/a3-validation.md` and claim ID-10. ID-7's model becomes A3 if ID-10 passes,
  before any ID-7 run.
- The runs of v3 and A2 stay in `runs/`.
