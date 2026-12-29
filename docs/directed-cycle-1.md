# Directed cycle, iteration 1: Na contacts at the PB(100) surface (ADR-0022)

Opened 2026-12-15. Decisions 1, 2, 3, 5, 6 and 7 approved by the owner on 2026-12-15;
decision 4 (label budget) on 2026-12-17. A4's claims are fixed here and in
`docs/claims.md` before A4 is trained (ADR-0013). Frame selection, labelling and the
dataset build are dataset generation, which is exempt from the reading rule (CLAUDE.md,
Hard rules).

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

  - Framework pairs (Fe-Fe, Fe-C, Fe-N, C-C) go beyond the 1×1 only from frame 98 on,
    and below 0.9 × their training minimum only from frame 99 (Fe-Fe 3.950 Å). Most of
    them do so in frames 106–109, as the collapse starts. Before frame 98 there is one
    framework flag, Fe-N 1.8074 Å against 1.8087 Å at frame 24, within the 1×1 range.
- **Motif M1: Na in the surface cages.**
  - Surface Fe 2882 (outer Fe plane, z 17.6 Å) takes Na 673, 2726 and 2727
    (z 19.4–20.0 Å) to within 2.48 Å.
  - The pair 2726/2727 stays below the Na-Na training minimum from frame 49 to frame
    107, down to 2.65 Å.
  - The collapsing pair (2733/3551) is a different pair.
- ID-11 (yes): in that environment, A3 has no Na-Na barrier down to 2.0 Å and a well
  near 2.2 Å.
- ADR-0023 step 3 (11787496, `results/mlmd-a3-restraint-f90/`): FAIL in both replicas.
  A3 with the Na-Na restraint, restarted from frame 90 of the 3×3 rep1:
  - Na-Na stays ≥ 2.5 Å (minimum 2.512 Å in rep1, 2.849 Å in rep2);
  - framework pairs leave the coverage from frame 7 (rep1) and frame 6 (rep2), and go
    below 0.9 × their training minimum from frame 9 (rep1, C-C 1.493 Å) and frame 14
    (rep2, Fe-Fe 4.049 Å); first at Fe 3345–3351 (sub-surface plane, z 27.6 Å), the
    pair the unrestrained run flagged first at its frame 98, near Na 3555 and Na 2320;
  - before the first framework flag, the Na contacts were Fe-Na 2.699–2.831, C-Na
    2.160–2.301, Na-Na 2.849–3.158 Å, and N-Na ≥ 2.207 Å (inside the coverage).
  - So the hole is not only Na-Na: with Na-Na held, the framework still breaks next to
    Na in the surface cages.
- Framework noise against breakup (A3 training minima, `train.tsv`). The deepest
  framework pair of a run, as a fraction of its training minimum:
  - stable runs: 0.9845 (train-1x1 rep1, Fe-Fe), 0.9983, 0.9984, 0.9912 (the other 1×1
    replicas); 0.9993 (3×3 rep1, frames 0–97);
  - breakups: 0.2088 (3×3 rep1), 0.3967 and 0.5892 (step 3 rep1 and rep2).
  - The strict test (any framework pair below its training minimum) flags thermal noise:
    every stable 1×1 replica fails it at least once in 60 ps.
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
- **Set A: harvest, no rebuild** (approved, decision 1).
  - The flagged frames of the four 1×1 A3 runs, already at labelable sizes.
  - Frames are 0.1 ps apart, so flags come in runs of neighbours. Per replica:
    - anchors: the frame of the deepest flag of each pair kind, always kept;
    - then the other flagged frames, deepest first (the frame's largest relative exit
      1 − d/d_train), each kept if it is at least 0.5 ps from every frame already kept.
  - Tool: `src/dc1_frames.py set-a`, `configs/dc1/set_a.json`; output
    `runs/dc1-set-a-v3/` (frames, manifest, SHA256SUMS). 106 frames (43 of 267 atoms, 63
    of 411), 43 split groups; the deepest flag of each of the 24 (replica, pair kind)
    combinations is in the set; no two frames of a replica closer than 0.5 ps.
  - Superseded selections, kept as a record (not used): `runs/dc1-set-a/` (time order:
    it dropped the deepest Na-H, 2.131 Å, and N-Na, 2.091 Å) and `runs/dc1-set-a-v2/`
    (deepest first without anchors: it dropped the deepest Na-H and two Fe-O exits).
- **Set B: rebuild in the 267-atom interface cell** (approved, decisions 2 and 3). It
  reaches the 3×3 depths, which the 1×1 runs do not.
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
    - The Na contacts of the step 3 run before its framework breakup lie within these
      windows (What the detector found), so no window is added.
    - Config `configs/dc1/b1_windows.json` (`1d3e742`; owner 2026-12-16, "aprovo"):
      - start: first `interface_longa` frame of `data/consolidado/train.xyz` (frame 1352,
        the ID-7 train-1x1 start);
      - pairs (LAMMPS ids): Na-Na 264/266 (5.00 Å), the vertical geometry of the
        collapsing 3×3 pair 2733/3551, through an Fe plane; no B3 source flags it (their
        Na-Na flags are the lateral surface pair 2726/2727, which enters through B3). Fe-Na 7/262 (3.30 Å; Fe 7
        is FeC6 of the outer plane, as Fe 2882). C-Na 50/262 (2.41 Å; C 50 is bonded to
        Fe 7);
      - K 100 eV/Å²: offset F/(2K) 0.04 Å at A3's largest Na-Na force in ID-11's rigid
        scan (8.7 eV/Å; 0.17 Å at ADR-0023's 25); ramp 500 + hold 2500 steps;
        `seed_base` 6000.
    - Job 11789710 (`runs/dc1-b1-windows`, `sequana_gpu`). The train-1x1 production
      replicas ran at 7.6 steps/s, so the 9 windows take about 1 h.
    - Frame selection (owner 2026-12-16, "aprovo"): per window the frames at 1.0, 1.5,
      ..., 3.0 ps, before the window's first framework pair below 0.9 × its A3 training
      minimum (ID-13). The ramp's last frame (0.5 ps) is left out: the pair has just reached
      d0 and the cell has not relaxed around it. The restrained pair must lie within 0.1 Å
      of d0 (a check: the tool refuses, it does not drop). `configs/dc1/set_b1.json`,
      `src/dc1_frames.py set-b1`.
  - **B3, transplant from the 3×3** (approved, decision 7). The Na environment that
    broke the 3×3, moved into the 411-atom thick 1×1 cell. The 3×3 is that cell repeated
    3×3 (30.261 = 3 × 10.087 Å, 3699 = 9 × 411 atoms), and before the breakup its
    framework is within the training range (above), so a Na motif can be placed in the
    same cage of a 1×1 framework with no framework seam.
    - Sources: frames before the run's breakup (first frame with a framework pair below
      0.9 × its A3 training minimum): 11785271 rep1 frames 0–98; 11787496 rep1 frames
      1–8 and rep2 frames 1–13 (their frame 0 is frame 90 of 11785271 rep1). A frame is
      a source if a Na pair kind (Fe-Na, C-Na, N-Na, Na-Na) is below its A3 training
      minimum; at least 0.5 ps between sources of one run, as set A.
    - Motif: the Na of each flagged closest pair (`flags.tsv`), with the water molecules
      whose O is within 3.0 Å of one of those Na (the first minimum of the interface-1
      AIMD Na-O g(r) is at 2.85–2.95 Å, `results/aimd-rdf-reference/`). Motifs that share
      a Na are merged; one built frame per motif.
    - Placement: the motif keeps its displacements from its reference Fe (the framework
      Fe nearest to the motif's Na); it is placed at the same Fe site of the host, the
      sites matched through each run's start structure. The motif's contacts with that
      Fe, and the Na-Na distances inside the motif, are kept exactly.
    - Host: a 411-atom frame of the A3 thick 1×1 runs with no flag, drawn with a fixed
      seed. For each motif Na placed, the host Na nearest to it is removed (Na count
      unchanged); a host water molecule with any atom closer to a motif atom than A3's
      training minimum for that pair kind is removed.
    - Check per built frame (`src/coverage_screen.py` minima): every pair that does not
      involve a motif Na is at or above its A3 training minimum, periodic images
      included. A frame that fails is dropped and counted.
    - Split: train, as B1 (each built frame is the only source of its environment).
    - Refinements (owner 2026-12-16, "aprovo"; tool `src/dc1_frames.py set-b3`, config
      `configs/dc1/set_b3.json`):
      - D1: a built frame keeps the host's 411 atoms in the host's order. Each motif Na
        takes the slot of the nearest host Na; each motif water takes the slot of a
        removed host water. The clashing host waters are removed, plus the nearest others
        until the counts match; a frame with more clashing waters than motif waters is
        dropped. So B3 frames join the 411-atom label blocks of `src/cp2k_label.py` (same
        elements by index, one prep per block).
      - D2: depth cap. A frame is dropped if a motif Na is closer to a non-motif Fe, C, N
        or Na than the smallest flagged distance of that kind over the sources. Only the
        reference Fe contact is kept exactly; the host's framework is not the 3×3's.
      - D3: hosts are distinct, drawn from the unflagged frames at t ≥ 20 ps (ID-7's
        discard), in the order of sha256("seed:host:frame"). Python's `random` keeps only
        `random()`'s sequence across versions, and the scripts run on 3.6 and 3.10.
  - **B2, DFT scan** (diagnostic, few labels). A symmetric Na-Na scan, as in ID-11, in
    one 1×1 frame: d = 2.0 to 3.6 Å in steps of 0.2 Å (9 points). Labelled with DFT, it
    gives the true Na-Na curve in this environment to set against A3's.
    - Frame, pair and tool (owner 2026-12-16, "aprovo"): `src/dc1_frames.py set-b2`,
      `configs/dc1/set_b2.json`. `src/na_pair_scan.py build` is not used: its grid must
      hold ID-11's D_REF (2.5 Å) and rule window (1.0–2.0 Å), and its output is not a dc1
      set, which `src/cp2k_label.py` and `pick` need.
      - Frame 200 (t = 20.0 ps) of the A3 thick 1×1 rep1 (11785273): the first frame at
        t ≥ 20 ps with no flag that is not a B3 host (B2 goes to valid, B3 to train).
      - Pair: Na 263/267, the 1×1 sites of the collapsing 3×3 pair 3551/2733. It is
        vertical, through the Fe plane at 27.7 Å, and 5.38 Å apart in that frame.
      - 411 atoms in the thick 1×1 order, as B3: the two sets can share label blocks.
- Pair kinds that left the coverage only in the 1×1 runs by small margins (Fe-O, Fe-N,
  N-H, Na-H) are covered by set A only.

### 2. Labels
- CP2K single points on neumann with the `consolidado` protocol (ADR-0021, item 2).
  Protocol: `docs/label-protocol.md` (neumann, 2026-12-15), from the legacy inputs
  registered in `results/legacy-label-protocol-qz/`.
- Budget (decision 4, approved 2026-12-17; Decisions, item 4): all 186 frames, the
  267-atom frames first; each 411-atom frame gets its own prep.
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

### 3. Dataset `consolidado-dc1` (approved, decision 5)
- `consolidado` train, valid and test are unchanged. The new frames are added with
  config_type `dc1_A_<pair>`, `dc1_B_<pair>_<d0>` or `dc1_B3_<pair>`.
- Split by group (ADR-0022: train or valid by motif group, never test):
  - set A: a group is a 5 ps block of one replica (about 12 blocks per 60 ps replica);
    about 10% of these groups go to valid, the rest to train. The valid blocks are
    drawn with a fixed seed, recorded with the dataset, before any label is seen;
  - set B1: every window goes to train (each d0 is the only frame source at its depth);
  - set B3: train;
  - set B2: valid only (diagnostic).
- The test set stays the `consolidado` test, so A3 and A4 are compared on the same test.
- Version: sha256 of train and valid, fixed before training. Fixed 2026-12-18
  (`results/consolidado-dc1/SHA256SUMS`, built at `25bebfd`):
  - `train.xyz` (2682 frames): `3f16dbba2b573defbefba26827f6311b2a1d5c398a7b3ccba5b61345d23d9693`
  - `valid.xyz` (335 frames): `dd1cdcf44ebf9e51711e3b20453a26af20ec39f8bd9f04412617b8f14a89f76c`

### 4. A4 training
- `configs/mace/pb_mace_a3.yaml` with `train_file` and `valid_file` set to
  `consolidado-dc1` and name `pb_mace_a4`. Nothing else changes: foundation, loss,
  learning rate, 150 epochs, seed 1, `r_max` 6.0, float64, E0s `estimated`. The E0s are
  refit on the new train set; that is part of A3's protocol.
- LAMMPS exports (login node; written 2026-12-21 before A4's export). A3's float32
  command was not recorded; this one is rebuilt from `runs/pb_mace_a3/export-f32.log`
  ("Selected head: Default from command line", "Converting model to float32", the
  `time` line) and the `f32/` symlink. The tool writes `<input>-lammps.pt` next to its
  input.

      cd runs/pb_mace_a4/MACE_models
      B=/scratch/acmes/eudes.fileti3/projects/shared/envs/mace_env/bin
      T='wall %e s, user %U s, sys %S s, maxrss %M kB'
      /usr/bin/time -f "$T" $B/mace_create_lammps_model pb_mace_a4.model \
        --head Default --dtype float64 > ../export-f64.log 2>&1
      mkdir f32 && ln -s ../pb_mace_a4.model f32/pb_mace_a4.model
      /usr/bin/time -f "$T" $B/mace_create_lammps_model f32/pb_mace_a4.model \
        --head Default --dtype float32 > ../export-f32.log 2>&1

### 4b. A4 health test (owner directive 2026-12-18; a test, ADR-0027 item 4)
- Owner (verbatim): "assim que o treino estabilizar (achatar a curva) pegue a melhor
  versao salva do modelo e execute uma MLMD teste com a interface 3x3 e veja se ele está
  saudável." Changed 2026-12-21 (owner: "§4b no modelo final"; agent: A4 was at epoch
  125 of 150, so a test during training would save a few hours at most).
- On A4's final model, `runs/pb_mace_a4/MACE_models/pb_mace_a4.model` (MACE writes it
  from its last checkpoint, saved only when the valid loss improves, with the EMA
  weights: the best saved version) → float32 LAMMPS export → the 3×3 slab from frame 90
  of 11785271 rep1, no restraint,
  5 ps, frames every 0.1 ps (`configs/mlmd/pb_mace_a3_slab_f32_restraint_f90.json`
  without the restraint).
- Healthy: in every frame Na-Na ≥ 2.5 Å and no framework breakup
  (`src/coverage_screen.py traj`, ID-13's thresholds), and 5 ps reached. One journal
  line; it changes neither A4's training nor ID-12 or ID-13.

### 5. Claims for A4 (approved, decision 6; pending in `docs/claims.md` before training)
- **ID-12:** A4 passes ID-10's rule, unchanged, on the ID-3 systems.
  Simplified 2026-12-21 (ADR-0027, owner's ok): verdict from A4's RDFs against AIMD
  (framework, water); G1, G2 and stability reported only (`docs/claims.md`).
- **ID-13:** A4 on the 3×3 slab, without the restraint, from ID-7's start, 2 replicas ×
  20 ps (past the 11 ps collapse of A3); read on the first 20 ps of the production run
  (decision 8). The rule reads `src/coverage_screen.py` on
  every frame, so a framework breakup that the job's UNSTABLE test misses is caught.
  Thresholds:
  - framework pairs (Fe-Fe, Fe-C, Fe-N, C-C, C-N, N-N) are compared with A3's training
    minima, `results/coverage-screen-a3/train.tsv`, not with `consolidado-dc1`'s: set A
    carries a few framework flags of the 1×1 runs, which would lower a dc1 bar;
  - a framework breakup is a framework pair below 0.9 × its A3 training minimum: the
    stable runs stay above 0.98 and the breakups go below 0.6 (What the detector found);
  - **yes** if, in every frame of both replicas, Na-Na ≥ 2.5 Å and there is no framework
    breakup;
  - **no** otherwise;
  - **inconclusive** only if a replica does not reach 20 ps for a reason other than the
    model (job failure, time limit).
  - Cost: about 10 h of one V100 per replica at the step 3 rate (2 × 5000 steps in
    18212 s). One `sequana_gpu` job for both replicas (about 20 h) fits its 4-day
    limit (11785271 ran with `-t 4-00:00:00`, journal 2026-12-13).
- Reported only: A4 against A3 on the `consolidado` test; the coverage screen of A4's
  runs.
- **ID-14** (decision 8): the slab water by ID-7's rule on A4's production run (2 × 60 ps),
  which also gives ID-13 (first 20 ps) and the stop test (ADR-0025).

### Fair comparison
A3 and A4 have the same protocol, seed and test set. Only the training data differ.

## Decisions (owner)
Approved 2026-12-15 (verbatim): "ok, aprovado", answering the agent's proposals 1, 2, 3, 5
and 6 below; 4 left to a neumann session.
1. Set A: the 0.5 ps spacing, on all four 1×1 replicas. Approved. Selection changed the
   same day, before any label (owner, verbatim: "ok, muda para mais fundo primeiro e roda
   o v2"; then "ok, implementa as âncoras e roda o v3"): anchors, then deepest first.
2. Set B1: driven windows rather than rigid scans; the list of windows. Approved; the
   step 3 run adds no window.
3. Set B2: a 9-point DFT Na-Na scan as a diagnostic. Approved.
4. Label budget of this iteration. Approved 2026-12-17 (owner, verbatim: "ok, aprovado,
   registra a decision 4"), from pilots 1 and 2 (`results/dc1-pilot-labels/`;
   `results/dc1-pilot2-labels/`, partial: 4672 ended in NODE_FAIL):
   - all 186 frames, in two stages, on n11 with the pilots' layout (96 ranks, 1 thread);
   - stage 1: the 83 267-atom frames not yet tried (set A 38, B1 45), about 8 per block;
   - stage 2: the 96 411-atom frames not yet tried (set A 61 with frame 57, B3 26, B2 9),
     one frame per block, so each gets its own 400/60 prep (`guess: prep`);
   - pilot frames that pass the gate go into `consolidado-dc1` as set A labels (267: 35,
     23, 17; 411: 88); those that failed it (3, 4, 72) are dropped, not retried;
   - after each stage the agent reports the gate rate and the cost; the owner decides
     whether to go on.
   Agent's justification: the 267-atom cost is measured on 5 frames, and n11 is the only
   node with a known CP2K layout. The only 411-atom frame that restarted from another
   frame's prep (57) had not converged after ≥ 9544 s when the node failed; the two
   411-atom frames labelled from their own prep took 1825 and 3712 s in all.
   Pilot data (n11, 96 ranks; pilot 1: CP2K run totals, one frame per run; pilot 2: OT
   step times summed per frame in `relabel.out`, prep as its run total):
   - 267 atoms, 5 frames: 2628, 1754, 505, 499 s converged; 6490 s for the NAO_CONV
     frame (outer SCF cap, 1100 steps); mean 2375 s.
   - 411 atoms, prep on the same frame, 2 frames: prep 1698 and 3613 s, label 127 and
     99 s; mean 2768 s.
   - Gate 3.90 / 0.70: 4 OK, 2 ESTADO (Fe2max 0.75, 0.78), 1 NAO_CONV of 7.
   - Estimate (pilot mean × frames; n = 5 and 2): stage 1 about 55 h of n11, stage 2
     about 74 h, about 12 300 core-hours in all (the pilots: 730). The pilots took the
     deepest Fe-Na frames, so the gate rate of the other frames is not known.
   Node changed before any submission (owner, 2026-12-17, verbatim: "nao, vamos usar o
   n12; vamos usa-lo inteiro"): stage 1 runs on n12 as 4 jobs of 112 ranks x 1 thread
   that share the node (`share_node`), the owner's n12 label layout (zn-proton
   `umbrella-v1`, "n12 four chains", 2026-12-10).
5. Split: set A by 5 ps blocks, about 10% of them to valid; B1 to train; B2 to valid.
   Approved (changed from "about 10% of the (run, replica) groups": set A has only four
   such groups, so one replica or one B1 window would go to valid whole).
6. ID-12 as drafted; ID-13 against A3's training minima, yes/no, inconclusive only for a
   non-model failure. Approved (changed from the dc1 minima and the three-way rule).
   Then, before ID-13 enters `docs/claims.md` and before any A4 run: a breakup is a
   framework pair below 0.9 × its A3 training minimum, not any pair below it, which
   every stable 1×1 replica fails on thermal noise. Approved 2026-12-15 (verbatim):
   "ok, aplica e commita".
7. Set B3, the transplant from the 3×3. Approved 2026-12-15 (verbatim): "ok, aplica e
   commita".
8. A4 runs in parallel, ID-13 inside the production run (owner 2026-12-21, verbatim:
   "submeta §4b, ID-12 e a produção 3×3 em paralelo. junte o ID-13 à produção de 2×60
   ps."). Agent: each sequential step waits about 2 days in the `sequana_gpu` queue (A4
   waited 44 h); §4b is the fail-fast. `configs/mlmd/pb_mace_a4_slab_f32.json` (3×3 and
   `water-bulk`, 2 × 60 ps) serves ID-13 (first 20 ps), the stop test (ADR-0025, 60 ps)
   and ID-14. Cost if ID-12 is no: up to ~67 h of one V100 (3×3) + 7.6 h (`water-bulk`),
   unless cancelled (ask first).
9. The 3×3 and `water-bulk` production is held until §4b is read (owner 2026-12-23,
   verbatim: "ok, commita os sha256 e submete, segura o 3×3"); this changes decision 8's
   "in parallel" for that job only. Agent: A4 gives forces up to ~170 eV/Å on an ordinary
   FeN6 site (Results, test 3); §4b starts from the same frame 90 as
   11787496, the run that gave that frame's motif.
   Released 2026-12-29 after §4b was read as healthy (11798277, `results/mlmd-a4-f90/`)
   and ID-12 as yes (owner, verbatim: "ok, aplica, registra, commita e submete os dois
   jobs"): 11803193 (3×3), 11803194 (`water-bulk`).

## Tools to write (after the decisions)
- Frame selection for set A (from `flags.tsv` and the trajectories), with a test.
- Set B3 transplant (source frames, motif, placement, host, check), with a test.
- Driven windows: a pair `bond` restraint option for `scripts/prep_mlmd.py`, or a small
  input writer next to `src/na_restraint.py`, with the pair-zero check as for ADR-0023.
- Dataset assembly (`consolidado-dc1`) with SHA256SUMS.

## Results
- Test 2 (§2, reported only; 2026-12-18): A3 float64 (`pb_mace_a3.model`, sha256
  `8cedec19…07c26`) on `data/dc1-labels-v1/labels.xyz` (143 frames), job 11792445
  (`sequana_gpu_dev`, 3 min 28 s), `src/mace_errors.py`; `results/pb-mace-a3-dc1-labels/`.
  - All atoms: RMSE_E 2.784 meV/atom, RMSE_F 787.763 meV/Å; A3 on `consolidado`
    `valid.xyz` (G1): 4.368 and 78.420. RMSE_F per element (valid in brackets): Na 645.3
    (400.4), Fe 848.8 (105.2), N 2015.9 (87.1), C 244.3 (41.9), O 61.7 (45.7), H 28.4 (15.0).
  - One frame dominates: frame 139 of `labels.xyz`, B3 index 20
    (`f90-rep1_f007_na2726-2727`), RMSE_F 8508.0 meV/Å. A3 gives 73–137 eV/Å on the six N
    bound to Fe 2 (0-based; Fe-N 2.05–2.37 Å; Na 263 at 2.36 Å from N 24), DFT
    1.2–2.5 eV/Å. The frame passed the gate; it is in A4's train set. Next: the B2 frames
    at 2.0, 2.2 and 2.4 Å (441.8, 313.0, 249.1 meV/Å).
  - Per config_type, RMSE_F: set A, B1, and B3 C-Na and Fe-Na 82–128 meV/Å; B2 262.2;
    B3 Na-Na 2837.7 (frame 139).
  - B2 Na-Na curve, E(d) − E(3.0 Å) in eV, DFT / A3 (`b2_curve.tsv`): 2.0 Å 3.731 / 6.034;
    2.2 2.700 / 4.075; 2.4 2.845 / 2.625; 2.6 1.155 / 1.537; 2.8 0.545 / 0.684. The DFT
    curve is not monotonic at 2.4 Å (cause unknown; not pursued, owner 2026-12-18). The
    geometry is not ID-11's (3×3 frame 109), where A3 had no barrier.
- Test 3 (2026-12-23, reported only): A4's force outliers. A4 float64
  (`23440d59…e4fe`), `src/mace_errors.py`; `results/pb-mace-a4-dc1-labels/` (11798263),
  `results/pb-mace-a4-train-errors/` (11798276).
  - 143 dc1 labels (128 are in A4's train set), RMSE_F: 980.4 meV/Å (A3 787.8); without
    frame 139, 82.9 (A3 122.8), lower than A3 in 140 of 142 frames. Frame 139: 10680
    (A3 8508).
  - 2682 train frames: 349.2 meV/Å; 62.8 without the four frames above 1000 meV/Å: 2678
    (= frame 139; 10680), 1020 (`interface_W4aTSr`, 7642), 2533 (`vacancia_aimd`, 2181),
    790 (`interface_N3`, 1113). A3's train RMSE_F was 62.7 (`results/mace-a3-train/`).
  - In each, 8 atoms (one N-bound Fe and its shell) hold 94–98% of the squared error
    (session script, not registered). In 2678 A4 gives 104–167 eV/Å on the six N, DFT
    1.2–2.5; Fe-N 2.05–2.37 Å.
  - FeN6 sites of the train set by mean Fe-N (session script, not registered): below
    2.22 Å, 0 of 7762 have an error above 5 eV/Å; from 2.22 Å on, 3 of 13. So an open
    shell is needed but the mean Fe-N alone does not set the wall. 2533 is another motif
    (4 N and 2 water O), not scanned.
- Test 4 (2026-12-23, reported only): Fe-N breathing scan (`src/fe_n_scan.py`,
  `configs/fe_n_scan/a4_outliers.json`; `results/fe-n-scan-6models/`), Fe 2 of train frame
  2678 and Fe 56 of 1020, δ −0.10 to +0.10 Å. Reading, fixed before each batch of jobs: a
  wall is |F| > 20 eV/Å on the Fe or its six N at some δ.

  | Model | Foundation | Replay | Loss | First mean Fe-N above 20 eV/Å (2678 / 1020) | Max force (eV/Å; 2678 / 1020) |
  |---|---|---|---|---|---|
  | MP-0b3 | – | – | – | none / none | 2.8 / 2.5 |
  | v3b_s2 | MP-0b3 | yes | Huber | none / none | 3.0 / 3.1 |
  | A2 | MP-0b3 | no | Huber | 2.209 / 2.243 Å | 1156 / 859 |
  | A3 | MP-0b3 | no | MSE | 2.219 / 2.253 Å | 1155 / 939 |
  | A4 | MP-0b3 | no | MSE | 2.209 / 2.243 Å | 1117 / 971 |
  | v2 | MP-0 small | no | MSE | 2.249 / 2.263 Å | 1259 / 1753 |

  - The false force points inwards and grows up to the edge of the grid. The control sites
    (mean Fe-N 1.91–2.11 Å) show no wall in any model, down to Fe-C 1.72 Å; they do not
    reach the opening of the walled sites.
  - The wall goes with the lack of replay, not with the loss or the foundation. Limits: one
    model per recipe, different numbers of epochs, two sites; DFT only at δ = 0.
  - Not shown: that the wall is what broke the 3×3 (step 3 of ADR-0023). It is a candidate:
    frame 139's motif is frame 7 of 11787496 rep1, where that framework left the coverage.
