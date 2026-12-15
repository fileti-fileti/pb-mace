# 0023. Na-Na restraint for A3 MLMD of the 3×3 slab: one-sided harmonic on all Na-Na pairs
- Status: Accepted. Pass rule of step 2 (Decision, item 4.2) superseded by
  [0024](0024-restraint-identity-rule.md). Step 3 failed (11787496,
  `results/mlmd-a3-restraint-f90/`); owner, 2026-12-15: A3 + restraint is not used on
  the 3×3 (journal 2026-12-15).
- Date: 2026-12-15. Decided by: owner (Eudes Fileti), proposed by the agent. Process:
  simulation protocol (ADR-0013).

## Context
- ID-11 (final: yes, `results/na-pair-scan-a3-cpu2/`). In the 3×3 frame before the
  collapse, A3 (float64) lets the two Na come to 2.0 Å with no barrier. Reported only:
  - the scan has a well near 2.2 Å (−0.85 eV against 2.5 Å);
  - the energy rises steeply only below about 1.9 Å;
  - the largest pull on the pair is 8.75 eV/Å per atom (F_sep at 2.8 Å).
- Na-Na minima (`results/na-distance-reports-a3/`, `results/coverage-screen-a3/`):
  - training set: 3.53 Å;
  - the four stable 1×1 replicas: 3.26 Å or more;
  - 3×3 rep1, before the collapse: one pair (ids 2726/2727) stayed below the training
    minimum from frame 49 to frame 107 (about 6 ps), down to 2.65 Å, without collapsing;
    another pair went to 2.24 Å (frame 109), then 1.28 Å.
- ADR-0022 (directed cycle) lets exploration runs carry a Na-Na restraint and flags the
  frames where it acts. A3 stays the production model until a directed-cycle model passes
  its claims.
- Owner, 2026-12-14: prefer harmonic restraints over a "wall"; options A (one-sided
  harmonic on Na-Na pairs) and B (each Na tethered to its site), chosen after ID-11.
- Pair-zero dev check of A on the 3×3 (2026-12-15, `src/na_restraint.py`). PASS with the
  restraint inactive (start frame, 2556 pairs, energy and forces 0) and active (frame 109,
  2 pairs; LAMMPS = analytic to 4.9e-11 eV/Å). Run dirs: `runs/na-restraint-dev2-inactive`
  and `runs/na-restraint-dev3-active`.
- Time step 1 fs; H is deuterium (mass 2.0141); production in float32 LAMMPS.

## Decision
1. **Form: option A.**
   - LAMMPS `fix restrain` with one `lbound` entry for every Na-Na pair (2556 in the 3×3),
     plus `fix_modify energy yes`, written by `src/na_restraint.py inc`.
   - E = K (r − r0)² for r < r0 and 0 otherwise (minimum image).
   - B is not chosen. It would hold every Na at its site, so it would also block Na hopping
     between sites, and it does not target the pair hole that ID-11 found.
2. **Parameters: r0 = 3.0 Å, K = 25 eV/Å².**
   - r0 lies above the A3 well (2.2 Å), and below the stable 1×1 minimum (3.26 Å) and the
     training minimum (3.53 Å). So the restraint is inactive in every configuration the
     stable runs visited.
   - K balances the largest pull of the ID-11 scan (8.75 eV/Å) within 0.18 Å of r0, so
     Na-Na stays at about 2.8 Å or more. It costs 6.25 eV at 2.5 Å and 16 eV at 2.2 Å
     (kT = 0.030 eV at 350 K).
   - Period of the restrained pair (reduced mass 11.49 amu): 31 fs, more than 30 steps of
     1 fs.
3. **Use.**
   - Every A3 MLMD of the 3×3 slab carries the restraint until a directed-cycle model
     replaces A3. This covers exploration and production.
   - Other systems do not carry it unless decided.
   - Each run reports the restraint's activity: f_rNa in the thermo output, the frames
     where it acts, and the minimum Na-Na distance.
   - Frames where it acts are Na-Na holes for the directed cycle (ADR-0022).
   - A claim read on a restrained run lists the restraint in its limits. Na-Na below r0 is
     then not a model prediction.
4. **Acceptance before the first restrained MLMD** (tests; each job ask-first):
   1. Pair-zero dev check: done, PASS (Context).
   2. MACE identity, on the 3×3 start frame, where the restraint is inactive. In one
      LAMMPS input, two `run 0` without the fix (A, B) and one with it (C), float32 as
      production. Pass: |E_C − E_A| and max |F_C − F_A| are each no larger than the
      larger of |X_B − X_A| (the run-to-run spread) and 1e-6 (eV, eV/Å).
   3. Restart test:
      - Start: positions of frame 90 of 11785271 rep1 (9.0 ps; Na-Na 2.85 Å; no
        framework pair below its training minimum). New Maxwell-Boltzmann velocities at
        350 K.
      - Run: 5 ps of NVT with the restraint, the production settings otherwise.
      - Pass if, in every frame, Na-Na ≥ 2.5 Å and `src/coverage_screen.py` flags no
        framework pair (Fe-Fe, Fe-C, Fe-N, C-C, C-N, N-N) below its training minimum.
      - If it fails, the owner decides. No change of K or r0 is fixed in advance.

## Owner's explanation (verbatim) or approval, and agent's check
- Owner, 2026-12-15 (verbatim): "ok, aplica, commita e segue com a ADR do restraint."
- Approval: owner, 2026-12-15 (verbatim): "ok, aprovado, aplica, commita e segue com o
  prep_mlmd", answering the agent's proposal: option A, r0 = 3.0 Å, K = 25 eV/Å², use on
  every A3 MLMD of the 3×3 slab, and the three acceptance steps.
- Agent's justification:
  - A targets the hole ID-11 measured, and its parameters come from measured distances
    and forces.
  - It costs one cheap fix (2556 distance checks per step against MACE on 3699 atoms).
  - It keeps the A3 track usable while the directed cycle builds A4.
- Agent's checks and limits:
  - It guards Na-Na only. Fe-Na (down to 2.48 Å) and C-Na (down to 2.01 Å) also left
    the training coverage before the collapse. They are left to the directed cycle, and
    the restart test watches the framework they could break.
  - K comes from a rigid-path force. The rise from 2.5 to 4.0 Å may include Na-N contacts
    of that path (ID-11 reading), so the real pull may be smaller. A large K then only
    makes the restraint stiffer, within the time-step limit above.
  - Na-Na structure below 3.0 Å is set by the restraint, not by the model.

## Consequences
- `scripts/prep_mlmd.py`:
  - an optional `restraint` key in `configs/mlmd/*.json` (`include` of the fix and
    f_rNa in thermo);
  - a start taken from a frame of a LAMMPS dump, for the restart test (diff first).
- `CLAUDE.md` status block: the restraint tasks of Later become Now.
- The Na-Na hole of ID-11 is the first motif of the directed cycle's iteration 1. The
  restraint does not replace it.
