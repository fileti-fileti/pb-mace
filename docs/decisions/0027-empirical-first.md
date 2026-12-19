# 0027. Empirical first: a-posteriori comparison over a-priori gates
- Status: Accepted. Supersedes research rule 1 of [0013](0013-lighter-decision-process.md)
  (Decision, item 3: the full reading rule in an experiment doc before every run that
  supports a claim) and the "Fix the reading rule first" hard rule built on it.
- Date: 2026-12-18. Decided by: owner (Eudes Fileti), proposed by the agent. Process:
  research protocol (ADR-0013, items 1–2).

## Context
- The owner, for all projects (2026-12-18): too many validation tests before a training
  or a production simulation. In physics the empirical part should weigh most; the
  protocol should rest on a-posteriori comparisons (experimental data, AIMD RDFs) more
  than on a-priori restrictions.
- In this project the a-priori part grew: multi-step acceptance of a restraint
  (ADR-0023, ADR-0024), export precision checks (`results/mlmd-a3-slab-f32-check/`), dev
  checks before most jobs, and experiment docs with full reading rules for diagnostics.

## Decision
1. Models and simulations are judged a posteriori against reference data: AIMD RDFs of
   the same systems (ADR-0019 window), experimental data where they exist, DFT single
   points on MLMD frames.
2. Before a training or production run, only the checks that save the allocation: inputs
   parse, the model loads, a few steps run. No dev cascades, export identity or precision
   checks or multi-step acceptance, unless a failure points there.
3. A claim's rule is 1–3 lines in `docs/claims.md`, fixed before its output is read: what
   is compared, against which reference, what counts as agreement (yes, no,
   inconclusive). It is never changed after the results are seen; a changed rule makes a
   new claim. A model's dataset version and hyperparameters are recorded at submission
   (`run_info.json`), not in a separate doc beforehand.
4. Tests, health checks, tuning and fail-fast runs need no experiment doc and no claim:
   one journal line (what, result).
5. Failures are caught while the run goes (monitoring, the coverage screen on the frames,
   stop on a breakup), not by gates before it.
6. Extra checks only when a result is surprising or disagrees with the reference; then
   the smallest one that decides.
7. Unchanged: ADR-0013 items 1–2 (decision process); research rules 2 and 3 (numbers from
   claims on registered results; fair comparisons, test data never drive a choice);
   ask-first for jobs (ADR-0005); checksums on transfers (ADR-0021); the commit recorded
   per run.

## Owner's explanation (verbatim) or approval, and agent's check
- Owner (verbatim): "Precisamos de objetividade! Tenho observado um preciosismo
  indesejável para a pesquisa; com uma enorme quantidade de testes de validacao, antes de
  submeter um treino, ou uma simulacao definitiva. Isso pode ser util em matematica ou
  computacao que demandam de muita precisao, estatística, rigor. Em fisica, a parte
  empírica deve falar mais alto; e nosso protocolo deve depender mais de comparacoes
  posteriores (como comparacao com dados/infomracoes experimetnais, ou RDF's AIMD) do que
  de restriçoes a priori." Approval: "ok, mete ficha pra tudo."
- Agent's check: the short rule before reading (item 3) stays. When the a-posteriori
  comparison is the protocol, the main risk is choosing the system, pair or window that
  agrees after seeing it; 1–3 lines are enough to prevent that. The same principle is in
  the owner's user-scope `~/.claude/CLAUDE.md` on SDumont (2026-12-18).

## Consequences
- `CLAUDE.md`: the hard rule "Fix the reading rule first" and task-loop step 2 follow
  this ADR.
- `docs/directed-cycle-1.md` §4b: the A4 health test is a test under item 4.
- Pending claims ID-12 and ID-13 keep their rules until a simplification is proposed and
  approved; no A4 result has been read, so they can still be changed without a new claim.
- lab-template and the owner's other projects get their own ADR at their next session
  (the user-scope section asks the agent there to propose it).
