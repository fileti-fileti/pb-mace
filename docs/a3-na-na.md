# A3 Na-Na pair scan: is there a short-range Na-Na hole? (ID-11)

Claim: `docs/claims.md` ID-11. Context: ID-7 (withdrawn 2026-12-14), `docs/slab-thick.md`.

## Question
Take the 3×3 slab frame 0.1 ps before its Na-Na collapse. Does A3 let the two Na come
closer than 2 Å with no energy barrier?

A "yes" means A3 has no short-range Na-Na repulsion in this environment, which is enough
to explain the collapse. A "no" means the float64 model alone does not explain it; the
float32 LAMMPS export is then the next suspect.

## Background
- Job 11785271 (`runs/mlmd-a3-f32-slab100-thick-3x3/`, A3 float32 LAMMPS export, ID-7
  production). Its replica 1 ran normally for about 11 ps. Then two framework Na came
  together, the temperature spiked far above the 350 K target, and the framework broke
  up. The job's UNSTABLE test (lost atoms, non-finite values) did not fire, because the
  thermostat kept pulling the temperature back. The job was cancelled at 20.1 ps (owner,
  2026-12-14); replica 2 never started.
- Seen in session diagnostics on 2026-12-14, before this rule was fixed. These are
  reported here only, never part of the verdict:
  - the minimum Na-Na distance of the 3×3 replica fell slowly in the ps before the
    collapse;
  - the training set holds no Na-Na pair as close as the pair before the collapse;
  - the four 1×1 replicas (thick-1x1, train-1x1) did not reach that range.
  - The values come from `src/na_pair_scan.py track` and `coverage` (Results). They are
    stated only after registration.
- A3 has ZBL (`configs/mace/pb_mace_a3.yaml`, MP-0b3 medium with ZBL). This scan does not
  separate the ZBL term from the learned term. It measures their sum, which is what the MD
  used.

## Design
- **Frame.** `runs/mlmd-a3-f32-slab100-thick-3x3/rep1/traj.xyz`, frame 109 (step 10900,
  10.9 ps), cell from `start.data` (30.261 × 30.261 × 50.294652 Å).
  - Pair: 0-based indices 2732 and 3550 (LAMMPS ids 2733 and 3551), the pair that
    collapsed in the next frame. Their distance in frame 109 is checked at build time
    (2.24 ± 0.01 Å).
  - Config: `configs/na_pair_scan/a3_3x3_rep1_f109.json`.
- **Scan.**
  - The two Na move symmetrically about their midpoint along the line joining them
    (minimum image). Every other atom stays fixed.
  - d = 1.0 to 4.0 Å in steps of 0.1 Å: 31 frames, plus the unmodified frame.
  - Built by `src/na_pair_scan.py build`, which writes `scan.xyz`, `SHA256SUMS` and
    `info.json` to `data/na-pair-scan-a3-3x3-f109/`.
- **Model.** A3 float64, `runs/pb_mace_a3/MACE_models/pb_mace_a3.model` (sha256
  `8cedec19797005ecc9096679e2678d16e51c250db4a0fd67edfe4a4b97d07c26`, checked
  2026-12-14).
  - Evaluated by `mace_eval_configs` through `scripts/prep_mace_eval.py` (float64). It is
    evaluated only; nothing is trained.
  - Device, changed 2026-12-14 before any output was read (rule unchanged): on CPU, not
    one V100. The float64 GPU evaluation ran out of memory (job 11785980, as 11766959 and
    11767064 in `docs/mace-v3.md`).
  - Loader, added 2026-12-15 before any output was read (rule unchanged): on CPU the job
    runs `src/mace_eval_cpu.py`, which lets the GPU-saved model load on a node without a
    GPU (11785985 failed at the load). Check on the login node, GPU hidden, one thread,
    frame 62 of `valid.xyz` (60 atoms): `MACE_energy` and `MACE_forces` equal those of the
    A3 GPU float64 evaluation (`runs/pb-mace-a3-valid/eval.xyz`) to the file's precision.
- **Fair comparison.** One model, one frame. There is no comparison between models.

## Reading rule (fixed 2026-12-14, before the evaluation)
Owner: "ok, segue com os passos sem job". It was given on the agent's proposal with these
windows and thresholds.
- E(d) = `MACE_energy` of the frame at separation d.
- ΔE_min = min over 1.0 ≤ d ≤ 2.0 Å of E(d) − E(2.5 Å).
- **yes** (no short-range barrier) if ΔE_min ≤ 0.5 eV, about 17 kT at 350 K;
  **no** if ΔE_min ≥ 2.0 eV; **inconclusive** otherwise.
- Reported only (`scan.tsv`):
  - F_sep(d) = (F_b − F_a)·u / 2 in eV/Å, where u points from a to b, so > 0 pushes the
    pair apart;
  - the nearest other atom to either Na at each d, which shows whether a C or N contact
    drives E(d);
  - E(orig) − E(2.5 Å).
- Reported only, already seen (Background):
  - Na-Na, Na-C and Na-N minima in `data/consolidado/train.xyz` (`coverage`);
  - the same minima per frame of the four ID-7 runs (`track`).
- Claim: `docs/claims.md` ID-11 (pending).
- Limits:
  - One frame and one pair.
  - The path is rigid: the environment does not relax. The cost along it is an upper
    bound for this path, so a yes is robust, but a no does not prove stability.
  - The float64 Python model is evaluated, not the float32 LAMMPS export the MD used.
  - There is no DFT reference (dataset generation is out of scope now).

## How to run
1. Clean tree, login node:
   `python3 src/na_pair_scan.py build configs/na_pair_scan/a3_3x3_rep1_f109.json`.
2. Reports, login node, one thread:
   - `python3 src/na_pair_scan.py coverage data/consolidado/train.xyz <out>.tsv`;
   - `python3 src/na_pair_scan.py track runs/<run>/repK/traj.xyz runs/<run>/start.data <out>.tsv`
     for the 3×3 rep1 and the four DONE replicas of 11785273 and 11785274 (`water-bulk`
     has no Na).
3. Evaluation (ask before submitting):
   `scripts/prep_mace_eval.py runs/pb_mace_a3/MACE_models/pb_mace_a3.model data/na-pair-scan-a3-3x3-f109/scan.xyz --name na-pair-scan-a3-cpu2 --partition sequana_cpu --device cpu --cpus 48 --time 02:00:00 --batch-size 1`.
   - 11785980 (`na-pair-scan-a3`, `sequana_gpu_dev`, one V100): CUDA out of memory,
     FAIL after 2:34.
   - 11785985 (`na-pair-scan-a3-cpu`, `sequana_cpu`): "Found no NVIDIA driver" while
     loading the model (e3nn `torch.jit.load` without `map_location`), FAIL after 3:02;
     before `src/mace_eval_cpu.py`.
4. Reading (clean tree):
   `python3 src/na_pair_scan.py read data/na-pair-scan-a3-3x3-f109 runs/na-pair-scan-a3-cpu2/eval.xyz <outdir>`.
   Register it, then apply the rule.

## Results
- 2026-12-15, job 11787440 (`sequana_cpu`, 48 CPUs, 6:50): **yes**, ΔE_min = −0.361 eV at
  d = 2.0 Å. Numbers and reading: `docs/claims.md` ID-11; evidence
  `results/na-pair-scan-a3-cpu2/`.
- Next (ADR-0022): the Na-Na hole is the first motif of the directed cycle. The restraint
  choice (A or B), which waited for ID-11, can now be made.
