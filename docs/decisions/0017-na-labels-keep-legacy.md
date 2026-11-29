# 0017. Na labels: keep the legacy 700/70 labels; q1 rejected; no Na relabelling
- Status: Accepted. Supersedes [0016](0016-na-label-protocol-q1.md) and the Na
  relabelling clause of [0015](0015-main-object-pb100-slab.md).
- Date: 2026-11-29. Decided by: owner (Eudes Fileti), proposed by the agent. Process:
  labelling protocol (ADR-0013).

## Context
- **ADR-0016** adopted Na q1 at 700/70, on the condition of the q1 check.
- **q1 check, rule v2:** inconclusive, 8 valid frames < 9 (`docs/na-relabel.md`, Results;
  `results/na-q1-check/`; jobs 4417–4420). Reported:
  - D(q1-c700, q9-c2000) = 166.7 meV and D(q1-c2000, q9-c2000) = 172.1 meV, against
    kT = 25.9 meV;
  - D(q1-c700, q1-c2000) = 5.4 meV;
  - q1 failed on 4 of 12 frames: the SCF did not converge on 2, and a low-spin Fe(II)
    moved by more than 0.05 on 2 more;
  - force RMS, q1-c700 vs q9-c2000: Na 83.7, Fe 43.1, N 40.6 meV/Å.
- **The converged alternative** is Na q9 at 2000/70 for every frame. Agent's estimate:
  139–165k core-h, about 15–18 days of n12 (journal 2026-11-29). Owner: "essa é uma aposta
  muito alta".
- **Na model check, claim ID-4:** final, yes (`results/na-model-check-v2/`).
  - On the 12 q1-check frames, the `pb_mace_v2` Na forces differ from the converged labels
    by A = 63.0 meV/Å and from the legacy training labels by B = 364.2 meV/Å. The label
    error is L = 373.9 meV/Å.
  - r_Na = 0.169 and β_Na = 0.040. The verdict is yes in every stratum (r 0.10–0.22).
  - The model averages out the Na grid error of its labels.
  - Reported only: the relative energies of the legacy labels differ from the converged
    ones by D(REF, C2K) = 21.3 meV, below kT. The model's own error is
    D(MACE, C2K) = 105.8 meV.
- **Literature** (agent's review, not a formal check; `docs/na-model-check.md`,
  Background):
  - Grid error is position-dependent noise, and relative-position models smooth most of it
    (Beck and Marsalek 2026).
  - Hetzel and Stein 2026 (MACE, aqueous NaCl) needed converged labels for stable MLPs.
  - ID-4 measured which case applies to this model.

## Decision
- **Labels.** The dataset keeps its legacy qz labels (700/70, Na q9) for all 3047 frames.
- **q1.** Na q1 is rejected as a label protocol.
- **Relabelling.** No Na relabelling is planned, neither with q1 nor with q9 at 2000/70.
  - The Na grid error stays a known limit of the labels.
  - ID-4 bounds its effect on the model's Na forces for interface-1np frames.

## Approval and agent's check
- Owner, 2026-11-29: "Ok para A e B". This answers the agent's proposal A: "ADR-0017,
  substituindo o ADR-0016: manter os rótulos antigos a 700/70, rejeitar o q1 e não
  re-rotular o Na, com base no ID-4 e no teste v2 do q1".
- Agent's justification:
  - q1's error on the relative energies of event frames (166.7 meV) is about 8× that of
    the legacy labels (21.3 meV), and its SCF failed on 2 of 12 frames.
  - The model averages out the Na force error of the legacy labels (ID-4). On these frames
    their relative energies are within kT of the converged ones.
  - A converged relabel would cost 139–165k core-h, with no measured gain for this model.

## Consequences
- **Scope.** The Na relabelling leaves the `CLAUDE.md` Project scope.
  `docs/na-relabel.md` becomes history; its runs and registered results stay.
- **Limits stated with the model's results.**
  - The Na labels carry the grid error (L_Na = 373.9 meV/Å on interface-1np).
  - ID-4 tested 12 training frames of one system. It did not test transfer or MD.
  - The model's own relative-energy error (D = 105.8 meV on those frames) is larger than
    the label difference.
- **Stability.** The MLMD stability of `pb_mace_v2` (ID-3: extrapolation hole at
  N–N < 2.38 Å) is a separate question, for the next model.
- **Revisit** if a later model or system shows Na force errors tied to the labels, for
  example if an ID-4-like check fails on another system.
