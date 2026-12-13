# MACE v3: a stable MLMD model for the interface and slab systems

**Status: draft, 2026-11-29 (SDumont).** Owner, 2026-11-29: "Vamos fazer tudo como
recomendado" (C1–C5, the rules and the sequence below, as proposed); "sim" to C1-b
(`num_samples_pt` 10000). Items still open are marked.
- Source: `sdumont_brief_v3_training.md` (neumann, 2026-11-29).
- ADR draft: [0018](decisions/0018-v3-training-protocol.md) (Proposed).
- The claims are proposals (ID-6). They enter `docs/claims.md` only after the owner's "ok",
  and before any v3 training.

## Question
Does a MACE model trained with a changed fine-tuning protocol (v3) run stable MLMD on the
ID-3 systems, without losing accuracy against `pb_mace_v2`? Only if it does is it used for
the PB(100) slab (ADR-0015, ID-5).

## Why
- **The failure.** ID-3 MLMD with v2 lost atoms in 4 of 15 replicas, between 1.0 and 5.1 ps:
  interface-1 rep2, rep3 and rep5, and cubo222 rep4.
  - The three interface-1 blow-ups start at the Fe56 site, with N–N below the training NN
    range (2.382 Å; journal SDumont 2026-11-21 and 2026-11-29).
  - cubo222 rep4 is not diagnosed.
- **Not the Na label noise.** Claim ID-4 is final, yes (`results/na-model-check-v2/`), and
  ADR-0017 keeps the labels.
- **v2's protocol** (`configs/mace/pb_mace_v2.yaml`):
  - naive fine-tuning (`multiheads_finetuning: False`);
  - `E0s: "average"`;
  - foundation `data/foundation/mace_mp_small.model`, which has no pair-repulsion term;
  - `patience: 40` with the scheduler defaults (`scheduler_patience` 50, `lr_factor` 0.8),
    so the LR never decayed.
  The MACE docs name these choices as MD-stability risks (brief, section 3).

## Facts in the installed MACE (Task A, 2026-11-29, SDumont, `mace_env`)
- **Version.** `mace.__version__` is `0.3.15`. The installed code is the source tree
  `/scratch/acmes/eudes.fileti3/projects/shared/source/mace_source` at
  `v0.3.15-46-g667eee4` (2026-03-01), 46 commits after the tag that was read on neumann.
- **Flags** (`mace_run_train --help`):
  - present:
    - `--multiheads_finetuning` (default True);
    - `--pt_train_file` (None);
    - `--num_samples_pt` (10000);
    - `--weight_pt_head` (1.0);
    - `--subselect_pt` {fps, random} (random);
    - `--filter_type_pt` {none, combinations, inclusive, exclusive} (none);
    - `--force_mh_ft_lr` (False);
    - `--pair_repulsion` (store_true, False);
    - `--E0s` ("Dictionary of isolated atom energies", None);
    - `--foundation_model`;
    - `--scheduler_patience` (50; its help text reads "Learning rate factor");
    - `--patience` (2048);
    - `--heads` (dict, None);
    - also `--foundation_head`, `--foundation_model_elements` (False),
      `--foundation_filter_elements` (True), `--real_pt_data_ratio_threshold` (0.1),
      `--lr_factor` (0.8), `--scheduler` (ReduceLROnPlateau);
  - **absent:** `--weight_pt`. The docs' example uses it; in this version the flag is
    `--weight_pt_head`.
- **Pair repulsion in fine-tuning.**
  - `extract_config_mace_model` sets `"pair_repulsion": hasattr(model, "pair_repulsion_fn")`
    (`mace/tools/scripts_utils.py:315`).
  - For `FoundationMACE`, `configure_model` returns
    `modules.ScaleShiftMACE(**model_config_foundation)`
    (`mace/tools/model_script_utils.py:328–329`).
  - So a fine-tuned model has the ZBL term exactly when its foundation has one;
    `--pair_repulsion` is not used on that path.
- **E0s.**
  - `average`: `get_atomic_energies` → `data.compute_average_E0s`
    (`mace/tools/scripts_utils.py:583`; `mace/data/utils.py:361`). It is a least-squares fit
    (`np.linalg.lstsq(A, B, rcond=None)`) of total energies on atom counts.
  - `estimated` (`mace/cli/run_train.py:474`): `data.estimate_e0s_from_foundation`
    (`mace/data/utils.py:391`). It runs the foundation on the training configurations and
    solves `A @ corrections = b`, with b the reference minus the foundation prediction, by
    `np.linalg.lstsq` (min-norm).
  - **This dataset** has composition rank 3 (C = N, H = 2·O, 7·C = 18·Fe + 6·Na;
    `docs/mace-training.md`), so both fits are rank-deficient:
    - `average` leaves three directions of the six E0s set only by the min-norm choice;
    - `estimated` leaves them at the foundation's E0s (zero correction there);
    - explicit isolated-atom E0s at our level fix all six.
- **Multihead E0s.** `pt_head` gets the foundation's E0s (`mace/cli/run_train.py`, the
  "Atomic energies for multiheads finetuning" block). Our head uses its own `E0s` setting.
  The heads are sorted with `pt_head` first.
- **LAMMPS export.** `mace_create_lammps_model` takes `--head`. Without it, it asks
  interactively and defaults to the last head (`mace/cli/create_lammps_model.py`,
  `select_head`). In a job, pass our head explicitly.
- **Foundation file.** `data/foundation/mace_mp_small.model`, sha256
  `2ddb079cee0e131eaaf6912ba581b394551ead283e95c99cfe78c605d10b5736`.
  - Loaded on CPU: `ScaleShiftMACE`; hidden irreps `128x0e`, max_ell 3, correlation 3, 2
    interactions, r_max 6.0, Bessel radial basis, float64, one head `default`; no
    `pair_repulsion_fn`.
  - Foundation E0s (eV): H −3.6672, C −8.4056, N −7.3601, O −7.2846, Na −2.7594,
    Fe −7.0490.
  - Release: unknown. It was not compared with the mace-foundations release page. The
    missing pair-repulsion term fits a first-generation file, but this is not proven.
- **Internet on SDumont:** TODO(owner). The owner brings the files through the laptop.
- **Replay data in the code.** With a foundation given as a path and no `--pt_train_file`,
  `run_train.py:191–199` logs a warning and sets `multiheads_finetuning = False`, so the
  replay file is mandatory. `--pt_train_file mp` downloads
  `https://github.com/ACEsuit/mace-foundations/releases/download/mace_mp_0b/mp_traj_combined.xyz`
  into `$XDG_CACHE_HOME/mace` (`multihead_tools.py:151`, `tools/utils.py:170`). A local
  path is read directly (`run_train.py` `check_path_ase_read` branch).
- **FPS needs `fpsample`, which is not installed in `mace_env`** (`ModuleNotFoundError`).
  With 10000 samples it is not reached (padding, below).
- **Replay keys and route.** For `--pt_train_file mp`, `prepare_pt_head`
  (`multihead_tools.py`) reads the replay with `energy` / `forces` / `stress`, sets the
  pt_head E0s to `foundation`, and `assemble_replay_data` filters and subsamples it.
  - For a file path instead, the pt_head uses a copy of our key specification
    (`run_train.py:239`): `REF_energy` / `REF_forces`, which the replay file does not have.
    The file is also read whole, with no filter and no subsampling.
  - So v3 uses `--pt_train_file mp`, offline: the verified file is placed in
    `$XDG_CACHE_HOME/mace/` under the name the code builds, `mp_traj_combinedxyz` (the file
    name with only alphanumerics and `_` kept). The job sets `XDG_CACHE_HOME` to a
    project dir.
  - The filter needs `--atomic_numbers` (`assemble_replay_data` passes it as
    `filter_atomic_numbers_pt`).
- **Replay content** (`data/replay/mp_traj_combined.xyz`, counted 2026-11-29): 145,923
  configurations, keys `energy`, `forces`, `stress`, `magmoms`.
  - 1066 configurations (34,724 atoms) contain only H, C, N, O, Na and Fe.
  - `combinations` keeps exactly those (`fine_tuning_select.py`, `filter_atoms`).
  - With `num_samples_pt` 10000 > 1066, the selection keeps all 1066 and pads with 8934
    random configurations from the rest (`fine_tuning_select.py`, ~line 448), with
    seed = `--seed`. FPS is not reached on this path.
  - The replay then holds ~0.33 M atoms against 491,772 in our training split (~+67% per
    epoch), before the medium model's own cost.
- **Files on SDumont** (owner's download and scp, 2026-11-29; `sha256sum -c` against the
  laptop's `shasum -a 256`: OK). Each sits with its `SHA256SUMS` and `SOURCE.txt`:
  - `data/foundation/v3/mace-mp-0b3-medium.model`, sha256
    `2f2be696351ac9e94fbe01cdfb6f017679acdbd2db7645209ef55fec9826b012`;
  - `data/replay/mp_traj_combined.xyz`, sha256
    `f4b49a2b67fd265518bc394c6ad3c47428fe9cf24969988c869cd095d51334a2`.
- **MP-0b3 medium, loaded on CPU:**
  - `ScaleShiftMACE`, with `pair_repulsion_fn` = `ZBLBasis`, so
    `extract_config_mace_model` gives `pair_repulsion` True;
  - hidden irreps `128x0e+128x1o`, max_ell 3, correlation 3, 2 interactions, r_max 6.0;
  - Bessel radial basis with the Agnesi distance transform, float64, head `default`;
  - 9,063,204 parameters, 89 elements including H, C, N, O, Na and Fe;
  - foundation E0s (eV): H −1.1173, C −1.2617, N −3.1244, O −1.5484, Na −0.2288,
    Fe −3.5200.
- **Release pages** (read 2026-11-29; no sha256 digest is shown for any asset):
  - `mace-mp-0b3-medium.model`, 75.8 MB, MIT. README: the second-generation release uses
    "core repulsion", and "we recommend using the second generation models for
    fine-tuning". Needs MACE >= v0.3.9.
  - `mace-mpa-0-medium.model`, 75.8 MB, MIT. The README does not say whether it has core
    repulsion, and does not name it for fine-tuning. Needs MACE >= v0.3.10.
  - `mp_traj_combined.xyz`, 567 MB (release `mace_mp_0b`).
  - MACE-MP-0 small assets `2023-12-10-mace-128-L0_energy_epoch-249.model` and
    `2023-12-10-mace-128-L0_epoch-199.model` are both 31.1 MB. Ours is 32,581,838 bytes
    (31.07 MiB) with hidden irreps `128x0e`: consistent with a MACE-MP-0 small (first
    generation) file, but the exact asset is unknown.
- **Tooling.** `scripts/prep_mace_train.py` checks and absolutises only `foundation_model`,
  `train_file`, `valid_file` and `test_file` (`PATH_KEYS`). A replay file
  (`pt_train_file`) or an E0s file would need that list extended, with a test, before a v3
  run. TODO(agent).

## Design (proposal; the owner decides C1–C5)
**Kept from v2:**
- data and split: `data/consolidado` train/valid, `REF_energy` / `REF_forces`;
- loss `weighted` (energy 1.0, forces 100.0, stress 0.0);
- lr 2e-4, batch 2, amsgrad, EMA 0.99, float64, seed 1;
- r_max 6.0, from the foundation;
- model selection: the lowest validation loss of our head.

| # | Decision | Proposal | Why |
|---|---|---|---|
| C1 | Fine-tuning mode | multihead replay: `--multiheads_finetuning True --pt_train_file mp` (offline cache, Facts) `--num_samples_pt 10000 --filter_type_pt combinations --atomic_numbers "[1, 6, 7, 8, 11, 26]" --weight_pt_head 1.0` (C1-b, owner "sim") | The docs (via Tompa et al.) report the least MD-stability failure with replay, and replay suppresses holes. Cost: 3–15× naive (docs). Needs the replay data: `mp` (internet), files brought by the owner, or pseudo-label replay. TODO(owner) |
| C2 | Foundation | `data/foundation/v3/mace-mp-0b3-medium.model` (second generation, MIT); **closed 2026-11-29**: the file has `pair_repulsion_fn` (`ZBLBasis`) and covers our elements | v3 inherits the term (`scripts_utils.py:315`), and the docs recommend the second generation for fine-tuning. Caveat (Warford et al. 2026): MP's selective +U; no foundation matches our +U convention anyway. To verify in the file: elements, architecture, licence |
| C3 | E0s | explicit isolated-atom energies at qz (6 CP2K single atoms on neumann; Fe with or without U and the spin states are protocol questions), else `estimated` | The docs' first choice, and it removes the rank-3 ambiguity. `estimated` is cheap and keeps the null space at the foundation E0s |
| C4 | LR schedule | `scheduler_patience` below `patience`, e.g. 10 against 40 (values for the owner) | v1/v2 never decayed the LR (status, Later) |
| C5 | Model size | decide after the smoke MD speed | 4×4 slab, v2-size model: ~0.39 steps/s estimated from 2.58 katom-step/s, so 100 ps ≈ 71 h per replica. This is an estimate; the slab `--check` measures it. A medium model is slower. **Closed 2026-12-02**: medium kept; slab 3×3 in float32 (Results, C5) |

- **Fair comparison.** v3 changes several factors at once. It is a new model judged by its
  own rule, not an ablation. The cheapest control is naive fine-tuning with the same new
  foundation and E0s (one more training), if the owner wants to know which change matters.
- **Hole data**, decision (a): not now (owner: "vamos discutir mais"). Proposed staging: add
  it only if v3 fails ID-6.

### C3 on neumann: isolated-atom E0s (settings fixed 2026-11-29, before the runs)
Brief: `data/neumann_brief_v3_e0s.md` (SDumont).
- **Owner**, 2026-11-29: "me ajude com tudo que o agente do sd sugere". This accepts the
  brief's recommendations:
  - no U on the lone Fe;
  - Fe with U computed and reported only;
  - boxes 15 and 18 Å;
  - the multiplicities and checks below.
- **Template.** The qz label input of `interface-1np-new/longa/rotulos/b02/relabel.inp`
  (sha256 `ca6ad845…1203`, the base input of the q1 check), computed as the labels:
  REFTRAJ over a one-frame pool, CP2K 2024.1, same DFT, XC, D3(BJ), SCF, OT and grid.
  - It changes only in: `WFN_RESTART_FILE_NAME` removed; `SCF_GUESS ATOMIC`;
    `MULTIPLICITY`; `PRINT_GOP T` (printing only); `ABC`; one atom at the box centre; the
    atom's KIND only, verbatim (lone Fe = the labels' `Fe2` kind, without U; Fe with U =
    `Fe3`); `STEPS`, `LAST_SNAPSHOT` and `TRAJ_FILE_NAME`.
  - `scripts/prep_isolated_e0s.py` checks every input against the template, and CP2K
    2024.1 `--check` parses them.
  - The template keeps `IGNORE_CONVERGENCE_FAILURE T`, so convergence is checked in the
    output.
- **Points.** Boxes 15 and 18 Å, each with:
  - H m2; C m3, m1; N m4, m2; O m3, m1; Na m2; Fe m5, m3; Fe+U m5.
  - That makes 22 single points (`configs/v3_e0s/isolated_atoms.json`).
- **Na shift.** Then one Na at 15 Å moved along x by half a grid spacing, h = box / the
  points of grid 1 in the centred run's output.
- **Layout.** 96 MPI × 1 on n12, as the legacy interface labels and the q1 check.
- **Checks** (`src/isolated_e0s.py`; inputs to training, not a claim):
  - a point is usable if its SCF converged and its Mulliken total spin is within 0.01 of
    MULTIPLICITY − 1;
  - per element, the state is the lowest usable multiplicity at 18 Å;
  - the element passes if the same multiplicity at 15 Å is usable, within 1 meV, and also
    the lowest there;
  - **E0 = its energy at 18 Å** × 27.211386245988 eV/Ha. The brief left open which box to
    use; this is the agent's choice, the larger one;
  - a failing element is not passed on, and the owner decides the fallback (`estimated`).
- **Reported:** every point; Fe with U; the Na shift ΔE; the Fe Mulliken block with
  orbital populations.
- **Back to SDumont:** `data/v3-e0s/` (`E0s.json`, `info.json`, `SHA256SUMS`), through the
  owner's laptop.
- **SCF of the atoms.** The labels' OT settings failed on the isolated atoms, so the SCF
  method was changed; cutoff, basis, pseudopotentials, D3 and integer occupations were kept.
  - **First run** (job 4429, cancelled; `runs/v3-e0s`): H converged, but the C triplet
    stalled at gradient ~2e-6 against EPS_SCF 1e-6, then fell 6.4 eV in an unstable
    stretch. That was a numerical artefact, not a state.
  - **SCF test 1** (jobs 4430, 4431; OT CG, FULL_KINETIC, 2PNT/3PNT; `runs/v3-e0s-scf-*`):
    - C and O converged, with the two line searches agreeing to ~2e-9 Ha;
    - 3PNT never raised the energy;
    - Fe crept down (gradient ~2e-5 at 1 h, TIMEOUT).
  - **SCF test 2** (job 4432; CG, 3PNT, FULL_ALL with ENERGY_GAP 0.001):
    - C and O converged again to the same energies;
    - Fe reached a gradient of 5.7e-6 at best and E = −123.3805074 Ha at the TIMEOUT;
    - at its first gradient below 1e-5, the Fe energy was 0.069 meV above that value (C
      0.023 meV, O ~0).
  - **Final settings** (owner "ok. vamos com 1e-5"): CG, `LINESEARCH 3PNT`, `FULL_ALL` with
    `ENERGY_GAP 0.001`, inner `MAX_SCF 3000`, outer `MAX_SCF 1`, `EPS_SCF 1.0E-5` (inner and
    outer); `configs/v3_e0s/final_L15.json` and `final_L18.json`.
  - **Two stages.**
    - Stage A: the 11 points at 15 Å from the atomic guess.
    - Stage B: the 11 points at 18 Å, each from the converged 15 Å wavefunction
      (`--restart-from`). The Gaussian basis is atom-centred, so it does not depend on the
      box.
    - Then the Na half-grid shift.
  - **Reference check, added before the final runs** (`configs/v3_e0s/reference_energies.json`):
    - C m3, O m3 and Fe m5 at 15 Å must be usable and at most 0.1 meV above the lowest
      energy of the tests (the method is variational);
    - a failure fails the element.
- **Results, 2026-11-29 on neumann.** Jobs:
  - 4433, stage A, 1:43:39;
  - 4434, stage B, 14:12;
  - 4435, Na shift, 1:39.

  All 23 points converged with the expected total spin.
  - **E0s**, 18 Å box, eV (`data/v3-e0s/E0s.json`, `src/isolated_e0s.py` with
    `--references`):

    | Element | E0 (eV) |
    |---|---|
    | H | −12.626140908284086 |
    | C | −146.37444651591252 |
    | N | −265.9252376891125 |
    | O | −431.6016419980006 |
    | Na | −1283.64475450639 |
    | Fe | −3357.354511907243 |

  - **Checks passed.**
    - The lowest multiplicity is C m3, N m4, O m3, Fe m5 (Fe m3 is +1.04 eV).
    - Box dependence, 15 vs 18 Å: at most 0.075 meV (Na; Fe 0.061 meV).
    - References: C +0.023, O +0.0001, Fe +0.069 meV.
  - **Reported only.**
    - δU = E(Fe with U) − E(Fe), 18 Å: −99.3 meV.
    - Na moved by half a grid spacing (0.03125 Å; grid 240³ at 15 Å): +18.7 meV.
    - Fe Mulliken, m5 at 18 Å: d 6.46, s 3.54. The first s function (the 3s semicore) holds
      ~2.0, so 4s is ~1.5: between 3d⁶4s² and 3d⁷4s¹. With U: d 6.00, s 4.00 (3d⁶4s²).
- **U on the lone Fe, agent's analysis (2026-11-29):**
  - E0s add a constant per atom, so they change no force.
  - Every composition used here, the thick slab included, obeys C = N, H = 2·O and
    7·C = 18·Fe + 6·Na. So the free E0 directions change no energy difference between our
    systems.
  - E0s matter through training: a large initial mismatch with the foundation drives large
    early updates.
  - No U is consistent with the labels' Fe2 (no U) and with the foundation's PBE E0s; the
    U energy of the Fe3 site stays in E_int.
  - The labels' Mulliken +U already gives negative U energies ("DFT+U energy contribution
    is negative"), so U on a lone atom would add ambiguity.
  - The Fe+U point measures the size of the choice: δ = E0(U) − E0(no U), a constant per
    Fe.
- **C3 decided by measurement.** Owner, 2026-11-29, "vamos de 2". The rule is fixed before
  any smoke run:
  - **Variants.** Two smoke runs on SDumont, identical except the E0s of our head:
    - (A) explicit: `data/v3-e0s/E0s.json`, only if all six elements pass the checks,
      otherwise A is not run;
    - (B) `E0s="estimated"`.
    - Everything else is the full v3 configuration: same data, seed, replay, foundation,
      hardware and number of epochs (2).
  - **Metrics.** Our head on `valid.xyz` only, as logged by MACE:
    1. the energy RMSE per atom of the initial evaluation, before training;
    2. the validation loss at the last smoke epoch.
  - **Choice.**
    - A variant is admissible if its initial energy RMSE per atom is below 0.4 eV/atom,
      the docs' E0-mismatch alarm.
    - Of the admissible ones, the lower final validation loss wins.
    - If the two are within 5% of each other, A wins: the docs' first choice, the owner's
      original C3.
    - If neither is admissible, stop and report to the owner.
  - **Reported only:** δ (Fe+U point), the force RMSE and the per-element energy errors
    of both variants.

## Configs and smoke runs (2026-11-30, SDumont)
- **Configs** (new): `configs/mace/pb_mace_v3a.yaml` (A, `E0s: data/v3-e0s/E0s.json`) and
  `configs/mace/pb_mace_v3b.yaml` (B, `E0s: "estimated"`). They differ only in `E0s`.
  - Against v2 they change: the foundation (C2), multihead replay (C1, C1-b; offline
    `replay_cache_file`), the E0s (C3), `scheduler_patience` 10 (C4) and
    `max_num_epochs` 200 (stage 1, below).
  - MACE's own parser reads both (`build_default_arg_parser` and `check_args`, no notes).
- **Epochs** (owner, 2026-12-02: "sim, aplica"; fixed before any full v3 training; was 400).
  - **Stage 1:** `max_num_epochs` 200, with early stopping (`patience` 40).
  - **Stage 2, a continuation up to 400 epochs in total.** It runs only if both hold:
    1. stage 1 ended by reaching epoch 199, not by early stopping;
    2. the best validation loss of epochs 160–199 is at least 1% below the best of epochs
       120–159.
    - Otherwise the stage 1 model is v3.
    - Stage 2 is a continuation run (`prep_mace_train.py --init-checkpoint`, as v2 was of
      v1) and a new model name; it is asked first.
  - **Why 1%**, from v1/v2 (`runs/pb_mace_v{1,2}/MACE_models/*_train.txt`; LR never
    decayed there):
    - the best validation loss improved 21.1, 20.5, 13.9, 7.1, 4.8, 3.4 and ~1.75% per
      40-epoch window, from 80–119 → 120–159 up to 320–359 → 360–398;
    - the epoch-to-epoch relative change over epochs 300–398 has median 0.33% and 90th
      percentile 0.71%;
    - so 1% lies just above that noise. A lower threshold would let noise decide, and 1%
      would not have stopped v2 at any window.
- **`force_mh_ft_lr: True`** keeps the approved lr 2e-4 and EMA 0.99. Without it, multihead
  mode silently sets lr 1e-4, `ema` True and `ema_decay` 0.99999 (`mace/cli/run_train.py`,
  the `multiheads_finetuning` block).
  - With decay 0.99999, the EMA weights that MACE validates would still be ~89% the
    initial ones after a 2-epoch smoke run (agent's estimate, ~12k steps). The C3 rule's
    final validation loss would then measure little of the training.
- **Smoke runs**, with `prep_mace_train.py` from those configs and `--epochs 2`:
  - names `pb_mace_v3a-smoke` and `pb_mace_v3b-smoke`;
  - `--exclude sdumont8042`;
  - partition and time from the cost estimate below (ask first).

## Smoke runs (toy jobs; ask before each)
- One per candidate configuration, 2 epochs.
  - `sequana_gpu_dev` (20 min) only if 2 epochs fit. v2 took 223 s per epoch (naive, small),
    and replay with 10000 pretraining samples may not fit. Otherwise `sequana_gpu` with a
    short `--time`, asked first.
- Each must show:
  1. it starts, and the heads and E0s appear in the log;
  2. the initial error per atom (an E0 mismatch shows above ~0.4 eV/atom);
  3. the time per epoch, from which the full cost follows;
  4. whether the saved model has `pair_repulsion_fn`;
  5. `mace_create_lammps_model --head <ours>`, then `prep_mlmd.py --check` on the ID-3 start
     frames (LAMMPS = MACE eval);
  6. MD timesteps/s on interface-1 and on the 4×4 thick slab.

## Reading rules (proposed; fixed before any v3 training)
- **ID-6, stability.**
  - The ID-3 MLMD protocol with the v3 LAMMPS file: the same three systems, 5 replicas,
    seeds 1001–1005, the same lengths and thermostat (`configs/mlmd/pb_mace_v2_rdf.json`
    with only the model changed).
  - **yes:** 0 of 15 replicas lose atoms or give non-finite values;
  - **no:** 2 or more;
  - **inconclusive:** exactly 1.
  - Reported only: per element pair, the fraction of frames below the training NN range,
    and the minimum distances at the Fe56 site.
- **Accuracy guards** (validation split only; the test split is never used):
  - **G1:** force RMSE on `valid.xyz` (all atoms) ≤ 1.1 × v2's.
    - v2's value is 73.476 meV/Å over 320 frames and 66,729 atoms
      (`results/pb-mace-v2-valid/errors/errors.tsv`, row `all`, registered 2026-11-30), so
      the threshold is 80.82 meV/Å.
    - v3 is evaluated the same way: `mace_eval_configs` on `valid.xyz`, then
      `src/mace_errors.py`, with `--head` set to our head.
  - **G2:** the Na model check (ID-4 method, `data/na-model-check/`) with v3 gives
    r_Na ≤ 0.5.
- **Use in the slab:** only if ID-6 is yes and G1 and G2 pass. Then ID-5 production with v3
  (ID-7 since 2026-12-02: the 3×3 slab, C5).

## Best-checkpoint preview on interface-1 (test; fixed 2026-12-05, before any run)
- **Why.** The stage-1 log puts the validation RMSE_F of head Default at 117.0–119.4 meV/Å
  from epoch 30 to 71 (G1 limit 80.82), with the LR still at 2e-4; at epoch 71 RMSE_F is
  60% above v2's and MAE_F 17% (the excess sits in the tails). The preview tells, before
  stage 1 ends, whether v3 is stable where v2 failed and whether the higher RMSE shows in
  the RDFs (owner, 2026-12-05: interface-1 instead of the 3×3 slab; "copia e converte";
  "prepara e me mostra").
- **Not a claim** (a test, ADR-0013). ID-6, G1, G2 and the stage-2 rule do not change and
  are read on the final v3 only.
- **Model.** Epoch 71 of job 11767081 (MACE keeps only the best checkpoint, with the EMA
  weights), copied and converted in `runs/pb_mace_v3b-best-ep71/` (`run_info.json`: strict
  load, round trip equal to the checkpoint); LAMMPS export float64, head Default.
- **Steps** (one job each, asked first):
  1. **Conversion check** (`sequana_gpu_dev`): `prep_mace_eval.py` on `valid.xyz`
     (`mace_eval_configs` uses head Default when `--head` is not given), then
     `src/mace_errors.py`. Pass: all-atom RMSE_F within 0.1% of the epoch-71 log value,
     117.571 meV/Å (v2: log 73.4763 at its best epoch, 390; eval 73.476). Reported: per
     config_type and element, next to `results/pb-mace-v2-valid/`.
  2. **LAMMPS = MACE** (`sequana_gpu_dev`): `prep_mlmd.py --check` with
     `configs/mlmd/pb_mace_v3b_ep71_interface1.json` (its usual tolerances).
  3. **MLMD** (`sequana_gpu`, ~2.5 h at 3.081 timesteps/s, `--time 04:00:00`), only after 1
     and 2 pass: the same config, the ID-3 protocol (5 replicas, seeds 1001–1005, 5.5 ps,
     350 K); only the model differs from `configs/mlmd/pb_mace_v2_rdf.json`.
  4. **RDFs**: a `configs/rdf/` file with this run's paths and the settings of
     `configs/rdf/mlmd_pb_mace_v2.json` (dr, nblocks, discard), then `src/rdf_compare.py`.
- **Reading** (fixed before step 3 runs):
  - Stability (ID-6 on one system): **S-yes** 0 of 5 replicas UNSTABLE; **S-no** 2 or
    more; **S-inconclusive** exactly 1.
  - RDFs: the ID-3 rule, unchanged (`docs/rdf-mlmd-vs-aimd.md`; against
    `results/aimd-rdf-reference/`, unstable replicas in `--unstable`), one verdict per
    group (framework, water, Na).
- **What each outcome leads to** (the agent's proposal to the owner, fixed now):
  - S-no: cancel job 11767081 and redesign C1 (e.g. a lower `weight_pt_head`), with a new
    ADR.
  - S-yes and RDF yes for every group: a guard on observables (the ID-3 rule on the three
    ID-3 systems, with the final v3) in place of G1 for the slab use, as a new claim fixed
    before the final v3 is evaluated; G1 is still read and reported.
  - S-yes and any group no or inconclusive: the RMSE loss shows in the observable; G1
    stays.
  - S-inconclusive: stage 1 goes on; nothing is proposed from this test.
- **Limits.** One checkpoint, epoch 71 of 200 (the final model can differ); one system;
  reproduction, not transfer (interface-1 AIMD frames are in the training set); 5 replicas
  of 5.5 ps (v2's interface-1 failures came at 1.0–4.9 ps).

## Stage 2: `pb_mace_v3b_s2` (fixed 2026-12-08, before its job)
- **The rule** (Epochs, above), applied to stage 1: job 11767081, `runs/pb_mace_v3b/`,
  COMPLETED 2026-12-07, MACE log `pb_mace_v3b_run-1.log`.
  1. Stage 1 reached epoch 199 (no early stopping): **yes**.
  2. The best head-`Default` validation loss of epochs 160–199 is 0.01313886 (epoch 196);
     of epochs 120–159, 0.01336777 (epoch 153). That is 1.71% lower: **yes**.
  - So stage 2 runs (asked first).
  - **Which loss.** The rule did not name a head when it was fixed (v1 and v2 have one).
    - The agent computed three readings before the choice: head `Default` 1.71% lower
      (stage 2 runs); `pt_head` 6.19% higher and the sum of both heads 3.50% higher (no
      stage 2).
    - Owner, 2026-12-08: "ok, Default".
    - Agent's reason: MACE itself checkpoints, stops early and steps the LR scheduler on
      that loss (`mace/tools/train.py`, "consider only the last head"), and condition 1
      already depends on it.
- **Stage 1 facts** (monitoring):
  - Best epoch 196: head `Default` valid RMSE_F 115.93 meV/Å, RMSE_E per atom 5.02 meV.
  - The LR stayed 2e-4 for all 200 epochs. Checkpoint of epoch 196: `_last_lr` 2e-4,
    `num_bad_epochs` 6, scheduler `best` 0.01317253 (epoch 189).
    - New validation minima came at most 11 epochs apart, and the LR was never reduced:
      `scheduler_patience` 10 (C4) never acted.
  - Time: ~21 min per epoch, 72 h of training, then 48 min of final metrics.
- **Design.**
  - `configs/mace/pb_mace_v3b_s2.yaml` is the v3b config with `name: "pb_mace_v3b_s2"` and
    `max_num_epochs: 400`.
  - `prep_mace_train.py --init-checkpoint` copies
    `runs/pb_mace_v3b/MACE_models/pb_mace_v3b_run-1_epoch-196.pt`, the only checkpoint
    MACE kept (the best).
  - MACE loads from it the model (EMA weights) and the Adam and scheduler states, and
    starts at epoch 196. So it trains epochs 196–399, 204 epochs; stage 1's epochs 197–199
    are redone from epoch 196.
  - Early stopping restarts at 0 (patience 40) and the best loss resets, so the first
    stage-2 epoch is always saved (as for v2, `docs/mace-training.md`).
- **Model v3** (fixed before stage 2 is trained, as for v1/v2): of stage 1 (epoch 196, loss
  0.01313886) and stage 2, the one with the lower head-`Default` validation loss in its log
  line. The registration, the LAMMPS exports, ID-6, G1 and G2 use that model.
- **Checks in the first ~15 min of the job.** The agent reads them. A failure is reported
  before anything else, and the owner decides whether to cancel.
  1. The log loads `pb_mace_v3b_s2_run-1_epoch-196.pt` and starts at epoch 196. MACE
     swallows a failed load and would train from the foundation at epoch 0
     (`mace/cli/run_train.py`, `restart_latest`).
  2. The initial head-`Default` evaluation equals epoch 196's (loss 0.01313886, RMSE_F
     115.93), up to GPU nondeterminism.
  3. The replay set is the same. MACE reselects it at the start, seeded
     (`mace/cli/fine_tuning_select.py`, `np.random.seed`), so
     `mp_finetuning-pb_mace_v3b_s2_run-1.xyz` and the valid-indices file must have the same
     sha256 as stage 1's.
  4. The head-`Default` E0s in the log equal stage 1's.
- **Compute:** `sequana_gpu`, 1 V100, `--exclude sdumont8042`, `--time 4-00:00:00` (as
  stage 1). That is ~204 × 21 min ≈ 72 h, plus setup and ~48 min of metrics, ≈ 74 h. If the
  job is cut, it resubmits itself at most twice (`restart_latest`).
- **Run:** `python3 scripts/prep_mace_train.py configs/mace/pb_mace_v3b_s2.yaml --partition
  sequana_gpu --exclude sdumont8042 --time 4-00:00:00 --init-checkpoint
  runs/pb_mace_v3b/MACE_models/pb_mace_v3b_run-1_epoch-196.pt`, then (ask first)
  `cd runs/pb_mace_v3b_s2 && sbatch job.sbatch`.

## Cost
- **Training** (C3 smoke runs): 20–22 min per epoch on one V100, validation included, so
  stage 1 (200 epochs) takes ~67–73 h. Add ~7 min for the initial evaluation and the
  post-training metrics: ≥ 22 min, since the `train_pt_head` inference was cut after 11 min
  in the smoke runs. The model files are saved before those metrics.
- **MD:** Results, C5.

## How to run
- After the decisions, the ADR and the claim:
  1. a v3 config in `configs/mace/`;
  2. `prep_mace_train.py` (extended for the replay and E0s files);
  3. the smoke runs (ask);
  4. the training (ask);
  5. LAMMPS export with `--head`;
  6. ID-6, G1 and G2.

## Results
### C3 smoke runs (2026-11-30, SDumont; registered 2026-12-02)
- **Runs.** Both on sdumont8047 (`sequana_gpu`, 1 V100), 2 epochs, commit `eb72b78`:
  - A: job 11763962, `runs/pb_mace_v3a-smoke2`;
  - B: job 11763961, `runs/pb_mace_v3b-smoke`.
  - Registered in `results/mace-v3a-smoke2/` and `results/mace-v3b-smoke/` (MACE log,
    `_train.txt`, `run_info.json`).
  - Both completed the 2 epochs and saved the model. Slurm shows FAILED (`rc=124`) because
    `timeout` cut the post-training metrics, during the inference on the pt_head's 9000
    replay training configurations.
  - The first A attempt (11763956, dev, cut at 15 min) had the same initial evaluation as
    the A repeat.
- **Rule** (fixed 2026-11-29; our head `Default` on `valid.xyz`, eval entries of
  `_train.txt`):

  | Variant | Initial RMSE_E per atom | Admissible (< 400 meV) | Validation loss, 2nd epoch |
  |---|---|---|---|
  | A, explicit E0s | 430.06 meV | no | 0.02215637 |
  | B, `estimated` | 10.55 meV | yes | 0.02217114 |

  - **Verdict: B (`E0s: "estimated"`)**, the only admissible variant.
  - The 5% clause compares admissible variants, so A does not enter it. A's loss is 0.07%
    lower: had A been admissible, it would have won.
- **Reported only** (2nd epoch):
  - `Default`: RMSE_E per atom A 49.39, B 20.89 meV; RMSE_F A 134.57, B 134.23 meV/Å.
  - `pt_head` (replay validation): RMSE_F 96.09 meV/Å initially, then A 110.26 and
    B 166.98 meV/Å; RMSE_E per atom A 110.90, B 112.37 meV. B moves further from the
    foundation on the replay forces.
  - Not computed: the per-element energy errors (they need an evaluation of the saved
    models). δ (Fe+U) = −99.3 meV (C3 on neumann).
- **Saved models:** `ScaleShiftMACE` with heads `pt_head` and `Default`; both have
  `pair_repulsion_fn` = `ZBLBasis` (loaded on CPU, 2026-12-02).
- **Timing** (log timestamps): 20–22 min per epoch, validation included. After training,
  the metrics took ~4.5 min for `train_Default`; `train_pt_head` was still running when
  the job was cut, at least 11 min in. The full training needs that margin in its wall
  time.

### C5 MD checks (2026-12-02, SDumont)
- **Model:** the LAMMPS exports of the B smoke model (`runs/pb_mace_v3b-smoke/MACE_models/`):
  float64 `pb_mace_v3b.model-lammps.pt` (sha256 `b7bb8c74…6eba6`) and float32
  `f32/pb_mace_v3b.model-lammps.pt` (sha256 `59597668…ca44a`). One V100 (32 768 MiB),
  `pair_style mace no_domain_decomposition`, `run 0` then 50 NVT steps.
- **Runs** (`sequana_gpu_dev`; tests). Registered: `results/mlmd-v3b-check/`,
  `results/mlmd-v3b-check-f32/`, `results/mlmd-v3b-mem3x3-test/` (owner, 2026-12-02); the
  3×3 float64 OOM (11766959) and the 4-GPU run (11766975) are in the journal only.

  | Job | Run dir (`runs/`) | System (atoms) | dtype | Result | timesteps/s (v2) |
  |---|---|---|---|---|---|
  | 11766850 | `mlmd-v3b-check` | cubo-puro (60) | float64 | PASS (LAMMPS = MACE) | 5.390 (17.955) |
  | | | cubo222 (530) | float64 | PASS | 2.273 (4.871) |
  | | | interface-1 (267) | float64 | PASS | 3.081 (7.013) |
  | | | slab100-thick-4x4 (6576) | float64 | CUDA out of memory | — |
  | 11766959 | `mlmd-v3b-check-3x3` | slab100-thick-3x3 (3699) | float64 | CUDA out of memory | — |
  | 11766963 | `mlmd-v3b-check-f32` | interface-1 (267) | float32 | dE 2.763e-6 eV/atom, max dF 1.258e-4 eV/Å against the float64 eval | 3.648 |
  | | | slab100-thick-4x4 (6576) | float32 | CUDA out of memory | — |
  | 11766975 | `mlmd-v3b-dd4-test` | 3×3 and 4×4, 4 GPUs, domain decomposition | float64 | MPI_Init failed (`pmijobid missing in fullinit command`) | — |
  | 11767064 | `mlmd-v3b-mem3x3-test` | slab100-thick-3x3 (3699), `expandable_segments` | float64 | CUDA out of memory (28.08 GiB allocated, 10.51 GiB more requested) | — |
  | | | | float32 | PASS: peak 23 940 MiB ≤ 29 491 MiB | 0.486 |

  - v2 speeds from `runs/mlmd-v2-check/check.tsv`.
  - 11767064's criterion, fixed in its `run_info.json` before the run: PASS if LAMMPS
    completes and the peak `memory.used` ≤ 90% of `memory.total`.
  - The 3×3 in float32 has no LAMMPS = MACE comparison: the float64 Python eval of the 3×3
    ran out of memory too. The float32 error was measured on interface-1, which has the
    same environments. A float32 eval of the 3×3 is compared before the slab production.
  - The 4-GPU run launched LAMMPS through `bash -c` inside `srun`; not retried.
- **Decision C5** (owner, 2026-12-02: "sim, prossiga", answering the agent's proposal):
  - keep the medium model;
  - the slab runs the 3×3 in float32 on one GPU (ID-7, `docs/slab-thick.md`): 100 ps
    (100 000 steps) ≈ 57 h per replica at 0.486 timesteps/s;
  - ID-6 uses the float64 export, as ID-3 did (only the model changes).

### Stage 2 and model v3 (2026-12-13, SDumont)
- Job 11778591 COMPLETED (rc 0) on 2026-12-12 12:34. It loaded the epoch-196 checkpoint and
  trained epochs 196–399 with no early stopping, at 21.65 min per epoch on average.
- Best head-`Default` validation loss 0.01249757, at epoch 392 (RMSE_F 114.69 meV/Å,
  RMSE_E 4.55 meV/atom). Stage 1 (epoch 196): 0.01313886.
- **Model v3** (rule above): stage 2, epoch 392,
  `runs/pb_mace_v3b_s2/MACE_models/pb_mace_v3b_s2.model`.
- Its log RMSE_F is above G1's 80.82 meV/Å. Not run (owner, 2026-12-13, ADR-0020): the
  LAMMPS exports, ID-6, G1 and G2. v3 is not used in the slab.
- Evidence: `results/mace-v3b-s{1,2}-train/`; `python3 src/training_log.py --head Default
  results/mace-v3b-s{1,2}-train/MACE_models/*.log`.
