# 0021. Scope: one Prussian-blue project on both machines; dataset generation and labelling in scope
- Status: Accepted. Supersedes the dataset-generation clause of
  [0015](0015-main-object-pb100-slab.md) ("Other dataset generation stays out of scope: no
  new AIMD"). Active-learning clause (item 5) superseded by
  [0022](0022-directed-cycle.md).
- Date: 2026-12-14. Decided by: owner (Eudes Fileti), proposed by the agent. Process:
  scope and infrastructure (ADR-0013).

## Context
- pb-mace's scope (owner, 2026-11-17) is training, validation and MLMD on an existing,
  already labelled dataset. Dataset generation is out of scope (`CLAUDE.md`, Project;
  ADR-0015).
- The dataset and the AIMD were made on neumann in `~/prussian-blue` (legacy, read-only,
  ADR-0008), outside any repo. TODO(owner): is `~/prussian-blue` a git repo?
- Two open items need new DFT data and are blocked by the scope (status block, Waiting on
  owner):
  - an independent test set (no test frames of cubo222 or the interface-1 AIMD);
  - targeted DFT data (v3 track, "vamos discutir mais").
- The owner wants the neumann dataset work and the SDumont training/MLMD work as one
  project with one general aim, and a transfer between machines that does not need the
  context retold (2026-12-14).
- zn-proton already runs this way: one repo on both machines, CP2K labels and AIMD on
  neumann, training and MLMD on SDumont.
- ADR-0002 gives one repo per project. The dataset and the model are one project.
- The agent's memory is per machine. The repo is the only context both sessions read.

## Decision
1. **pb-mace is the one repo of the Prussian-blue project, on both machines.**
   - Dataset generation and labelling enter the scope: AIMD and CP2K single points on
     neumann.
   - They join MACE training, validation and MLMD on SDumont.
   - Each dataset task is opened by the owner and follows the task loop. Jobs stay
     ask-first on both machines (ADR-0005).
2. **Label protocol.**
   - New labels use the protocol of the `consolidado` dataset.
   - Before the first new label, that protocol is written down in a doc from the legacy
     CP2K inputs, which are registered as `legacy-*` (ADR-0008).
   - A different protocol needs its own ADR.
3. **Transfers between machines** go through the owner's Mac.
   - Before files leave a machine, the sending session registers their manifest as
     `results/<name>/` (`SHA256SUMS`, with `PROVENANCE.json` giving the producing commit
     and inputs).
   - The same session writes a journal entry: what the files are, why, and for which task.
   - The receiving session checks the sha256 before first use and records the check in its
     journal entry.
4. **The name stays pb-mace.** A rename would touch the GitHub repo, the `github-pb-mace`
   alias on both machines and the paths of ADR-0014.
5. **Unchanged; each needs its own decision to reopen:**
   - the nanocube stays dropped and interface-2 (111) stays out (ADR-0015);
   - no Na relabelling (ADR-0017);
   - the A3 freeze (ADR-0020);
   - active learning stays out.

## Owner's explanation (verbatim) and approval, and agent's check
- Owner, 2026-12-14 (verbatim):
  - "O que eu quero é que tudo que seja feito em um o outro projeto já entenda e assimile.
    Por exemplo, se a cada tarnsferencia de arquivos e dataset que eu fizer, eu nao ter que
    dar todo o contexto do projeto..."
  - "eu fiz uma ' unificacao' para o projeto zn-proton. e me pareceu bem satisfatorio; pq
    nao podemos fazer igual?"
- Approval: owner, 2026-12-14 (verbatim): "aprovado, pode aplicar e commitar", answering
  this proposal.
- Agent's justification:
  - One repo gives one status block, journal and `claims.md`, and `/start-session` reads
    them on both machines.
  - pb-mace already has the two-machine machinery: `configs/machines/neumann.yaml`,
    per-machine status and sync lines, and a neumann cost ledger.
  - Two repos would need a cross-repo protocol to serve one researcher.
- Agent's check: the scope opens the door only. Each dataset job is still ask-first and
  costs neumann core-hours.

## Consequences
- Changed with this ADR:
  - `CLAUDE.md`: Project and status block;
  - ADR-0015's status line;
  - `docs/decisions/README.md`.
- The two blocked items become owner decisions on what to generate first.
- The neumann clone (`~/pb-mace`, last neumann sync 2026-12-04) becomes a working clone.
  Its first session runs the new-clone checklist: hooks, `data`/`runs`/`logs` symlinks,
  tests, `machine_config.py detect`.
- The label-protocol doc is written before the first new label.
