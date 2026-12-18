# Label protocol (qz) for new CP2K labels

ADR-0021, item 2: new labels use the protocol of the `consolidado` dataset, written down
here from the legacy CP2K inputs before the first new label. Written on neumann,
2026-12-15. Every input and script quoted below is registered verbatim in
`results/legacy-label-protocol-qz/` (20 files). The source tree is neumann
`~/prussian-blue/cubo/dataset/` (legacy, read-only, ADR-0008). It is not a git repo.
A different protocol needs its own ADR (ADR-0021).

## Where the `consolidado` labels come from
- `consolidado/MANIFEST.txt`: built 2026-11-16 by `consolida_dataset.py`, md5
  `900b2b88…3afd9`; the registered copy has the same md5. The manifest names the
  protocol "qz (UKS PBE-D3(BJ), U 6 eV só Fe(III), 700/70, EPS 1e-6)".
- Each frame's source file is in `consolidado/frames.tsv`, column `origem`. Apart from the
  `agua_300K_legado` frames, which come from `agua-pura/REFTRAJ.out`, every source is the
  `relabel.out` of a CP2K REFTRAJ run over a pool of frames.
- Interface (`interface_*` config_types): `eventos/interface-1np/<event>/rotulos/jNN/`
  (13 frames per block) and `interface-1np-new/{rotulagem,longa/rotulos}/bNN/`. Both use
  the files in `eventos/interface-1np/base/`.

## Physics (all systems)
| Setting | Value |
|---|---|
| Spin | UKS; CHARGE 0; MULTIPLICITY set per system (interface: 41) |
| XC | PBE; D3(BJ) as a pair potential, reference PBE, `dftd3.dat` |
| DFT+U | Mulliken; `U_MINUS_J` 6.0 eV, L 2, on kind Fe3 only (MAGNETIZATION 5.0); Fe2: MAGNETIZATION 0.0, no U |
| Basis | DZVP-MOLOPT-SR-GTH on all elements |
| Pseudopotentials | GTH-PBE: Fe q16, C q4, N q5, O q6, H q1, Na q9 |
| Grid | CUTOFF 700 Ry, REL_CUTOFF 70 Ry |
| Precision | EPS_DEFAULT 1e-12; EPS_SCF 1e-6, inner and outer loop |
| Other | STRESS_TENSOR ANALYTICAL (computed; `consolidado` stores no stress); H MASS 2.0141 in the interface inputs (no effect on a single point) |

- Data files (sha256): `BASIS_MOLOPT` `686dd72e…81a61`, `POTENTIAL` `eaf55651…b6ff9`,
  `dftd3.dat` `1f504191…7dafd`. `dftd3.dat` (1.9 MB) is above the 1 MiB limit, so it is not
  registered. Six label dirs have the same three files: interface `base`, W4a `j01`,
  longa `b01`, cubo222 `b01`, vacancia W1 `j01` and agua-pura-new `b01`.
  `vacancia-14wat/relabel_qz/c01` has no local copy.

## Interface SCF and run settings
From `eventos/interface-1np/W4a/rotulos/j01/relabel.inp`:
- `SCF_GUESS RESTART` from `base/chute.wfn`, `EXTRAPOLATION USE_GUESS`: the seeded label
  protocol (glossary). Session count, 2026-12-15: 74 of the 78 interface label inputs
  (`eventos/interface-1np/*/rotulos/j*`, `interface-1np-new/longa/rotulos/b*`,
  `interface-1np-new/rotulagem/*`) use it. The other four:
  - N3 `j01` and W4a `j12`: ATOMIC, `USE_PREV_WF`;
  - longa `b01`: RESTART, `USE_PREV_WF` (registered; it differs from W4a `j01` in that
    line only);
  - rotulagem `b01`: ATOMIC, `USE_GUESS`.

  Three of them are listed in `docs/na-relabel.md`.
- OT: DIIS, STEPSIZE 0.05, PRECONDITIONER FULL_ALL, ENERGY_GAP 0.01.
- MAX_SCF 100 and OUTER_SCF MAX_SCF 10. `IGNORE_CONVERGENCE_FAILURE T`: the gate below
  drops frames whose SCF did not converge. New labels from stage 2 on: OUTER_SCF
  MAX_SCF 4 (ADR-0026).
- `INIT_U_RAMPING_EACH_SCF F`, `U_RAMPING 0.0`.
- Mulliken populations printed every MD step (the gate reads them).
- `RUN_TYPE MD`, `ENSEMBLE REFTRAJ` over `pool_lote.xyz`, `EVAL_ENERGY_FORCES T`,
  `EVAL_FORCES T`; `FFTW_PLAN_TYPE MEASURE`.
- Cell `ABC 10.087 10.087 36.002`. Kinds come from `base/COORD.inc` by atom index:
  Fe3 = atoms 1–4 and 57–60, Fe2 = atoms 5–8 and 61–64.
- The other systems start from `SCF_GUESS ATOMIC`, and their U-ramping settings and OT
  details differ (cubo222 `b01`, vacancia W1 `j01`, agua-pura-new `b01`,
  vacancia-14wat `c01`; registered inputs).

## Initial wavefunction of the interface (`base/chute.wfn`)
- `chute.wfn` is not registered (binary, 26 MB). Its sha256 is `4dad4f21…3712d`.
- `base/prep.inp`: an ENERGY_FORCE at 400/60 Ry on `base/COORD.inc`, from `chute.wfn`.
  - The SCF converged in 1 step, E = −3949.923439373963 Ha.
  - The header of `base/partida.xyz` reads "interface-1np: i = 5500", E =
    −3949.9234390415 Ha, which agrees within 4 × 10⁻⁷ Ha. TODO(owner): is `chute.wfn` the
    interface-1np AIMD wavefunction at i = 5500?
- `teste_atomic/prep.inp`: the same calculation from `SCF_GUESS ATOMIC`, with U_RAMPING
  0.5 eV.
  - It ran on 96 MPI ranks in 2301 s and converged in 130 SCF steps.
  - E = −3949.922142491605 Ha, 35.3 meV (1.297 mHa) above the run from `chute.wfn` on the
    same geometry.
  - The Mulliken spin moments of the 16 Fe agree within 0.01 between the two runs: Fe3
    from 4.01 to 4.57, Fe2 from 0.16 to 0.65. The surface Fe57 is at 4.01.
  - The cause of the 35.3 meV difference is not known.

## Acceptance gate (`filtra_relabel.py`, `consolida_dataset.py`)
- A frame is accepted if all three hold:
  - its SCF converged;
  - the minimum Mulliken spin moment over the Fe3 atoms is ≥ F3MIN;
  - the maximum over the Fe2 atoms is ≤ F2MAX.
- Thresholds:
  - paths containing `interface-1np`: F3MIN 3.90, F2MAX 0.70 (script comment: surface
    Fe57 about 4.0 and Fe64 about 0.65 in the ground state, ATOMIC test of 2026-11-08);
  - other systems: 4.40 and 0.50;
  - frames without Fe: convergence only.
  - The environment variables `PORTAO_F3MIN` and `PORTAO_F2MAX` override the thresholds.
    pb-mace runs are not under an `interface-1np` path, so they set the thresholds
    explicitly.
- Geometry and forces are read from `<PROJECT>-pos-1.xyz` and `<PROJECT>-frc-1.xyz`. They
  are matched to a frame by the energy in the comment line, because CP2K appends to these
  files on every attempt.
- Duplicates are detected by species plus positions rounded to 1e-4 Å. The copy with the
  lowest valid energy is kept.
- Units (CODATA 2018): energy Ha → eV × 27.211386245988; forces Ha/bohr → eV/Å × 27.211386245988 / 0.529177210903.
- Output keys and settings: `REF_energy`, `REF_forces`, `config_type`, `pbc="T T T"`; the
  cell is taken from `&CELL ABC`.

## Run layout on neumann
- `eventos/rotulos_batch.sh` with `roda_fila_rotulos.sh` runs a queue of blocks;
  `eventos/sp_batch.sh` runs one input in one folder. Both:
  - use one whole `batch` node (the scripts' comments name n09, n10 and n11), e.g.
    `sbatch -w n11 -n 96`, with `--cpus-per-task=1 --mem=0 --time=999:00:00`;
  - load the module `cp2k/2024.1-gcc-12.2.0-iy4ur5k`;
  - set `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 STACKSIZE=1G LIBXSMM_DEFAULT_QUANTIZATION=1`;
  - run `mpirun -np <ntasks> --bind-to none --mca opal_set_max_sys_limits 1 --mca btl ^openib -x OMP_NUM_THREADS cp2k.psmp`,
    one MPI rank per CPU with 1 thread.
- Jobs are ask-first (ADR-0005), and are submitted from a dir under `runs/`.

## New labels in pb-mace (directed cycle 1)
Approved 2026-12-15 (owner, verbatim: "ok, aprovado, escreve o doc e registra o legado").
This answers the agent's proposals for the label pilot (`results/dc1-pilot/`).
- **267-atom frames** (interface cell: set A frames from `train-1x1`, set B): the
  interface input above, unchanged. That means:
  - kinds from `base/COORD.inc` by index, MULTIPLICITY 41, CHARGE 0;
  - guess from `chute.wfn`;
  - gate 3.90 / 0.70.
- **411-atom frames** (`slab100-thick` 1×1). There is no legacy input for this system.
  1. Guess: an ENERGY_FORCE prep at 400/60 Ry from `SCF_GUESS ATOMIC` (as
     `teste_atomic/prep.inp`), then the 700/70 Ry label restarting from its wavefunction.
     `chute.wfn` cannot be used, because it belongs to another system.
     One prep per frame (decision 4, 2026-12-17): in pilot 2 the only frame that
     restarted from another frame's prep had not converged when the node failed.
     Prep OUTER_SCF MAX_SCF 6 (legacy 60; ADR-0026).
  2. Gate: 3.90 / 0.70. The surface Fe sites are those of the interface.
  3. Input:
     - kinds: atoms 1–267 as `base/COORD.inc`; atoms 268–411 are 48 water molecules
       (O, H);
     - MULTIPLICITY 41 (8 Fe3 × 5 unpaired electrons + 1) and CHARGE 0, as the interface;
       the added water is neutral;
     - cell `ABC 10.087 10.087 50.294652`.
- Check, done 2026-12-15 on both pilot frames (session script, not registered): the first
  267 atoms follow the element order of `base/COORD.inc`. In both frames, each of the 16
  Fe matches its kind: Fe3 has 5–6 N and no C within 2.4 Å, Fe2 has 6 C and no N.
- After labelling, as the legacy pipeline:
  - units and keys as above;
  - a frame is kept only if it passes the gate.
- The label budget is decision 4 of `docs/directed-cycle-1.md` (approved 2026-12-17),
  set from pilots 1 and 2.

## Limits
- Na forces: the qz Na force labels carry the CP2K grid (egg-box) error
  (`docs/na-label-grid-error.md`). New labels with this protocol carry it too. That keeps
  them consistent with `consolidado` (ADR-0017 keeps the legacy Na labels). Sets A and B
  of directed cycle 1 target Na contacts.
- 411-atom guess: it starts from ATOMIC and not from an AIMD wavefunction. On the 267-atom
  cell at 400/60 Ry, ATOMIC reached the same spin state 35.3 meV higher (0.13 meV/atom).
  How large this difference is at 700/70 Ry, and in the thick cell, is not known. The
  gate checks only the spin state.
- MULTIPLICITY is fixed at 41, as in the legacy labels. A frame whose lowest state has
  another total spin is not explored.
