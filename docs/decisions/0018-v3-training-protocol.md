# 0018. Training protocol of the v3 model: multihead replay fine-tuning against MLMD instability
- Status: Accepted (2026-12-02, SDumont; C5 was the last open item). Slab clause (the
  slab runs v3) superseded by [0020](0020-a3-single-candidate.md).
- Date: 2026-11-29. Decided by: owner (2026-11-29 to 2026-12-02), proposed by the agent.
  Process: training protocol (ADR-0013).

## Context
- **The failure.** `pb_mace_v2` lost atoms in 4 of 15 ID-3 MLMD replicas (1.0–5.1 ps;
  interface-1 3/5 and cubo222 1/5).
  - The interface-1 blow-ups start at one site, Fe56, with N–N below the training NN range
    (journal SDumont 2026-11-21, 2026-11-29).
  - The Na label noise is excluded: ID-4 is final, yes, and ADR-0017 keeps the labels.
  - A LAMMPS repulsive wall is rejected by the owner.
- **The v1 and v2 protocol**: naive fine-tuning (`multiheads_finetuning: False`) of
  `data/foundation/mace_mp_small.model` (no pair-repulsion term), `E0s: "average"`, and an
  LR that never decayed (`patience` 40 < `scheduler_patience` 50).
- **MACE docs** (neumann, 2026-11-29; quotes in the v3 brief):
  - naive fine-tuning has the worst MD stability and multihead replay the least failure;
  - ZBL "does not prevent these many-body holes";
  - `average` E0s are to be avoided;
  - second-generation MP foundations add core repulsion.
- **Installed MACE** (`v0.3.15-46-g667eee4`; `docs/mace-v3.md`, Facts):
  - a fine-tuned model inherits the foundation's pair repulsion and ignores
    `--pair_repulsion`;
  - `estimated` E0s correct the foundation's E0s by least squares;
  - the dataset's composition rank is 3, so `average` leaves three E0 directions arbitrary.

## Decision (proposed; each item needs the owner's "ok")
Train a new model, v3, on the same data and split as v2. It changes only:
- **C1** multihead replay fine-tuning;
- **C2** a second-generation foundation with a pair-repulsion term;
- **C3** explicit isolated-atom E0s at the qz level, else `estimated`;
- **C4** a scheduler patience below the early-stopping patience;
- **C5** the model size, chosen after the smoke MD speed.

v3 is judged by its own stability rule (ID-6) and by two accuracy guards fixed before
training (`docs/mace-v3.md`). The protocol is not an ablation.

## Owner's approval and agent's check
- Owner, 2026-11-29: "Vamos fazer tudo como recomendado. Consulte a pagina e traga os
  arquivos necessários, primeiro pro meu laptop depois para o SD."
- C2 closed, 2026-11-29: `mace-mp-0b3-medium.model` (sha256 `2f2be696…b012`) has
  `pair_repulsion_fn` (`ZBLBasis`) and covers H, C, N, O, Na and Fe (`docs/mace-v3.md`,
  Facts).
- C1-b, owner "sim": `num_samples_pt` 10000 with `filter_type_pt combinations`, i.e. all
  1066 replay configurations made only of our elements, padded with 8934 random ones.
  Replay through `--pt_train_file mp` from the offline cache (a file path would be read
  with our `REF_*` keys).
- The status stays Proposed until C3 is settled: explicit E0s need the qz isolated-atom
  settings (U on Fe, spin states); the fallback is `estimated`.
- C3 settings, 2026-11-29 on neumann. Owner: "me ajude com tudo que o agente do sd
  sugere", accepting the E0 brief's recommendations: no U on the lone Fe, Fe with U
  reported only, boxes 15 and 18 Å, the multiplicities and checks of the brief.
  `docs/mace-v3.md`, "C3 on neumann", has the runs and the checks. The status stays
  Proposed until the E0s pass, or the owner falls back to `estimated`.
- C3 by measurement, 2026-11-29 on neumann. Owner: "vamos de 2", answering the agent's
  analysis of U.
  - E0s change no force, and the free E0 directions change no energy difference between
    our systems. Their effect is through training.
  - Two smoke runs, explicit isolated-atom E0s and `estimated`, are compared by the rule in
    `docs/mace-v3.md` ("C3 decided by measurement"), fixed before any smoke run.
- C3 SCF of the atoms, 2026-11-29 on neumann. Owner: "ok. vamos com 1e-5".
  - OT CG with 3PNT, FULL_ALL with ENERGY_GAP 0.001, EPS_SCF 1e-5.
  - A reference check against the SCF tests.
  - The 18 Å points restart from the 15 Å wavefunctions.
  - Details in `docs/mace-v3.md`, C3 on neumann.
- C3 decided by its fixed rule, 2026-12-02: B, `E0s: "estimated"`. A (explicit E0s) was
  not admissible: initial 430.06 meV/atom against the 400 limit; B gave 10.55
  (`results/mace-v3b-smoke/`, `results/mace-v3a-smoke2/`; `docs/mace-v3.md`, Results).
  The fine-tuned models keep the foundation's `ZBLBasis`.
- C5 decided by the MD checks, 2026-12-02 (`docs/mace-v3.md`, Results, C5). Owner: "sim,
  prossiga", answering the agent's proposal: keep the medium model; the slab MLMD runs the
  3×3 slab in float32 on one V100; the ID-3 systems (ID-6) stay in float64.
  - MP-0b3 exists only as medium. On one V100 the 4×4 slab fits in neither float64 nor
    float32, and the 3×3 does not fit in float64; the 3×3 in float32 fits (peak 23 940 of
    32 768 MiB) at 0.486 timesteps/s.
  - A 4-GPU domain-decomposition run failed at MPI start and was not retried; a small
    foundation was not needed.
- The agent's justification for each item is in `docs/mace-v3.md`, Design.
- Open facts: internet on SDumont (the files came through the owner's laptop); the exact
  release of the current v1/v2 foundation file (MACE-MP-0 small, first generation, by size
  and architecture).

## Consequences
- **Downloads** (foundation, replay data) need the owner's "ok", or the files come through
  the owner's laptop.
- **Cost:** replay costs 3–15× naive per epoch (docs), plus any change of model size;
  smoke runs measure it first. Measured: 20–22 min per epoch on one V100 (stage 1, 200
  epochs: ~70 h); MD 2.1–3.3× slower than v2 on the ID-3 systems.
- **Tooling:** `scripts/prep_mace_train.py` must handle `pt_train_file` and an E0s file.
- **Comparisons:** v2 stays the reference for the accuracy guards.
- **Slab:** the slab MLMD waits for v3 to pass ID-6. It runs the 3×3 slab in float32 (C5),
  so ID-5, fixed on the 4×4, is replaced by ID-7 before any run.
