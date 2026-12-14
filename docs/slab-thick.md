# Thick-water PB(100) slab: build, and the bulk-water test

Claim: `docs/claims.md` ID-7 (pending; it replaced ID-5 on 2026-12-02). Context: ADR-0015
(the slab is the main MLMD object) and ADR-0017 (labels).

## Question
In the PB(100)/water slab with 17.5 Å of water on each side, does the water reach bulk
behaviour? If so, from which distance D from the PB surface?

## Design
- **Geometry** (owner, 2026-11-29):
  - one PB slab centred in the cell, so the periodic boundary does not cut it;
  - 17.5 Å of water on each side, measured from the outermost Fe plane, which makes 35 Å
    between the two faces through the water;
  - a 4×4 lateral supercell of the interface-1 cell. **Changed to 3×3 on 2026-12-02**
    (owner: "sim, prossiga"; C5 of `docs/mace-v3.md`: the v3 model does not fit the 4×4
    on one V100). The 3×3 is 30.261 × 30.261 × 50.295 Å, 3699 atoms; its lateral edge
    exceeds twice the 12 Å receptive field.
- **Build.** `scripts/build_slab_thick.py`, on neumann, writing to `data/slab100-thick/`
  (`slab.xyz`, `info.json`, `SHA256SUMS`). It starts from `data/consolidado/train.xyz`:
  - **Slab frame:** the first `interface_longa` frame (frame 1352, group
    `interface_longa:1`), the start of the ID-3 interface-1 MLMD. Kept for the ID-7
    production (owner, 2026-12-13: "mantém o frame 1352"; the ID-10 interface-1 MLMD of A3
    started from this frame, 5 of 5 replicas DONE, 0 UNSTABLE).
  - **Bulk water:** the first `agua_350K` frame (frame 139): 128 waters, 15.665 Å cube,
    0.03330 Å⁻³.
  - **Cell.** The outermost Fe planes are 15.295 Å apart. One cell is
    10.087 × 10.087 × 50.295 Å; the 4×4 supercell is 40.348 × 40.348 × 50.295 Å with 6576
    atoms.
  - **Water.** The frame's 49 waters stay, split at the middle of the old water layer, each
    half on its own face. The 14.29 Å gap at the cell boundary gets 48 waters (ρ_bulk ×
    gap volume): 29 from a block of the bulk frame and 19 by random insertion with seed
    20261129. That gives 97 waters per 1×1 cell.
  - **Insertion thresholds:** O–O ≥ 2.5, O–H ≥ 1.6, H–H ≥ 1.7 Å. The resulting minimum
    contacts match those of the source frames: H–H 1.703 against 1.701 in the bulk frame,
    O–O 2.455 as in the slab frame. Fe2/Fe3 from geometry: 8/8 per cell, unchanged.
  - **Domain.** Every local environment comes from training frames: the interfacial water
    of interface-1, and bulk water at the training density. What is new is only the
    longer distance between the two faces.
- **Systems** (`configs/mlmd/slab100_thick.json`): NVT at 350 K, 1 fs, 2 replicas.
  - `water-bulk`: the reference.
  - `slab100-train-1x1`: the training slab (the owner's first test).
  - `slab100-thick-1x1`.
  - `slab100-thick-4x4`: the owner's second test.
- **Model.** Not fixed yet.
  - The config uses `pb_mace_v2`, for the `--check` only: LAMMPS = MACE eval, and speed.
  - Production waits for the owner's model decision (journal 2026-11-29): v2 lost atoms in
    3 of 5 interface-1 replicas (ID-3).
  - The production run gets its own config, and the claim records the model.
  - 2026-12-02: v3 (ADR-0018), its float32 LAMMPS export (C5), after ID-6 and the guards
    G1, G2 (`docs/mace-v3.md`).
  - 2026-12-13: A3 instead (ADR-0020), its float32 export, only if ID-10 is yes
    (`docs/a3-validation.md`).
- **Limits.**
  - The added water is at the training density, in NVT. The central density depends on how
    much water the interfaces bind, so one round of adjusting the water count may be
    needed. A changed system makes a new run, read by the same rule.
  - At the start, the 4×4 (and the 3×3) repeats the 1×1 water. The dynamics decorrelates
    it, and the equilibration is discarded.

## Reading rule (fixed 2026-11-29, before any MLMD of these systems)
- **2026-12-02: ID-7 replaces ID-5** before any run (owner: "sim, prossiga"). The rule below
  holds with `slab100-thick-3x3` in place of `slab100-thick-4x4`, the 1×1 lateral check
  against the 3×3, and the v3 float32 export for the slab and for `water-bulk`. Nothing
  else changes.
Owner: "(b) pode seguir em frente e gerar a slab", answering the agent's proposal with this
criterion.
- **Data.**
  - Production trajectory of `slab100-thick-4x4`, both replicas. The first 20 ps are
    equilibration and are discarded.
  - Errors from 5 blocks per replica.
  - The reference is the `water-bulk` MLMD with the same model, temperature and
    thermostat.
  - ρ_ref = 0.03330 Å⁻³, the training density, which NVT keeps fixed.
- **Coordinate.** d is the distance along z from the nearest outermost Fe plane: the mean
  height of that plane's Fe, in each frame. Water molecules are placed by their O, and the
  two faces are pooled.
- **Metrics.**
  1. ρ_O(d) in 1 Å windows, for d from 0 to 17.5 Å.
  2. ⟨cos θ⟩(d), with θ the angle between the water dipole and the outward normal of the
     nearest face.
  3. The O–O RDF of the O with d ≥ 12.5 Å (the central 10 Å band), against the reference
     RDF: r1 (first-peak position) and n1 (coordination number at the reference's first
     minimum).
- **Verdict**, on the central band d ∈ [12.5, 17.5] Å:
  - **inconclusive** if the block standard error of the band's mean ρ_O exceeds 1% of
    ρ_ref (the run is too short to decide);
  - otherwise **yes** (bulk reached) if all three hold:
    1. the band's mean ρ_O is within ±2% of ρ_ref;
    2. in every 1 Å window, |⟨cos θ⟩| ≤ 2 block standard errors;
    3. |Δr1| ≤ 0.05 Å and |Δn1| ≤ 5% of the reference;
  - **no** (bulk not reached: thicken the water) otherwise.
- **D**, reported: the smallest d such that every 1 Å window from d to 17.5 Å has ρ_O
  within ±5% of ρ_ref and |⟨cos θ⟩| ≤ 2 block standard errors.
- **Reported only.**
  - The full ρ_O(d), ⟨cos θ⟩(d) and Na distribution against d.
  - The same profiles for `slab100-thick-1x1`, the lateral finite-size check against the
    4×4.
  - The same profiles for `slab100-train-1x1`, the thin water of the AIMD cell.
- **Analysis script:** `src/slab_water.py`, tests in `tests/test_slab_water.py` (written
  2026-12-13, before the production run). Implementation points the rule left open
  (agent's proposal; owner, 2026-12-13: "ok, pode implementar os cinco pontos"):
  1. Windows: [0, 0.5), [0.5, 1.5), ..., [16.5, midplane], the only 1 Å grid that tiles the
     band [12.5, 17.5] and ends at 17.5. The top window ends at each frame's midplane,
     (Lz − plane distance)/2, with that frame's volume.
  2. Planes: the build's definition (the Fe within 1 Å of the lowest and of the highest Fe,
     heights from the middle of the Fe-free gap); members fixed in the start frame (36 per
     plane in the 3×3), mean height per frame.
  3. Water: each H goes to its nearest O (minimum image). ρ_O counts every O; ⟨cos θ⟩ only
     the O with exactly 2 H, dipole = sum of the two O→H vectors. O and Na between the two
     outermost planes (inside the slab) are left out of the profiles and counted.
  4. Errors: 10 contiguous blocks (5 per replica, after the 20 ps), SE = sd/√10; values
     from all frames pooled. `water-bulk`: the same 20 ps discard.
  5. Band O–O RDF: centres the O with d ≥ 12.5 Å, neighbours every O; dr 0.02 Å; r1 and n1
     as `src/rdf_compare.py` (ADR-0019), in the window up to `water-bulk`'s first minimum;
     |Δ| against 0.05 Å and 5 % (the rule has no 2σ margin); block errors reported.

## How to run
1. **Build** (done on neumann; Results):
   `python3 scripts/build_slab_thick.py <consolidado>/train.xyz --out data/slab100-thick`.
   It needs a clean tree; tests are in `tests/test_build_slab_thick.py`.
2. **Copy.** The owner copies `data/slab100-thick/` to SDumont `data/`.
3. **SDumont `--check`** (ask before submitting):
   `scripts/prep_mlmd.py configs/mlmd/slab100_thick.json --check --name slab100-thick-check-v2 --partition sequana_gpu_dev --exclude sdumont8042`
   - It reports LAMMPS vs MACE eval for the four systems, and timesteps/s.
4. **Production:** after the owner's model decision. Use a new config with that model and
   `nsteps` set from the check's speed.
   - ID-7, 2026-12-13 (agent's proposal; owner: "ok, aplica, commita e prepara os quatro
     runs", then "ok, submete os quatro"): `configs/mlmd/pb_mace_a3_slab_f32.json`
     (`c3adf41`), A3's float32 export, the four systems. 60 ps per replica (20 ps
     discarded + 40 ps: 5 blocks of 8 ps), frames every 0.1 ps, 2 replicas (seeds 4001,
     4002). One job per system on `sequana_gpu`, 1 V100: 11785271 (3×3, 4 days),
     11785272 (`water-bulk`), 11785273 (thick-1x1), 11785274 (train-1x1), 1 day each.
     Wall estimated from the check's 50-step speeds: 3×3 about 67 h, the others 10–13 h.
     Replicas run in turn, with no restart.
   - 2026-12-14: 11785272–11785274 ended with 2 of 2 replicas DONE. 11785271 (3×3) was
     cancelled at 20.1 ps of replica 1, which became unstable at about 11 ps (Na-Na
     collapse; `docs/a3-na-na.md`). ID-7 is withdrawn; step 5 is not run for it.
5. **Analysis** (clean tree; the mace_env python):
   `<env>/bin/python src/slab_water.py --ref runs/<water-bulk run> --slab runs/<3x3 run> --reported runs/<1x1 run> --reported runs/<other 1x1 run> <outdir>`.
   About 0.15 s per 3×3 frame (start frame, login node; its CPU limit is 1800 s per
   process).

## Results
- Build, 2026-11-29 on neumann, commit `a3a9f33`:
  `python3 scripts/build_slab_thick.py data/consolidado/train.xyz --out data/slab100-thick`.
  - On neumann, `data/consolidado` is a symlink to the legacy dataset dir; `train.xyz`
    matches `data/consolidado.sha256`.
  - Output: `slab.xyz` (sha256 `054cf880aec870539cd1a494496a4aae55dc77ed1ef0daf7cb79634758cfd55a`), with `info.json` and `SHA256SUMS`.
  - Contents: 411 atoms, cell 10.087 × 10.087 × 50.295 Å, 97 waters (49 from the frame,
    29 from the block, 19 random), Fe2/Fe3 8/8.
  - Minimum contacts as listed in Design.
  - `prep_mlmd.system_files` passes on `slab100-thick-1x1` (411 atoms) and
    `slab100-thick-4x4` (6576 atoms, 40.348 × 40.348 × 50.295 Å, Fe2/Fe3 128/128
    recomputed = copies).
