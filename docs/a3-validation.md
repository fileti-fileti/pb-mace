# A3 validation: stable MLMD and AIMD-like first shells on the ID-3 systems (ID-10)

**Status: read, 2026-12-13 (SDumont): ID-10 yes.** Decision: ADR-0020 (owner, 2026-12-13,
"aprovo"). The reading rule below is fixed on 2026-12-13, before any A3 job. Claim:
`docs/claims.md` ID-10 (final: yes).

## Question
- Is A3 fit for the production MLMD, the slab (ID-7)? That needs three things:
  - stable MLMD on cubo-puro, cubo222 and interface-1;
  - v3's accuracy guards, G1 and G2;
  - the AIMD first-shell structure of the framework and the water.

## Design
- **Model.** A3, `runs/pb_mace_a3/MACE_models/pb_mace_a3.model`:
  - sha256 `8cedec19797005ecc9096679e2678d16e51c250db4a0fd67edfe4a4b97d07c26`;
  - job 11778647, best epoch 146;
  - `configs/mace/pb_mace_a3.yaml`: MP-0b3 medium with ZBL, `estimated` E0s, MSE loss,
    no replay (`docs/v3-ablations.md`).
- **LAMMPS file.** `mace_create_lammps_model … --dtype float64 --head Default`, on the
  login node as for v2 and the epoch-71 preview. It writes `pb_mace_a3.model-lammps.pt`.
- **MLMD.** `configs/mlmd/pb_mace_a3_rdf.json` is `configs/mlmd/pb_mace_v2_rdf.json` with
  only the model changed. That is the ID-3 protocol:
  - start frames from `train.xyz`;
  - 5 replicas per system, seeds 1001–1005;
  - the AIMD lengths and timesteps;
  - Nosé–Hoover NVT at 350 K, tdamp 100 fs.
- **RDFs.** `configs/rdf/mlmd_pb_mace_a3.json` is `configs/rdf/mlmd_pb_mace_v2.json` with
  only the paths and labels changed.
- **Validation data.** `data/consolidado/valid.xyz` (G1) and
  `data/na-model-check/frames.xyz` (G2), both training side. The test split is not used.
- **Expected cost.** From the v3b check speeds (`results/mlmd-v3b-check/check.tsv`; same
  foundation and size); A3's own speeds come from its check. Per replica:

  | System | Steps | Timesteps/s | Hours |
  |---|---|---|---|
  | cubo-puro | 8666 | 5.390 | ≈ 0.45 |
  | cubo222 | 5500 | 2.273 | ≈ 0.67 |
  | interface-1 | 5500 | 3.081 | ≈ 0.50 |

  - 5 replicas each, ≈ 8.1 GPU-h in total.
  - Plus three dev jobs of ≤ 20 min.

## Reading rule (fixed 2026-12-13, before any A3 job)
- **Stability (S)**, ID-6 protocol, over the 15 replicas. UNSTABLE means `prep_mlmd.py`
  found lost atoms or non-finite values.
  - **S-yes:** 0 UNSTABLE;
  - **S-no:** 2 or more;
  - **S-inconclusive:** exactly 1.
- **G1.** A3's all-atom force RMSE on `valid.xyz` ≤ 80.82 meV/Å, i.e. 1.1 × v2's 73.476
  (`results/pb-mace-v2-valid/`). Computed with `prep_mace_eval.py`, then
  `src/mace_errors.py`.
  - First, the conversion check: the eval must lie within 0.1% of the epoch-146 log value,
    78.420 meV/Å (`_train.txt`: 0.0784200).
- **G2.** The Na model check (ID-4 method, `docs/na-model-check.md`) gives r_Na ≤ 0.5.
- **RDF groups.** The ID-3 rule (`docs/rdf-mlmd-vs-aimd.md`), with the ADR-0019 window
  (`src/rdf_compare.py`):
  - r1 within 0.05 Å, n1 within 5%;
  - σ = s·√(1 + 1/5);
  - yes / no / inconclusive per pair, then per group and system.
- **ID-10 verdict:**
  - **yes** (A3 goes to the slab, ID-7) if all four hold:
    - S-yes;
    - G1 passes;
    - G2 passes;
    - no framework or water group of the three systems is no.
  - **no** otherwise. The owner then decides (ADR-0020).
  - **Na groups** are reported, not part of the verdict: the AIMD Na reference carries
    the CP2K grid error (ID-3, limit 7), and ADR-0015 asks for another Na reference.
  - **Inconclusive groups** are reported and do not block.
  - Owner, on this verdict rule: "ok. aprovo." (2026-12-13).
- **Reported only:**
  - A3's valid errors per element and per `config_type`, from G1, next to
    `results/pb-mace-v2-valid/`;
  - RMSE_E;
  - g1 and the MLMD block errors (`rdf_compare.py`);
  - timesteps/s.
- **Limits:**
  - Reproduction, not transfer: the three systems' AIMD frames are in the training set, and
    the MLMD starts from one of them.
  - 5 replicas of AIMD length (5.5–13 ps) per system. The slab runs 100 ps per replica
    (ID-7).
  - G1 is not an independent test: A3 was chosen by its log value on the same split. It
    checks the conversion and the threshold.
  - Na does not gate (above).
  - One training seed.
  - A3's RMSE_E is higher than A2's (4.37 vs 1.72 meV/atom).

## How to run
Each job is asked first. Commit with a clean tree before each prep. mace_env, from the repo
root.
1. **Export** (login node): `mace_create_lammps_model
   runs/pb_mace_a3/MACE_models/pb_mace_a3.model --dtype float64 --head Default`.
2. **J1, LAMMPS = MACE** (`sequana_gpu_dev`): `scripts/prep_mlmd.py
   configs/mlmd/pb_mace_a3_rdf.json --check --name mlmd-a3-check --partition
   sequana_gpu_dev --exclude sdumont8042`. Every row of `check.tsv` must PASS. Its
   timesteps/s set `--time` in step 5.
3. **J2, G1** (`sequana_gpu_dev`): `scripts/prep_mace_eval.py
   runs/pb_mace_a3/MACE_models/pb_mace_a3.model data/consolidado/valid.xyz --name
   pb-mace-a3-valid --partition sequana_gpu_dev --exclude sdumont8042`. Then
   `src/mace_errors.py`, as for `results/pb-mace-v2-valid/`.
4. **J3, G2** (`sequana_gpu_dev`): the same with `data/na-model-check/frames.xyz` and
   `--name na-model-check-a3`. Then `src/na_model_check.py` (`docs/na-model-check.md`,
   How to run, step 4).
5. **J4–J6, MLMD** (`sequana_gpu`, after J1 passes), per system:
   `scripts/prep_mlmd.py configs/mlmd/pb_mace_a3_rdf.json --system <system> --name
   mlmd-a3-<system> --partition sequana_gpu --time <from J1> --exclude sdumont8042`.
6. **RDFs:** `src/rdf.py configs/rdf/mlmd_pb_mace_a3.json runs/mlmd-a3-rdf`. Run it on the
   login node if it fits its CPU limit, else in a dev job. Then `src/rdf_compare.py
   results/aimd-rdf-reference runs/mlmd-a3-rdf runs/mlmd-a3-compare --replicas 5
   [--unstable …]`. Register, then apply the rule.

## Results
- **2026-12-13 (SDumont), partial.**
  - Export: `pb_mace_a3.model-lammps.pt`, sha256 `f6d0a72c…10c87`
    (`runs/pb_mace_a3/export-f64.log`; 139 s wall).
  - J1, 11784921 (`results/mlmd-a3-check/`): LAMMPS = MACE PASS on the 3 systems.

    | System | dE, eV/atom | max dF, eV/Å | Timesteps/s |
    |---|---|---|---|
    | cubo-puro | 1.298e-10 | 1.110e-08 | 13.852 |
    | cubo222 | 1.051e-10 | 1.150e-08 | 3.299 |
    | interface-1 | 5.957e-11 | 9.800e-09 | 4.909 |

  - J2, 11784929 (`results/pb-mace-a3-valid/`): all-atom RMSE_F 78.420 meV/Å, equal to
    the log's 78.420, so the conversion check passes. **G1 passes** (≤ 80.82). RMSE_E 4.368
    meV/atom (reported).
  - J3, 11784933 (`results/na-model-check-a3/`): r_Na 0.329, A_Na 122.9 < B_Na 319.5
    meV/Å. **G2 passes** (v2: r_Na 0.169).
  - MLMD J4–J6: 11784930 (cubo-puro, `--time 01:30:00`), 11784931 (cubo222, 04:00:00),
    11784932 (interface-1, 03:00:00), all COMPLETED, exit 0:0. Times were set from the J1
    speeds: 0.9, 2.3 and 1.6 h for 5 replicas. 15 of 15 replicas DONE, 0 UNSTABLE
    (`results/mlmd-a3-{cubo-puro,cubo222,interface-1}/`): **S-yes**.
  - RDFs: `src/rdf.py` on the login node (45 s CPU) → `runs/mlmd-a3-rdf`;
    `src/rdf_compare.py … --replicas 5`, no `--unstable` → `results/mlmd-a3-compare/`.
    Framework yes on the three systems; water inconclusive on cubo222 and interface-1; Na
    inconclusive (cubo-puro), no (cubo222, interface-1).
  - **ID-10: yes** (S-yes, G1, G2; no framework or water group is no). A3 goes to the slab
    (ID-7).
- **Reported only** (`results/pb-mace-a3-valid/` against `results/pb-mace-v2-valid/`):
  - force RMSE, A3 vs v2: Fe 105.2 vs 89.2, N 87.1 vs 73.7, H 15.0 vs 19.3 meV/Å;
  - RMSE_E ~5.5 meV/atom in every interface `config_type`, against 0.4–1.4 for v2.
  - Agent's hypothesis, no claim: a per-composition energy offset (E0s), not random error.
    It does not enter the NVT forces.
  - MLMD timesteps/s (`Loop time` in `rep*/log.lammps`): cubo-puro 26.886–26.993, cubo222
    3.525–3.562, interface-1 5.728–5.840. Cubo-puro ran about twice J1's 13.852; cause not
    known.
  - Na-O: no Na–O pair within r_c in 3 of 5 cubo222 replicas and 4 of 5 interface-1
    replicas (`runs/mlmd-a3-rdf/rdf_<system>_r<k>_Na-O.dat`). `rdf_compare.py` then takes
    r1 at the first bin for that replica (argmax of an all-zero g), so the Na-O r1 means
    (0.905 and 0.471 Å) are not peak positions. Na does not gate.
