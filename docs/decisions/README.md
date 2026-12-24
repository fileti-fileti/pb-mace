# Decisions (ADRs)

Never edit an accepted ADR; write a new one that supersedes it and link both ways.
Status: Proposed → Accepted → "Superseded by NNNN".
Decisions need the owner's "ok" or "approved" plus the agent's justification; no
teach-back (ADR-0013, superseding that part of ADR-0001).

| ADR | Title | Status |
|---|---|---|
| [0001](0001-conventions.md) | Repo conventions and decision process | Accepted; decision process and rule 1 superseded by 0013 |
| [0002](0002-repositories.md) | Template repo plus one repo per project | Accepted |
| [0003](0003-sync-mac-hub.md) | Sync through the Mac hub with bare repos | Superseded by 0012 |
| [0004](0004-locations-and-storage.md) | Repo locations and large-storage symlinks | Accepted (neumann); bare repos and SDumont superseded by 0012 |
| [0005](0005-cost-and-ask-first.md) | Cost accounting and ask-first limits | Accepted (partial) |
| [0006](0006-language.md) | Language of docs and chat | Accepted |
| [0007](0007-python-environments.md) | Python environments recorded per machine | Accepted |
| [0008](0008-legacy-results.md) | Legacy work stays in place; registered as legacy-* | Accepted |
| [0009](0009-cost-ledger-per-machine.md) | One cost ledger file per machine | Accepted |
| [0010](0010-ledger-attribution-and-shared-extension-list.md) | Ledger attribution by WorkDir; shared blocked-extension list | Accepted |
| [0011](0011-workflow-and-tasks.md) | Session and task workflow; tasks live in the status block | Accepted |
| [0012](0012-github-origin-and-sdumont-locations.md) | GitHub as origin; SDumont locations | Accepted; SDumont clone location superseded by 0014 |
| [0013](0013-lighter-decision-process.md) | Lighter decision process: the owner's ok replaces the teach-back | Accepted; research rule 1 superseded by 0027 |
| [0014](0014-sdumont-clone-in-scratch.md) | SDumont clone in /scratch | Accepted |
| [0015](0015-main-object-pb100-slab.md) | Main MLMD object: the PB(100)/water slab; Na relabelling in scope | Accepted; Na relabelling clause superseded by 0017; dataset-generation clause superseded by 0021 |
| [0016](0016-na-label-protocol-q1.md) | Na label protocol: GTH-PBE-q1 at 700/70 | Superseded by 0017 |
| [0017](0017-na-labels-keep-legacy.md) | Na labels: keep the legacy 700/70 labels; q1 rejected; no Na relabelling | Accepted |
| [0018](0018-v3-training-protocol.md) | Training protocol of the v3 model: multihead replay fine-tuning against MLMD instability | Accepted; slab clause superseded by 0020 |
| [0019](0019-rdf-first-peak-window.md) | RDF first-shell window: an extremum must hold on the 5-bin running mean (±0.1 Å) | Accepted |
| [0020](0020-a3-single-candidate.md) | Production model: A3 as the single candidate, one validation pass; ablations and the v3 track frozen | Accepted; single-candidate clause amended by 0022; replay freeze amended by 0028 (A5 only) |
| [0021](0021-scope-dataset-generation.md) | Scope: one Prussian-blue project on both machines; dataset generation and labelling in scope | Accepted; active-learning clause superseded by 0022 |
| [0022](0022-directed-cycle.md) | Directed cycle: find holes in 3×3 MLMD, rebuild them in labelable cells, label, retrain | Accepted; stop clause superseded by 0025 |
| [0023](0023-na-na-restraint.md) | Na-Na restraint for A3 MLMD of the 3×3 slab: one-sided harmonic on all Na-Na pairs (r0 3.0 Å, K 25 eV/Å²) | Accepted; step-2 rule superseded by 0024; step 3 failed, not used on the 3×3 |
| [0024](0024-restraint-identity-rule.md) | ADR-0023 step 2: accepted on the evidence of job 11787487; the noise-sample rule is replaced | Accepted |
| [0025](0025-directed-cycle-stop-test.md) | Directed cycle stop test: the production-length 3×3 run passes ID-13's stability rule | Accepted |
| [0026](0026-label-outer-scf-cap.md) | Label SCF: outer-loop cap of 4 (label) and 6 (prep) for new labels | Accepted |
| [0027](0027-empirical-first.md) | Empirical first: a-posteriori comparison over a-priori gates | Accepted |
| [0028](0028-a5-replay-recipe.md) | A5 training recipe: A4's protocol plus multihead replay, two arms (10000 and 1000 replay samples), chosen by the Fe-N scan | Accepted |

## Template

```
# NNNN. <title>
- Status: Proposed | Accepted | Superseded by [NNNN](...)
- Date: YYYY-MM-DD. Decided by: <who>

## Context
## Decision
## Owner's explanation (verbatim) or approval, and agent's check
## Consequences
```
