# CLAUDE.md — pb-mace

Instructions for the agent working in this repo. Personal preferences (tone, name, execution
habits) live in `~/.claude/CLAUDE.md` on each machine, not here. This file holds project
rules and conventions only. Keep it under ~160 lines; history goes to `docs/journal.md`.

## Project
- **pb-mace**: train a MACE machine-learned force field (MLFF) on an existing, already
  labelled Prussian-blue dataset; test and validate it; run MLMD with it and compare its
  RDFs with the AIMD RDFs (owner, 2026-11-17). Main MLMD object: the PB(100)/water slab
  (ADR-0015). Na labels: the legacy 700/70 labels are kept, no Na relabelling (ADR-0017,
  claim ID-4; ADR-0016 superseded). Dataset generation and labelling (AIMD, CP2K single
  points on neumann) are in scope (ADR-0021): one project on both machines; new labels use
  the `consolidado` protocol. Directed cycle (ADR-0022): holes found in 3×3 MLMD are
  rebuilt in labelable cells (≤ 530 atoms), labelled and trained into the next model; A3
  stays in production until that model passes its claims. Out of scope now: interface-2,
  Na relabelling.
- Dataset: neumann `~/prussian-blue/cubo/dataset/consolidado/` (2026-11-16): MACE extxyz
  train/valid/test split by groups, `REF_energy`/`REF_forces` (eV, eV/Å), labels qz; no
  stress/virial for Prussian blue. To SDumont from the owner's Mac (sha256: journal
  2026-11-17). Other training files on SDumont: TODO(owner): path, at the first session.
- Validation plan (owner, 2026-11-17): short MLMD runs of interface-1, cubo222 and
  cubo-puro; their RDFs compared with AIMD RDFs of the same systems, computed on neumann.
- Machines: training and MLMD on SDumont, clone and store in
  `/scratch/acmes/eudes.fileti3/projects/` (ADR-0014; purge rule unknown: keep anything
  irreplaceable elsewhere too); neumann: dataset generation and labelling (CP2K), the AIMD
  RDFs. Transfers go through the Mac: `results/<name>/SHA256SUMS` and a journal entry
  before the files leave; sha256 checked on arrival (ADR-0021).
- Legacy (read-only, ADR-0008): neumann `~/prussian-blue` (owner's CP2K/AIMD work).
- Unpublished work: private repo; data and results stay on the owner's machines.
- Started from lab-template `24a7f02` (2026-11-17, `docs/new-project.md`); remote
  `template` = `~/git/lab-template.git` on neumann.

## Hard rules
- **Never fabricate** numbers, paths, versions, hyperparameters, job IDs, hashes or
  references. Unknown → `TODO(owner): <question>`, and list it in the report.
- **Empirical first** (ADR-0027). Models and simulations are judged a posteriori against
  reference data (AIMD RDFs, experiment, DFT on MLMD frames), not by a-priori gates.
  Before a run, only checks that save the allocation (inputs parse, model loads, a few
  steps run). A claim's rule is 1–3 lines in `docs/claims.md`, fixed before its output is
  read (what is compared, against which reference, what counts as agreement) and never
  changed after; a changed rule makes a new claim. Tests, health checks and tuning: no
  claim, one journal line. Extra checks only when a result surprises or disagrees.
- **Decisions** (ADR-0013, no teach-back): the agent proposes in 2–3 lines (what and why);
  the owner answers "ok" or "approved"; the record keeps that answer and the agent's
  justification. An ADR only for general choices (physics, training or simulation
  protocol, analysis method, infrastructure); experiment choices go in the experiment doc,
  small ones in the journal entry (Decisions).
- **Ask first before:** submitting or cancelling **any** job (until per-machine limits are
  set, ADR-0005); deleting or overwriting files the agent did not create; force-push;
  `sudo` or any system-wide change; anything outside the repo. Existing work directories
  (Prussian blue, ZnCl2, AlCl3, ...) are **read-only**.
- **Secrets:** never ask for or write passwords, passphrases, tokens, VPN credentials or keys.
  Give the owner the command; the owner types it.
- **Explain commands:** git, SSH, VS Code and Claude Code commands get one line (what and
  why). Shell and Slurm: no explanation unless unusual.
- **Fair comparisons:** same model and same compute per run; validation data drawn from the
  training side only; test data never influence a choice.
- **Style:** simplest design, surgical changes, a check for every step (then run it). Show
  the diff before editing an existing file.

## Workflow
**Session loop** (one machine per session): `/start-session` (read-only recap,
fast-forward pull) → work the *Now* tasks → `/end-session` (journal, status, ledger,
results, commit, push). Skills in `.claude/skills/`; their facts come from
`python3 scripts/session_facts.py`.

**Tasks** live only in the status block (ADR-0011): *Now* (this session), *Later*
(backlog), *Waiting on owner* (blocked on the owner's decision or a fact). One line each.
A finished task leaves the block and goes to the journal entry (Done or Problems).

**Task loop** — every step has a check; run it and report its output:
1. Decision involved? Propose it in 2–3 lines; apply only after the owner's "ok"
   (ADR-0013); a general choice gets its ADR before it is applied.
2. Run that will support a claim? Its 1–3-line rule goes into `docs/claims.md` as
   *pending* before its output is read (ADR-0027); tests and health checks need none.
3. Job? Ask first; submit from a dir under `runs/`, clean tree, commit recorded.
4. Ended? At `/end-session`: register results, apply the fixed rule to the claim, cost
   from the ledger.

## Two machines
- `origin` is a private GitHub repo (ADR-0012): pull at `/start-session`, push at
  `/end-session`; one deploy key per (repo, machine) behind an ssh alias `github-<repo>`.
  Repos created before ADR-0012 keep their bare `origin` (`~/git/<repo>.git`) until migrated.
- Scripts detect the machine from `hostname` and read `configs/machines/<machine>.yaml`
  (strict YAML subset, unknown keys rejected; `scripts/machine_config.py detect|show|validate`).
  Paths, partitions, modules, envs and cost unit live there, never hard-coded; `unknown`
  marks an unverified fact and is never replaced by a guess.
- Scripts in `scripts/` use the Python standard library only, run on Python >= 3.6
  (neumann `/usr/bin/python3` is 3.6.8) and must not rely on the active conda env
  (neumann auto-activates `deepmd_intel` in interactive shells only).
  Job scripts activate their env explicitly, from the machine YAML.
- neumann: `/home` is NFS-exported to the nodes; `/scratch` exists on the headnode only.
- SDumont: the login node limits CPU time per process (`ulimit -t 1800`); heavy interactive
  work goes to `salloc`/`srun` on a `*_dev` partition. TODO(owner): confirm usage policy.
- CP2K: never guess MPI×threads; copy the layout of the owner's benchmarked SLURM scripts.

## Conventions
- **Journal** (`docs/journal.md`): append-only, newest first, below the marker line.
  Title: `## YYYY-MM-DD — <machine> — <short title>`; fields Goal / Done (commit hashes, job
  IDs) / Results / Decisions / Problems / Next.
- **ADRs** (`docs/decisions/NNNN-title.md`): Context → Decision (who, date) → owner's
  explanation or approval + agent's check → Consequences. Never edit an accepted ADR;
  supersede it (linked both ways). Index and template: `docs/decisions/README.md`.
- **Claims** (`docs/claims.md`): status final / provisional / pending (+ "negative").
  A number not in a claim is not stated.
- **Results** (`results/<name>/`): verbatim copies + `PROVENANCE.json`, via
  `scripts/register_result.py`; never hand-edited. Legacy results enter as `legacy-*`
  (ADR-0008).
- **Cost**: one ledger per machine, `results/cost_ledger_<machine>.csv`, appended by
  `scripts/cost_ledger.py` from scheduler accounting; failed and cancelled jobs count.
  Only jobs submitted under `runs/` (or given with `--jobs`) are charged to the project
  (ADR-0005, ADR-0009, ADR-0010).
- **Runs** record the exact commit (`git rev-parse HEAD`) and refuse a dirty tree.
- **Never in git**: `data/`, `runs/`, `logs/` (gitignored; symlinks to large storage),
  extensions in `scripts/blocked_extensions.txt` (checkpoints, arrays, archives,
  datasets, trajectories), files > 1 MiB. Enforced by `.githooks/pre-commit` →
  `scripts/check_staged_files.sh`.
- Docs in English; chat with the owner in Portuguese (ADR-0006).
- Commit messages: `<type>: <summary>` (feat, fix, docs, chore, test).

## Where things live
| Question | Place |
|---|---|
| What is true now? | status block below |
| What do we do next? | status block: Now / Later / Waiting on owner |
| What happened? | `docs/journal.md` |
| Why is it built this way? | `docs/decisions/` |
| What can we state? | `docs/claims.md` |
| What is it based on? | `results/<name>/` |
| What did it cost? | `results/cost_ledger_<machine>.csv` |
| What does this word mean? | `docs/glossary.md` |
| Who said so? | `docs/references.bib` (entry only after a Crossref/arXiv check) |
| Machine facts | `configs/machines/<machine>.yaml` |
| Python envs (record only) | `envs/<machine>.environment.yml` |
| Agent permissions | `.claude/settings.json` (ask: jobs, push; deny: force-push, `rm -rf`, edits in `results/`) |

## New clone checklist
1. `git config core.hooksPath .githooks` (turns on the pre-commit hook; per clone).
2. Create the `data`, `runs`, `logs` symlinks to the machine's storage (project repos only).
3. Run the tests: `python3 -I -m unittest discover -s tests` (stdlib only).
4. `scripts/machine_config.py detect` prints this machine's name (else add/fix its YAML).

## Status
<!-- BEGIN STATUS -->
- Updated: 2026-12-30 — sdumont
- State: on neumann, SDumont (`/scratch`, ADR-0014) and GitHub. Main MLMD object: the
  PB(100)/water slab (ADR-0015), `data/slab100-thick/`. Production model: A3 (ADR-0020;
  no replay, MSE, MP-0b3 medium + ZBL), ID-10 yes (`docs/a3-validation.md`): 15/15
  replicas stable, G1 and G2 pass, framework yes, water inconclusive, Na reported (no on
  cubo222 and interface-1, does not gate).
  - On the 3×3 slab A3 was not stable (ID-7 withdrawn 2026-12-14): in rep1 of 11785271,
    two Na collapsed at about 11 ps, the job's UNSTABLE test did not catch it, and the
    job was cancelled. The training set's Na-Na minimum is 3.53 Å; the 3×3 reached 2.24
    and then 1.28 Å (`results/na-distance-reports-a3/`).
  - ID-11 final yes: A3 float64 has no Na-Na barrier down to 2.0 Å (`docs/a3-na-na.md`).
  - Na-Na restraint (ADR-0023): step 3 FAIL (11787496, `results/mlmd-a3-restraint-f90/`):
    Na-Na held ≥ 2.5 Å, the framework broke in both replicas within 1 ps. Owner: A3 +
    restraint is not used on the 3×3; the slab waits for A4.
  - Directed cycle (ADR-0022): the 3×3 is the production size; holes found by
    `src/coverage_screen.py` (`results/coverage-screen-a3/`). Iteration 1
    (`docs/directed-cycle-1.md`): decisions 1–7 approved (sets A, B1, B2, B3; split;
    ID-12, ID-13 pending in `docs/claims.md`; decision 4, label budget, 2026-12-17). Set
    A: 106 frames (`results/dc1-set-a-v3/`); label pilot of 2 frames
    (`results/dc1-pilot/`). A3 stays until A4 passes its claims. Set B1: 45 frames of 267
    atoms (`results/dc1-set-b1/`), 5 per driven window of 11789710
    (`results/dc1-b1-windows/`; no framework breakup in the 9 windows).
    Set B3: 26 frames of 411 atoms (`results/dc1-set-b3/`; D1–D3, 14 of 40 motifs dropped);
    set B2: 9 scan frames of 411 atoms (`results/dc1-set-b2/`); `src/dc1_frames.py set-b3`,
    `set-b2`, `set-b1`.
  - Stop test (ADR-0025, supersedes ADR-0022 item 2): the production model runs the 3×3
    at the production length (2 × 60 ps now) and passes ID-13's rule; the production
    slab claim is the stop test (its rule carries that pass rule).
  - A4's claims: **ID-12 final yes** (2026-12-29, `results/mlmd-a4-compare/`): framework
    yes, water inconclusive, Na no on cubo222 and interface-1, every pair verdict as A3's;
    interface-1 N-H n1 is outside its tolerance in the mean. ID-13 (first 20 ps), the stop
    test and ID-14 (slab water, ID-7's rule; replaces ID-7) are read on the production run
    (`configs/mlmd/pb_mace_a4_slab_f32.json`, dc1 decision 8): pending.
  - Labels: qz protocol in `docs/label-protocol.md`, from the legacy inputs
    (`results/legacy-label-protocol-qz/`); inputs by `src/cp2k_label.py build`. Pilot 1
    (4660, `results/dc1-pilot-labels/`, 96 ranks on n11): gate OK on both frames;
    f267 label 2628 s from `chute.wfn`; f411 prep 1698 s plus label 127 s. Set A frames
    on neumann: `data/dc1-set-a-v3/` (sha256 OK); set B frames: `runs/dc1-set-b{3,2,1}/`
    (sha256 OK). Pilot 2 (4672, NODE_FAIL; `results/dc1-pilot2-labels/`, partial): 5 of
    8 frames written; gate: f267 23, 17 OK, 3 ESTADO, 4 NAO_CONV; f411 72 ESTADO.
  - Decision 4 (`docs/directed-cycle-1.md`, item 4): all 186 frames in two label stages;
    passing pilot frames (267: 35, 23, 17; 411: 88) join set A.
    - Stage 1 (83 frames of 267 atoms, 4673–4676 on n12, `results/dc1-s1-*-labels/`):
      64 of 83 pass the gate (set A 31 of 38, B1 33 of 45); 13 NAO_CONV, all SCF runaway
      (glossary), cause unknown; B1 window NaNa-3.30 has no frame. Cost 2659.41
      core-hours.
    - Outer SCF cap from stage 2 on (ADR-0026): label 4, prep 6.
    - Stage 2 (96 frames of 411 atoms, one prep per frame, 4687–4696,
      `results/dc1-s2-*-labels/`): 75 of 96 pass the gate (set A 49 of 61, B3 20 of 26,
      B2 6 of 9: 2.0–3.0 Å); 13 ESTADO, 0 NAO_CONV, 8 preps at cap 6 (B2 3.2–3.6 Å among
      them); no label at cap 4. Cost 5900.68 core-hours.
  - A4's data (owner 2026-12-18: A4 trains on these; if it fails, mine more frames for an
    A5; D2 not pursued): `results/dc1-labels-v1/` (143 gate-OK frames, 49125 atoms,
    `src/dc1_dataset.py labels`); `consolidado-dc1` (`results/consolidado-dc1/`,
    `configs/dc1/consolidado_dc1.json`, `src/dc1_dataset.py assemble`): train 2554 + 128,
    valid 320 + 15 frames; in `data/` on neumann and SDumont (sha256 OK). Test 2 (report
    only, 11792445, `results/pb-mace-a3-dc1-labels/`, dc1 doc Results): A3's force error
    on these labels is dominated by one B3 frame.
  - A4 (`configs/mace/pb_mace_a4.yaml`, `results/mace-a4-train/`): trained (11792460, epoch
    135), exports and sha256 in ID-12 (`0855364`). It is not the production model.
    - Fe-N wall (glossary; dc1 doc, Results, tests 3 and 4): A4, A3, A2 and v2 give a false
      force up to ~1000 eV/Å when an FeN6 site opens (mean Fe-N ≳ 2.21–2.25 Å); MP-0b3 and
      v3b_s2 (replay) do not (`results/fe-n-scan-6models/`; two sites scanned). Without its
      four outlier frames A4's train RMSE_F equals A3's (62.8 and 62.7 meV/Å).
    - §4b (11798277, `results/mlmd-a4-f90/`): healthy, 5 ps in both replicas from the frame
      where A3 broke. FeN6 sites open to 2.235 Å at most, the onset of the wall; in A3's 3×3
      they passed 2.48 Å in the 2 ps before the Na collapse (journal 2026-12-29).
    - Production run (2 × 60 ps, released by the owner 2026-12-29): 3×3 11803193 RUNNING
      (1.46 ps/h; rep1 at 43.2 ps on 2026-12-30 20:42; ends about 2027-01-02 01:30). Rep1 to
      42.8 ps: no frame below ID-13's bars, FeN6 sites open to 2.206 Å at most
      (`runs/mlmd-a4-f32-slab100-3x3-screen-rep1/`, not registered; journal 2026-12-30).
      `water-bulk` 11803194 COMPLETED, not read. It is A4's test, not slab data, until
      ID-13 and the stop test pass.
    - DFT along the Fe-N scan (a test): 8 frames, δ ±0.05 and ±0.10 Å at the two walled
      sites (`data/fe-n-scan-a4-dft/`, `src/fe_n_scan.py pick`); 4840 (267 atoms) and 4841
      (411 atoms) RUNNING on n12 since 2026-12-24 07:09 (`runs/fe-n-dft-{267,411}-labels`).
  - A5 (ADR-0028, `9a80f36`): A4's protocol plus multihead replay, two arms,
    `configs/mace/pb_mace_a5a.yaml` (`num_samples_pt` 10000) and `pb_mace_a5b.yaml` (1000:
    our six elements only, no padding). Choice by the Fe-N scan (A5b if wall-free); then
    new claims with ID-12's and ID-13's rules. Both RUNNING: A5b 11803179 (epoch 156 of
    200, ends about 2026-12-31 05:00 plus the final metrics); A5a 11803178 (NODE_FAIL
    2026-12-30 15:28 on sdumont8052, requeued by Slurm, resumed 16:09 from the epoch 69
    checkpoint; epoch 80, ends about 2027-01-01 15:00). Replay selection and lr as
    expected. `weight_pt_head` does not reach the Huber loss of multihead mode (checked in
    both machines' MACE).
  - A3 float32 export (`f32/`, sha256 `86992c26…d8c8f`) was checked on the four ID-7
    systems (`results/mlmd-a3-slab-f32-check/`). RDF window: ADR-0019.
  - v3 (stage 2, epoch 392) is above G1 and not used; ID-8 Q1 yes, ID-9 inconclusive.
    Frozen (ADR-0020): A1, A2's stability, v4, v3's ID-6/G1/G2, isolated-H2O E0s.
  - Na labels: legacy (ADR-0017, ID-4 yes). Pending: ID-1, ID-2. V7 in
    `pb-mace-store/manuscript/`.
- Now (neumann):
  - When 4840 and 4841 end: gate, register the labels, compare their forces at the 8 points with the six models of `results/fe-n-scan-6models/fe-n-scan-v2/scan_all.tsv` (one journal line).
  - `cost_ledger.py add --dry-run` with an early `--since`: earlier allocations of requeued jobs (`e46713c`) may be missing from neumann's ledger.
- Now (SDumont):
  - When A5b ends (about 2026-12-31 05:00): its Fe-N scan (ADR-0028 item 2, `sequana_gpu_dev`, ask first). No wall at either site: A5 = A5b without waiting for A5a; write its claims before any A5 MLMD; register the training.
  - ID-13 when rep2 passes 20 ps (about 2026-12-31 22:00): coverage screen (`logs/par_coverage_screen_2026-12-30.py`, same output, 8 processes) and FeN6 opening of both replicas; register the screens. Breakup: ID-13 is no, propose to cancel the rest.
  - When A5a ends (about 2027-01-01 15:00): its Fe-N scan; register the training.
- Later:
  - If ID-13 is yes: stop test, then ID-14 (needs `water-bulk`), when the production run ends (60 ps, about 2027-01-02 for the 3×3); register `water-bulk` (11803194) then.
  - A4's G1 and G2 evals (`pb-mace-a4-valid`, `na-model-check-a4`; ID-12 only reports them): not submitted.
  - `sdumont.yaml`: job limits per user (`sacctmgr`, 2026-12-23): `sequana_gpu_dev` 1 submitted; `sequana_gpu` 4 running, 24 submitted (diff first).
  - If A4 fails ID-13: more frames alone may not remove the Fe-N wall (both scanned sites were in A4's train set), so A5 (ADR-0028) comes first; then mine more frames (owner 2026-12-18; options in the journal): B1 windows on other pairs and starts (no driven Na-Na at 3.1–3.6 Å), B3 motifs in more hosts, Fe-Na contacts (below the training minimum in 117 of 429 frames of A4's 3×3 rep1); for that batch, prep outer cap 6 → 4 with an ADR (stage 2: no converged prep needed more than 3).
  - Agent's proposal, not decided (2026-12-18): after A4 trains, its Na-Na rigid scan against the B2 DFT curve (the fail-fast run from frame 90 became §4b's health test).
  - `configs/dc1/*_labels.json` read `chute.wfn` and `dftd3.dat` in place from `~/prussian-blue/.../interface-1np/base/` (the agent's copy was denied; the owner's did not reach neumann): copy them to `data/legacy-label-protocol-qz/` (owner) before the legacy tree can move.
  - `prep_mlmd.py` and `src/dc1_windows.py build`: refuse a `time` above the partition's limit (`sequana_gpu_dev` 20 min; 11787487 sat PENDING).
  - FeN6 opening script (`logs/fen6_opening_2026-12-29.py`, per window `logs/fen6_windows_2026-12-30.py`; SDumont, not in git) into `src/` with a test, if a claim needs it.
  - Structure check (non-O-H pairs < 0.85 Å, H–H pairs, per-frame displacement; session scratchpad 2026-12-14) into `src/` with a test, if a reading needs it.
  - ID-1, ID-2: test metrics in `runs/pb_mace_v{1,2}-test/` (written 2026-11-20, unlogged); register both, apply their rules; V7 `[PENDING]`s.
  - A3's RMSE_E ~5.5 meV/atom per interface `config_type` (`results/pb-mace-a3-valid/`): check for a per-composition (E0s) offset before any energetic use of A3.
  - RDF comparison figure script (session scratchpad, 2026-12-06) into `src/` with a test: ID-10 was read without it; only if a figure is needed.
  - `rdf_compare.py`: r1 of an all-zero g(r) is the first bin (Na-O, `docs/a3-validation.md`); report it as missing instead (diff first).
  - Slab for a paper: slab-thickness and lateral convergence, a Na reference other than the 400/60 AIMD (ADR-0015).
  - Into `src/` with tests: Fe-motif coverage, training NN range, Fe56 site check (journal 2026-11-21).
  - `prep_mlmd.py --check` parses only IN_CHECK: also run the production input briefly (2026-11-21 failure); it refuses `replicas: 1` under `--check`.
  - `tests/test_{cost_ledger,machine_config,prep_mace_train,register_result,session_facts}.py` run alone fail on import (the suite is fine).
  - Na doc "Not known" items (journal 2026-11-20; diff first); prep `grid_points()` gives 250, CP2K 256 at 1600 Ry: fix before reuse.
  - `sdumont.yaml`: GROMACS modules exist; login node has 2 V100 (diff first).
  - Multi-GPU LAMMPS: `bash -c` inside `srun --mpi=pmi2` fails at MPI_Init (11766975); only if a larger slab is needed.
  - `template` remote on SDumont once lab-template is on GitHub (ADR-0012).
  - `prep_mace_train.py`: refuse `--max-chain` > 0 on a `*_dev` partition (11778592, journal 2026-12-09).
  - neumann: lab-template's ADR for empirical first (ADR-0027, Consequences).
- Waiting on owner:
  - Directed cycle: a ceiling on iterations, e.g. review the strategy if A5 also fails (agent's proposal 2026-12-21; owner: "defino depois").
  - Paper: which first (the model on cubo222/interface, V7, or the slab) and with which model (A3 or A4) (owner: "defino depois"); a model paper needs a transfer test (ID-10 is reproduction).
  - Backlog review: one round of yes/no/drop on this list (agent's proposal 2026-12-21).
  - Stability: the job's UNSTABLE test misses a structural breakup. The 3×3 production claim reads the coverage screen (ADR-0025); agent's proposal, open for other MLMD readings: the coverage screen as a required step.
  - neumann outage 2026-12-16 22:08:55 (8 nodes froze, n12 lost contact; owner reset them 2026-12-17 05:52): root cause (headnode log 21:55–22:10, as root)? n03 down since 2025-12-20.
  - Unused run dirs `runs/dc1-s1-{a267,b1}-labels` (n11 builds, never submitted): owner deletes them (`rm -r`)?
  - n10 for label batches: does it run CP2K, and with which rank layout? (n12: owner's 4 × 112 layout; n09 kills CP2K after ~11–13 h; n01–n08 do not run it; owner-reported)
  - `docs/label-protocol.md` TODO: is `chute.wfn` the interface-1np AIMD wavefunction at i = 5500?
  - ID-7 runs 11785272–11785274 (DONE, not used by any claim): register their logs?
  - Dataset: which labelled subsystems outside `consolidado` exist (all 20 config types are in already); which run "nem chegou a evoluir".
  - Paper on cubo222 and the interface: scope of dynamics (diffusion), DFT single points on MLMD frames (agent's proposals 2026-12-06).
  - v3: brief sha256 mismatch; the duplicate v3 files in `/scratch/acmes/eudes.fileti3/` (delete?); (a) targeted DFT data "vamos discutir mais".
  - Slab: `runs/slab100-thick-check-v2` (4×4, v2) obsolete: drop it?; `configs/mlmd/slab100_test.json` still needed?
  - Slab paper: the 2–3 central questions (agent's proposal 2026-11-25).
  - ID-1/ID-2: which files to register; add the Na grid-error limit to both (diff first).
  - SDumont: cost unit (ADR-0005), `/scratch` purge rule, Slurm e-mail at job end.
  - Git author name on SDumont (`fileti-fileti`) vs neumann (`Eudes Fileti`): keep or align.
  - Manuscript V7 `[CONFIRM]`s: b/TS/TSr variants, interface_aimd/longa, gate, AIMD block length, per-system std.
  - Independent test set (no test frames of cubo222 or the interface-1 AIMD): in scope since ADR-0021; generate it, and when?
- Last sync — neumann: 2026-12-24, end-of-session commit on top of `9a80f36`
- Last sync — sdumont: 2026-12-30, end-of-session commit on top of `e46713c`
<!-- END STATUS -->
