# 0019. RDF first-shell window: an extremum must hold on the 5-bin running mean within ±0.1 Å
- Status: Accepted.
- Date: 2026-12-13. Decided by: owner (Eudes Fileti), proposed by the agent (journal
  2026-12-09). Process: analysis method (ADR-0013).

## Context
- The ID-3 rule (`docs/rdf-mlmd-vs-aimd.md`, fixed 2026-11-19) takes the first-shell
  window from contact to r_c. r_c is the first local minimum after the first local maximum
  of the AIMD's g, both on its 5-bin running mean.
- In 7 of the 26 AIMD reference pairs (`results/aimd-rdf-reference/`), noise sets that
  window: its maximum and minimum are 0.02–0.04 Å apart. Example: cubo222 N-H has a "peak"
  at 1.77 Å with g 0.0021 ± 0.0021 and r_c 1.79 Å.
- The scan read the AIMD curves only; no MLMD curve was read (journal 2026-12-09).

## Decision
- A maximum (minimum) counts only if it is also the highest (lowest) value of the 5-bin
  running mean within ±0.1 Å of it (5 bins at dr 0.02 Å). The rest of the ID-3 rule is
  unchanged.
- Code: `src/rdf_compare.py` (`EXT_HALF`, `first_peak_window(g, hw)`, `ext_bins`), with
  tests in `tests/test_rdf_compare.py`. `compare_info.json` records
  `extremum_halfwidth_A`.
- It applies to claims fixed from 2026-12-13 on (ID-10). ID-3 is withdrawn unread. The
  epoch-71 preview verdicts (old window) stay as read.

## Owner's approval and agent's check
- Owner, 2026-12-13: "aprovo", together with ADR-0020.
- Agent's check: `src/rdf_compare.py` with this change, on the AIMD curves only, gives the
  2026-12-09 scan. Positions in Å; "max" is the first-shell maximum.
  - 14 of 26 pairs are unchanged.
  - The 7 noise windows become first-shell windows:
    - cubo222: N-H (max 2.89, r_c 3.25; was 1.77/1.79); Na-C (r_c 2.85 → 3.37); Na-O
      (max 2.27, r_c 2.91; was 2.23/2.25);
    - interface-1: N-H (max 1.91, r_c 2.37; was 1.85/1.87); Na-C (r_c 2.91 → 3.51); Na-N
      (max 2.81, r_c 3.39; was 2.73/2.75); Na-O (max 2.43, r_c 2.81; was 2.13/2.15).
  - r_c moves in 5 more pairs:
    - cubo222: O-O 3.21 → 3.45; Na-N 3.31 → 3.35; Fe3-O 2.65 → 3.39, across a g = 0
      plateau (n 0.374626 → 0.375000);
    - interface-1: O-O 3.23 → 3.37;
    - cubo-puro: Na-C 3.39 → 3.47.

## Consequences
- interface-1 Na-N has a shallow minimum: r_c is 3.39, 3.61 or 3.89 Å with a half-width of
  ±0.1, ±0.2 or ±0.3 Å, so its n1 depends on the half-width. ID-10 reports the Na groups
  only.
- The half-width is not tuned per pair. A different one needs a new ADR.
