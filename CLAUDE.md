# CLAUDE.md — pb-mace

Instructions for the agent working in this repo. Personal preferences (tone, name, execution
habits) live in `~/.claude/CLAUDE.md` on each machine, not here. This file holds project
rules and conventions only. Keep it under ~160 lines; history goes to `docs/journal.md`.

## Project
- **pb-mace**: train a MACE machine-learned force field (MLFF) on an existing, already
  labelled Prussian-blue dataset; test and validate it; run MLMD with it and compare its
  RDFs with the AIMD RDFs (owner, 2026-11-17). Main MLMD object: the PB(100)/water slab
  (ADR-0015). Na labels: the legacy 700/70 labels are kept, no Na relabelling (ADR-0017,
  claim ID-4; ADR-0016 superseded). Out of scope now: dataset generation (new AIMD,
  interface-2, relabelling), active learning.
- Dataset: neumann `~/prussian-blue/cubo/dataset/consolidado/` (2026-11-16): MACE extxyz
  train/valid/test split by groups, `REF_energy`/`REF_forces` (eV, eV/Å), labels qz; no
  stress/virial for Prussian blue. To SDumont from the owner's Mac (sha256: journal
  2026-11-17). Other training files on SDumont: TODO(owner): path, at the first session.
- Validation plan (owner, 2026-11-17): short MLMD runs of interface-1, cubo222 and
  cubo-puro; their RDFs compared with AIMD RDFs of the same systems, computed on neumann.
- Machines: training and MLMD on SDumont, clone and store in
  `/scratch/acmes/eudes.fileti3/projects/` (ADR-0014; purge rule unknown: keep anything
  irreplaceable elsewhere too); neumann: setup and the AIMD RDFs.
- Legacy (read-only, ADR-0008): neumann `~/prussian-blue` (owner's CP2K/AIMD work).
- Unpublished work: private repo; data and results stay on the owner's machines.
- Started from lab-template `24a7f02` (2026-11-17, `docs/new-project.md`); remote
  `template` = `~/git/lab-template.git` on neumann.

## Hard rules
- **Never fabricate** numbers, paths, versions, hyperparameters, job IDs, hashes or
  references. Unknown → `TODO(owner): <question>`, and list it in the report.
- **Fix the reading rule first** (ADR-0013). Before the output of a run whose result will
  support a claim or a comparison is analysed, the experiment doc fixes the question, the
  metric, the threshold and what counts as yes, no or inconclusive, and `docs/claims.md`
  gets a *pending* claim with that rule. A model's dataset version, split and
  hyperparameters are fixed before it is trained. The rule is never changed after the
  results are seen; a changed rule makes a new claim.
  Benchmarks, dataset generation/labelling, tests and toy jobs are exempt (still ask-first).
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
2. Run that will support a claim or comparison? Copy `docs/experiment-template.md`, fix
   the reading rule and add the *pending* claim before anything runs.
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
- Updated: 2026-12-09 — sdumont
- State: on neumann, SDumont (`/scratch`, ADR-0014) and GitHub; `pb_mace_v2` is the current model;
  main MLMD object: the PB(100)/water slab (ADR-0015), thick-water build in
  `data/slab100-thick/`, run as a 3×3 in float32 (ID-7 rule fixed, ID-5 withdrawn;
  `docs/slab-thick.md`); Na labels: legacy kept, q1 rejected, no relabel (ADR-0017; ID-4
  final yes; `results/na-q1-check/`); ID-3 MLMD: 4 of 15 replicas lost atoms (journal
  2026-11-21), RDFs pending; v3: ADR-0018 accepted (C1 replay, C2 MP-0b3 medium with ZBL,
  C3 B `estimated` E0s, C4, C5 medium + slab 3×3 in float32; `docs/mace-v3.md`), stage 1
  ended (11767081, best epoch 196, RMSE_F 115.93 meV/Å), stage 2 job 11778591 running (start checks pass);
  v3b trained with MACE's Huber (`universal`) loss, not its configured MSE (journal
  2026-12-09); ablations A2 (no replay, Huber) and A3 (no replay, MSE) running
  (`docs/v3-ablations.md`, ID-8, ID-9; start checks pass; smokes registered); epoch-71 preview on interface-1: S-yes, RDFs
  framework yes, water and Na inconclusive, G1 stays (journal 2026-12-06); RDF first-peak
  window set by noise in 7 of 26 AIMD pairs (ID-3 held); ID-1–ID-3, ID-6–ID-9 pending; V7
  in `pb-mace-store/manuscript/`.
- Now (neumann): none (training and MLMD run on SDumont).
- Now (SDumont):
  - v3 stage 2: job 11778591 (`runs/pb_mace_v3b_s2`, `sequana_gpu`, 4 days; RUNNING since 2026-12-09 09:59, end estimated 2026-12-12 ~09:30–10:30, limit 2026-12-13 09:59; the four start checks pass, journal 2026-12-09): when ended: model v3 (stage 1 epoch 196 or stage 2, lower head-`Default` loss), register, LAMMPS export float64 and float32 (`--head Default`), then ID-6, G1, G2 (ask each job).
  - Ablations (`docs/v3-ablations.md`, ID-8, ID-9): A2 11778646 and A3 11778647 (`runs/pb_mace_a{2,3}`, `sequana_gpu`, 36 h; RUNNING since 2026-12-09 09:59, end estimated 2026-12-10 ~11:30–12:15, limit 2026-12-10 21:59; start checks and ZBL pass, journal 2026-12-09): when ended: register the MACE logs (A2, A3, v1, v3b stage 1), `src/training_log.py`, Q1 and Q3; then Q2 (ask each job); A1 only if A2 is not stable.
- Later:
  - ID-3: MLMD RDFs (`configs/rdf/mlmd_pb_mace_v2.json`), `src/rdf_compare.py --unstable cubo222_r4,interface-1_r2,interface-1_r3,interface-1_r5`, register, apply the rule; held until the window decision (Waiting on owner).
  - RDF comparison figure script (session scratchpad, 2026-12-06) into `src/` with a test, if ID-3 or ID-6 needs it.
  - Before the slab production: float32 eval comparison of the 3×3 (LAMMPS = MACE, dev job); 3×3 float32 production config; ID-7 analysis script with tests (`docs/slab-thick.md`, TODO(agent)).
  - Slab for a paper: slab-thickness and lateral convergence, a Na reference other than the 400/60 AIMD (ADR-0015).
  - ID-1, ID-2: test metrics in `runs/pb_mace_v{1,2}-test/` (written 2026-11-20, unlogged), register both, apply their rules; V7 `[PENDING]`s.
  - Into `src/` with tests: Fe-motif coverage, training NN range, Fe56 site check (journal 2026-11-21); then diagnose cubo222 rep4.
  - `prep_mlmd.py --check` parses only IN_CHECK: also run the production input briefly (2026-11-21 failure); it also refuses `replicas: 1` under `--check`.
  - `tests/test_prep_mace_train.py` run alone fails on its import order (it already did before; the suite is fine).
  - Na doc "Not known" items (journal 2026-11-20; diff first); prep `grid_points()` gives 250, CP2K 256 at 1600 Ry: fix before reuse.
  - `sdumont.yaml`: GROMACS modules exist; login node has 2 V100 (diff first).
  - Multi-GPU LAMMPS (domain decomposition): `bash -c` inside `srun --mpi=pmi2` fails at MPI_Init (11766975); direct `srun` untested; only if a larger slab is needed.
  - `template` remote on SDumont once lab-template is on GitHub (ADR-0012).
  - `prep_mace_train.py`: refuse `--max-chain` > 0 on a `*_dev` partition (one job at a time there; 11778592, journal 2026-12-09).
- Waiting on owner:
  - `docs/v3-ablations.md` (How to run, step 2): cite `results/mace-a3-smoke/` and `results/mace-a2-smoke2/` for the smoke facts (agent's proposal, journal 2026-12-09, third entry; diff first).
  - RDF first-peak window set by noise in 7 of 26 AIMD pairs: agent's proposal (journal 2026-12-09, second entry): extremum within ±0.1 Å on the 5-bin mean, ADR-0019, new claim ID-10, ID-3 withdrawn unread; before ID-3 and the v3 RDFs.
  - Dataset: which labelled subsystems outside `consolidado` exist (all 20 config types are in already); which run "nem chegou a evoluir".
  - Paper on cubo222 and the interface: scope of dynamics (diffusion), DFT single points on MLMD frames (agent's proposals 2026-12-06).
  - v3: brief sha256 mismatch; the duplicate v3 files in `/scratch/acmes/eudes.fileti3/` (delete?); (a) targeted DFT data "vamos discutir mais".
  - Slab: the v2 `--check` in `runs/slab100-thick-check-v2` (4×4, v2) is obsolete now that the slab runs v3 in float32: drop it?; production start frame (frame 1352 holds the Fe56 site); `configs/mlmd/slab100_test.json` (3×3, thin water) still needed?
  - Slab paper: the 2–3 central questions (agent's proposal 2026-11-25).
  - ID-1/ID-2: which files to register; add the Na grid-error limit to both (diff first).
  - SDumont: cost unit (ADR-0005), `/scratch` purge rule, Slurm e-mail at job end.
  - neumann: isolated-H2O check of the v3 E0s (agent's proposal 2026-12-02; one small CP2K job): run or not.
  - Git author name on SDumont (`fileti-fileti`) vs neumann (`Eudes Fileti`): keep or align.
  - Manuscript V7 `[CONFIRM]`s: b/TS/TSr variants, interface_aimd/longa, gate, AIMD block length, per-system std.
  - Independent test set (no test frames of cubo222 or the interface-1 AIMD): dataset generation is out of scope now.
- Last sync — neumann: 2026-12-04, end-of-session commit on top of `dc9b005`
- Last sync — sdumont: 2026-12-09, end-of-session commit on top of `e78fe7b`
<!-- END STATUS -->
