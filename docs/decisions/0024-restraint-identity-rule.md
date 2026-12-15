# 0024. ADR-0023 step 2: accepted on the evidence of job 11787487; the noise-sample rule is replaced
- Status: Accepted. Supersedes the pass rule of step 2 in
  [0023](0023-na-na-restraint.md) (Decision, item 4.2).
- Date: 2026-12-15. Decided by: owner (Eudes Fileti), proposed by the agent. Process:
  simulation protocol (ADR-0013).

## Context
- ADR-0023, step 2 (MACE identity on the 3×3 start frame, restraint inactive). Pass if
  |E_C − E_A| and max |F_C − F_A| are each no larger than the larger of |X_B − X_A| and
  1e-6. A and B are `run 0` without the fix; C is `run 0` with it.
- Job 11787487 (`sequana_gpu_dev`, 4:51, `runs/mlmd-a3-restraint-check/`):
  - B − A: dE 1.597e-5 eV, max dF 1.699e-5 eV/Å;
  - C − A: dE 1.907e-5 eV, max dF 1.907e-5 eV/Å;
  - so FAIL by the rule.
- The agent's analysis of the same files (`forces*.dump`, `log.lammps`):
  - LAMMPS with the float32 MACE export on the GPU is not deterministic. A and B differ
    on 3698 of 3699 atoms.
  - C − A differs on all 3699 atoms. The largest difference is on an N (1.91e-5 eV/Å);
    on Na atoms it is among the smallest (at most 4.8e-6 eV/Å). C − B: dE 3.1e-6 eV,
    max dF 1.81e-5 eV/Å.
  - f_rNa = 0 in C. In the pair-zero dev check the inactive restraint gave exactly zero
    energy and force.
- The rule's flaw (the agent's design): it compared one draw of the run-to-run noise with
  another. Even if the fix has no effect, C − A exceeds B − A about half the time.

## Decision
1. **Step 2 is accepted.** With the restraint inactive, LAMMPS with the fix equals LAMMPS
   without it within the GPU float32 run-to-run noise. This acceptance is the owner's
   decision on the evidence above. It does not rest on the rule in item 2.
2. **Rule for any later identity check** (`src/na_restraint.py identity`): pass if
   |E_C − E_A| and max |F_C − F_A| are each no larger than 3 × max(|X_B − X_A|, 1e-6).
   This rule was written after the numbers of 11787487 were seen, so it does not judge
   that job.
3. Step 3 (the restart test) is unchanged.

## Owner's approval and agent's check
- Approval: owner, 2026-12-15 (verbatim): "ok, vai de ADR-0024, cancela e ressubmete o
  reinício". It answers the agent's proposal (a): "Você aceita o passo 2 com base nessa
  evidência, e isso fica numa ADR-0024 curta que substitui só a regra do passo 2 ...
  Depois cancelo o 11787488 e ressubmeto o reinício sem dependência".
- Agent's check:
  - The evidence shows no effect of the inactive restraint above the noise, and no
    pattern on Na atoms.
  - The factor 3 in item 2 is a margin for one noise draw against another. It is not
    calibrated.

## Consequences
- ADR-0023's status line and `docs/decisions/README.md`.
- `src/na_restraint.py identity` applies item 2's rule.
- 11787488 (the restart test, held by its dependency on 11787487) was cancelled before
  it started. The same run dir (`runs/mlmd-a3-restraint-f90/`, commit `72ef2d2`) was
  resubmitted as 11787496.
- `sequana_gpu_dev` allows at most 20 min per job for this account (`sacctmgr`, checked
  2026-12-15). 11787487 was submitted with 1 h and lowered to 20 min with
  `scontrol update`, so its `run_info.json` and `job.sbatch` still say 01:00:00.
