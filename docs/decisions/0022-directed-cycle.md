# 0022. Directed cycle: find holes in 3×3 MLMD, rebuild them in labelable cells, label, retrain
- Status: Accepted. Supersedes the active-learning clause of
  [0021](0021-scope-dataset-generation.md) (item 5, "active learning stays out") and amends
  the single-candidate clause of [0020](0020-a3-single-candidate.md) (item 1): a
  directed-cycle model may replace A3 after its own claim. Stop clause (item 2)
  superseded by [0025](0025-directed-cycle-stop-test.md).
- Date: 2026-12-15. Decided by: owner (Eudes Fileti), proposed by the agent. Process:
  scope and training protocol (ADR-0013).

## Context
- The 3×3 slab (`slab100-thick-3x3`, 3699 atoms, 30.261 × 30.261 × 50.295 Å) is the
  production size. Larger cells do not fit in SDumont GPU memory (4×4: C5 of
  `docs/mace-v3.md`; `docs/slab-thick.md`). Owner, 2026-12-15: 3×3 is the best we can do.
- A3 was not stable on it. In rep1 of 11785271, a Na pair went from 2.2420 Å (frame 109)
  to 1.2774 Å (frame 110). The training set's Na-Na minimum is 3.53 Å
  (`results/na-distance-reports-a3/`). ID-7 was withdrawn; ID-11 (pending) asks whether
  float64 A3 has a short-range Na-Na barrier.
- The labelled systems of `consolidado` have 60 to 530 atoms (cubo222 is the largest). A
  DFT single point of a 3699-atom frame with the `consolidado` protocol is not practical.
- A3's energy and forces on an atom depend only on atoms within its receptive field,
  12.0 Å (r_max 6.0 Å, two interactions; `runs/pb_mace_a3/MACE_models/pb_mace_a3_run-1.log`).
  A local motif can therefore be represented in a smaller cell.
- A one-sided Na-Na restraint (option A, `src/na_restraint.py`) passed its pair-zero dev
  check on the 3×3 (2026-12-15). The choice of restraint waits for ID-11.

## Decision
1. **The directed cycle** ("ciclo dirigido") is in scope. It is a targeted form of active
   learning. One iteration:
   1. **Explore.** Run MLMD of the 3×3 slab with the current model. An exploration run may
      carry the Na-Na restraint, so that a known hole does not end it; a frame where the
      restraint acts is flagged as a Na-Na hole.
   2. **Detect.** Flag frames that leave the training coverage. The first detector is
      geometric: for each element pair, the minimum distance in the frame against the
      minimum in `train.xyz` (`src/coverage_screen.py`). Only frames up to the first
      breakup are used; frames after it are not physical. Other detectors (e.g. a
      committee) need their own decision.
   3. **Rebuild.** Rebuild each flagged motif in a labelable cell of at most 530 atoms.
      The default cell is the 1×1 slab of the interface systems (267 atoms), whose labels
      already exist at that size. Motifs are rebuilt, not cut: a periodic 1×1 cut from a
      disordered 3×3 frame has artificial seams. The method (e.g. a scan along the
      flagged coordinate, or a 1×1 MLMD driven to the flagged distances) is fixed per
      iteration in its experiment doc.
   4. **Label.** CP2K single points on neumann with the `consolidado` protocol (ADR-0021:
      the protocol doc comes before the first new label). Transfers follow ADR-0021.
   5. **Train.** The next model (A4 for the first iteration) is A3's protocol
      (`configs/mace/pb_mace_a3.yaml`: foundation, loss, hyperparameters, seed) with the
      new frames added on the training side. The new frames go to train or valid by
      motif group, never to test. Dataset version, split and hyperparameters are fixed
      before training (ADR-0013).
   6. **Validate.** Before its MLMD is used, the new model must pass:
      - ID-10's rule again (no loss on cubo-puro, cubo222, interface-1);
      - a 3×3 stability claim with its rule fixed before the run.
2. **Stop.** The cycle ends when the 3×3 runs the production length with no flagged frame,
   or when the owner stops it. Each iteration's jobs stay ask-first on both machines
   (ADR-0005).
3. **A3 stays the production model** until a directed-cycle model passes its claims.
4. **Unchanged:** no Na relabelling (ADR-0017); the ADR-0020 freeze of A1, A2, v3 and v4;
   the independent test set stays a separate owner decision.

## Owner's explanation (verbatim) and approval, and agent's check
- Owner, 2026-12-15 (verbatim):
  - "vamos considerar apenas que 3x3 é o melhor que podemos fazer (já que testes maiores
    mostraram que o sdumont nao tem memoria o bastante para lidar)."
  - "Vamos seguir com os testes 3x3 e verificar se ele o modelo/dataset tem buracos que
    poderiam ser preenchidos com frames obtidos da propria MLMD e que seriam rotulados
    para aprimorarem o dataset para um novo treino."
- Approval: owner, 2026-12-15 (verbatim): "ok, escreve a ADR e começa o varrimento de
  cobertura. Registra o "CICLO DIRIGIDO" pois ele parece ser um caminho bem eficiente para
  a exploracao, rotulagem e treino", answering the agent's proposal: "entra no escopo um
  ciclo dirigido: buracos detectados na MLMD do 3×3 → motivo reproduzido em célula
  ≤ ~530 átomos → rotulado no neumann com o protocolo do `consolidado` → retreino A4".
- Agent's justification:
  - It fixes the cause (missing data) instead of hiding it; the restraint can only hide it.
  - Rebuilding motifs in 267-atom cells keeps each label at the cost of the existing
    interface labels.
  - The 12 Å receptive field makes a local motif transferable between cell sizes.
  - Holes are found where they matter, in the production system and model.
- Agent's checks and limits:
  - In a 1×1 cell (10.087 Å) a motif meets its own periodic image inside the 12 Å
    receptive field. The labelled environment is therefore not identical to the 3×3 one.
    The interface labels share this limit.
  - The geometric detector sees only short contacts. A hole with normal distances (a
    wrong energy at normal geometry) needs another detector.
  - Each iteration costs neumann core-hours (labels) and SDumont GPU hours (training,
    validation, MLMD). TODO(owner): neumann cost of one 267-atom `consolidado` single
    point.

## Consequences
- Changed with this ADR:
  - `CLAUDE.md`: Project (active learning leaves "out of scope");
  - status lines of ADR-0020 and ADR-0021;
  - `docs/decisions/README.md`;
  - `docs/glossary.md` (Directed cycle).
- First iteration:
  - coverage screen of the 3×3 rep1 (frames before the breakup) and the four 1×1 runs;
  - ID-11;
  - the label-protocol doc (ADR-0021, item 2);
  - an experiment doc with the rebuild method, then the A4 claim.
