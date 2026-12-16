# 0025. Directed cycle stop test: the production-length 3×3 run passes ID-13's stability rule
- Status: Accepted. Supersedes the stop clause of [0022](0022-directed-cycle.md)
  (Decision, item 2).
- Date: 2026-12-16. Decided by: owner (Eudes Fileti), proposed by the agent. Process:
  simulation protocol (ADR-0013).

## Context
- ADR-0022, item 2: "The cycle ends when the 3×3 runs the production length with no
  flagged frame, or when the owner stops it." This has two flaws:
  1. The production length has no number there.
  2. "No flagged frame" cannot be reached. A frame is flagged when any element pair is
     below its training minimum (coverage screen, `docs/glossary.md`), and stable runs
     are flagged on thermal noise. Every stable 1×1 A3 replica fails the strict framework
     test at least once in 60 ps. The four stable 1×1 replicas have 141 unique flagged
     frames (`docs/directed-cycle-1.md`, What the detector found). With that bar, the
     cycle ends only when the owner stops it.
- ID-13 (pending; rule fixed 2026-12-15) runs A4 on the 3×3 for 2 replicas × 20 ps. It
  reads yes if, in every frame, Na-Na ≥ 2.5 Å and no framework pair is below 0.9 × its A3
  training minimum. On that measure, stable runs stay at or above 0.98 of the minimum and
  breakups go below 0.6.
- The production use of the 3×3 is longer than ID-13. ID-7's rule (withdrawn) needs
  2 replicas × 60 ps with the first 20 ps discarded (`configs/mlmd/pb_mace_a3_slab_f32.json`:
  nsteps 60000 at 1 fs, frames every 0.1 ps; owner, 2026-12-13). A3 broke at about 11 ps
  of replica 1. That is one event, so a 20 ps pass does not show that a model holds for
  60 ps.

## Decision
1. **Stop test.** The production model runs the 3×3 slab at the production length, with
   no restraint and frames every 0.1 ps. The production model is a directed-cycle model
   that passed its own claims (ADR-0022, item 1.6).
   - Production length: 2 replicas, each as long as the production claim needs. Now that
     is 60 ps per replica (ID-7's rule). If the slab-water claim that replaces ID-7 fixes
     another length before its run, that length is used.
   - **Pass** if, in every frame of both replicas, Na-Na ≥ 2.5 Å and no framework pair
     (Fe-Fe, Fe-C, Fe-N, C-C, C-N, N-N) is below 0.9 × its A3 training minimum
     (`results/coverage-screen-a3/train.tsv`), read with `src/coverage_screen.py traj`.
     This is ID-13's rule at the production length.
2. **Stop.** The cycle ends when the stop test passes, or when the owner stops it. Other
   flags (short contacts that are neither Na-Na below 2.5 Å nor a framework breakup) do
   not block the stop. They are reported with the run.
3. **Fail.** If the stop test fails, the run's frames up to its first breakup are the
   exploration step of the next iteration (ADR-0022, items 1.1–1.2). Meanwhile, the
   production model is the one ADR-0022, item 3 names.
4. **The production run is the stop test.** The slab-water claim that replaces ID-7
   carries item 1's pass rule in its own rule, fixed before its run. A run that breaks is
   then read as no or inconclusive, never as a water result. The claim's rule says which
   of the two. One pair of runs serves both the claim and the stop test.
5. Unchanged:
   - ID-13's rule: a model still passes ID-12 and ID-13 before it becomes the production
     model.
   - The rest of ADR-0022.

## Owner's approval and agent's check
- Approval: owner, 2026-12-16 (verbatim): "ok, aprovado; escreve a ADR do critério de
  parada". It answers the agent's question "Você aprova as propostas (a) e (b), e devo
  escrever a ADR nova que substitui o critério de parada da ADR-0022?" and its proposals
  (verbatim):
  - (a) "o novo claim do slab-água (substituto do ID-7) inclui na própria regra o
    `coverage_screen` em todo frame: Na-Na ≥ 2,5 Å e nenhum par do framework abaixo de
    0,9 × o mínimo do treino. Uma produção que quebra vira "não" ou "inconclusivo", nunca
    uma leitura errada da água."
  - (b) "nova ADR que substitui o item 2 da 0022. O ciclo para quando o modelo passa na
    regra do ID-13 no comprimento de produção do slab, com 2 réplicas, ou quando você
    mandar parar."
- Agent's justification:
  - A stable run can reach this bar, and the bar is already calibrated: ID-13's breakup
    margin separates the stable runs (≥ 0.98) from the breakups (< 0.6).
  - The length is the length of the use, so a pass means the production run itself held.
  - No extra runs: the production run is the stop test.
- Agent's checks and limits:
  - A pass allows short contacts that do not break the framework, such as Fe-Na or C-Na
    below their training minima. The model may extrapolate there, and its forces there
    are not checked against DFT. Those flags are reported; another iteration stays the
    owner's choice (item 2).
  - The 2.5 Å Na-Na bar is below the `consolidado` Na-Na minimum (3.53 Å). Set B1's
    windows hold Na-Na at d0 = 2.4–3.3 Å (`docs/directed-cycle-1.md`).
  - The detector is geometric only (ADR-0022). A wrong energy at normal geometry is not
    seen.
  - Two replicas from one start structure. An event slower than 60 ps would not be seen.
  - The bar is A3's training minima, not a DFT reference, as in ID-13.

## Consequences
- Changed with this ADR:
  - ADR-0022's status line;
  - `docs/decisions/README.md`;
  - `docs/glossary.md` (Directed cycle).
- The slab-water claim that replaces ID-7 (Later, after ID-13) is written with item 1's
  pass rule in it.
- The status-block item on the job's UNSTABLE test (Waiting on owner) is answered for the
  3×3 production claim. This ADR does not make the coverage screen a required step of
  other MLMD readings.
- Cost of a stop test: the cost of the production run itself. ID-7's 3×3 config
  estimated about 67 h of one V100 for both replicas, from its check's speed (0.499
  timesteps/s). That is under the 4-day `sequana_gpu` limit.
