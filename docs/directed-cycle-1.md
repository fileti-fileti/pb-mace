# Directed cycle, iteration 1: Na contacts at the PB(100) surface (ADR-0022)

Opened 2026-12-15. Design proposals are marked (proposal) and wait for the owner's ok. No
claim is fixed yet: A4's claims are fixed here and in `docs/claims.md` before A4 is
trained (ADR-0013). Frame selection, labelling and the dataset build are dataset
generation, which is exempt from the reading rule (CLAUDE.md, Hard rules).

## Question
Do labelled frames of motif M1 (Na near the surface Fe, C and other Na), added to A3's
training set, give a model (A4) that:
- runs the 3×3 slab with no Na-Na collapse and no restraint;
- still passes ID-10's rule?

## What the detector found (`results/coverage-screen-a3/`, `src/coverage_screen.py`)
- The training minima per element pair are in `train.tsv`. The water-bulk replicas have
  no flag.
- 3×3 rep1 of 11785271, frames 0–109 (before the collapse at frame 110). These pairs
  go beyond what the four stable 1×1 replicas also reach:

  | Pair | Train min (Å) | 1×1 min (Å) | 3×3 min (Å) | Frames beyond the 1×1 |
  |---|---|---|---|---|
  | Fe-Na | 3.021 | 2.835 | 2.483 | 89 |
  | Na-Na | 3.534 | 3.257 | 2.242 | 56 |
  | C-Na | 2.323 | 2.224 | 2.010 | 24 |

  - Framework pairs (Fe-Fe, Fe-C, Fe-N, C-C) leave the coverage only from frame 98 on.
    Most of them do so in frames 106–109, as the collapse starts.
- **Motif M1: Na in the surface cages.**
  - Surface Fe 2882 (outer Fe plane, z 17.6 Å) takes Na 673, 2726 and 2727
    (z 19.4–20.0 Å) to within 2.48 Å.
  - The pair 2726/2727 stays below the Na-Na training minimum from frame 49 to frame
    107, down to 2.65 Å.
  - The collapsing pair (2733/3551) is a different pair.
- ID-11 (yes): in that environment, A3 has no Na-Na barrier down to 2.0 Å and a well
  near 2.2 Å.
- The four 1×1 replicas (8 Na each; 267 or 411 atoms) also leave the coverage, but by
  less. They have 141 unique flagged frames, mostly Fe-Na, N-Na and Na-Na:

  | Run | Flagged frames | Deepest exits |
  |---|---|---|
  | train-1x1 rep1 (267 atoms) | 33 | Fe-Na 2.922, Na-Na 3.433 |
  | train-1x1 rep2 (267 atoms) | 22 | Fe-Na 2.902, Na-Na 3.352, N-Na 2.125 |
  | thick-1x1 rep1 (411 atoms) | 44 | Fe-Na 2.870, N-Na 2.091, Na-Na 3.464 |
  | thick-1x1 rep2 (411 atoms) | 42 | Fe-Na 2.835, Na-Na 3.257, Fe-O 1.776 |

## Design
### 1. Frames
- **Set A: harvest, no rebuild** (proposal).
  - The flagged frames of the four 1×1 A3 runs, already at labelable sizes.
  - Keep a flagged frame only if it is at least 0.5 ps from the last one kept in the same
    replica. Frames are 0.1 ps apart, so flags come in runs of neighbours.
  - The count after selection is printed by the selection tool, before any label.
- **Set B: rebuild in the 267-atom interface cell** (proposal). It reaches the 3×3
  depths, which the 1×1 runs do not.
  - **B1, driven windows** (training frames). 1×1 A3 MLMD of `slab100-train-1x1` with a
    LAMMPS `fix restrain bond` on one pair, holding it near a target d0:
    - Na-Na: d0 = 2.4, 2.7, 3.0, 3.3 Å;
    - Fe-Na: d0 = 2.5, 2.7, 2.9 Å;
    - C-Na: d0 = 2.0, 2.2 Å.

    Each window runs 3 ps; the first 0.5 ps are discarded; frames are kept every 0.5 ps.
    The rest of the cell relaxes around the pair, so the frames look like what an MD
    visits.
    - Cost estimate: 9 windows × 3000 steps at about 3.4 steps/s (the train-1x1 check)
      ≈ 2.2 h of one V100.
  - **B2, DFT scan** (diagnostic, few labels). A symmetric Na-Na scan, as in ID-11, in
    one 1×1 frame: d = 2.0 to 3.6 Å in steps of 0.2 Å (9 points). Labelled with DFT, it
    gives the true Na-Na curve in this environment to set against A3's.
- Pair kinds that left the coverage only in the 1×1 runs by small margins (Fe-O, Fe-N,
  N-H, Na-H) are covered by set A only.

### 2. Labels
- CP2K single points on neumann with the `consolidado` protocol (ADR-0021, item 2).
  **Blocker:** the protocol doc is not written yet. It comes from the legacy CP2K inputs
  on neumann, so it is a neumann session task.
  TODO(owner): where the legacy CP2K inputs of `consolidado` are on neumann.
- Budget: TODO(owner): neumann cost of one 267-atom and one 411-atom single point. The
  number of labels of this iteration is set from it.
- Transfer: frames from SDumont to the Mac to neumann, and labels back the same way. Each
  transfer gets a registered `SHA256SUMS` and a journal entry; the sha256 is checked on
  arrival (ADR-0021).
- On arrival on SDumont:
  - SCF converged for every frame;
  - `REF_energy` and `REF_forces` in eV and eV/Å, as in `consolidado`.
- Reported only, before any training:
  - A3's energy and force errors on the new labels against its validation errors (G1:
    all-atom RMSE_F 78.42 meV/Å). This is the size of the hole in DFT terms.
  - From B2: the DFT Na-Na curve against A3's.

### 3. Dataset `consolidado-dc1` (proposal)
- `consolidado` train, valid and test are unchanged. The new frames are added with
  config_type `dc1_A_<pair>` or `dc1_B_<pair>_<d0>`.
- Split by group (ADR-0022: train or valid by motif group, never test):
  - groups are (run, replica) for set A and (window) for set B;
  - about 10% of the groups go to valid, the rest to train;
  - B2 frames go to valid only (diagnostic).
- The test set stays the `consolidado` test, so A3 and A4 are compared on the same test.
- Version: sha256 of train and valid, fixed before training.

### 4. A4 training
- `configs/mace/pb_mace_a3.yaml` with `train_file` and `valid_file` set to
  `consolidado-dc1` and name `pb_mace_a4`. Nothing else changes: foundation, loss,
  learning rate, 150 epochs, seed 1, `r_max` 6.0, float64, E0s `estimated`. The E0s are
  refit on the new train set; that is part of A3's protocol.
- Float32 LAMMPS export: the A3 export command was not recorded (Later). Write it down
  before A4's export.

### 5. Claims for A4 (to fix before training; proposals)
- **ID-12:** A4 passes ID-10's rule, unchanged, on the ID-3 systems.
- **ID-13:** A4 on the 3×3 slab, without the restraint, from ID-7's start, 2 replicas ×
  20 ps (past the 11 ps collapse of A3). The run must also report a framework breakup
  that the job's UNSTABLE test would miss (structural check, Waiting on owner).
  Thresholds:
  - **yes** if, in every frame, Na-Na ≥ 2.5 Å and no framework pair is below its dc1
    training minimum;
  - **no** if any replica reaches Na-Na < 2.0 Å or breaks the framework;
  - **inconclusive** otherwise.
- Reported only: A4 against A3 on the `consolidado` test; the coverage screen of A4's
  runs.

### Fair comparison
A3 and A4 have the same protocol, seed and test set. Only the training data differ.

## Open decisions (owner)
1. Set A: the 0.5 ps spacing, on all four 1×1 replicas.
2. Set B1: driven windows rather than rigid scans; the list of windows.
3. Set B2: a 9-point DFT Na-Na scan as a diagnostic.
4. Label budget of this iteration (needs the neumann cost per single point).
5. Split: about 10% of the groups to valid.
6. ID-12 and ID-13 as above, fixed before A4 is trained.

## Tools to write (after the decisions)
- Frame selection for set A (from `flags.tsv` and the trajectories), with a test.
- Driven windows: a pair `bond` restraint option for `scripts/prep_mlmd.py`, or a small
  input writer next to `src/na_restraint.py`, with the pair-zero check as for ADR-0023.
- Dataset assembly (`consolidado-dc1`) with SHA256SUMS.

## Results
- pending
