# 0026. Label SCF: outer-loop cap of 4 (label) and 6 (prep) for new labels
- Status: Accepted
- Date: 2026-12-17. Decided by: owner (Eudes Fileti), proposed by the agent. Process:
  label protocol (ADR-0013, ADR-0021).

## Context
- The qz label protocol (`docs/label-protocol.md`) uses OT DIIS with MAX_SCF 100 and
  OUTER_SCF MAX_SCF 10 in the label, and MAX_SCF 150 with OUTER_SCF MAX_SCF 60 in the
  400/60 Ry ATOMIC prep of the 411-atom frames.
- Label stage 1 (jobs 4673–4676, 83 frames of 267 atoms, `results/dc1-s1-*-labels/`;
  SCF traces read from `relabel.out`; agent's session script, not registered):
  - 70 frames converged (64 OK, 6 ESTADO at the gate), all within 1–4 outer passes
    (48–358 inner steps), at E −3949.68 to −3949.90 Ha, S² 420.2.
  - 13 frames did not converge (NAO_CONV). Each one reached the same basin
    (E −3949.69 to −3950.27 Ha, smallest gradient 1.1e-6 to 1.3e-5, criterion 1e-6) and
    stalled there under DIIS. Then, in outer pass 4–7, the energy fell steadily to
    −3966.7 to −3991.7 Ha (17–42 Ha below the basin; S² 400–446). That is not a physical
    state. All 13 ran the full 11 outer passes (1100 inner steps) and were dropped by the
    gate.
  - The NAO_CONV frames are 16% of the frames and took 14.4 of the 23.7 h of CP2K time.
  - No frame converged after its 4th outer pass.
- The cause of the descent is not known. CP2K's warning "DFT+U energy contribution is
  negative" appears at every step of every frame, OK frames included, so it does not
  separate the two groups.
- Prep: in pilots 1 and 2 the two 411-atom preps converged in 2 and 3 outer passes. A prep
  that ran away like a label would run up to 61 × 150 steps, about 17–22 h at the
  pilots' 6.7–8.8 s per step.

## Decision
New labels from label stage 2 on (`src/cp2k_label.py`, config key `outer_max_scf`):
1. Label input: OUTER_SCF MAX_SCF 4 (legacy 10).
2. Prep input: OUTER_SCF MAX_SCF 6 (legacy 60).
Everything else in the protocol is unchanged: inner MAX_SCF, EPS_SCF, OT settings, the
gate. With MAX_SCF 10, CP2K ran 11 outer passes. With 4 and 6, it is expected to run at
most 5 and 7; this has not been observed yet.

## Owner's explanation (verbatim) or approval, and agent's check
- Item 1, 2026-12-17: "aprovo D1".
- Item 2, 2026-12-17: "ok pra tudo." (answer to the agent's proposal of the prep cap of 6, made
  with the stage 2 plan).
- Agent's check: a frame that converges within the cap follows the same SCF path as
  before, so its label is unchanged. In stage 1, the cap of 4 would have kept every
  converged frame. With the cap, a NAO_CONV label costs at most 5 of its current 11
  passes. The prep cap rests on only 2 prep runs (2 and 3 passes), so 6 leaves a margin
  of 2×. A prep that does not converge aborts (`IGNORE_CONVERGENCE_FAILURE F`), and the
  job script then skips its label. That frame is lost.

## Consequences
- Stage 1 labels (cap 10) and stage 2 labels (cap 4) are the same protocol for every frame
  that passes the gate.
- A frame that would have converged after pass 4 (label) or 6 (prep) is lost. None did
  in stage 1, and the prep evidence is thin: count the preps that hit the cap in stage 2.
- Recovering NAO_CONV frames with another SCF setting (D2, journal 2026-12-17) is a
  separate decision.
