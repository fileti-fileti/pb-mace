# Journal

Append-only. Newest entry first, directly below the marker line.
Title: `## YYYY-MM-DD — <machine> — <short title>`.

```
## YYYY-MM-DD — <machine> — <short title>
- Goal: ...
- Done: ... (each item with its commit hash and job ID)
- Results: the conclusion and the few numbers that carry it, linked to the doc
- Decisions: ADRs added or changed (teach-back or owner approval recorded there)
- Problems: what failed, with job IDs and error lines (root cause)
- Next: concrete steps
```

<!-- NEW ENTRIES BELOW -->

## 2026-12-30 — sdumont — A4's 3×3 rep1 clean to 42.8 ps; A5a survived a node failure; ledger counts requeued jobs
- Goal: Now (SDumont): coverage screen and FeN6 opening of the 3×3 rep1. Added: the ledger
  fix.
- Done:
  - Start: in sync with `origin`; all registered results OK.
  - Rep1 of 11803193 screened up to 42.8 ps (snapshot of its 429 complete frames and the
    outputs in `runs/mlmd-a4-f32-slab100-3x3-screen-rep1/`; not registered).
  - `e46713c`: `cost_ledger.py` counts every allocation of a requeued job (`sacct -D`; rows
    keyed by job ID and start; `sum` adds all rows of a job). The two new tests fail on the
    old code; suite OK (311).
  - Ledger: 2 rows added (11803178's NODE_FAIL allocation, 91970 s; 11803194, 25536 s); 14
    ended jobs outside the project skipped.
- Results:
  - 3×3 rep1, against ID-13's bars: no frame below any of them. Minima up to 20 ps and up to
    42.8 ps: Na-Na 3.441 and 3.441 Å (bar 2.5), Fe-N 1.813 and 1.788 (1.628), Fe-C 1.689 and
    1.675 (1.531), C-N 1.107 and 1.107 (1.003), N-N 2.437 and 2.348 (2.144); Fe-Fe and C-C
    stay above the training minimum. ID-13 stays pending: it needs rep2.
  - FeN6 opening (36 sites): at most 2.206 Å, at 0.3 ps; at most 2.166 Å after 8 ps; no
    sample above 2.21 Å. A3's rep1 passed 2.48 Å by 11 ps. The run did not reach the Fe-N
    wall; this does not show that A4 has none (it has: `results/fe-n-scan-6models/`).
  - Flags (reported only): Fe-Na below the training minimum in 117 of 429 frames (run
    minimum 2.891 Å, training 3.021 Å); every other pair in at most 13 frames.
  - `water-bulk` 11803194: COMPLETED 14:18, 601 frames per replica; not read (ID-14).
  - A5b: epoch 156, head `Default` valid RMSE_F 110.25 meV/Å. A5a: epoch 80, 119.72.
- Decisions:
  - Owner: "ok, roda o coverage_screen e o FeN6 na rep1"; "ok, aplica o patch e commita".
  - Agent: no ADR for the ledger fix (it applies the rule that failed jobs count); the
    screens are registered with ID-13, `water-bulk` with ID-14.
- Problems:
  - A5a (11803178): NODE_FAIL 2026-12-30 15:28 on sdumont8052, after 25 h 33 min; cause
    unknown. Slurm requeued it; it resumed at 16:09 on sdumont8023 from the epoch 69
    checkpoint, with a new 4-day limit. The valid loss is continuous (head `Default`,
    0.01455 before and after) and the replay selection is seeded, so it is the same.
  - The 3×3 runs at 1.46 ps/h, slower than the last entry's estimate: rep2 passes 20 ps
    about 2026-12-31 22:00, not 06:00.
  - Rep1's readings at 12 and 20 ps were due the night before and were done today.
- Next:
  - A5b's Fe-N scan when it ends (about 2026-12-31 05:00): without a wall it is A5
    (ADR-0028 item 2), before A5a ends.
  - ID-13 about 2026-12-31 22:00.
  - neumann: read 4840 and 4841; ledger dry-run with an early `--since`.

## 2026-12-29 — sdumont — A5a and A5b training; dc1 §4b healthy; ID-12 yes; A4's 3×3 production released
- Goal: Now (SDumont): submit A5a and A5b, read §4b, apply ID-12's rule. Added by the owner:
  release the 3×3 and `water-bulk`; a summary of the results and of the conditions to go on
  with the interface MLMD.
- Done:
  - Start: fast-forward pull of `9a80f36` and `67f8ad4`; all registered results OK.
  - A5a 11803178 and A5b 11803179 (`runs/pb_mace_a5{a,b}`, prepared at `67f8ad4`,
    `sequana_gpu`, 4 days, `--max-chain` 2): RUNNING since 13:55. The configs were parsed
    with SDumont's MACE first; no smoke run (v3b's protocol, already run here).
  - `6b6d0a6`: `configs/rdf/mlmd_pb_mace_a4.json` (A3's with paths and labels changed).
  - `9753645`: ID-12 final; registered `results/mlmd-a4-{cubo-puro,cubo222,interface-1}/`,
    `results/mlmd-a4-compare/`, `results/mlmd-a4-f90/` (with its coverage screens).
  - A4's production run, prepared at `9753645`: 11803193 (3×3, 4 days), RUNNING since
    15:02 on sdumont8001; 11803194 (`water-bulk`, 1 day), PENDING (`AssocMaxJobsLimit`).
    Against A3's runs only the model, the seeds (7001, 7002) and the names differ.
  - Ledger: 3 rows added (11798277, 11798279, 11798280); 13 ended jobs outside the project
    skipped.
- Results:
  - dc1 §4b (11798277; a test): **healthy**. Both replicas reached 5 ps; smallest Na-Na
    2.849 Å, in the start frame (≥ 3.398 Å from frame 2 on); worst framework pair Fe-N
    1.7772 Å, 0.983 of A3's training minimum (`results/mlmd-a4-f90/screen-rep*/`).
  - **ID-12: yes** (`docs/claims.md`). Framework yes on the 3 systems, water inconclusive
    on cubo222 and interface-1: every pair verdict equals A3's. Interface-1 N-H n1 is
    outside its tolerance in the mean (|Δ| 0.0131, tolerance 0.0095); A3's was inside.
  - FeN6 opening (reported only; `logs/fen6_opening_2026-12-29.py`, not in git, not
    registered: mean Fe-N over the six N nearest in frame 0, sites with six N only):
    - A4 §4b: at most 2.235 and 2.228 Å; 17 of 3672 site-samples above 2.21 Å, none above
      2.25 Å. It touches the onset of the Fe-N wall and comes back.
    - A3 3×3 (11785271 rep1): at most 2.272 Å up to 9 ps, 2.484 Å in 9–10 ps, 2.631 Å in
      10–11 ps; Na-Na falls to 1.277 Å at 11.0 ps. The sites open before the Na collapse:
      this suggests, and does not show, that the wall takes part (one replica; Na-Na was
      already 2.7–2.9 Å from 8 ps on).
    - ID-12's runs: above 2.21 Å only on interface-1 (reps 2 and 5, 8 of 11020
      site-samples).
  - A5 logs: A5b "Subselecting 1000 from filtered 1066"; A5a "selecting 8934 random
    configurations"; lr 0.0002 and `ema_decay` 0.99 in both. The line "setting learning
    rate to 0.0001" is printed whatever `force_mh_ft_lr` says (`run_train.py:211`).
    Head `Default` valid RMSE_F: A5a 135.76 meV/Å (epoch 1, 21.3 min per epoch), A5b
    121.84 (epoch 4, 11.8 min per epoch).
  - SDumont's MACE (`shared/source/mace_source`): `UniversalLoss` does not read
    `config_weight` either, so `weight_pt_head` does not change the training here
    (ADR-0028, Context, left it unchecked). A1 would have trained as v3b.
- Decisions:
  - Owner: "ok, prepara e submete o A5a e o A5b"; "ok, segue com o §4b e depois o ID-12";
    "ok, aplica, registra, commita e submete os dois jobs" (ID-12's text, the five
    registrations, the release of the production run held by dc1 decision 9).
  - Agent's reading: the 3×3 run is A4's test until ID-13 (20 ps) and the stop test (60 ps)
    pass; no slab result is read from it before.
- Problems:
  - A5 was approved on 2026-12-24 and submitted on 2026-12-29; the three A4 jobs that ended
    on 2026-12-24 also waited until today.
  - `sequana_gpu` runs 4 jobs per user: `water-bulk` waits for one of the 3×3, A5a, A5b and
    the owner's other project to end.
- Next:
  - 3×3 (11803193): coverage screen and FeN6 opening when rep1 passes 12 ps (about 6 h
    after its start) and 20 ps (about 10 h). A breakup makes ID-13 no: propose to cancel the
    rest. ID-13 when rep2 passes 20 ps (about 39 h).
  - A5a and A5b: Fe-N scan when they end (ADR-0028 item 2), then A5's claims.
  - neumann: read 4840 and 4841.

## 2026-12-24 — neumann — ADR-0028 (A5: replay, two arms); DFT labels along the Fe-N scan (4840, 4841)
- Goal: neumann had no Now task. Owner: start with the A5 recipe (Now, SDumont: propose the
  ADR); then use the idle n12 for labels.
- Done:
  - Start: fast-forward pull of three SDumont commits to `401eefc`; 72 of 72 registered
    results OK.
  - MACE 0.3.15 source, the copy installed on neumann (ADR-0028, Context):
    - multihead mode forces `UniversalLoss`;
    - `weight_pt_head` reaches only the per-config `weight`, which that loss does not read;
    - `num_samples_pt` below 1066 takes a subset of the 1066 configurations of our six
      elements, with no padding.
  - `9a80f36`:
    - ADR-0028, which amends ADR-0020 item 2 for A5 only (the index and ADR-0020's status
      line link it);
    - `configs/mace/pb_mace_a5{a,b}.yaml`;
    - `src/fe_n_scan.py pick` with three tests (suite: 309 tests, OK);
    - `configs/fe_n_scan/a4_outliers_dft{267,411}_labels.json`.
  - Scan rebuilt on neumann from `data/consolidado-dc1/train.xyz`.
    `data/fe-n-scan-a4/scan.xyz` sha256 `909cb57b…8992`, equal to SDumont's
    (`results/fe-n-scan-6models/fe-n-scan-a4/run_info.json`).
  - Set `data/fe-n-scan-a4-dft/` (8 frames; `frames.xyz` `90ec2f09…13a6`, `manifest.tsv`
    `8bdbcff1…b191`).
  - Kind check (session script): in train frames 1020 and 2678, the 8 Fe3 of the legacy
    kinds are N-bound and the 8 Fe2 are C-bound.
  - Run dirs `runs/fe-n-dft-{267,411}-labels`, built at `9a80f36`:
    - 411: inputs identical to stage 2's (`runs/dc1-s2-b3-1-labels/f000`);
    - 267: inputs as stage 1's (`runs/dc1-s1-b1-1-labels/b1-01`) apart from the outer
      SCF cap (4, ADR-0026) and the frame count.
  - Submitted 2026-12-24 07:09 on n12, 112 ranks each (share_node); both RUNNING at the
    end of the session:
    - 4840 (`fe-n-dft-267`): block s1020, 4 frames from `chute.wfn`;
    - 4841 (`fe-n-dft-411`): 4 frames, one prep each.
  - Ledger: 0 rows added; 141 ended jobs outside the project skipped.
- Results: none yet (labels running). The 8 points have a mean Fe-N of 2.1432–2.3432 Å
  (site 1020, δ −0.10, −0.05, +0.05, +0.10) and 2.1285–2.3285 Å (site 2678).
  `results/fe-n-scan-6models/fe-n-scan-v2/scan_all.tsv` already holds the six models'
  Fmax and F_radial at these points.
- Decisions:
  - Owner:
    - "ok, começa pela proposta da receita do A5";
    - "ok, aprovo a receita; escreve o ADR e os configs";
    - after the `weight_pt_head` finding: "ok, troca para num_samples_pt 1000 e escreve
      o ADR";
    - "ok, aplica os dois diffs" (index, ADR-0020 status);
    - "ok, gera o scan Fe-N e prepara os 8 labels";
    - "ok, aplica, commita, gera e submete os dois jobs".
  - Owner, on timing: "vamos direto para os treinos?" A5a and A5b go without waiting for
    §4b. The submission is on SDumont (ask first there).
  - Agent's, small:
    - δ ±0.05 and ±0.10 Å at the two walled sites (δ = 0 is the training label);
    - the 267 block from `chute.wfn` (stage 1 practice), one prep per 411 frame
      (stage 2 practice);
    - two jobs of 112 ranks on n12.
  - Agent's correction: A5b's 1000 samples keep the replay of our six elements (1000 of
    1066) and drop the padding with other chemistry. The agent had first said that A5b
    covers less chemistry.
- Problems:
  - The approved recipe's A5b (`weight_pt_head` 0.1) would have trained as A5a: in
    neumann's MACE copy, `UniversalLoss` does not read the per-config weight. A1
    (ADR-0020) had the same flaw. Not checked in SDumont's build (0.3.15-46-g667eee4).
  - A dry run of `cp2k_label.py` from a scratch copy looked for the legacy inputs inside
    that copy (its repo root comes from the module path). It was rerun with the repo root;
    this was a dry run only.
- Next:
  - neumann, when 4840 and 4841 end:
    - gate, register the labels;
    - compare their forces at the 8 points with the six models in `scan_all.tsv` (a test,
      one journal line).
  - SDumont:
    - prep A5a and A5b (`prep_mace_train.py`, `sequana_gpu`, `--time 4-00:00:00`) and
      ask to submit;
    - check the replay-selection lines in both logs;
    - ID-12 (11798279, 11798280) and §4b (11798277).

## 2026-12-23 — sdumont — A4 trained; its force outliers are an Fe-N wall that fine-tuning without replay creates; 3×3 held
- Goal: Now (SDumont): A4's exports, then the 6 MLMD jobs and 3 evals. Changed during the
  session: A4's train RMSE_F (349.2 meV/Å against A3's 62.7) was surprising, so its cause
  was looked for before the 3×3 production.
- Done:
  - Start: clone in sync with origin at `16d727b`; all registered results OK.
  - A4 (11792460) COMPLETED 0:0, 2026-12-21T19:48:40, 95171 s; model from epoch 135.
    Registered `results/mace-a4-train/`.
  - LAMMPS exports, float64 and float32 (dc1 §4 commands, login node, 135 s each); model
    and export sha256 into ID-12 (`0855364`), before any A4 MLMD.
  - 11798263 (`pb-mace-a4-dc1-labels`): A4 on the 143 dc1 labels, in place of the planned
    15-frame `pb-mace-a4-dc1-valid`; 11798276 (`pb-mace-a4-train-errors`): A4 on its 2682
    train frames. Both registered (`eval.xyz` left out).
  - `371f4ab`: `src/fe_n_scan.py`, its test and `configs/fe_n_scan/a4_outliers.json`; scan
    in `data/fe-n-scan-a4/` (84 frames). Six models, `sequana_gpu_dev`: 11798299 (A3),
    11798300 (A4), 11798317 (MP-0b3), 11798326 (v3b_s2), 11798335 (A2), 11798342 (v2).
    Registered `results/fe-n-scan-6models/`.
  - Submitted 2026-12-23: 11798277 (`mlmd-a4-f90`, §4b), 11798278 (`mlmd-a4-cubo-puro`),
    11798279 (`mlmd-a4-cubo222`), 11798280 (`mlmd-a4-interface-1`). At 23:44: 11798278
    COMPLETED (27 min 16 s, not read), 11798279 and 11798280 RUNNING, 11798277 PENDING.
  - Ledger: 10 rows added; 4 ended jobs outside the project skipped.
- Results (tests, no claim; details in `docs/directed-cycle-1.md`, Results):
  - Four of A4's 2682 train frames carry the excess: 2678 (B3, the frame 139 of
    `labels.xyz`), 1020, 2533 and 790. Without them the train RMSE_F is 62.8 meV/Å. On the
    dc1 labels without frame 139: 82.9 against A3's 122.8 meV/Å.
  - The error sits on one N-bound Fe and its shell. When the six Fe-N bonds open (mean
    ≳ 2.21–2.25 Å), A2, A3, A4 and v2 give a false inward force that grows to ~1000 eV/Å
    (an **Fe-N wall**); DFT gives ≤ 2.5 eV/Å there. MP-0b3 and v3b_s2 (replay) have no
    wall. The wall follows the lack of replay, not the loss (A2 is Huber) nor the
    foundation (v2 is MP-0 small).
- Decisions:
  - Owner: "ok, faz os exports e submete o eval dos 143 frames"; "ok, commita os sha256 e
    submete, segura o 3×3" (dc1 decision 9: the 3×3 and `water-bulk` are held until §4b is
    read); "ok, commita, gera o scan e submete os dois jobs"; "ok, submete o scan do modelo
    de fundação"; "ok, submete os três scans"; the four registrations.
  - Agent's: the reading fixed before 11798263 ("error in one or two frames: submit the 6
    MLMD") was met, but the agent advised against following it: the frame's geometry and
    DFT forces are ordinary, and it did not explain the whole train error. A test's
    reading, no claim touched.
  - Not submitted: `pb-mace-a4-valid` (G1) and `na-model-check-a4` (G2); ID-12 only reports
    them.
- Problems:
  - The A4 scan, then the A2 and v2 scans, were refused with `AssocMaxSubmitJobLimit`. Cause
    (`sacctmgr show assoc`): `sequana_gpu_dev` takes 1 submitted job per user; the agent
    first blamed the account's total. They were submitted one at a time. `sequana_gpu`: 4
    running, 24 submitted; the owner's other projects count (11798277 waited on it).
  - A4 ended 2026-12-21 19:48 and its jobs were submitted on 2026-12-23: 2 days idle.
- Next:
  - ID-12 when 11798279 and 11798280 end; §4b when 11798277 ends.
  - The A5 recipe (replay or not, and its weight): an ADR, since ADR-0020 froze A1 and the
    replay track.

## 2026-12-21 — sdumont — ID-12 simplified; ID-13 into the production run, ID-14; A4 runs prepared
- Goal: Now (SDumont): A4 (11792460) log checks; the ID-12 decision before any A4 result
  is read; §4b plan; the float32 export command. Owner: a review of where the project
  stands and what moves it forward.
- Done:
  - Start: clone in sync with origin at `d1ec1d3`; 70 of 70 registered results OK.
  - A4 log (11792460, RUNNING since 2026-12-20 17:22 on sdumont8072): 2682 train and 335
    valid configs; refit E0s within 9 meV of A3's (Na −242.140 against −242.132 eV);
    MACE "rank deficient (rank 3/6)" warning, as in A3's log; no error. Epoch 127 of 150
    at 2026-12-21 15:48 (about 10.5 min per epoch); best checkpoint epoch 106 (patience
    40). No validation metric was read before `7a17bfe`.
  - MACE 0.3.15 source (`shared/source/mace_source`, `tools/train.py`): a checkpoint is
    saved only when the valid loss improves (EMA weights) and the final model is loaded
    from the last one, so `pb_mace_a4.model` is the best saved version.
  - `7a17bfe`: ID-12 simplified under ADR-0027 (verdict from A4's RDFs against AIMD,
    framework and water; G1, G2 and stability reported only; G1's conversion check
    dropped); §4b on A4's final model.
  - `1706731`: dc1 decision 8; ID-13 changed (in parallel with ID-12; read on t ≤ 20 ps of
    the production run; no float32 check before the run, ADR-0027 item 2); ID-14 added
    (slab water by ID-7's rule after the stop test; replaces ID-7); LAMMPS export commands
    in dc1 §4 (A3's float32 command rebuilt from `runs/pb_mace_a3/export-f32.log`);
    configs `configs/mlmd/pb_mace_a4_{rdf,slab_f32,slab_f32_f90}.json`, which differ from
    A3's only in model, model_source, seed_base (7000, 8000), the dropped 1×1 systems and
    the dropped restraint.
  - Project review (chat): 5 final claims (ID-4, 8, 9, 10, 11), all on the model; none
    yet on the slab water. neumann ledger 13183.3 core-hours in 44 jobs; SDumont 50 jobs,
    cost unit unknown.
  - Ledger: 0 rows added; 1 ended job outside the project skipped.
- Results:
  - A4 log (health check, no claim): valid loss 8.108 before training, 0.688 at epoch 0,
    0.290 at epoch 127, on the 335 valid frames (320 `consolidado` + 15 dc1). Not
    comparable with A3's G1 (320 `consolidado` frames only).
- Decisions:
  - Owner: "ok, aprovo a proposta do ID-12 e §4b no modelo final"; "aplica os difffs"
    (`7a17bfe`).
  - Owner: "submeta §4b, ID-12 e a produção 3×3 em paralelo. junte o ID-13 à produção de
    2×60 ps." (dc1 decision 8); "aplica os diffs 1 a 4 e commita com os configs"
    (`1706731`); "ok, segue quando o A4 terminar" (go for the 9 jobs, Now).
  - Agent's, small (in the approved diffs): ID-14 is inconclusive, not no, on a breakup;
    the production run is one job with the replicas in turn (ID-13 readable about 44 h
    after start, not 22 h; `src/slab_water.py` reads one run dir); ID-12 keeps ID-10's
    seeds (1001–1005); a third eval for the 15 dc1 valid frames (reported in ID-12).
  - Skipped check: the rebuilt float32 command was not run on A3 to compare with its
    export's sha256 (`86992c26…d8c8f`).
  - Owner, on a ceiling for the directed cycle and on which paper first: "defino depois"
    (Waiting on owner).
- Problems:
  - A4 waited 44 h in the queue (submitted 2026-12-18T20:52:29, started
    2026-12-20T17:22:29): each sequential step costs about 2 days of queue.
- Next:
  - When 11792460 ends: exports, sha256 into ID-12, commit; prep and submit the 6 MLMD
    jobs and 3 evals (status block, Now).
  - §4b reading; if not healthy, ask to cancel the production jobs.
  - ID-12 when its MLMD ends; ID-13 at 20 ps; stop test and ID-14 at 60 ps.

## 2026-12-18 — sdumont — test 2 (A3 on dc1-labels-v1); A4 submitted (11792460); ADR-0027
- Goal: Now (SDumont): arrival of `consolidado-dc1` and `dc1-labels-v1`; their sha256
  into `docs/directed-cycle-1.md` §3 and ID-12; test 2 (§2, report only); A4 config and
  training job.
- Done:
  - The session ended without `/end-session`: this entry, the status block and the push
    were done on 2026-12-19 (sdumont) from the commits, the run dirs and the session
    transcript. Work started on `0a67965`.
  - Arrival: `data/consolidado-dc1/` and `data/dc1-labels-v1/` (copied by the owner via
    the Mac). `prep_mace_eval.py` and `prep_mace_train.py` check every file of the
    checksum list they read; on 2026-12-19 all 8 files matched `results/*/SHA256SUMS`.
  - `623bca3`: train and valid sha256 into §3 and ID-12.
  - Test 2: job 11792445 (`runs/pb-mace-a3-dc1-labels`, commit `623bca3`,
    `sequana_gpu_dev`), COMPLETED 0:0 in 3 min 28 s; errors per `config_type` by
    `src/mace_errors.py`; `b2_curve.tsv` by a session script. Registered
    `results/pb-mace-a3-dc1-labels/` (`eval.xyz`, 7.4 MiB, left out), ledger 11792445, dc1
    doc Results, `configs/mace/pb_mace_a4.yaml` (A3's with only name, train_file and
    valid_file changed) (`1f2042c`).
  - A4: `prep_mace_train.py` → `runs/pb_mace_a4` (commit `1f2042c`; train and valid
    sha256 in `run_info.json` equal §3). Job 11792460 submitted 2026-12-18T20:52:29
    (`sequana_gpu`, 1 GPU, 12 CPUs, 1-12:00:00, up to 2 automatic resubmissions),
    PENDING (Priority). Agent's length estimate ~28 h (A3's 91919 s × 1.089, the ratio of
    train atoms).
  - `2724f63`: ADR-0027 (empirical first; supersedes ADR-0013 rule 1), the `CLAUDE.md`
    hard rule and task-loop step 2, §4b (A4 health test). Outside the repo: the section
    "Research protocol: empirical first" in the user-scope `~/.claude/CLAUDE.md` on
    SDumont.
- Results:
  - Test 2 (reported only; numbers in `docs/directed-cycle-1.md`, Results): A3's RMSE_F on
    the 143 dc1 frames is 787.763 meV/Å (78.420 on `consolidado` valid). One B3 frame (139
    of `labels.xyz`, `f90-rep1_f007_na2726-2727`) has 8508.0 meV/Å: A3 gives 73–137 eV/Å on
    the six N of Fe 2, DFT 1.2–2.5 eV/Å. That frame is in A4's train set. B2 curve,
    E(d) − E(3.0 Å): A3 above DFT at every distance except 2.4 Å, where the DFT curve is
    not monotonic.
- Decisions:
  - Owner: "aplica e commita" (sha256 into §3 and ID-12); "sim" (test 2 job); "sim pra
    tudo." (doc, registration, ledger, A4 config, commit); "submete." (A4 job).
  - A4 without a smoke (agent's, small): A3's protocol, which had its smoke
    (`results/mace-a3-smoke/`); a data error would show in the first minutes of the log.
  - §4b A4 health test: owner directive (verbatim in §4b), a test under ADR-0027 item 4.
  - ADR-0027: owner "ok, mete ficha pra tudo." (owner's explanation verbatim in the ADR).
  - Agent's proposal, not decided: ID-12 lighter, with G1, G2 and the 15 replicas reported
    only and the verdict from A4's RDFs against the AIMD RDFs (framework and water) on the
    three systems. It can change only before any A4 result is read (ADR-0027,
    Consequences).
- Problems:
  - Session not closed: 3 commits stayed unpushed and the status block kept the done
    tasks until 2026-12-19.
  - The B2 curve script was session-only (scratchpad): `b2_curve.tsv` is registered, its
    script is not.
  - A4's start estimate moved: 2026-12-20 06:34 (2026-12-18); 2026-12-20T18:14, then
    N/A (Slurm, 2026-12-19).
- Next:
  - When 11792460 runs: in its log, the config counts (2682 train, 335 valid), the refit
    E0s and the first epoch.
  - When A4's valid curve looks flat: §4b health test (job, ask first); before its export,
    write down the float32 export command.
  - Before any A4 result is read: the owner decides on the ID-12 proposal above.
  - After training: A4's model sha256 into ID-12, then ID-12 (jobs, ask first).
  - neumann: lab-template's ADR for empirical first (ADR-0027, Consequences).

## 2026-12-18 — neumann — label stage 2 done (75/96 pass the gate); dc1-labels-v1 and consolidado-dc1 for A4
- Goal: Now (neumann): label stage 2 (4687–4696) at its end: spin gate per run dir, count
  the preps at cap 6 and the labels at cap 4, ledger, register the 10 run dirs; report the
  gate rate and the cost to the owner (decision 4).
- Done:
  - `/start-session`: HEAD `e031c29`, in sync with origin, tree clean. 4687–4695
    COMPLETED 0:0; the n12 jobs ended by 2026-12-18T08:16:10, 4695 (n11) at 05:22:56.
    4696 (n11) COMPLETED 0:0 at 18:46:56, elapsed 13:23:59.
  - Spin gate 3.90 / 0.70 per block, the stage 1 command (`filtra_relabel.py`). Each run
    dir's `gate_3.90_0.70.txt` also lists, as a comment line, every block whose prep
    stopped at the outer cap (no `relabel.out`). Cap counts and times from `prep.out`,
    `relabel.out` and the `slurm-*.out` timestamps. Session scripts `gate_s2.sh` and
    `s2_tally.py` (scratchpad, not registered).
  - `SHA256SUMS` of every block's `relabel.out`, `rqz-1.ener`, `rqz-frc-1.xyz` and
    `rqz-pos-1.xyz` in each run dir. Registered `results/dc1-s2-{a-1..a-6,b3-1,b3-2,b3-3,
    b2}-labels/` (121, 110, 115, 115, 110, 115, 104, 94, 93, 89 files; `--check` OK) with
    pilot 2's patterns (`prep.inp`, `prep.out` included). Ledger 4687–4696 (`d219661`).
  - `src/dc1_dataset.py labels` with 13 tests (`c42a09d`): the gate-OK frames of label run
    dirs to extxyz in the `consolidado` format (the conversion of `consolida_dataset.py`,
    CODATA 2018). It refuses a changed set, pos/frc energies that differ from
    `relabel.out`, species or positions that differ from the set, OK frames that differ
    from `aceitos.txt`, and a frame OK twice.
  - `data/dc1-labels-v1/` from the 16 label run dirs (pilots 1–2, stage 1, stage 2) at
    `c42a09d`; registered `results/dc1-labels-v1/` (`225e914`). The CP2K positions equal
    the set frames' (largest difference 0). ASE reads the file. Net and RMS forces are in
    the range of the `consolidado` interface frames (|net F| median 1.66 there, 1.66 and
    1.63 eV/Å here for 267 and 411 atoms).
  - Pushed `d219661`, `c42a09d`, `225e914` (owner: "fechar b2, commitar e pushar").
  - `src/dc1_dataset.py assemble`, `configs/dc1/consolidado_dc1.json` and 11 tests
    (`25bebfd`); `data/consolidado-dc1/` at `25bebfd`; registered `results/consolidado-dc1/`
    (`4ed32b8`). The first 46243536 (train) and 6269490 (valid) bytes equal `consolidado`'s;
    ASE reads 2682 and 335 frames. A mutation of the draw fails 3 tests. Suite 303 OK on
    Python 3.10 and 3.6.8.
  - Ledger at the end: 0 rows added; 3 ended jobs outside the project skipped.
- Results:
  - Stage 2 gate (96 frames of 411 atoms): set A 61: 49 OK, 9 ESTADO, 3 prep cap; B3 26:
    20 OK, 4 ESTADO, 2 prep cap; B2 9: 6 OK (2.0–3.0 Å), 3 prep cap (3.2, 3.4, 3.6 Å).
    In all 75 OK, 13 ESTADO, 0 NAO_CONV, 8 preps at cap 6. Every ESTADO is Fe2max
    0.70–0.83 with Fe3min ≥ 3.98.
  - Caps (ADR-0026): no label reached outer 4; all 88 labels converged in outer
    iteration 1. The 88 converged preps took 2 (75) or 3 (13) outer iterations.
  - Time per frame (n12 112 ranks and n11 96 ranks together): prep median 1276 s, label
    median 104 s. The 8 capped preps took 14.12 h of prep wall time; the 88 converged
    ones 38.37 h.
  - Cost: stage 2 5900.68 core-hours (4687–4696), 78.7 per accepted frame; stage 1 was
    41.6 per accepted 267-atom frame.
  - SCF failures at the vertical Na-Na pair through the Fe plane: B2 3.2, 3.4 and 3.6 Å
    (prep cap), and stage 1's B1 window NaNa-3.30 (5 of 5 NAO_CONV). Cause unknown. Set A
    has 10 OK frames with Na-Na 3.26–3.52 Å, from MLMD.
  - B2 DFT energies (gate files): E(2.0 Å) − E(3.0 Å) = +0.137122 Ha (+3.73 eV). Set
    against A3 in the test 2 report.
  - `dc1-labels-v1`: 143 OK frames, 49125 atoms (A 84, B1 33, B3 20, B2 6); 21 ESTADO,
    14 NAO_CONV, 8 NO_LABEL, 3 NOT_DONE (pilot 2's 57, 103, 68, labelled in stage 2).
  - `consolidado-dc1`: train 2554 + 128 dc1 frames (43968 atoms), sha256 `3f16dbba…9693`;
    valid 320 + 15 dc1 frames (9 of set A from 4 groups, 6 of B2), `dd1cdcf4…f76c`. Set A
    valid groups: `thick-1x1-rep2_b06`, `train-1x1-rep2_b00`, `train-1x1-rep2_b02`,
    `train-1x1-rep2_b11`.
  - No claim changed (labelling and dataset building are dataset generation).
- Decisions:
  - Owner: "começa pelos 9" (gate, caps, ledger and registration of the 9 ended run dirs).
  - D2 not pursued (owner, verbatim): "Nao vamos perder tempo tentando aprimorar o
    DFT/SCF pois esse sistema é muito elusivo, dificil demais. Façamos apenas o
    necessário sobre esse ponto." D2 leaves Later.
  - Test 2 (A3's errors on the new labels, `docs/directed-cycle-1.md` §2, reported only):
    owner "é interessante, vamos fazer."
  - A4 on the current labels (owner, verbatim): "nao, vamos treinar o A4 assim, elá na
    frente se o A4 falhar, tentamos minerar mais frames para um A5." It answers the
    agent's proposal to choose between mining more first and A4 now by test 2 (A3's Na or
    Fe force RMSE on B1/B3 above 2× its valid value). Test 2 stays a report. Mining
    options discussed for an A5 (agent's): B1 windows on other pairs and starts (no driven
    Na-Na at 3.1–3.6 Å), B3 motifs in more hosts.
  - Set A valid draw (decision 5; owner "aprovo"): the 4 of 43 groups with the smallest
    sha256("dc1-valid:" + group), over every group of the set A manifest, gate not used.
    Agent's justification: decision 5's "before any label is seen" could no longer hold,
    since the stage 1 and 2 labels had been read; the draw uses only the group names;
    sha256 order is the same on Python 3.6 and 3.10 (as D3).
  - Agent (small): registration patterns as pilot 2; the gate file notes prep-capped
    blocks; `dc1-labels-v1` and `consolidado-dc1` stay in `data/` (files over 1 MiB) with
    their `SHA256SUMS` registered.
- Problems:
  - 8 stage 2 preps stopped at the outer cap 6 (`SCF run NOT converged` in `prep.out`):
    set A f046, f063, f087; B3 f014, f016; B2 f006, f007, f008. Cause unknown; not retried
    (owner).
  - `dc1_dataset.py` records the commit and needs a clean tree, so the files were written
    only after the owner's ok to commit.
  - n12 idle from 2026-12-18T08:16:10 on; no approved job for it.
  - Agent error, caught before any use: the mutation-test copy first failed on a missing
    module (only part of `src/` copied); no repo file was involved.
- Next:
  - Owner: copy `data/consolidado-dc1/` and `data/dc1-labels-v1/` neumann → Mac →
    SDumont, `sha256` checked at each step.
  - SDumont: sha256 on arrival; record the `consolidado-dc1` sha256 in
    `docs/directed-cycle-1.md` §3 and ID-12 (diff proposed 2026-12-18, owner's ok
    pending); test 2 (A3 float64 on `labels.xyz`, `prep_mace_eval.py` and
    `mace_errors.py`; job, ask first); `configs/mace/pb_mace_a4.yaml`; A4 training (job,
    ask first).

## 2026-12-17 — neumann — label stage 1 done (64/83 pass the gate); SCF runaway; ADR-0026; stage 2 submitted
- Goal: Now (neumann): label stage 1 (4673–4676) at its end: spin gate, time per frame,
  ledger, register; report the gate rate and the cost to the owner (decision 4).
- Done:
  - No `/start-session` (the session began with "vamos ver como estão os cálculos"); HEAD
    `70a503c`, tree clean. 4673–4676 all COMPLETED 0:0 on n12: elapsed 5:52:39, 3:11:55,
    8:39:53 and 6:00:14; the last ended 2026-12-17T14:56:48.
  - Spin gate 3.90 / 0.70 per block, same command as pilot 2. Each run dir got its
    `gate_3.90_0.70.txt` and `aceitos.txt`; a second pass gave the same table.
  - Time per frame from the `UsedTime` column of `rqz-1.ener`: OK median 397 s (set A)
    and 416 s (B1); NAO_CONV median 3976 s and 3935 s. CP2K frame time 23.68 h in all, of
    which 14.41 h in the 13 NAO_CONV frames.
  - `SHA256SUMS` of every block's `relabel.out`, `rqz-1.ener`, `rqz-frc-1.xyz` and
    `rqz-pos-1.xyz` in each run dir. Registered `results/dc1-s1-{a267-1,a267-2,b1-1,
    b1-2}-labels/`, one per job as for pilot 2 (32, 32, 31, 32 files, `--check` OK). Left
    out: `b1-03/relabel.out` (1234532 bytes, over the 1 MiB limit). It stays in `runs/`,
    and its sha256 is in the registered `SHA256SUMS` (`b2e6140`).
  - Ledger 4673–4676: 658.2800 + 358.2444 + 970.4489 + 672.4356 = 2659.41 core-hours
    (`b2e6140`).
  - SCF diagnosis of the 83 frames (session scripts `scf_trace.py` and `u_warn.py`, not
    registered); numbers in ADR-0026, Context.
  - `outer_max_scf` in `src/cp2k_label.py`: an optional `{label, prep}` config key that
    sets the MAX_SCF of the template's `&OUTER_SCF` section and is recorded in
    `run_info.json`. Two tests and five config refusals added; suite 279 OK. ADR-0026,
    `docs/label-protocol.md` and the ADR index updated; 10 stage 2 configs
    `configs/dc1/s2_*_labels.json` (`809aa10`).
  - Dry build of the 10 configs with the patched module (scratch copy) before any repo
    edit: 96 frames of 411 atoms, MULTIPLICITY 41; label outer MAX_SCF 4, prep 6, inner
    100 and 150 unchanged. Against the legacy label template, only the expected lines
    differ.
  - Stage 2 run dirs `runs/dc1-s2-{a-1..a-6,b3-1,b3-2,b3-3,b2}-labels` at `809aa10`
    (11, 10, 10, 10, 10, 10, 9, 9, 8, 9 frames; one frame per block, each with its own
    prep), `bash -n` OK. Submitted 4687–4696 (owner ok). 4687–4690 (n12) and 4695 (n11)
    started at 2026-12-17 22:09:13; 4691–4694 (n12) and 4696 (n11) wait in the queue. One
    minute later every running prep had 1–7 OT steps and no error line in
    `mpi_prep.log`; n11 and n12 were allocated 544/544 CPUs.
  - Ledger at the end: 0 rows added; 9 ended jobs outside the project skipped
    (dmim-proton 4677–4684, zn-proton 4686).
- Results:
  - Stage 1 gate: set A 38 frames, 31 OK, 3 ESTADO, 4 NAO_CONV; B1 45 frames, 33 OK,
    3 ESTADO, 9 NAO_CONV; in all 64 of 83 pass (77%). With the passing pilot frames (35,
    23, 17), set A has 34 of its 43 267-atom frames.
  - B1 by window: NaNa-3.30 5 of 5 NAO_CONV. NAO_CONV + ESTADO: FeNa-2.50 1 + 1,
    FeNa-2.70 2 + 0, FeNa-2.90 1 + 1, CNa-2.20 0 + 1. NaNa-2.40, NaNa-2.70, NaNa-3.00 and
    CNa-2.00 all OK. B1 has no frame of the NaNa-3.30 window.
  - Cost: 2659.41 core-hours, 41.6 per accepted frame. Decision 4 estimated stage 1 at
    about 55 h of n11 (96 ranks).
  - NAO_CONV mechanism (SCF runaway, glossary): every NAO_CONV frame reached the basin
    of the OK frames, then fell 17–42 Ha below it; no frame converged after its 4th outer
    pass. Cause unknown. The DFT+U negative-energy warning appears at every step of every
    frame, OK frames included.
  - No claim changed (labelling is dataset generation).
- Decisions:
  - Owner: "sim, registra o estagio 1. lança os jobs no ledger, e leia o historido dos
    frames. Faça o diagnostico primeiro depois definios os estagio 2."
  - ADR-0026 (label protocol): label OUTER_SCF MAX_SCF 10 → 4 (owner: "aprovo D1"); prep
    60 → 6 (owner: "ok pra tudo.").
  - D2 (retry the NAO_CONV frames with another SCF setting, first as a test on 2–3
    frames): not now (owner: "o D2 pode demorar"). It goes to Later.
  - Stage 2 layout (experiment choice; owner: "ok pra tudo."):
    - n12: 8 jobs of 112 ranks with `share_node`, 4 running at a time and the others
      queued;
    - n11: 2 jobs of 96 ranks, one after the other;
    - agent's justification: jobs of about 10 frames let the queued ones fill n12's
      slots as they free; n11 runs the pilots' layout.
  - Agent (small): one registration per job, named as its run dir.
- Problems:
  - 13 NAO_CONV frames in stage 1: SCF runaway, cause unknown (see Results).
  - The owner asked for 36 h of load while offline. Stage 2 is estimated at about 15–20 h
    from the pilots' mean (2768 s per frame, n = 2), and no other approved work exists.
    n09 stays idle (owner-reported CP2K kills after about 11–13 h).
  - Agent errors, caught before any use:
    - the first SCF trace parse read the wrong columns;
    - the first patch of `load_config` refused configs without `outer_max_scf`. The
      tests in the scratch copy failed (8 failures, 2 errors) before the patch reached
      the repo.
  - The owner's 4655 (`JobHeldUser`) and 4656–4657 (dependent on it) sit in the
    EPYC_9734 queue. Released, they compete with stage 2 for n12.
- Next:
  - At the end of 4687–4696:
    - spin gate 3.90 / 0.70 per run dir;
    - count the preps that hit cap 6 (`NOT converged` in `prep.out`, label skipped) and
      the labels that hit cap 4;
    - ledger, register the 10 run dirs;
    - report the gate rate and the cost to the owner.
  - D2 when the owner chooses.

## 2026-12-17 — neumann — pilot 2 ended in NODE_FAIL; decision 4; label stage 1 on n12
- Goal: Now (neumann): label pilot 2 (4672) at its end: ledger, spin gate, time per
  frame, register; then decision 4.
- Done:
  - `/start-session`: clone in sync with `origin` (`92d8a31`), tree clean, no pull. All
    registered results' checksums OK. 4672 ended NODE_FAIL at 2026-12-16T22:08:55 after
    6:21:51 on n11 (610.9600 core-hours).
  - neumann outage (owner, as admin; agent read-only checks): n01, n02, n04–n06, n08, n10
    and n11 "Not responding" since 2026-12-16T22:08:55, no ping, ARP `FAILED` for n10 and
    n11 on `enp7s0f1`. Owner: `rpower stat` all "on", `rpower reset` at 05:52; n10 pinged
    at 05:54:36; all 8 `idle` at 05:58 (`ReturnToService = 2`). n03 is down since
    2025-12-20 and was not reset. 4661 (owner, outside the project, n12) also ended
    NODE_FAIL at 22:08:55; n12 came back without a reset.
  - Ledger: 4672 (`f65b807`).
  - Spin gate 3.90 / 0.70 on pilot 2 (`results/dc1-pilot2-labels/gate_3.90_0.70.txt`,
    same command as pilot 1): f267 pool 3 ESTADO (Fe3min 4.00, Fe2max 0.75), 4 NAO_CONV
    (0.74, 3.31), 23 OK, 17 OK; f411 pool 72 ESTADO (3.98, 0.78). f411 frame 57 had not
    converged when the node failed (outer SCF iteration 7); 103 and 68 did not run.
  - Time per frame (OT step times summed per frame in `relabel.out`, session script
    `frame_times.py`): f267 1754, 6490 (NAO_CONV, 1100 steps), 505, 499 s (CP2K total
    9262.6 s); f411 prep 3613 s (run total), frame 72 99 s, frame 57 ≥ 9544 s (650 steps).
  - Registered `results/dc1-pilot2-labels/` as partial (24 files, `--check` OK; same
    globs as pilot 1 with `slurm-4672.out`) (`f65b807`).
  - Decision 4 in `docs/directed-cycle-1.md` and `docs/label-protocol.md` (`f65b807`).
  - Stage 1 configs on n11 (`078329f`), built into `runs/dc1-s1-{a267,b1}-labels`, not
    submitted. Node changed to n12 (`b1df6e2`): `share_node` in `src/cp2k_label.py`
    (no `--mem=0`, so jobs share a node) with a test; 4 configs
    `configs/dc1/s1_{a267_1,a267_2,b1_1,b1_2}_labels.json`; the 2 n11 configs removed.
  - Run dirs at `b1df6e2`: `runs/dc1-s1-{a267-1,a267-2,b1-1,b1-2}-labels` (19, 19, 23, 22
    frames; blocks of 6–8). Checks: `relabel.inp` differs from pilot 2's f267 only in
    `STEPS`/`LAST_SNAPSHOT`; `bash -n` OK; each Fe's kind against its C/N neighbours
    within 2.4 Å (session script `fe_kind_check.py`): 0 mismatches in the 83 frames.
  - Submitted 4673–4676 on n12 (owner ok), started 06:16:57; `relabel.out` shows 112 MPI
    processes in each; `CPUAlloc=448`. At 06:19:53 no frame had ended yet.
  - Ledger at the end: 0 rows added; 16 ended jobs outside the project skipped. Suite:
    277 OK.
- Results: `results/dc1-pilot2-labels/` (partial). Pilots 1 and 2 together: 4 OK,
  2 ESTADO, 1 NAO_CONV of 7 frames. No claim changed (labelling is dataset generation).
- Decisions:
  - Owner: "ok, lança o 4672 no ledger e roda o gate"; "ok, registra o dc1-pilot2-labels
    como parcial"; "ok, leva a decision 4 com os 7 frames" (no rerun of f411 57, 103, 68
    before decision 4).
  - Decision 4: owner "ok, aprovado, registra a decision 4"; then "ok, aplica as edições"
    (text and agent's justification in `docs/directed-cycle-1.md`, Decisions, item 4).
  - Node: owner "nao, vamos usar o n12; vamos usa-lo inteiro". Agent: 4 jobs of 112 ranks
    × 1 thread without `--mem=0`, the owner's n12 label layout (zn-proton `umbrella-v1`,
    "n12 four chains", 2026-12-10; 4602, 4605, 4608, 4610 started together). No
    benchmark compares it with 2 × 112 or 224 × 2 on n12. Owner: "ok, aplica o diff e gera
    os 4 run dirs"; "ok, submete os 4 jobs no n12".
- Problems:
  - 4672 NODE_FAIL: n11 froze with 7 other nodes at the same time (BMC "on", no ARP).
    Root cause unknown; the headnode log from 2026-12-16 21:55 to 22:10 was not read
    (needs root).
  - The agent first read "the second frame fails in both sizes" as a position effect.
    The input says otherwise: `EXTRAPOLATION USE_GUESS` with `SCF_GUESS RESTART` from a
    fixed file (`chute.wfn` for f267, `prep-RESTART.wfn` for f411), so every frame starts
    from the same guess. Why frames 4 and 57 fail is not known.
  - Pilot 1 times are CP2K run totals (one frame per run); pilot 2's are OT step sums
    per frame. Both kinds are in decision 4's record, labelled.
  - `runs/dc1-s1-a267-labels` and `runs/dc1-s1-b1-labels` (n11 builds, `078329f`) are
    unused; left in place (`rm -rf` is denied to the agent).
  - `ssh n10` (publickey) and `ssh n11` (host key verification) failed after the reset;
    not needed.
- Next: stage 1 (4673–4676): time per frame on n12 after the first frames; at the end,
  the gate per block, ledger, register; report the gate rate and cost; stage 2 after the
  owner's go.

## 2026-12-16 — neumann — set B frames checked on arrival; pilot 2 running
- Goal: Now (neumann): set B3, B2 and B1 frames, sha256 on arrival (ADR-0021); 4672 at
  its end.
- Done:
  - `/start-session`: clone behind `origin` by 12 (SDumont commits up to `c9c0a4c`), tree
    clean; `git pull --ff-only origin main`. All registered results' checksums OK, the new
    `dc1-b1-dev`, `dc1-b1-windows` and `dc1-set-b{1,2,3}` included. No ended project job
    outside the ledger.
  - Set B frames: copied by the owner from the Mac (`~/pb-mace-transfer`, `tar` over
    `ssh`, 2026-12-16 17:36) into `runs/dc1-set-b{3,2,1}/` (`frames.xyz`,
    `manifest.tsv`, `SHA256SUMS`). `sha256sum -c` against
    `results/dc1-set-b{3,2,1}/SHA256SUMS`: `frames.xyz` and `manifest.tsv` OK in all
    three sets; each copied `SHA256SUMS` is identical to the registered one. Frames in
    `frames.xyz`: B3 26, B2 9, B1 45.
  - 4672 at 17:42 (RUNNING on n11, 1:55:29): f267 frame 1 converged in 77 SCF steps
    (`rqz-frc-1.xyz` written 16:16:46). f267 frame 2 not converged (below). f411 not
    started.
  - Ledger: 0 rows added; 22 ended jobs outside the project skipped. Suite: 276 OK (36
    skipped), `/usr/bin/python3` 3.6.8.
- Results: none yet (4672 is running).
- Decisions: owner: "ok, registra no journal o sha256 dos sets B". The agent did not
  propose cancelling 4672: frames 3 and 4 start again from `chute.wfn`, and the cost of
  a frame that fails is data for decision 4.
- Problems:
  - 4672, f267 frame 2 (`f267/relabel.out`): outer SCF iterations 1–5 at E −3949.7988 to
    −3949.7992 Ha, RMS gradient 0.10E-05 to 0.20E-04 (EPS_SCF 1.0E-6); from iteration 6
    the energy jumps: −3981.6910, −3988.6893, −3969.4175 Ha (iterations 6–8). At 17:41
    it was in iteration 9 (OT SD/DIIS), E about −3944.2 Ha. With
    `IGNORE_CONVERGENCE_FAILURE T` the frame is written; the spin gate drops frames
    whose SCF did not converge (NAO_CONV, `docs/label-protocol.md`). Root cause unknown.
    "unphysical Mulliken charges" appears 900 times in this `relabel.out` (402 in pilot
    1's f267 output).
- Next: 4672 at its end (Now, neumann); then decision 4 with the 186 frames and the
  pilot's NAO_CONV count.

## 2026-12-16 — sdumont — B1 windows ended; set B1 built and registered
- Goal: continued after the end-of-session commit `570578d`: set B1 at the end of 11789710
  (Now, SDumont).
- Done:
  - 11789710: COMPLETED, 01:03:05 (16:07:22–17:10:27, sdumont8066); 9 of 9 windows
    `rc=0 DONE`, top-level `DONE`; about 7 min per window.
  - `ae3dd76`: ledger row of 11789710 (3785 s; SDumont unit unknown), committed alone so
    that `set-b1` ran on a clean tree.
  - Coverage screen of the 9 trajectories (`src/coverage_screen.py traj`, login node) →
    `runs/dc1-b1-windows/screen-<window>/`; 31 frames each.
  - `b7c340c`: `src/dc1_frames.py set-b1`, `tests/test_dc1_b1.py` (2 tests),
    `configs/dc1/set_b1.json`, the B1 rule in `docs/directed-cycle-1.md`. Written in a
    scratch copy; suite there 276 OK (`/usr/bin/python3` 3.6.8, 36 skipped; 3.10.20); 276
    OK in the repo before the commit.
  - `set-b1` at `b7c340c` → `runs/dc1-set-b1`. `frames.xyz` sha256
    `3e623c883bc67aabf14cb17860293df76d140580fbeb0071a9b9de1902a5e99a`, the same as the
    scratch dry run; `sha256sum -c` OK. The flagged pairs of the 45 frames match the
    screens' `flags.tsv` (0 differences).
  - `fbfdb0e`: `results/dc1-set-b1/` (`manifest.tsv`, `SHA256SUMS`, `info.json`, as B3
    and B2); `--check` OK.
  - `results/dc1-b1-windows/` (48 files: `job.sbatch`, `run_info.json`,
    `slurm-11789710.out`, `*/in.lmp`, `*/log.lammps`, `screen-*/*.tsv`; precedent
    `mlmd-a3-restraint-f90`); `--check` OK; in this end-of-session commit.
  - Glossary: Framework ratio.
  - Ledger at the end: 0 rows added; 27 ended jobs outside the project skipped.
  - Suite: 276 OK (36 skipped), `/usr/bin/python3` 3.6.8.
- Results:
  - B1 windows (`results/dc1-set-b1/info.json`): every window has 31 frames and no
    framework breakup. d is the restrained pair over the 5 kept frames.

    | Window | Pair | d kept (Å) | Smallest framework ratio |
    |---|---|---|---|
    | NaNa-2.40 | 264-266 | 2.4007–2.4215 | 1.0017 (C-N, frame 13) |
    | NaNa-2.70 | 264-266 | 2.7009–2.7137 | 0.9985 (C-N, frame 1) |
    | NaNa-3.00 | 264-266 | 2.9887–3.0029 | 1.0085 (C-N, frame 9) |
    | NaNa-3.30 | 264-266 | 3.3016–3.3032 | 1.0105 (C-C, frame 6) |
    | FeNa-2.50 | 7-262 | 2.5006–2.5337 | 1.0054 (C-N, frame 1) |
    | FeNa-2.70 | 7-262 | 2.7006–2.7168 | 1.0169 (C-N, frame 25) |
    | FeNa-2.90 | 7-262 | 2.8999–2.9152 | 0.9922 (Fe-N, frame 11) |
    | CNa-2.00 | 50-262 | 2.0052–2.0269 | 1.0096 (Fe-C, frame 16) |
    | CNa-2.20 | 50-262 | 2.2035–2.2247 | 1.0182 (C-N, frame 19) |

  - Set B1 (`results/dc1-set-b1/manifest.tsv`): 45 frames of 267 atoms, steps 1000–3000
    of each window; `dc1_B1_Na-Na` 20, Fe-Na 15, C-Na 10. Flagged pairs per frame: Na-Na
    17, C-Na + Fe-Na 17, Fe-Na 4, C-Na 4, Fe-Na + Na-Na 3.
  - Secondary contacts (`results/dc1-b1-windows/screen-*/summary.tsv`): pulling Na 262
    toward Fe 7 brings it close to Fe 7's C; C-Na reaches 2.1287 Å (FeNa-2.50) and 2.1279 Å
    (FeNa-2.70) against a training minimum of 2.3229. In the C-Na windows, Fe 7–Na 262
    reaches 2.7024 Å (CNa-2.00) against 3.0211.
  - Frames of iteration 1 for decision 4: A 106 (2 in pilot 1, 8 in pilot 2), B3 26, B2 9,
    B1 45; 186 in all.
- Decisions:
  - B1 frame selection (owner: "aprovo"): per window, steps 1000 to 3000 every 500,
    before its first framework breakup. Agent's justification: the doc's "first 0.5 ps
    discarded" read both ways (45 or 54 frames). The ramp's last frame (step 500) has the
    pair just at d0 and the cell not yet relaxed around it. One 267-atom label took 2628 s
    in pilot 1.
  - `set-b1` code, run and registration (owner: "aprovo, faz o set-b1 e mostra o diff";
    then "ok, aplica, commita, roda o set-b1 e registra"). `d0_tol_A` 0.1 Å is a check
    that refuses the run, not a filter; it was shown in the diff as not approved
    separately. The largest offset was 0.0337 Å (FeNa-2.50).
  - `dc1-b1-windows` registered (owner chose "Registrar", the agent's recommended globs).
- Problems:
  - No job problem. One test file alone: `python3 -I -m unittest discover -s tests -p
    test_dc1_b1.py`; `-m unittest tests.test_dc1_b1` fails (`tests/` is not a package).
- Next:
  - Transfer of the B3, B2 and B1 `frames.xyz` to neumann via the Mac; `sha256sum -c` on
    arrival (ADR-0021).
  - neumann: 4672 at its end → decision 4 with the 186 frames.
  - `consolidado-dc1` assembly tool once labels exist; then A4 on SDumont.

## 2026-12-16 — sdumont — sets B3 and B2 built and registered; B1 running
- Goal: continued after the end-of-session commit `bb67264`: the B3 transplant tool and
  the B2 frames (Now, SDumont) while 11789710 runs.
- Done:
  - `c6426d9`: `results/dc1-b1-dev/` (recorded in the previous entry).
  - B3 survey (session scratchpad, read-only):
    - site map: 3×3 id i sits on thick 1×1 site (i − 1) mod 411 + 1, all 3699 atoms,
      largest mismatch 5.02e-15 Å;
    - 25 sources and 40 motifs; 39 motifs have no water within 3.0 Å; 30 sit at Fe 2882;
    - hosts: 557 (rep1) and 559 (rep2) unflagged thick 1×1 frames.
  - `bce03d7`: `src/dc1_frames.py set-b3`, `tests/test_dc1_b3.py` (4 tests),
    `configs/dc1/set_b3.json`, D1–D3 in `docs/directed-cycle-1.md`. Written in a scratch
    copy of the tree; suite there 272 OK (`/usr/bin/python3` 3.6.8, 36 skipped; 3.10.20);
    272 OK in the repo before the commit.
  - `set-b3` at `bce03d7` → `runs/dc1-set-b3` (17 s, login node). `frames.xyz` sha256
    `26269a99cd7e8687d3e7f807fbf95cab9d369a8fb82c5e049cae45f7bb01c43b`, the same as the
    scratch dry run; `sha256sum -c` OK.
  - `f9a1bac`: `results/dc1-set-b3/` (`manifest.tsv`, `SHA256SUMS`, `info.json`;
    `frames.xyz` stays in `runs/`, as `dc1-set-a-v3`); `--check` OK.
  - B2 survey: the thick 1×1 sites of 2733/3551 are 267/263. In rep1 frame 200 (step
    20000; no flag, not a B3 host) the pair is 5.3817 Å apart, vector (0.28, 0.27,
    −5.37) Å, z 25.26 and 30.62 Å, across the Fe plane at 27.7 Å.
  - `fac0e06`: `src/dc1_frames.py set-b2`, `tests/test_dc1_b2.py` (2 tests),
    `configs/dc1/set_b2.json`, B2 in the dc1 doc. Suite 274 OK in the scratch copy (3.6.8,
    36 skipped; 3.10.20) and in the repo before the commit.
  - `set-b2` at `fac0e06` → `runs/dc1-set-b2`. `frames.xyz` sha256
    `140374e3fa9b951259478e77624ecbcc2dd3c5b144f5c99e6306390862659575`, the same as the
    dry run; `sha256sum -c` OK.
  - `315bcef`: `results/dc1-set-b2/` (3 files, as B3); `--check` OK.
  - 11789710: RUNNING; 6 of 9 windows DONE by 16:49:37 (NaNa-2.40, 2.70, 3.00, 3.30,
    FeNa-2.50, 2.70), about 7 min each.
  - Glossary: Host frame, Site map, Depth cap.
  - Ledger: 0 rows added; 52 ended jobs outside the project skipped.
  - Suite: 274 OK (36 skipped), `/usr/bin/python3` 3.6.8.
- Results:
  - Set B3 (`results/dc1-set-b3/info.json`):

    | Source | Frames | Flagged (Na kinds) | Kept | Motifs |
    |---|---|---|---|---|
    | 3x3-rep1 | 0–98 | 94 | 18 | 26 |
    | f90-rep1 | 1–8 | 8 | 3 | 8 |
    | f90-rep2 | 1–13 | 13 | 4 | 6 |

    - depth caps: Fe-Na 2.6813, C-Na 2.0239, N-Na 2.1178, Na-Na 2.6829 Å; 741 host
      candidates;
    - 26 frames built, all of 411 atoms (`dc1_B3_Na-Na` 11, Fe-Na 8, C-Na 6, N-Na 1);
      none holds a motif water;
    - 14 dropped. Depth: 13, all C-Na, at 1.5703–2.0168 Å. Waters: 1 (Na 2316: 4 host
      waters clash, the motif has 3).
  - Set B2 (`results/dc1-set-b2/info.json`): 9 frames, d = 2.0 to 3.6 Å, 411 atoms. The
    nearest other atom to the pair is N 84, at 1.7366 Å (d 2.0) to 2.1323 Å (d 3.6). That
    is below the N-Na training minimum (2.1719 Å) in all 9 frames, and below the thick
    1×1's deepest N-Na (2.091 Å) in 8.
  - Frames of iteration 1 for decision 4: set A 106 (2 in pilot 1, 8 in pilot 2), B3 26,
    B2 9; B1 45–54 after its selection (neumann journal estimate).
- Decisions:
  - B3 refinements D1–D3 (owner: "aprovo"). Agent's justification:
    - D1, host atom count and order kept: `src/cp2k_label.py` blocks need the same
      elements by index; otherwise every frame needs its own ATOMIC prep (1698 s for
      pilot 1's f411);
    - D2, depth cap: only the reference Fe contact is kept, and the host's framework is
      not the 3×3's;
    - D3, host order by sha256: Python's `random` keeps only `random()`'s sequence across
      versions (3.6 and 3.10 here). Distinct hosts, at t ≥ 20 ps (ID-7's discard).
  - B3 code, run and registration (owner: "ok, aplica, commita e roda o set-b3"; "sim,
    registra o dc1-set-b3"). The agent's question had listed `frames.xyz` too. It followed
    the `dc1-set-a-v3` registration instead, said so, and offered `--update`.
  - B3's drop rate under D2 (13 of 40; 4 of them within 0.013 Å of the cap): reported, no
    change proposed; recovering those frames would be a new decision.
  - B2 (owner: "aprovo, faz o set-b2 e mostra o diff"; then "ok, aplica, commita, roda o
    set-b2 e registra"). Agent's justification:
    - `set-b2` in `dc1_frames` in place of `na_pair_scan build`: that tool's grid must hold
      ID-11's D_REF (2.5 Å) and rule window (1.0–2.0 Å), and its output is not a dc1 set;
    - frame 200 of the thick 1×1 rep1, not a B3 host: B3 goes to train, B2 to valid;
    - pair 263/267: the collapse geometry (ID-11), in another cell and frame than B1's
      264/266.
- Problems:
  - The status block's plan, B2 "with `src/na_pair_scan.py build`", did not fit (grid
    check, output format); found before any code was written.
  - B2 is a rigid path through the Fe(CN) window. N 84 sits 1.74–2.13 Å from a moved Na,
    so the DFT curve mixes Na–N and Na–Na repulsion (ID-11's scan had C at 2.13–2.36 Å).
  - Scratch copy: the first copy (`src/`, `scripts/`, `tests/` only) failed 110 tests that
    read other tracked files (`.gitignore`); `git archive HEAD` fixed it. The profile's
    `cp` is `cp -i`, which did not overwrite without a prompt; `command cp -f` was used.
  - A scratchpad command with `rm -rf` was denied by the permission rules; a new output
    directory was used instead.
- Next:
  - 11789710 at its end: per-window status, ledger, coverage screen of the 9
    trajectories, B1 frame-selection rule (owner's ok), B1 frames as a dc1 set (tool with
    a test), register.
  - Transfer of the B3 and B2 `frames.xyz` (and later B1's) to neumann via the Mac;
    `sha256sum -c` on arrival (ADR-0021).
  - neumann: 4672 at its end → decision 4.

## 2026-12-16 — sdumont — set B1 config, dev check and job 11789710
- Goal: the Now task (SDumont): set B1 config, `dev` + `check`, `build`, the 9 windows.
- Done:
  - `/start-session`: tree clean, behind `origin` by 4 (neumann's `42b1540`, `51cc28e`,
    `45ce201`, `a8f27df`); `git pull --ff-only origin main`. All registered results'
    checksums OK; 0 ended project jobs outside the ledger.
  - Start frame read (session scratchpad): first `interface_longa` frame of
    `data/consolidado/train.xyz` (frame 1352). Fe planes at z −1.3, 3.8, 8.9, 14.0 Å
    (unwrapped); the 8 Na are all in cages: 260–262 in the lower surface cage layer,
    263–264 in the middle one, 265–267 in the upper surface one.
  - 3×3 facts used for the choice:
    - M1's surface Fe 2882 is FeC6 (`runs/mlmd-a3-f32-slab100-thick-3x3/start.data`);
    - the collapsing pair 2733/3551 starts at z 29.58 and 25.97 Å, on the two sides of
      the sub-surface Fe plane at 27.6 Å;
    - Na-Na flags of `results/coverage-screen-a3/slab100-thick-3x3-rep1/flags.tsv` in
      frames 0–98 (B3's source range): 2726-2727 in 50 frames (min 2.6829 Å), 2730-2732
      in 1 (3.4195 Å), 1499-2320 in 1 (3.5021 Å); none on the collapsing pair. The step
      3 sources (`results/mlmd-a3-restraint-f90/screen-rep{1,2}/flags.tsv`, rep1 frames
      1–8, rep2 frames 1–13) flag 2726-2727 only.
  - `1d3e742`: `configs/dc1/b1_windows.json`.
  - `dev` (`runs/dc1-b1-dev`, 38 s on the login node) and `check`: 9/9 PASS; max |dF|
    4.971e-11 eV/Å; E LAMMPS = E analytic in every window (NaNa-2.40: 678.04434341 eV);
    `f_wnd` at step 0 ≤ 2.132e-11 eV; dump steps 0, 100, 200, 300. Registered after the
    end-of-session commit (owner: "sim, registra o dc1-b1-dev"): `results/dc1-b1-dev/`,
    58 files (`check.tsv` written from `src/dc1_windows.py check` at registration, as
    `na-restraint-dev-*`); `--check` OK.
  - `build` at `1d3e742`: `runs/dc1-b1-windows` (`sequana_gpu`, 03:00:00, 6 CPUs,
    `--exclude sdumont8042`).
  - Job 11789710 submitted: RUNNING on sdumont8066 since 2026-12-16T16:07:22; NaNa-2.40
    started 16:07:23.
  - `docs/directed-cycle-1.md`, set B1: the config and the job.
  - Ledger: 0 rows added; 52 ended jobs outside the project skipped (all
    `alcl3-urea-mlmd-store`).
  - Suite: 268 OK (36 skipped), `/usr/bin/python3` 3.6.8.
- Results: none (11789710 running). Wall estimate: the train-1x1 production replicas of
  11785274 ran at 7.557 and 7.649 timesteps/s (their `log.lammps`), so 9 × 3000 steps
  take about 1 h.
- Decisions:
  - B1 config (owner: "aprovo"). Agent's justification:
    - start: the ID-7 train-1x1 start, already in the form `dc1_windows` reads;
    - Na-Na 264/266 (5.00 Å, vertical, through the Fe plane at 8.9 Å): the geometry of
      the collapsing pair and of ID-11, which only B1 can put in train (B2 goes to
      valid; B3's sources flag the lateral pair 2726/2727 only);
    - Fe-Na 7/262 (3.30 Å) and C-Na 50/262 (2.41 Å): the shortest of each kind in the
      frame; Fe 7 is FeC6 of the outer plane, as M1's Fe 2882; C 50 is bonded to Fe 7;
    - K 100 eV/Å²: A3's Na-Na force reaches 8.7 eV/Å in ID-11's rigid scan, an offset
      F/(2K) of 0.04 Å (0.17 Å at ADR-0023's 25, over half the 0.3 Å window step);
      thermal spread 0.012 Å at 350 K; spring period ≥ 12.7 fs (C-Na) at dt 1 fs;
    - ramp 500 + hold 2500 steps (decision 2's 3 ps, the ramp is the 0.5 ps
      discarded); `seed_base` 6000 (seeds used before: 1001–5002).
  - Build on `sequana_gpu`, 3 h (owner: "ok, roda o build e mostra o job.sbatch"): one
    job runs the 9 windows in turn, about 1 h, above `sequana_gpu_dev`'s 20 min; 3 h
    covers the check-speed estimate (2.2 h).
  - Submission (owner: "ok, submete o B1").
  - Agent's proposal, not decided: B1 frames are kept only before the window's first
    framework pair below 0.9 × its A3 training minimum (decision 6's breakup rule), read
    with `src/coverage_screen.py` before any transfer.
- Problems:
  - The status block's "nearest same-side partner" was ambiguous. The nearest Na-Na pair
    within one surface cage layer (260/261, 4.49 Å) has the lateral geometry that B3
    already holds, while the 3×3 collapse was a vertical pair. The owner approved the
    vertical pair.
  - The 50-step check speed (3.4 steps/s) is half the train-1x1 production speed, so
    wall estimates taken from checks are about 2× too high.
- Next:
  - 11789710 at its end: per-window status, ledger, coverage screen of the 9
    trajectories, frame-selection rule (owner's ok), register.
  - B3 transplant tool (plan shown to the owner first); B2 frames.
  - neumann: 4672 at its end → decision 4.

## 2026-12-16 — neumann — label pilot 2 built and submitted (4672)
- Goal: the Now task: label pilot 2 (`configs/dc1/pilot2_labels.json`), after the owner's
  ok.
- Done:
  - `/start-session`: clone in sync with `origin` (ahead 0, behind 0), tree clean; all
    registered results' checksums OK; no ended project job outside the ledger.
  - Built `runs/dc1-pilot2-labels` with
    `/usr/bin/python3 -I src/cp2k_label.py build configs/dc1/pilot2_labels.json runs/dc1-pilot2-labels`
    at `45ce201` (clean tree). Checks:
    - `job.sbatch` is 4660's, except the job name and the commit in its comment;
    - `relabel.inp` differs from pilot 1's only in `STEPS` and `LAST_SNAPSHOT` (1 → 4),
      in both blocks; `prep.inp` is identical;
    - `indices.txt`: f267 3, 4, 23, 17; f411 72, 57, 103, 68; 4 frames in each
      `pool_lote.xyz`;
    - guess per frame: `EXTRAPOLATION USE_GUESS` with `SCF_GUESS RESTART`. f267 starts
      every frame from `chute.wfn`; f411 starts every frame from `prep-RESTART.wfn`. The
      label's PROJECT is `rqz`, so it does not overwrite the prep file.
  - Job 4672 submitted from `runs/dc1-pilot2-labels`. RUNNING on n11; f267
    `relabel.inp` started 2026-12-16 15:47:07 (`slurm-4672.out`).
  - The first f267 SCF steps print "unphysical Mulliken charges". Pilot 1's f267 output
    has this warning 402 times, and that run ended with the gate OK.
  - Frame count, for decision 4:
    - set A: 106 frames (43 of 267 atoms, 63 of 411). Pilot 1 labelled 2 of them and
      pilot 2 labels 8, which leaves 96;
    - set B is not generated yet. B1 has 9 windows of 5–6 frames each (45–54; the exact
      number comes from its config, not written yet); B2 has 9 points; B3 is unknown.
  - Nothing has to be sent to SDumont for set B: the A3 model, the 1×1 and 3×3 MLMD
    runs and set A's sources are there (set A and the coverage screen were built there,
    `PROVENANCE.json`).
  - Ledger: 0 rows added; 22 jobs outside the project skipped. Suite: 268 OK (36
    skipped), `/usr/bin/python3` 3.6.8.
- Results: none (4672 is running).
- Decisions:
  - Owner: "ok, monta o piloto 2 e mostra o job.sbatch", then "ok, submete o piloto 2 no
    n11". Agent's justification: pilot 1 measured one frame per size. Its f267 label
    (2628 s) is above the legacy range, and its f411 label (127 s) restarted from a prep
    of the same frame, the best case. Pilot 2 measures the cost per frame with the
    production guess (one prep for several frames) on the deepest Fe-Na frames, the
    hardest case for the SCF and the gate.
  - Agent's proposal, not decided: pilot labels that pass the gate go into
    `consolidado-dc1` as set A labels (same protocol).
- Problems: none.
- Next:
  - At the end of 4672: ledger; spin gate 3.90/0.70 (as
    `results/dc1-pilot-labels/gate_3.90_0.70.txt`); time per frame per size; register
    `results/dc1-pilot2-labels/`; then decision 4.
  - SDumont, while 4672 runs: set B1 config (Now, SDumont).

## 2026-12-16 — neumann — label pilot 4660 read; set A on neumann; pilot 2 config; sync
- Goal: pick up the label pilot (4660) and the set A frames the owner brought to neumann
  ("os frames a serem rotulados estao em ... data/dc1-set-a-v3").
- Done:
  - An earlier neumann session today (commits at 09:33) left no journal entry and did
    not push (cause unknown; SDumont had the same today, journal entry below). Its
    commits, rebased in this session:
    - `42b1540` (was `85f65a9`): registered `results/dc1-pilot-labels/` (24 files:
      inputs, CP2K outputs, `gate_3.90_0.70.txt`, `job.sbatch`, `run_info.json`,
      `slurm-4660.out`; `--check` OK) and the ledger row of 4660;
    - `51cc28e` (was `a078266`): `configs/dc1/pilot2_labels.json` (pilot 2, not built,
      not submitted).
  - The gate file records its command:
    `PORTAO_F3MIN=3.90 PORTAO_F2MAX=0.70 /usr/bin/python3 -I results/legacy-label-protocol-qz/filtra_relabel.py runs/dc1-pilot-labels/<block>`
    (2026-12-16T12:28:51Z).
  - Set A on neumann: `data/dc1-set-a-v3/` (owner, 15:32). `sha256sum -c` OK for
    `frames.xyz` and `manifest.tsv` against `results/dc1-set-a-v3/SHA256SUMS` and the
    local SHA256SUMS.
  - Pilot 2 indices checked against the set A manifest. Per size, they are the next four
    deepest Fe-Na frames after pilot 1's:
    - 267 atoms: 3, 4, 23, 17 (Fe-Na 2.9219–2.9387 Å);
    - 411 atoms: 72, 57, 103, 68 (2.8702–2.8940 Å).
  - Sync: the clone had diverged (ahead 2, behind 3: SDumont's `fcd089f`, `bd1dd6c`,
    `9687802`). Fixed with `git pull --rebase origin main` at `/end-session`, clean.
  - Ledger: 0 rows added; 22 jobs outside the project skipped. Suite: 268 OK (36
    skipped), `/usr/bin/python3` 3.6.8. All registered results' checksums OK.
  - No job submitted.
- Results:
  - 4660 COMPLETED 0:0, 2026-12-15 17:04:26–18:18:54: 4468 s, 96 CPUs on n11,
    119.1467 core-hours (ledger).
  - CP2K wall times (registered outputs, 96 ranks):

    | Step | Time (s) | Outer SCF iterations | Guess |
    |---|---|---|---|
    | f267 label | 2628.013 | 4 | `chute.wfn` |
    | f411 prep (400/60 Ry) | 1698.112 | 2 | ATOMIC |
    | f411 label | 126.549 | 1 | the prep's wavefunction |

  - Spin gate 3.90 / 0.70 (`gate_3.90_0.70.txt`): both frames OK.
    - f267: E −3949.785709 Ha, Fe3 min 4.01, Fe2 max 0.65.
    - f411: E −4777.296790 Ha, Fe3 min 3.99, Fe2 max 0.68.
  - The f267 label (2628 s) is above the legacy per-frame range on 96 ranks (422–2551 s,
    journal 2026-12-15).
- Decisions:
  - Owner: none this session. The agent proposed, in this order:
    - the rebase;
    - building `runs/dc1-pilot2-labels` from `configs/dc1/pilot2_labels.json`, showing
      `job.sbatch` and submitting it on n11.
    The owner answered with `/end-session`. The rebase was done as part of it, so the
    push could go through. Pilot 2 is not approved yet.
  - Whether the owner approved pilot 2's config in the earlier session: unknown (no
    journal entry).
- Problems:
  - The earlier neumann session today ended with two unpushed commits and no journal
    entry. A late `/end-session` found the clone diverged from `origin`.
- Next:
  - Pilot 2 (owner's ok first): build, show `job.sbatch`, submit on n11. At its end:
    ledger, spin gate, time per frame for both sizes, register. Then decision 4.
  - With decision 4: set A blocks in parallel on n09 (blocks under the owner-reported
    11–13 h CP2K kill), n10 and n11.

## 2026-12-16 — sdumont — B1 window tool reviewed and committed; ADR-0025 (directed cycle stop test)
- Goal: pick up the B1 tool left uncommitted by an earlier session today, review it, and
  answer the owner's question of what is still missing to fix the MLFF for the final
  simulations.
- Done:
  - Recap (`session_facts.py --fetch`): in sync with origin at `7081b82`; queue empty.
    `src/dc1_windows.py` and `tests/test_dc1_windows.py` were untracked, written 08:54–08:55
    by an earlier session today that left no journal entry (cause unknown).
  - Review of `src/dc1_windows.py` against `scripts/prep_mlmd.py`, `src/na_restraint.py`,
    `src/na_pair_scan.py` and `src/compare_lammps_eval.py`; no correctness bug found:
    - `fix restrain bond i j K K r0start r0stop`: E = K(r − r0)², minimum image, r0
      ramped linearly within the run (LAMMPS `10 Sep 2025`, as in our logs);
    - `start.data` ids follow the frame order (`prep_mlmd.lammps_data`), `r_start` comes
      from the same wrapped positions, masses are in the data file (`kinds.inc` is read
      only by `src/rdf.py`);
    - input and job templates match `prep_mlmd`'s; the analytic check's sign and minimum
      image are tested across the boundary.
  - Fixes (owner: "sim, aplica o diff e roda a suíte"): unused `import os` removed;
    `load_config` checks the types of `model`, `masses` and `lammps_ld_library_path`; the
    refusal tests check each refusal's message (`assertRaisesRegex`), plus the new case.
  - Suite: 268 OK (36 skipped) on `/usr/bin/python3` 3.6.8; 268 OK on 3.10.20
    (`mace_env`).
  - `fcd089f`: `src/dc1_windows.py` and `tests/test_dc1_windows.py`.
  - `bd1dd6c`: ADR-0025; ADR-0022's status line, `docs/decisions/README.md`,
    `docs/glossary.md` (Directed cycle).
  - Ledger: 0 rows added; the 49 skipped ended jobs are all in
    `alcl3-urea-mlmd-store/runs` (another project).
  - Glossary: Driven window, Stop test.
- Results: no job, no new number. What is still missing for the final model
  (agent's summary for the owner): the A4 path of `docs/directed-cycle-1.md`, i.e. decision
  4 from 4660's cost; sets B1, B2 and B3; transfer and labels; `consolidado-dc1`; the
  float32 export command; A4 training; ID-12; ID-13. Then the stop test (ADR-0025).
- Decisions:
  - ADR-0025 (owner, 2026-12-16: "ok, aprovado; escreve a ADR do critério de parada"):
    the directed cycle stops when the production model passes ID-13's rule at the
    production length (2 × 60 ps now), or when the owner stops it; it supersedes
    ADR-0022 item 2.
  - Proposal (a), approved in the same answer: the slab-water claim that replaces ID-7
    carries that pass rule in its own rule, so a run that breaks is not read as a water
    result (ADR-0025, item 4).
  - B1 before B3: the agent proposed finishing the B1 tool first (the status block listed
    B3 first), since it was nearly done; the owner went ahead with B1 ("sim, revisa os
    arquivos do B1").
- Problems:
  - Two holes in the plan, found while answering the owner, both handled by ADR-0025:
    - ADR-0022's stop rule ("no flagged frame") cannot be reached, since stable runs
      are flagged on thermal noise; its production length had no number;
    - ID-13 tests 20 ps, the production slab runs 60 ps, and A3's one collapse (11 ps)
      does not tell the rate.
  - `python3 -I -m unittest tests/test_dc1_windows.py` fails to import the module; use
    `unittest discover -s tests -p 'test_dc1_windows.py'` (as for the other test files).
- Next:
  - Set B1 config (agent proposes the `slab100-train-1x1` start frame, the pairs with the
    nearest same-side partner, K, `dump_every` 100), commit, `dev` + `check` on the login
    node, `build`; the 9 windows (job, ask first, about 2.2 h of one V100).
  - Set B3 tool; set B2 frames; `consolidado-dc1` assembly tool; A3 float32 export
    command.
  - neumann: 4660 at its end → ledger, spin gate, cost per single point → decision 4.

## 2026-12-15 — neumann — label protocol doc; legacy qz inputs registered; cp2k_label; label pilot 4660
- Goal: `/start-session` recap (the first neumann session after ADR-0021). Find the
  legacy CP2K inputs of `consolidado`, write the label-protocol doc, and build and submit
  the label pilot.
- Done:
  - `/start-session`: fast-forward `5281139..ef7176a` (25 commits); registered results'
    checksums OK; purge none.
  - ADR-0021 new-clone checklist, already satisfied:
    - `core.hooksPath` is `.githooks`;
    - the `data`/`runs`/`logs` symlinks exist (2026-11-17);
    - `machine_config.py detect` gives neumann;
    - suite 253 OK (36 skipped) on `/usr/bin/python3` 3.6.8.
  - Pilot frames from SDumont via the Mac (ADR-0021, item 3):
    - first in `data/dc1-pilot/dc1-pilot/` (an `scp -r` into an existing dir);
      `sha256sum -c` OK for `frames.xyz` and `manifest.tsv` against
      `results/dc1-pilot/SHA256SUMS`;
    - the owner then moved them to `data/dc1-pilot/` (16:52); OK against the local and
      the registered SHA256SUMS.
  - Legacy CP2K inputs found in neumann `~/prussian-blue/cubo/dataset/`. That tree is not
    a git repo, which answers ADR-0021's TODO.
    - Every `origem` in `consolidado/frames.tsv` is the `relabel.out` of a CP2K REFTRAJ
      run, except `agua_300K_legado` (`agua-pura/REFTRAJ.out`).
  - `39315bb`:
    - `docs/label-protocol.md`;
    - registered `results/legacy-label-protocol-qz/` (20 files; `--check` OK): label and
      prep inputs, `COORD.inc`, `partida.xyz`, `BASIS_MOLOPT`, `POTENTIAL`, the ATOMIC
      test, `filtra_relabel.py`, `consolida_dataset.py` (md5 as in `MANIFEST.txt`), the
      run scripts and `MANIFEST.txt`;
    - `docs/directed-cycle-1.md`: the blocker line now points to the doc.
  - `7ed9874`: `src/cp2k_label.py build` (qz label inputs from a dc1 frame set and the
    registered legacy templates), `tests/test_cp2k_label.py` (11 tests),
    `configs/dc1/pilot_labels.json`.
  - Config fixes: `4c81b5b` (`set_dir`); `4c1317b` (`dftd3.dat` and `chute.wfn` read in
    place from the legacy base, read-only, sha256 checked by the build).
  - Checks before the job:
    - Fe kinds by index, against coordination, in both pilot frames (session script):
      16 of 16 Fe match (Fe3: 5–6 N and no C within 2.4 Å; Fe2: 6 C and no N);
    - the built inputs are identical to a dry run. Against the legacy W4a `j01` input,
      only the D3 path, the cell format and STEPS/LAST_SNAPSHOT 1 change;
    - `cp2k.psmp --check`: SUCCESS on the three inputs; `bash -n` OK on `job.sbatch`.
  - 4660 (`dc1-pilot-labels`, `batch`, n11, 96 ranks × 1 thread, 24 h limit, commit
    `4c1317b`):
    - RUNNING since 17:04:28;
    - f267 SCF from the `chute.wfn` restart: 14 OT DIIS steps at about 5.7 s each at the
      first look.
  - `docs/label-protocol.md`: one generalization corrected at the end of the session
    (Problems).
  - Glossary: spin gate, label pilot.
  - Ledger: 0 rows added; 162 jobs outside the project skipped. Suite: 264 OK (36
    skipped), `/usr/bin/python3` 3.6.8.
- Results:
  - Protocol (`docs/label-protocol.md`):
    - physics: UKS PBE-D3(BJ); U 6 eV (Mulliken) on Fe3 only; 700/70 Ry;
      DZVP-MOLOPT-SR-GTH; GTH-PBE (Fe q16); EPS_DEFAULT 1e-12, EPS_SCF 1e-6;
    - interface: MULTIPLICITY 41, CHARGE 0;
    - spin gate 3.90 / 0.70 on interface paths, 4.40 / 0.50 elsewhere;
    - layout: one whole node, one rank per CPU, one thread.
  - Interface label inputs (session count): 74 of 78 are seeded (RESTART from
    `chute.wfn`, `USE_GUESS`). The other four are N3 `j01`, W4a `j12`, longa `b01` and
    rotulagem `b01`.
  - ATOMIC test of the interface (`teste_atomic`, 400/60 Ry, 96 ranks, 2301 s, 130 SCF
    steps):
    - the same Fe spin state as `chute.wfn` (16 Fe within 0.01);
    - E 35.3 meV (1.297 mHa) higher; cause not known.
  - `BASIS_MOLOPT`, `POTENTIAL` and `dftd3.dat` have the same sha256 in six legacy label
    dirs; `vacancia-14wat/relabel_qz/c01` has no local copy.
  - Legacy cost, for planning only (session read of the `relabel.out` timing lines, not
    registered): the 23 interface blocks on 96 ranks (22 of 13 frames, 1 of 4) took
    422–2551 s per frame. In the chat the agent first gave 420–1330 s, read from a
    listing cut at 40 lines.
- Decisions (owner):
  - "ok, procura os inputs CP2K legados."
  - The 411-atom choices (an ATOMIC prep at 400/60 Ry, then the 700/70 Ry label from its
    wavefunction; gate 3.90 / 0.70; kinds by index plus the water), the doc and the
    legacy registration: "ok, aprovado, escreve o doc e registra o legado".
  - "ok, aplica o diff, commita e monta os inputs do piloto".
  - `set_dir`: "ok, aplica o diff". Legacy files read in place: "ok, aplica o diff para
    ler do legado e roda o build".
  - "ok, submete o dc1-pilot-labels no n11".
- Problems:
  - The large files did not reach `data/`:
    - the agent's copy of `chute.wfn` and `dftd3.dat` from the legacy base into `data/`
      was denied by the auto-mode check;
    - the owner's copies did not reach this host: `~/pb-mace-store/data/` was last
      modified at 16:14:34, and no `legacy-label-protocol-qz` dir exists;
    - resolved by reading both files in place (`4c1317b`).
  - The agent's first draft of `docs/label-protocol.md` had invented tails in the
    `BASIS_MOLOPT` and `POTENTIAL` sha256 abbreviations: only 12-character prefixes were
    known. Corrected from `PROVENANCE.json` before `39315bb`.
  - The same doc said "the longa blocks differ in one line only, USE_PREV_WF", a
    generalization from `b01`. Corrected at the end of the session with the count above.
  - Headnode: `module purge` plus `module load cp2k/2024.1-gcc-12.2.0-iy4ur5k` left no
    module loaded and no `cp2k.psmp` on PATH. The syntax check used the binary path from
    `module show`. On n11 the job's `module purge; module load` works (4660 runs).
  - `ls` adds `-F` markers (`@`), which broke a scripted `ls -d` path list; use
    `readlink -f`.
- Next:
  - When 4660 ends:
    - ledger;
    - the spin gate 3.90 / 0.70 with the registered `filtra_relabel.py`
      (`PORTAO_F3MIN`/`PORTAO_F2MAX`);
    - the time of each step (f267 label, f411 prep, f411 label) from the CP2K outputs
      and `sacct`; the Mulliken spins of the 16 Fe;
    - register; then decision 4 (label budget) from the measured cost.
  - SDumont: B3, B2, B1 (status block).

## 2026-12-15 — sdumont — ADR-0023 step 3 FAIL; directed cycle 1 designed (B3, ID-12, ID-13); set A selected; label pilot
- Goal: `/start-session` recap; read ADR-0023 step 3 (11787496); take the directed-cycle
  decisions; prepare frames for labelling on neumann.
- Done:
  - `/start-session`: in sync with `origin` at `581bf20`; registered results' checksums
    OK; purge rule unknown. 11787496 COMPLETED 0:0 (end 12:27:02), not yet in the ledger.
  - Ledger: 11787496 (`e6b46fe`). At this end: 0 rows added, 0 jobs outside the project
    skipped; cost unknown (no unit).
  - ADR-0023 step 3 read: `src/coverage_screen.py traj` on rep1 and rep2 against
    `runs/coverage-screen-a3/train.tsv` (about 20 s each, login node), into
    `runs/mlmd-a3-restraint-f90/screen-rep{1,2}/`; `f_rNa` from the logs. Registered
    `results/mlmd-a3-restraint-f90/` (12 files: inputs, logs, screens; `e6b46fe`).
  - `docs/directed-cycle-1.md`: decisions 1–3, 5, 6 (`e6b46fe`); set B3 and the 0.9
    breakup margin (`2a23d74`); wall-time TODO resolved (`b099838`); set A rule as run
    (`9f12d3a`).
  - `docs/claims.md`: ID-12 and ID-13 pending, fixed before A4 is trained (`b099838`).
  - `src/dc1_frames.py`: `set-a` (`07efae2`), deepest first (`33ba029`), anchors
    (`2372e52`), `pick` (`fe20ff9`); `configs/dc1/set_a.json`; `tests/test_dc1_frames.py`
    (3 tests). Suite: 253 tests OK (36 skipped), `/usr/bin/python3` 3.6.8; the new tests
    also pass on the env's 3.10.
  - Set A: `runs/dc1-set-a/` (time order), `runs/dc1-set-a-v2/` (deepest first),
    `runs/dc1-set-a-v3/` (anchors, then deepest first; registered
    `results/dc1-set-a-v3/`, `9f12d3a`). v1 and v2 kept as a record, not used.
  - Label pilot: `runs/dc1-pilot/` (`pick` of set A indices 35 and 88); registered
    `results/dc1-pilot/` (`0a6b8c2`). `frames.xyz` stays out of git (ADR-0021).
  - No job submitted.
- Results:
  - **ADR-0023 step 3 (11787496): FAIL in both replicas** under its fixed rule.
    - Na-Na ≥ 2.5 Å in every frame: minimum 2.5116 Å (rep1, frame 30), 2.8490 Å (rep2,
      frame 0).
    - Framework flagged from frame 7 (rep1, C-C 2.1037 Å) and frame 6 (rep2, Fe-Fe
      4.4960 Å). Deepest: rep1 Fe-Fe 2.0030, C-C 1.1002, C-N 0.9714, N-N 0.9449 Å; rep2
      Fe-Fe 3.5197, C-C 1.2873, Fe-C 1.6396 Å.
    - Below 0.9 × the training minimum from frame 9 (rep1, C-C 1.4930 Å) and frame 14
      (rep2, Fe-Fe 4.0493 Å): the verdict also holds under ID-13's margin.
    - First framework pair Fe 3345–3351 (sub-surface Fe plane, z 27.6 Å), the pair the
      unrestrained 11785271 rep1 flagged first (its frame 98), near Na 3555 and 2320.
    - `f_rNa` > 0 in 19 of 51 thermo lines (rep1, max 16.4078 eV at step 3000) and 22 of
      51 (rep2, max 0.5700 eV at step 0). rep1 PE rose from −1170097.7 to −1169789 eV
      between steps 3100 and 3200.
    - Before the first framework flag: Fe-Na 2.699–2.831, C-Na 2.160–2.301, Na-Na
      2.849–3.158 Å, N-Na ≥ 2.207 Å (inside the coverage).
    - Wall: rep1 2:33:33, rep2 2:29:25.
  - Framework noise against breakup: the deepest framework pair of a run over its A3
    training minimum is 0.9845, 0.9983, 0.9984, 0.9912 in the four stable 1×1 replicas
    and 0.9993 in the 3×3 rep1 frames 0–97; 0.2088, 0.3967, 0.5892 in the breakups (3×3
    rep1, step 3 rep1, rep2).
  - Set A (v3): 106 frames (43 of 267 atoms, 63 of 411), 43 split groups, 24 anchors, no
    two frames of a replica closer than 0.5 ps; `frames.xyz` sha256 `cf1909d8…a2cda`.
    config_types: Fe-Na 61, N-Na 16, Na-Na 14, Fe-O 6, C-Na 3, Fe-Fe 2, Fe-C 1, Fe-N 1,
    N-H 1, Na-H 1. The deepest flag of every (replica, pair kind) is in the set. v1 missed
    Na-H 2.1307 and N-Na 2.0910 Å; v2 missed Na-H and Fe-O 1.7758 and 1.8278 Å.
  - Pilot: index 35 (train-1x1 rep2, step 35200, Fe-Na 2.9025 Å; 267 atoms, Fe16 C48 N48
    Na8 O49 H98, cell 10.087 × 10.087 × 36.002 Å) and index 88 (thick-1x1 rep2, step
    27200, Fe-Na 2.8351 Å; 411 atoms, O97 H194, z 50.295 Å); identical to the
    trajectories (|Δpos| 0). `frames.xyz` sha256 `b369984f…837aa`.
  - Interface-1 AIMD Na-O g(r) (`results/aimd-rdf-reference/`): first peak near 2.45 Å,
    first minimum at 2.85–2.95 Å (B3's 3.0 Å first-shell radius).
- Decisions (owner):
  - "ok, segue com o ledger e o coverage screen".
  - Step 3: "sim, registra e vamos partir para as decisoes do ciclo dirigido", answering
    the agent's proposal to close A3 + restraint as not usable on the 3×3 and go to A4.
  - Directed cycle 1, decisions 1, 2, 3, 5, 6: "ok, aprovado"; the doc: "ok, aplica e
    commita". B3 and the 0.9 breakup margin (decisions 7, 6): "continuemos", then "ok,
    aplica e commita". ID-12 and ID-13 pending: "ok, aplica e commita".
  - Frames from SDumont, CP2K inputs on neumann (agent's recommendation: the protocol,
    the Fe spin check and the MPI layout live there); the pilot followed ("prepara").
  - Set A: "ok, escreve o set-a com o teste"; "ok, muda para mais fundo primeiro e roda
    o v2"; "ok, implementa as âncoras e roda o v3"; "ok, aplica, registra e commita".
  - Discussed, no decision: why the 1×1 ran and the 3×3 did not (lockstep images in the
    1×1, 9× more Na, the 1×1 is the training cell; the root is A3's hole); neither A3 slab
    is fit for publication; the path is A4, ID-13 and a lateral-convergence check.
- Problems:
  - The agent's first ID-13 rule (any framework pair below its training minimum) flags
    thermal noise: every stable 1×1 replica fails it. Replaced by the 0.9 margin before
    any A4 run (`2a23d74`).
  - The doc's "framework pairs leave the coverage only from frame 98" meant beyond the
    1×1; there is one Fe-N noise flag at frame 24 (1.8074 against 1.8087 Å). Corrected.
  - The agent's first summary of the pre-breakup ranges included the flagged frame (Fe-Na
    2.68, N-Na 2.16 Å); corrected before the doc.
  - Set A selection took three runs: time order dropped deepest exits; the agent said
    deepest first would keep them, but it ranks across pair kinds and dropped Na-H and
    Fe-O; anchors fixed it.
  - `cp` is aliased to `cp -i`: the first copy of the doc did not overwrite; use
    `command cp -f`. `python3 -I -m unittest tests.<module>` fails (no cwd on the path):
    use `discover -s tests -p <file>`.
- Next:
  - Owner: carry the pilot SDumont → Mac → neumann (commands in the chat; on arrival
    `sha256sum -c` against `results/dc1-pilot/SHA256SUMS` from git).
  - neumann: label-protocol doc from the legacy CP2K inputs; cost of one 267- and one
    411-atom single point (decision 4); template for the 411-atom frames; Fe spin state
    against the legacy labels.
  - SDumont: B3 transplant tool with a test; B2 frames (`src/na_pair_scan.py build`;
    frame and Na pair to propose); B1 driven-window tool, then the 9 windows (job, ask
    first).

## 2026-12-15 — sdumont — ID-11 yes; directed cycle (ADR-0022); Na-Na restraint (ADR-0023, ADR-0024); restart test running
- Goal: `/start-session` recap; fix the failed ID-11 job and read ID-11; choose and
  implement the Na-Na guard; start the directed cycle (owner: "Precisamos convergir logo
  um modelo para as simulações MLMD! ... precisamos de foco!").
- Done:
  - `/start-session`: in sync with `origin` at `6af740a`; registered results' checksums
    OK; purge rule unknown. 11785985 FAILED (Problems), not yet in the ledger.
  - `b1fb3da`:
    - `src/mace_eval_cpu.py`, a wrapper that makes `torch.jit.load` default to
      `map_location="cpu"` and then runs `mace.cli.eval_configs`;
    - `scripts/prep_mace_eval.py --device cpu` runs it (refuses if it is missing);
    - tests; the loader note in `docs/a3-na-na.md`; the run renamed `na-pair-scan-a3-cpu2`.
    - Login-node check, GPU hidden: without the wrapper the load fails ("No CUDA GPUs are
      available"); with it, frame 62 of `valid.xyz` gives the GPU float64 eval's energy
      and forces.
  - 11787440 (`na-pair-scan-a3-cpu2`, `sequana_cpu`, 48 CPUs): COMPLETED in 6:50.
    `46d087a` ledger; `84a7a17` registered `results/na-pair-scan-a3-cpu2/`; `d97f149`
    ID-11 final (Results).
  - Restraint, option A (`src/na_restraint.py`: `inc`, `dev`, `check`, `identity`;
    `3375721`, `3393916`, `48f4287`). One `fix restrain` with an `lbound` entry for every
    Na-Na pair (2556 pairs for 72 Na).
  - Coverage screen (`src/coverage_screen.py`, `3e13ab4`): per element pair, the minimum
    distance per frame against the training minimum within 6.0 Å. It ran on the
    training set and on the ID-7 trajectories; registered `results/coverage-screen-a3/`
    (`84a7a17`).
  - ADR-0022 directed cycle (`81f18e4`); `CLAUDE.md` Project line, ADR-0020/0021 status
    lines, glossary.
  - ADR-0023 Na-Na restraint (`ee13a8d`): option A, r0 3.0 Å, K 25 eV/Å², used in all A3
    MLMD of the 3×3 slab; acceptance in three steps (1 pair-zero dev check; 2 identity
    with MACE; 3 restart from frame 90 for 5 ps).
  - `72ef2d2`: `scripts/prep_mlmd.py` takes an optional `restraint {k, r0}` (production
    includes `restraint.inc` and prints `f_rNa`; `--check` adds run 0 B and C and writes
    `identity.tsv`); `src/mlmd_frame.py` writes one MLMD frame as a start set; configs
    `pb_mace_a3_slab_f32_restraint_check.json` and `..._restraint_f90.json`; tests.
  - Frame-90 start set: `data/slab100-thick-3x3-rep1-f90/start.xyz` (3699 atoms, step
    9000 of the 3×3 rep1), sha256 `d81df78a…6fe53`.
  - 11787487 (`mlmd-a3-restraint-check`, `sequana_gpu_dev`): FAILED 1:0 after 291 s at
    the identity step (Results, Problems). 11787488 (restart, `afterok` on 11787487):
    cancelled before it started (owner).
  - ADR-0024 (`05ebe1b`): step 2 accepted on 11787487's evidence; new identity rule for
    later checks; ADR-0023 status line and README.
  - 11787496 (`mlmd-a3-restraint-f90`, `sequana_gpu`, 6 CPUs, 8 h, commit `72ef2d2`,
    2 replicas × 5000 steps, seeds 5001 and 5002): RUNNING since 07:23:30.
  - `614e069`: `docs/directed-cycle-1.md` (draft, iteration 1); ledger.
  - Pushed `6af740a..614e069` to `origin` (owner: "ok, faz o push").
  - Registered (owner's choice): `results/na-restraint-dev-inactive/`,
    `results/na-restraint-dev-active/` (step 1; `check.tsv` written from
    `src/na_restraint.py check` at registration), `results/mlmd-a3-restraint-check/`
    (step 2, 11787487), `results/slab100-thick-3x3-rep1-f90/` (start set); `--check` OK.
  - Ledger: 3 rows (11785985, 11787440, 11787487); 11787488 never started and has no row;
    0 jobs outside the project skipped; cost unknown (no unit).
- Results:
  - **ID-11 final: yes** (`docs/claims.md`): ΔE_min = −0.361 eV at d = 2.0 Å. A3 float64
    lets the two Na reach 2.0 Å with no barrier; the profile has a well near 2.2 Å.
  - Coverage screen (`results/coverage-screen-a3/`, `docs/directed-cycle-1.md`):
    - water-bulk: no flag;
    - 3×3 rep1, frames 0–109, beyond the four 1×1 replicas: Fe-Na 2.483 Å (89 frames),
      Na-Na 2.242 (56), C-Na 2.010 (24); framework pairs leave the coverage only from
      frame 98;
    - motif M1: Na in the surface cages (surface Fe 2882 with Na 673, 2726, 2727);
    - the 1×1 replicas: 141 unique flagged frames, mostly Fe-Na, N-Na and Na-Na.
  - ADR-0023 step 1 (pair zero, K 10 eV/Å², r0 3.0 Å): PASS on both frames.
    - 3×3 start: 0 active pairs of 2556, d_min 4.4876 Å, E 0.
    - Frame 109: 2 active, d_min 2.2420 Å, E_lammps = E_analytic = 5.92833085 eV,
      max dF 4.941e-11 eV/Å.
  - ADR-0023 step 2 (11787487, `results/mlmd-a3-restraint-check/identity.tsv`): FAIL
    under ADR-0023's rule (C − A ≤ max(B − A, 1e-6)).
    - B − A: dE 1.597e-05 eV, max dF 1.699e-05 eV/Å.
    - C − A: dE 1.907e-05 eV, max dF 1.907e-05 eV/Å; f_rNa = 0.
    - Differences are spread over all atoms, with no pattern on Na.
    - Accepted by the owner on this evidence (ADR-0024, item 1). The 3 × rule (item 2)
      was written after these numbers and does not judge this job.
  - 11787487 `check.tsv` (float32 LAMMPS against the float64 eval): dE 1.191e-06
    eV/atom, max dF 1.902e-04 eV/Å, 0.676 timesteps/s. Reported, no verdict: the same
    as 11785201's 3×3 (journal 2026-12-13), the float64 tolerances do not apply.
  - 11787496 (session observation, rep1 log): f_rNa 0.570 eV at step 0, 0 at step 100.
    Step 3 is not read.
- Decisions (owner):
  - "ok, segue com o wrapper, check e ledger"; "ok, submete o na-pair-scan-a3-cpu2".
  - 3×3 is the production size: "vamos considerar apenas que 3x3 é o melhor que podemos
    fazer"; look for holes with frames from the MLMD itself, label them, retrain.
  - ADR-0022: "ok, escreve a ADR e começa o varrimento de cobertura. Registra o "CICLO
    DIRIGIDO"".
  - ADR-0023: "ok, aprovado, aplica, commita e segue com o prep_mlmd".
  - Frame 90 and the two runs: "ok, aplica, commita, gera o frame 90 e prepara os dois
    runs"; "submete".
  - ADR-0024, cancel 11787488, resubmit the restart: "ok, vai de ADR-0024, cancela e
    ressubmete o reinício".
  - Push: "ok, faz o push". Registration of the four results above (owner's selection).
- Problems:
  - 11785985 (`na-pair-scan-a3-cpu`): "Found no NVIDIA driver" while loading the model,
    after 3:02. Root cause: e3nn's `CodeGenMixin.__setstate__` calls `torch.jit.load`
    with no `map_location`, so a model saved on CUDA cannot load on a CPU node. Fixed by
    the wrapper (`b1fb3da`).
  - LAMMPS restraint input:
    - "Expected floating point parameter instead of 'lbound'": this build needs r0stop
      on every entry but the last (`3393916`);
    - `read_dump` of an xyz file takes the frame index, not the step (`3393916`), and
      needs a `labelmap` (`48f4287`).
  - 11787487 sat PENDING (AssocMaxWallDurationPerJobLimit): asked for 1 h, and
    `sequana_gpu_dev` allows 20 min. Lowered with `scontrol update`; its `run_info.json`
    and `job.sbatch` still say 01:00:00.
  - Identity rule (ADR-0023 step 2): the agent's design compared one draw of the GPU
    float32 run-to-run noise with another, with no margin, so it could fail on noise
    alone. Replaced for later checks by ADR-0024.
  - The agent re-read 11787487 with the ADR-0024 rule, reported it as "PASS" to the owner
    and wrote that file into the run dir. ADR-0024 says the rule does not judge that job:
    the file was moved out and not registered.
  - `rm -r` on a run dir hung on the interactive `rm -i` alias; failed dev dirs
    (`runs/na-restraint-dev-{inactive,active}`, `runs/na-restraint-dev2-active`) kept as a
    record.
- Next:
  - 11787496: ledger; `src/coverage_screen.py traj` on rep1 and rep2 against
    `runs/coverage-screen-a3/train.tsv`; read ADR-0023 step 3; report the `f_rNa`
    activity; register.
  - Owner decisions in `docs/directed-cycle-1.md` (6 items); on neumann, the label
    protocol and the cost per single point.

## 2026-12-14 — sdumont — ID-7 3×3 unstable (Na-Na collapse), ID-7 withdrawn, ID-11 set up
- Goal: `/start-session` recap; check the ID-7 jobs.
- Done:
  - `/start-session`: in sync with `origin` at `3218761`; 31 registered results,
    checksums OK. 11785272–11785274 COMPLETED (exit 0:0), 2 of 2 replicas DONE each, no
    error lines; 11785271 (3×3) RUNNING in rep1.
  - Health check of the six DONE replicas (session scratchpad scripts, not registered).
    T over 20–60 ps is 349.0–350.9 K per replica. There is no non-O-H pair below 0.85 Å
    and no H–H pair, and framework atoms move at most 0.9 Å per 0.1 ps.
  - 3×3 rep1 broke at about 11 ps.
    - Registered: the Na pair 2732/3550 went from 2.2420 Å at frame 109 (step 10900) to
      1.2774 Å at frame 110 (`results/na-distance-reports-a3/`), and the log has
      temperature spikes up to 41666 K at 16.7 ps (`results/mlmd-a3-f32-slab100-thick-3x3/`).
    - Session diagnostic: framework atoms then moved more than 10 Å per 0.1 ps, and H–H
      pairs at about 0.70 Å appeared from about 15 ps.
    - The job's `status()` checks only lost atoms and non-finite values, so it would
      have marked the replica DONE, and `slab_water.py` would have accepted it.
  - ID-10 runs: the highest T after 0.5 ps is 469.7 K or less in all 15 replicas
    (thermo only, session diagnostic).
  - 11785271 cancelled at 05:25:19 (owner: "ok, cancela o 11785271"); rep1 ended at
    step 20100, and rep2 never started.
  - Agent's analysis of the start configuration (owner asked "será que o problema não é
    essa conf inicial?"):
    - frame 0 is within the training coverage (Na-Na 4.49, Na-C 2.41, Na-N 2.36 Å), and
      the 1×1 runs from it are stable;
    - in the 3×3, a Na pair drifted below the training minimum and then collapsed.
  - Restraint options discussed. The one-sided harmonic restraint (`fix restrain lbound`)
    works in our LAMMPS build: a toy with 2 atoms, K 10 eV/Å² and r0 3.5 Å gave E 22.5 /
    10 / 2.5 / 0 / 0 eV at d 2.0 / 2.5 / 3.0 / 3.5 / 4.0 Å. The build has
    `hybrid/overlay`, `table`, `fix spring/self` and `fix restrain`, but not
    `harmonic/cut`. The choice between A and B waits for ID-11.
  - `22f946a`:
    - `src/na_pair_scan.py` (build/read/track/coverage) with 9 tests;
    - `configs/na_pair_scan/a3_3x3_rep1_f109.json` and `docs/a3-na-na.md`;
    - ID-7 withdrawn, a dated limit note in ID-10, ID-11 pending, a note in
      `docs/slab-thick.md`.
  - Scan built: `data/na-pair-scan-a3-3x3-f109/scan.xyz`, 32 frames, sha256
    `b07048bd…d6ef9`, d_orig 2.2420 Å. ASE cross-check: pair distance within 1e-8 Å of d,
    other atoms unmoved.
  - `b105a47`: registered `results/mlmd-a3-f32-slab100-thick-3x3/` (rep1 log, slurm
    out, inputs), `results/na-distance-reports-a3/` (coverage and track) and
    `results/na-pair-scan-a3-3x3-f109/` (info.json, SHA256SUMS).
  - 11785980 (`na-pair-scan-a3`, `sequana_gpu_dev`): FAILED after 154 s, out of GPU
    memory (Problems).
  - `2fcd0ef`: `scripts/prep_mace_eval.py --device cpu` with a test; the device change
    noted in `docs/a3-na-na.md` (rule unchanged).
  - 11785985 (`na-pair-scan-a3-cpu`, `sequana_cpu`, 48 CPUs, 2 h): submitted; PENDING
    at session end.
  - Ledger: 5 rows (11785271–11785274, 11785980; elapsed 38176, 27329, 25772, 15843 and
    154 s); 0 jobs outside the project skipped; cost unknown (no unit).
- Results:
  - ID-7 withdrawn: the rule cannot be applied (rep1 unstable, rep2 not run). It is not
    a "no" on the water.
  - Na distances (`results/na-distance-reports-a3/`):
    - `train.xyz`: Na-Na at least 3.53 Å, Na-C at least 2.32, Na-N at least 2.17
      (1141 frames with Na);
    - the four 1×1 replicas: Na-Na minimum 3.26–3.46 Å;
    - the 3×3 rep1: 2.2420 Å at frame 109, then 1.2774 Å at frame 110.
  - ID-11 pending; nothing of the scan has been read.
- Decisions (owner):
  - cancel 11785271 ("ok, cancela o 11785271");
  - keep the stability criterion as it is, "pq é possível que essa temperatura suba no
    início de uma simulação que ainda esteja fora do equilíbrio";
  - withdraw ID-7, add the ID-10 note, and fix the ID-11 rule with thresholds 0.5 and
    2.0 eV ("ok, segue com os passos sem job");
  - prefer harmonic restraints over a "wall"; agent: a one-sided harmonic on all Na-Na
    pairs (A) or tethering each Na to its site (B), chosen after ID-11;
  - CPU float64 evaluation ("ok, aplica, commita e submete o na-pair-scan-a3-cpu").
- Problems:
  - 11785271 rep1: Na-Na collapse at 11.0 ps, not caught by the job's UNSTABLE test (it
    looks only for lost atoms and non-finite values). ID-11 examines the cause.
  - 11785980: "RuntimeError: CUDA out of memory. Tried to allocate 10.47 GiB … 27.75 GiB
    is allocated by PyTorch". Root cause: a float64 evaluation of the 3×3 does not fit on
    one V100. This was already known (11766959, 11767064, `docs/mace-v3.md`); the agent
    prepared the job on GPU without checking.
  - Login node: an ASE/numpy diagnostic used user 4:37 plus sys 14:10 of CPU across its
    threads, close to the 1800 s per-process limit. Later runs used one thread.
- Next:
  - When 11785985 ends: run the ledger, then `src/na_pair_scan.py read` (clean tree),
    register the output, and apply the ID-11 rule (diff first).
  - After ID-11:
    - restraint A or B, with an ADR;
    - a dev check that LAMMPS with the restraint inactive matches MACE;
    - a short 3×3 test counting how often the restraint acts;
    - then a new slab-water claim.

## 2026-12-13 — sdumont — ID-7 jobs running (check only)
- Goal: `/start-session` recap; check the four ID-7 jobs.
- Done:
  - `/start-session`: in sync with `origin` at `7551420`; 31 registered results, checksums
    OK.
  - 11785271–11785274 RUNNING, all in rep1; no error lines in the `log.lammps` or
    `slurm-*.out` files; T 330–370 K (target 350 K). Steps at 21:22 (`log.lammps`):
    3×3 5000 (start 18:49), `water-bulk` 23900, thick-1x1 25500, train-1x1 41800 (start
    19:50). At that pace (agent's estimate; the log may be buffered): train-1x1 ends
    about 00:15 on 12-14, thick-1x1 about 03:00, `water-bulk` about 03:30, the 3×3 about
    61 h in all (about 07:30 on 12-16), within its 4 days.
  - `src/slab_water.py` refuses a replica without DONE: no reading before the jobs end.
  - Ledger: 0 rows added (no project job ended); 0 outside the project.
- Results: none (no run ended).
- Decisions: none.
- Problems: none.
- Next:
  - At each end: ledger, DONE/UNSTABLE per replica.
  - When the 3×3 and `water-bulk` have both replicas DONE: `src/slab_water.py` (clean tree;
    `docs/slab-thick.md`, How to run 5), register the output, apply the ID-7 rule.

## 2026-12-13 — sdumont — ID-7: analysis script, production config, four jobs submitted
- Goal: the ID-7 analysis script with tests before the production; then the production
  config and its jobs.
- Done:
  - `/start-session`: in sync with `origin` at `3df5871`; queue empty; 31 registered results,
    checksums OK.
  - `src/slab_water.py` and `tests/test_slab_water.py` (the `docs/slab-thick.md` rule with
    the five implementation points), recorded in `docs/slab-thick.md` (`84c6289`). Full
    suite: 224 tests OK under `python3 -I` and under the mace_env python.
  - The script on the real 3×3 start (`runs/mlmd-a3-slab-f32-check/slab100-thick-3x3/
    start.extxyz`; the build, not an MLMD result): 36 Fe per outermost plane, midplane
    17.5000 Å, 18 windows, 0 O and 72 Na inside the slab, 0 O without exactly 2 H; band
    333 O (0.03636 Å⁻³, one frame); 0.149 s per frame on the login node.
  - Production config `configs/mlmd/pb_mace_a3_slab_f32.json` (`c3adf41`): the f32 check
    config with nsteps 60000, seed_base 4000, no eval keys. Runs prepared by
    `prep_mlmd.py` at `c3adf41`: `runs/mlmd-a3-f32-{slab100-thick-3x3,water-bulk,
    slab100-thick-1x1,slab100-train-1x1}`; the 3×3 and `water-bulk` `start.data` are
    identical to the f32 check's (11785201), and `water-bulk` maps `O H` as in that check.
  - Submitted: 11785271 (3×3, `-t 4-00:00:00`), 11785272 (`water-bulk`), 11785273
    (thick-1x1), 11785274 (train-1x1), `-t 1-00:00:00` each; all PENDING (Priority) at
    the end of the session.
  - `src/slab_water.py`: `--reported` now takes one run per flag (`action="append"`); with
    `nargs="*"` it swallowed OUTDIR (checked: argparse error). Test added; the
    `docs/slab-thick.md` command fixed. This commit.
  - Ledger: 0 rows added (no project job ended); 0 outside the project.
- Results: none (no run ended).
- Decisions:
  - Owner, "ok, mantém o frame 1352 e começa pelo script": the slab start frame stays
    1352. A3's ID-10 interface-1 MLMD started from it: 5 of 5 replicas DONE, 0 UNSTABLE.
  - Owner, "ok, pode implementar os cinco pontos" (agent's proposal, the points the ID-7
    rule left open; text in `docs/slab-thick.md`): half-integer window edges, the top
    window to each frame's midplane; plane members fixed in the start frame; H to its
    nearest O, cos only for O with 2 H, O and Na inside the slab counted; 10 blocks (5 per
    replica); band O–O RDF as `src/rdf_compare.py` (ADR-0019), plain |Δ| against the
    tolerances.
  - Owner, "ok, aplica, commita e prepara os quatro runs": 60 ps per replica, frames every
    0.1 ps, 2 replicas, seed_base 4000, one job per system on `sequana_gpu`, the two 1×1
    included (reported only).
  - Owner, "ok, submete os quatro".
- Problems:
  - The status block placed the analysis script "before the production output is read",
    `docs/slab-thick.md` "before the production run"; the stricter was followed.
  - The 3×3 runs its two replicas in turn in one job, with no restart: a failure mid-replica
    restarts that replica from step 0. Its wall (about 67 h) is estimated from a 50-step
    bench (11785201), against the 4-day limit.
  - In this shell `cp` is `cp -i`: a `cp` over an existing file waited for input until
    stopped; `command cp` used.
- Next:
  - Monitor 11785271–11785274; at each end: ledger, DONE/UNSTABLE per replica.
  - When the 3×3 and `water-bulk` have both replicas DONE: `src/slab_water.py` (clean tree;
    command in `docs/slab-thick.md`, How to run 5), register the output, apply the ID-7
    rule.

## 2026-12-13 — sdumont — ID-10 yes; A3 float32 export checked on the ID-7 systems
- Goal: read ID-10 once the three MLMD jobs ended; A3 float32 export and its check on the
  ID-7 systems; close the ledger.
- Done:
  - 11784931 (cubo222, 7832 s) and 11784932 (interface-1, 4748 s) COMPLETED, exit 0:0.
    With 11784930: 15 of 15 replicas DONE, 0 UNSTABLE.
  - RDFs: `src/rdf.py` on the login node → `runs/mlmd-a3-rdf`; `src/rdf_compare.py …
    --replicas 5`, no `--unstable`. Registered `results/mlmd-a3-{cubo-puro,cubo222,
    interface-1}/` and `results/mlmd-a3-compare/`; ID-10 read (`410fbaf`).
  - A3 float32 LAMMPS export: `runs/pb_mace_a3/MACE_models/f32/pb_mace_a3.model-lammps.pt`,
    sha256 `86992c26…d8c8f`; `f32/pb_mace_a3.model` is a symlink to the source model
    (`8cedec19…07c26`).
  - `prep_mlmd.py`: optional top keys `eval_device` (cuda|cpu) and `eval_dtype`
    (float64|float32) for the `--check` eval, with tests; config
    `configs/mlmd/pb_mace_a3_slab_f32_check.json` (`955f833`).
  - 11785201 (`runs/mlmd-a3-slab-f32-check`, `sequana_gpu_dev`, commit `955f833`)
    COMPLETED, exit 0:0, 382 s: the float32 export in LAMMPS against a float64 MACE eval of
    the source model on CPU, on the four ID-7 systems. Registered
    `results/mlmd-a3-slab-f32-check/` (`--check` OK).
  - Ledger: 3 rows (11784931, 11784932, 11785201); 0 outside the project.
- Results:
  - **ID-10 final: yes** (`docs/claims.md`, `docs/a3-validation.md`): S-yes, G1 and G2
    pass; framework yes on the three systems; water inconclusive on cubo222 and
    interface-1; Na inconclusive on cubo-puro, no on cubo222 and interface-1 (does not
    gate). A3 goes to the slab (ID-7).
  - Float32 check (`results/mlmd-a3-slab-f32-check/check.tsv`), reported, no verdict (the
    float64 PASS tolerances do not apply; the FAIL column is theirs):

    | System | Atoms | dE (eV/atom) | max dF (eV/Å) | timesteps/s |
    |---|---|---|---|---|
    | water-bulk | 384 | 2.486e-06 | 5.020e-05 | 2.496 |
    | slab100-train-1x1 | 267 | 3.119e-06 | 1.268e-04 | 3.422 |
    | slab100-thick-1x1 | 411 | 1.122e-06 | 1.743e-04 | 2.585 |
    | slab100-thick-3x3 | 3699 | 1.196e-06 | 1.911e-04 | 0.499 |

    Same order as v3's float32 export on interface-1 (2.763e-6, 1.258e-4; 3×3 at 0.486
    timesteps/s; journal 2026-12-02). The 3×3 ran on one V100 without running out of memory;
    peak GPU memory not recorded.
- Decisions:
  - Owner, "ok" (recorded in the config's description): the float32 check before the slab
    production. Eval on CPU: the float64 GPU eval of the 3×3 ran out of memory (11766959).
  - Owner, "pode seguir, fecha o ledger e registra o 11785201".
- Problems:
  - The work after `48c15e3` (`410fbaf`, `955f833`, 11785201) had no `/end-session`: no
    journal entry, status block or ledger rows, not pushed. Closed in this entry.
  - The config's description abbreviates the export hash as `86992c26...c8d8f`; the file's
    is `…d8c8f` (full and correct in `runs/mlmd-a3-slab-f32-check/run_info.json`). Left as
    is: the config's sha256 (`7941746f…`) is recorded in that run_info.
  - The float32 export command is not recorded in the repo.
  - Na-O with no pair within r_c in some replicas: `rdf_compare.py` takes r1 at the first
    bin (argmax of an all-zero g); the Na-O r1 means of cubo222 and interface-1 are not
    peak positions (`docs/a3-validation.md`).
  - Cubo-puro ran about twice J1's speed; cause not known (carried over).
- Next:
  - ID-7: the production start frame (owner; frame 1352 holds the Fe56 site), then the 3×3
    float32 production config (A3 export; `water-bulk` with the same model and dtype);
    ask the job.
  - The ID-7 analysis script with tests (`docs/slab-thick.md` rule), before the
    production output is read.

## 2026-12-13 — sdumont — ID-10 MLMD: cubo-puro 5/5 DONE; cubo222 and interface-1 running
- Goal: follow the ID-10 MLMD jobs (11784930–32). Owner: "vamos esperar os tres
  terminarem".
- Done:
  - `/start-session`: clean, in sync with `origin/main` at `50d57ca`; no pull. 11784930
    RUNNING; 11784931 and 11784932 PENDING (Priority).
  - 11784930 (`mlmd-a3-cubo-puro`) COMPLETED, exit 0:0, elapsed 00:27:35. rep1–rep5 DONE,
    from the job's own classifier (`prep_mlmd.py`): rc 0, `Total wall time` in
    `log.lammps`, no `Lost atoms`, `Non-numeric`, nan or inf. All five reached step 8666.
  - 11784931 (cubo222, start 14:48:14) and 11784932 (interface-1, start 14:50:26) RUNNING
    at session end.
  - Ledger: 1 row (11784930); 0 outside the project.
  - No result registered: ID-10 is read once the three jobs have ended.
- Results: none. ID-10 is pending; one system of three has ended.
- Decisions:
  - Owner, "vamos esperar os tres terminarem": no RDF or other work before the three jobs
    end. The session closed with two jobs running.
- Problems:
  - Cubo-puro took 27 min 35 s for 5 replicas; the J1 speed (13.852 timesteps/s) gave
    0.9 h (`docs/a3-validation.md`). Cause not known.
- Next:
  - When 11784931 and 11784932 end:
    - each replica DONE or UNSTABLE;
    - `src/rdf.py configs/rdf/mlmd_pb_mace_a3.json runs/mlmd-a3-rdf`;
    - `src/rdf_compare.py` with `--unstable`;
    - register; read ID-10.
  - If ID-10 is yes: A3 float32 export, the 3×3 float32 eval comparison, then ID-7 (ask
    each job). If no: the owner decides (ADR-0020).

## 2026-12-13 — sdumont — A2/A3 read; A3 the single candidate (ADR-0020, ID-10): G1, G2 pass, MLMD queued
- Goal:
  - read the ended jobs (v3 stage 2, A2, A3);
  - owner: "vamos analisar e comparar os testes ... e ver para onde devemos seguir";
  - then, owner: "estamos dispersando ... avaliar com parcimonia se dá pra seguir em
    frente".
- Done:
  - `/start-session`: clean, in sync with `origin/main` at `b1e7a36`; no pull. 11778591,
    11778646 and 11778647 COMPLETED (rc 0).
  - Registered the MACE logs (log, `run_info.json`, Slurm output) in
    `results/mace-{v1,v3b-s1,v3b-s2,a2,a3}-train/`. Ran `src/training_log.py`, read ID-8
    and ID-9, and chose model v3 by the stage-2 rule (`f044389`).
  - Commit `f044389` (diffs shown first):
    - ADR-0019 (±0.1 Å RDF window), in `src/rdf_compare.py` with 2 tests;
    - ADR-0020 (A3 as the single candidate; freeze);
    - ID-3 and ID-6 withdrawn;
    - ID-10, `docs/a3-validation.md`, and the A3 MLMD and RDF configs;
    - ID-7's model becomes A3 if ID-10 is yes.
  - A3 float64 LAMMPS export (login node): `pb_mace_a3.model-lammps.pt`, sha256
    `f6d0a72c…10c87`.
  - Jobs 11784921 (`mlmd-a3-check`), 11784929 (`pb-mace-a3-valid`) and 11784933
    (`na-model-check-a3`) COMPLETED, registered under those names in `results/`.
  - MLMD jobs PENDING (Priority) at session end: 11784930 (cubo-puro), 11784931 (cubo222),
    11784932 (interface-1).
  - Ledger: 6 rows (11778591, 11778646, 11778647, 11784921, 11784929, 11784933); 0
    outside the project.
  - Glossary: conversion check, guards G1/G2, R(run, N), UNSTABLE replica; first-peak
    window and ZBL updated.
  - Tests: 209 OK (system python and mace_env).
- Results:
  - ID-8 Q1 **yes**: f = 1.80; R(·, 150) is 86.51 for A2, 99.83 for v1 and 116.45 meV/Å
    for v3b. Q2 withdrawn.
  - ID-9 **inconclusive**: g = 0.49; R(A3, 150) 78.42 meV/Å.
  - Model v3: stage 2, epoch 392 (loss 0.01249757 < 0.01313886; RMSE_F 114.69 meV/Å).
    That is above G1's 80.82, so v3 is not used (ADR-0020).
  - ADR-0019 window on the 26 AIMD pairs: reproduces the 2026-12-09 scan.
  - ID-10, partial (`docs/a3-validation.md`, Results):
    - LAMMPS = MACE PASS on the 3 systems;
    - A3 runs at 13.85 / 3.30 / 4.91 timesteps/s (v3b: 5.39 / 2.27 / 3.08);
    - G1 78.420 meV/Å, equal to the log value: passes;
    - G2 r_Na 0.329, A_Na 122.9 < B_Na 319.5 meV/Å: passes.
  - Reported only: against v2, A3's force RMSE is higher in Fe and N and lower in H. Its
    RMSE_E is ~5.5 meV/atom in every interface `config_type` (v2: 0.4–1.4). Agent's
    hypothesis: a per-composition offset (E0s).
- Decisions:
  - Owner, "aprovo", on the agent's inventory (no model had passed the project's
    validation; the RDF window blocked every reading):
    - A3 as the single candidate, in one validation pass;
    - frozen: A1, A2's stability, a v4, v3's ID-6/G1/G2, the isolated-H2O E0s check and ID-3
      on v2;
    - the ±0.1 Å window.
    - Recorded as ADR-0019 and ADR-0020.
  - Owner, "continue": batch 1 applied.
  - Owner, "ok. aprovo.": the ID-10 verdict rule (Na and inconclusive groups do not block)
    and batch 2.
  - Owner, "primeiro descreva ... depois submeta": job 11784921.
  - Owner, "submete e me avise qd acabar": jobs 11784929 and 11784930–32, then 11784933
    once 11784929 had ended.
  - Agent:
    - result names `mace-*-train`, `mlmd-a3-check`, `pb-mace-a3-valid` and
      `na-model-check-a3`, with the files of their v2/v3b counterparts;
    - MLMD `--time` 01:30 / 04:00 / 03:00, from the J1 speeds;
    - status cleanup: v2's cubo222 rep4 diagnosis dropped, since v2 is not the production
      model.
- Problems:
  - The session moved from sdumont17 to sdumont18. `/tmp` is node-local, so the drafted
    batch was lost. It was regenerated, and its diff (255 lines) matched the one shown
    before applying.
  - `cp` is aliased to `cp -i`, so the first apply waited on a prompt. The process was
    stopped with no file changed and the apply redone with `command cp -f`.
  - The A3 export took 139 s of wall time (v3b epoch 71: 13 s); cause not known.
  - `ps -u $USER` fails on sdumont18 ("user name does not exist"); `ps -eo` works.
  - The 2026-12-09 entry gives the cubo222 N-H noise peak as g 0.004 ± 0.002, but its bin
    reads 0.0021 ± 0.0021. ADR-0019 uses the bin value.
  - The owner asked to compare "A1 e A2". A1 never ran, so A2 and A3 were compared.
- Next:
  - MLMD 11784930–32, when ended:
    - each replica DONE or UNSTABLE;
    - `src/rdf.py configs/rdf/mlmd_pb_mace_a3.json runs/mlmd-a3-rdf`;
    - `src/rdf_compare.py` with `--unstable`;
    - register; read ID-10.
  - If ID-10 is yes: A3 float32 export, the 3×3 float32 eval comparison, then ID-7 (ask
    each job). If no: the owner decides (ADR-0020).

## 2026-12-09 — sdumont — running jobs monitored: A2/A3 at epoch 34, stage 2 at 210 (no claim read)
- Goal: push the morning's end-of-session commit; cite the registered smokes; a
  monitoring look at the three running jobs (owner: "vamos fazer uma analise dos testes
  que estao em curso").
- Done:
  - `/start-session`: clean, 1 ahead of `origin/main` (`6ef4e6a` unpushed), 0 behind; no
    pull. The three jobs RUNNING (6:11 elapsed), no error lines.
  - `git push origin main`: `e78fe7b..6ef4e6a`.
  - `docs/v3-ablations.md` (How to run, step 2): the smokes cite `results/mace-a3-smoke/`
    and `results/mace-a2-smoke2/`; 11778613 recorded as run, all checks pass (diff shown
    first; this commit).
  - Monitoring read: `src/training_log.py --head Default --epochs 10,20,30,35` on the v1,
    v3b, A2 and A3 logs; the epoch-34 eval entries of their `_train.txt`; the stage-2 epoch
    lines 196–210; the LR-scheduler state of the stage-1 epoch-196 and stage-2 epoch-208
    checkpoints (`mace_env`, CPU, login node).
  - Ledger: 0 rows (no project job ended). Glossary: q95_F.
- Results (monitoring only: not part of ID-8, ID-9 or the model-v3 choice; their rules read
  at N = 150 and at stage 2's end, unchanged):
  - Stage-2 check 1 completed: its first epoch line is `Epoch 196` (10:33:28).
  - Epoch 34 (35 of 150 passes over our data), head `Default`, `valid.xyz`, from
    `_train.txt` (RMSE_F, MAE_F, q95_F in meV/Å; RMSE_E in meV/atom):

    | Run | Change | RMSE_F | MAE_F | q95_F | RMSE_E |
    |---|---|---|---|---|---|
    | v1 | MP small, MSE | 114.39 | 46.11 | 158.49 | 6.33 |
    | v3b | replay, Huber | 119.39 | 38.83 | 117.58 | 10.07 |
    | A2 | v3b without replay | 115.58 | 34.48 | 102.85 | 2.32 |
    | A3 | A2 with MSE | 88.46 | 36.10 | 123.70 | 12.06 |

  - R(·, 35): v1 114.39 (epoch 34), v3b 119.00 (33), A2 115.58 (34), A3 88.46 (34); A2 and
    A3 still set a new best at the last epoch read.
  - Agent's reading (hypothesis, no claim): A3 vs A2 (only the loss differs): RMSE_F 27.12
    meV/Å lower with MSE, MAE_F and q95_F lower with Huber, i.e. Huber fits the bulk of the
    atoms and leaves the tail, as ID-9's hypothesis. v3b vs A2 (the replay, with unequal
    steps per epoch): 3.81 meV/Å. Early: v1 fell 14.56 meV/Å from R(v1, 35) to R(v1, 150).
  - Energy: A3's RMSE_E 12.06 meV/atom is 5.2× A2's and 1.9× v1's. Q3 reads RMSE_F only
    (RMSE_E is reported only): a v4 with the MSE loss must also fix its energy weight, before
    it is trained.
  - Stage 2, epochs 196–210 (~23.9 min per epoch, not stage 1's 21): best head-`Default`
    loss 0.01304898 (epoch 208), 0.68% below stage 1's 0.01313886; RMSE_F 115.69–116.58
    (stage 1, epochs 180–199: 115.55–116.84). LR 2e-4 → 1.6e-4: the epoch-196 checkpoint
    had `num_bad_epochs` 6 and scheduler `best` 0.01317253, epochs 196–200 stayed above it,
    so the scheduler cut the LR after epoch 200 (epoch-208 checkpoint: `_last_lr` 1.6e-4,
    `best` 0.01305060, `num_bad_epochs` 2).
  - End estimates: A2 and A3 at ~10.3 min per epoch, 2026-12-10 ~12:05; stage 2 2026-12-12
    ~20:00 (limit 2026-12-13 09:59, ~14 h of margin).
- Decisions:
  - Owner, "ok, pode fazer o push": `6ef4e6a` pushed.
  - Owner, "ok, pode aplicar": the `docs/v3-ablations.md` diff.
  - Owner, "ok, registra no journal no end-session", on the agent's proposal: stage 2
    keeps running until the Q1/Q3 reading of 2026-12-10; if that points to a v4, the
    owner decides whether to cancel it. Agent: the A2/A3 signal puts v3's RMSE_F ceiling
    on the Huber loss, so stage 2 is likely to end near stage 1's RMSE_F; it blocks nothing
    (3 of 4 `sequana_gpu` jobs) and gives model v3 for ID-6, G1 and G2.
- Problems:
  - The morning's push of `6ef4e6a` was cut ("Tool permission stream closed before
    response received"); pushed this session.
  - The agent first told the owner that stage 2's LR had not been reduced; the checkpoint
    shows 1.6e-4 since epoch 201. Corrected in this entry; the reading does not change.
  - The morning's stage-2 end estimate (2026-12-12 ~09:30–10:30) used stage 1's 21 min per
    epoch; stage 2 runs at ~23.9.
- Next:
  - A2 and A3, when ended (~2026-12-10 12:05): register the MACE logs (A2, A3, v1, v3b
    stage 1), `src/training_log.py`, Q1 and Q3 (`docs/v3-ablations.md`); then Q2 (ask
    each job); then whether to cancel stage 2 (owner).
  - Stage 2, when ended: model v3, register, LAMMPS exports, ID-6, G1, G2 (ask each job).

## 2026-12-09 — sdumont — v3 stage 2, A2 and A3 started: start checks pass; smokes registered
- Goal: the start checks of v3 stage 2 (11778591), A2 (11778646) and A3 (11778647); push
  the previous end-of-session commit; the owner-blocked items.
- Done:
  - `/start-session`: clean, 1 ahead of `origin/main` (`e78fe7b` unpushed), 0 behind; no
    pull. The three jobs RUNNING since 2026-12-09 09:59:37 (stage 2 on sdumont8041, A2 on
    sdumont8048, A3 on sdumont8049); the status block had them PENDING (stage 2: Slurm's
    estimate 2026-12-10 18:54).
  - `git push origin main`: `a9f7235..e78fe7b`.
  - Start checks read from the MACE logs, the run dirs and the epoch-0 checkpoints
    (`mace_env`, CPU, login node; a session-scratchpad script lists the
    `pair_repulsion_fn.*` keys of a checkpoint's `model` state dict).
  - Registered `results/mace-a3-smoke/` (11778592, `runs/pb_mace_a2-smoke`, run commit
    `8801091`) and `results/mace-a2-smoke2/` (11778613, `runs/pb_mace_a2-smoke2`, run commit
    `844fc31`): MACE log, `_train.txt`, `run_info.json`, as `mace-v3b-smoke`; `--check` OK.
  - Ledger: 0 rows (no project job ended). Glossary: SWA.
- Results:
  - Stage 2 (11778591), the four checks of `docs/mace-v3.md` (Stage 2) pass:
    1. `Loading checkpoint: MACE_models/pb_mace_v3b_s2_run-1_epoch-196.pt` (10:08:56);
       `restart_latest` returns the epoch of that file as `start_epoch`
       (`mace/cli/run_train.py:864-872`).
    2. Initial head-`Default` evaluation: loss 0.01313886, RMSE_E 5.02 meV/atom, RMSE_F
       115.93 meV/Å; `pt_head` 0.02608599, 140.78 meV/atom, 312.67 meV/Å. Both equal to
       stage 1's epoch-196 lines.
    3. sha256 equal to stage 1's: `mp_finetuning-pb_mace_v3b_s2_run-1.xyz` (and its
       `_combined` copy) `4f52bde28d48…`, `pb_mace_v3b_s2_valid_indices_1.txt`
       `6952456e0be2…`.
    4. Head-`Default` E0s equal to stage 1's; Na differs by 6e-14 eV
       (-242.13192378165266 vs -242.13192378165272).
    - The log warns "No SWA checkpoint found, while SWA is enabled": harmless.
      `restart_latest` first tries an SWA checkpoint (`run_train.py:857`); with none,
      `_get_latest_checkpoint_path` warns and fails, and the `swa=False` fallback
      (`run_train.py:864`) loads epoch 196. The run's config has `swa=False`.
  - A2 (11778646): one head, `Default`; `UniversalLoss(energy_weight=1.000,
    forces_weight=100.000, stress_weight=0.000)`; head-`Default` E0s equal to v3b's;
    initial head-`Default` loss 0.10781424, RMSE_E 10.55 meV/atom, RMSE_F 357.69 meV/Å.
  - A3 (11778647): one head, `Default`; `WeightedEnergyForcesLoss(energy_weight=1.000,
    forces_weight=100.000)`; E0s equal to v3b's (Na differs by 6e-14 eV); initial loss
    8.27271850 (as 11778592), RMSE_E 10.55 meV/atom, RMSE_F 357.69 meV/Å.
  - `pair_repulsion_fn` (ZBL) in both epoch-0 checkpoints: 5 tensors (`c` (4,), `p`,
    `covalent_radii` (119,), `a_exp`, `a_prefactor`).
  - Time: epoch 0 with validation 10:07:19 → 10:17:24 (A2) and 10:07:18 → 10:17:18 (A3),
    ~10.1 min, as the 10.2 min estimate.
  - Monitoring only (not part of ID-8): A2's epoch-0 line equals smoke2's (loss 0.02109544,
    10.49 meV/atom, 131.98 meV/Å): same seed, same result.
  - End estimates from these rates (early stopping, `patience` 40, can end a run sooner):
    A2 and A3 2026-12-10 ~11:30–12:15 (150 epochs; Slurm limit 2026-12-10 21:59); stage 2
    2026-12-12 ~09:30–10:30 at stage 1's 21 min per epoch (204 epochs plus ~48 min of
    metrics; limit 2026-12-13 09:59).
- Decisions:
  - Owner, "ok, pode começar pelos checks".
  - Owner, "ok, enquanto isso pode fazer o push": `e78fe7b` pushed.
  - Owner, "ok, registra os dois smokes": proposal 1 of the previous entry (names
    `mace-a3-smoke` and `mace-a2-smoke2`; the files of `mace-v3b-smoke`).
- Problems:
  - `e78fe7b` (previous end-of-session commit) was not pushed in that session; cause not
    recorded. Pushed this session.
- Next:
  - A2 and A3, when ended: register the MACE logs (A2, A3, v1, v3b stage 1),
    `src/training_log.py`, Q1 and Q3 (`docs/v3-ablations.md`); then Q2 (ask each job).
  - Stage 2, when ended: model v3 (lower head-`Default` loss), register, LAMMPS exports,
    ID-6, G1, G2 (ask each job).
  - Owner: the RDF window proposal (previous entry, proposal 2); the citation of the two
    registered smokes in `docs/v3-ablations.md` (How to run, step 2; diff first).

## 2026-12-09 — sdumont — A2 smoke2 passed; A2 and A3 submitted; RDF window proposal (AIMD curves only)
- Goal: read the A2 smoke2 (11778613); set `--time` and submit A2 and A3; take up the
  items blocked on the owner.
- Done:
  - `/start-session`: clean, in sync with `origin/main` at `a9f7235`; no pull.
  - 11778613 read (Results); its epoch-0 checkpoint read for `pair_repulsion_fn`
    (`mace_env`, CPU, login node).
  - `runs/pb_mace_a2` and `runs/pb_mace_a3` prepared at `a9f7235` (`prep_mace_train.py
    configs/mace/pb_mace_a{2,3}.yaml --partition sequana_gpu --exclude sdumont8042 --time
    1-12:00:00`); their configs differ only in `name` and loss. Jobs 11778646 (A2) and
    11778647 (A3), PENDING at session end.
  - Ledger: row 11778613.
  - First-peak window scan of the 26 AIMD reference RDFs (`results/aimd-rdf-reference/`)
    under candidate rules, with a session-scratchpad script (not in the repo); no MLMD curve
    read.
- Results:
  - 11778613 (A2 smoke2): FAILED 1:0 after 15:01, the job's `rc=124` (5-min margin); no
    resubmission (`--max-chain 0`). One head, `Default`; `UniversalLoss(energy_weight=1.000,
    forces_weight=100.000, stress_weight=0.000)`; head-`Default` E0s equal to v3b's (Na
    differs by 5.7e-14 eV); initial head-`Default` loss 0.10781424, RMSE_E 10.55 meV/atom,
    RMSE_F 357.69 meV/Å, as v3b. The four smoke checks of `docs/v3-ablations.md` pass.
  - Time: epoch 0 ended before the cut, 1277 batches plus validation in 610 s (09:37:31 →
    09:47:41); mean 0.438 s per batch in `_train.txt`; setup 4.8 min (11778592: 8.1 min).
    11778592 (MSE) at its cut: 891 batches in 412 s wall, 0.462 s per batch: same cost.
  - Smoke2 epoch-0 log line (monitoring only; not part of ID-8): loss 0.02109544, RMSE_E
    10.49 meV/atom, RMSE_F 131.98 meV/Å.
  - `pair_repulsion_fn` (ZBL) in the smoke2 epoch-0 checkpoint: 5 tensors (`c`, `p`,
    `covalent_radii`, `a_exp`, `a_prefactor`), as in v3b's epoch-196 checkpoint.
  - `--time` estimate for A2 and A3: setup ≤ 8 min + 150 × 10.2 min ≈ 25.4 h + final
    metrics ≤ 48 min (v3b; v1 6.5 min) ≈ 26.5 h. `1-12:00:00` (36 h) leaves ~35%, like v3b
    stage 1 (~74 h in 4 days). The job keeps 15 min of margin (`MARGIN=900`) and resubmits
    itself at most twice.
  - Slurm limits (`sacctmgr`, account acmes): `sequana_gpu` MaxJobs 4, MaxSubmit 24;
    `sequana_gpu_dev` 1 and 1. Stage 2, A2 and A3 make 3.
  - 11778591 (v3 stage 2): PENDING (Priority); Slurm's estimated start 2026-12-10T18:54:29.
  - RDF window scan (AIMD curves only; proposal, no decision):
    - Extra condition "a maximum or minimum counts only if it is the extreme of the 5-bin
      running mean within ±0.1 Å (5 bins)": the 7 defective pairs get a first-shell
      window (cubo222 N-H: the "peak" at 1.77 Å has g 0.004 ± 0.002; window 2.89–3.25 Å);
      14 of 26 pairs unchanged.
    - r_c moves in 5 more pairs: cubo222 O-O 3.21 → 3.45, interface-1 O-O 3.23 → 3.37,
      cubo-puro Na-C 3.39 → 3.47, cubo222 Na-N 3.31 → 3.35, cubo222 Fe3-O 2.65 → 3.39
      across a g = 0 plateau (n 0.374626 → 0.375000).
    - interface-1 Na-N has a shallow minimum: r_c 3.39 / 3.61 / 3.89 Å with ±0.1 / ±0.2 /
      ±0.3 Å.
    - A wider running mean alone (11 bins) leaves interface-1 Na-C on the peak (2.89 /
      2.91 Å).
- Decisions:
  - Owner, "ok, pode começar pelo smoke2": smoke2 read.
  - Owner, "ok, prepara e submete os dois", on the agent's `--time 1-12:00:00` for both
    (from the smokes; equal for both, so equal compute): 11778646, 11778647.
  - Owner, "ok" (no item named) to the agent's offer to take up another item: the agent
    chose the two owner-blocked items and proposed (no answer by session end):
    1. register 11778592 as `mace-a3-smoke` and 11778613 as `mace-a2-smoke2` (log,
       `_train.txt`, `run_info.json`, as `mace-v3b-smoke`): the setup facts cited in
       `docs/v3-ablations.md` live only in `runs/` on `/scratch`;
    2. the ±0.1 Å extremum condition above; ADR-0019 (analysis method) and a new claim
       ID-10 with ID-3's rule and the new window, for the v2 MLMD; ID-3 withdrawn unread
       (as ID-5); the epoch-71 preview verdicts stay as read; the `src/rdf_compare.py` diff
       (`first_peak_window`) with a test shown before it is applied.
- Problems:
  - The first 2026-12-09 entry gives 11778592 as "667 batches in 304 s": a reading taken
    while it ran. Its `_train.txt` at the cut holds 891 batches (412 s wall); the same
    ~0.46 s per batch, so the estimate stands.
  - The status block asked to register the smokes "as `mace-v3b-smoke`": that name is the
    v3b smoke of 2026-11-30 (registered 2026-12-02); new names proposed.
- Next:
  - 11778646 and 11778647, when they start: one head, the loss line, E0s and the initial
    evaluation (first ~10 min); `pair_repulsion_fn` in their epoch-0 checkpoints (~20 min).
  - 11778591, when it starts: the four checks of `docs/mace-v3.md` (Stage 2).
  - Owner: proposals 1 and 2 above.

## 2026-12-09 — sdumont — v3 stage 2 queued; v3b trained with MACE's Huber loss: A2 corrected, A3 and ID-9 added; log reader
- Goal: check the jobs after v3 stage 1; submit stage 2 and the A2 smoke; write the log
  reader of the ablation rule; log the 2026-12-08 session.
- Done:
  - Session of 2026-12-08 (closed without `/end-session`; logged here): `8801091`, the
    stage-2 rule applied (head-`Default` best loss of epochs 160–199 1.71% below that of
    120–159, so stage 2 runs), `configs/mace/pb_mace_v3b_s2.yaml`, `docs/v3-ablations.md`
    with pending claim ID-8, `configs/mace/pb_mace_a2.yaml`; `runs/pb_mace_v3b_s2`
    prepared at `8801091`, not submitted.
  - Jobs: 11778591 (v3 stage 2, `runs/pb_mace_v3b_s2`, `sequana_gpu`, 4 days; PENDING at
    session end); 11778592 (A2 smoke, `runs/pb_mace_a2-smoke`, `sequana_gpu_dev`);
    11778613 (A2 smoke2, `runs/pb_mace_a2-smoke2`, at `844fc31`; RUNNING at session end).
  - `3b963f0`: `src/training_log.py` (R(run, N) of the ablation rule, single- and
    multihead MACE logs; refuses an unparsable validation line and a repeated
    (epoch, head)) with `tests/test_training_log.py` (5 tests); the TODO(agent) of
    `docs/v3-ablations.md` closed; ledger row 11767081. Suite: 207 OK (19 skipped) with
    the system python 3.6.8, 207 OK in `mace_env`.
  - `844fc31`: A2 with `loss: universal`, `huber_delta: 0.01`;
    `configs/mace/pb_mace_a3.yaml` (the first A2 config, MSE); ID-8 correction note and
    four-factor limit; claim ID-9 (pending); G typo fixed (16.61 → 16.62); smokes on the dev
    partition with `--max-chain 0`.
  - Ledger: rows 11767081 and 11778592. Glossary: Naive fine-tuning, Universal loss.
- Results:
  - 11767081 (v3 stage 1): COMPLETED 0:0, 2026-12-07 05:43 (3-00:58:27); best epoch 196,
    head-`Default` valid RMSE_F 115.93 meV/Å, RMSE_E 5.02 meV/atom (MACE log).
  - `src/training_log.py` on the logs reprints the ID-8 references: v1 R(·, 120) 107.59,
    R(·, 150) 99.83 (epoch 149); v3b 116.80 and 116.45 (epoch 145); v3b initial 10.55 meV,
    357.69 meV/Å, best epoch 196 (loss 0.01313886, 115.93); v2 best epoch 390, 73.48.
  - 11778592 (A2 smoke with `loss: weighted`, now A3's config): one head, `Default`;
    head-`Default` E0s equal to v3b's (Na differs by 6e-14 eV); initial head-`Default`
    RMSE_E 10.55 meV/atom and RMSE_F 357.69 meV/Å, as v3b; 667 batches in 304 s, ~0.46 s
    per batch, ~10 min per epoch. Cut before the end of epoch 0: no epoch value exists.
  - **v3b's loss was not its configured one.** MACE 0.3.15 sets `args.loss = "universal"`
    in multihead mode (`mace/cli/run_train.py:383`): v3b's log has
    `UniversalLoss(energy_weight=1.000, forces_weight=100.000, stress_weight=0.000)`
    (Huber, `huber_delta` 0.01), the A2 smoke `WeightedEnergyForcesLoss(...)`; initial
    head-`Default` loss 0.10781424 (v3b) vs 8.27271850 (smoke) at equal RMSEs. v3b's lr
    (2e-4) and EMA (0.99) were kept by `force_mh_ft_lr: True` (param groups at 2e-4); its
    "setting learning rate to 0.0001" line is printed either way.
  - Hypothesis, no claim (ID-9 tests it): Huber at 10 meV/Å is close to L1 for ~100 meV/Å
    force errors, which fits v3b at 150 epochs: MAE_F 35.27 vs v1 41.45, RMSE_F 116.45 vs
    99.83 (`docs/v3-ablations.md`), the excess in the worst frames (journal 2026-12-06).
- Decisions:
  - Owner, 2026-12-08, "ok, Default": the stage-2 rule read on the head-`Default` loss
    (`docs/mace-v3.md`, Stage 2).
  - Owner, "ok, submete os dois": 11778591 and 11778592.
  - Owner, "ok, pode começar" and "ok, pode aplicar os dois diffs": the log reader, the
    ledger row, the doc's TODO(agent) (`3b963f0`, owner "ok, pode commitar").
  - Owner, "ok, prepara os diffs", then "sim" on the diff (`844fc31`): A2 keeps v3b's loss
    (`universal`), a config correction before any A2 epoch was read (ID-8's rule
    unchanged); A3 (MSE) with ID-9, rule fixed before any A2 or A3 epoch was read. Agent:
    otherwise A2 changes two factors (replay and loss) and a Q1 "yes" could come from the
    loss; replay with MSE cannot be tested without patching MACE.
  - Owner, "corrija", on the agent's proposal to move ID-8's "no" bound from 110.91 to
    110.92: the agent found its own error (the typo was G, 116.45 − 99.83 = 16.62, not
    16.61; both bounds were computed with 16.62) and proposed the G fix instead; owner
    "sim".
  - Owner, "sim, submete o smoke2": 11778613.
- Problems:
  - 11778592: `mace_run_train rc=124` at 09:25:31 (the job's 5-min margin of the 20-min
    limit; ~7.5 min setup, ~10 min per epoch), then `wall time reached: resubmitting
    (chain 1 of 2)` and `sbatch: error: AssocMaxSubmitJobLimit` (`sequana_gpu_dev`: one job
    at a time). Root cause: the doc estimated ~5 min per epoch from v3b's time scaled by
    configurations (v3b's replay batches are small); smokes now use `--max-chain 0`.
  - The 2026-12-08 session ended without `/end-session` (no journal entry, commit
    unpushed).
  - The agent's first ID-8 bound fix was wrong (computed with the typo'd G); caught before
    it was applied.
  - The session moved to another login node mid-way; `/tmp` is node-local, so the
    scratchpad proposals were lost and rebuilt. `cp` is aliased to `cp -i` in this shell
    (non-interactive: no overwrite); `command cp` works.
- Next:
  - 11778613: the smoke2 checks (`UniversalLoss`, initial loss 0.10781424, E0s, time per
    batch); then A2 and A3 on `sequana_gpu`, `--time` from the smokes (ask); their
    epoch-0 checkpoints for `pair_repulsion_fn`.
  - 11778591: the four checks of `docs/mace-v3.md` (Stage 2) in its first ~15 min.

## 2026-12-06 — sdumont — v3 epoch-71 preview read (S-yes; RDFs framework yes, water and Na inconclusive); RDF window defect; v3 plateau vs v1
- Goal: check the jobs; finish and read the v3 epoch-71 preview on interface-1
  (`docs/mace-v3.md`, "Best-checkpoint preview"); discuss the G1 limit, a paper on cubo222 and
  the interface, and how to find the source of v3's higher force error.
- Done:
  - Session of 2026-12-05 (closed without `/end-session`; logged here): `7f6e324` (preview
    config, reading fixed in `docs/mace-v3.md`); `322a76c` (epoch-71 valid eval and the
    conversion record registered); jobs 11772856 (valid eval), 11772867 (LAMMPS = MACE check)
    and 11772917 (MLMD, 5 replicas). The approvals of those jobs were not logged.
  - Sync: `git rebase origin/main` (owner "ok"), undone with `git reset --hard 322a76c` and
    merge `c9fca8a` (owner "ok"); see Problems.
  - `563bbea`: `src/rdf_compare.py --systems` (only the named AIMD systems; a name not in
    AIMD_DIR is refused) with a test; `configs/rdf/mlmd_pb_mace_v3b_ep71_interface1.json`.
    Suite: 202 tests OK in `mace_env`, 202 OK (19 skipped) with the system python.
  - Step 4 on the login node: `src/rdf.py` (13 s) → `runs/mlmd-v3b-ep71-interface-1-rdf`;
    `src/rdf_compare.py ... --replicas 5 --systems interface-1` →
    `runs/mlmd-v3b-ep71-interface-1-compare`.
  - Figure `runs/mlmd-v3b-ep71-interface-1-compare/rdf_compare_interface-1.{png,pdf}`
    (g(r) and n(r) per pair, AIMD vs replicas and mean, r_c, verdicts), from a script in the
    session scratchpad (not in the repo).
  - Registered: `results/mlmd-v3b-ep71-check/`, `results/mlmd-v3b-ep71-interface-1/`,
    `results/mlmd-v3b-ep71-interface-1-compare/` (owner: "Os 3, como proposto").
  - Ledger: 3 rows added (11772856, 11772867, 11772917); 1 ended job outside the project
    skipped (11761928, alcl3-urea-mlmd).
  - Glossary: Ablation, First-peak window, Preview.
- Results:
  - 11767081 (v3 stage 1): running; head Default RMSE_F 116.23 meV/Å at epoch 143, lowest
    116.04 at epoch 134; the scheduler state in the epoch-153 checkpoint has `_last_lr` 2e-4
    (never reduced), `num_bad_epochs` 7.
  - Preview step 1 (11772856): all-atom RMSE_F 117.571 meV/Å = the epoch-71 log value: pass.
    Step 2 (11772867): dE 5.952e-11 eV/atom, max dF 1.020e-08 eV/Å, 4.302 timesteps/s: PASS.
  - Step 3 (11772917): 5 of 5 replicas DONE (5500 steps, 551 frames each; no lost atoms, no
    nan/inf): **S-yes** (v2 on interface-1: 3 of 5 unstable). Loop time 1052.59–1079.69 s per
    replica (5.09–5.23 timesteps/s). Sanity only: mean T 345.9–354.0 K (steps ≥ 500).
  - Step 4 (`results/mlmd-v3b-ep71-interface-1-compare/verdicts.tsv`): framework **yes**
    (Fe2-C, Fe3-N, C-N), water **inconclusive** (O-H yes; O-O, Fe3-O, N-H inconclusive), Na
    **inconclusive** (Na-C, Na-N, Na-O). Outcome row "S-yes and any group no or
    inconclusive": G1 stays; nothing else changes. No group is "no".
  - RDF rule defect: in 7 of 26 AIMD reference pairs the first-peak window ends 0.02–0.04 Å
    after the smoothed maximum (interface-1 N-H, Na-C, Na-N, Na-O; cubo222 N-H, Na-C, Na-O):
    r_c sits on the peak, set by noise, so r1 and n1 there do not measure the first shell.
    The Na group of this preview carries no information; ID-3 uses the same rule.
  - v2 → v3 (epoch 71), valid split, force RMSE (MAE) in meV/Å
    (`results/pb-mace-v2-valid/`, `results/pb-mace-v3b-ep71-valid/`): all 73.5 → 117.6
    (31.5 → 36.8); without Na atoms 47.2 → 103.8; Fe 89.2 → 204.5, N 73.7 → 182.2, O 41.5 →
    99.4, C 41.4 → 44.1, H 19.3 → 15.6, Na 390.1 → 393.6; cubo222 99.8 → 181.2; vacancy types
    RMSE 2.0–3.6×, MAE ≤ 1.5×. Dropping the 20 worst frames: 117.6 → 103.3.
  - Equal epochs, head Default valid RMSE_F (training logs): v1 113.8 / 111.6 / 109.6 / 100.0
    / 87.3 at epochs 40 / 70 / 100 / 150 / 190; v3b 118.3 / 117.6 / 116.6 at 40 / 70 / 100,
    116.2 at 143; v2 (v1 continued) 73.48 at 390. v3 is ~5% above v1 up to epoch 70, then
    stalls while v1 keeps improving.
- Decisions:
  - Owner, "ok par reset+merge": undo the rebase; agent: when the clone diverges, merge, not
    rebase, because runs record the commit hash.
  - Owner, "sim, ok para o systemas e para rodar no login node", then "ok" on the diff:
    `--systems` and the RDF config (`563bbea`); RDFs of the preview on the login node.
  - Owner, on the figure: the RDF comparisons are "muito boas", the differences small.
  - G1: the owner asked why not 120 meV/Å; agent: G1 was a non-regression guard (1.1 × v2,
    fixed 2026-11-29), and a limit chosen after seeing 116 is fitted to the result
    (ADR-0013); G1 unchanged. A better accuracy rule can be fixed for a new model before it
    is trained.
  - Owner, "ok. para esse plano, vamos esperar": ablations, after 11767081 ends: A2 (naive
    fine-tuning, MP-0b3 medium with its ZBL, `estimated` E0s, scheduler as v3, same data,
    150 epochs; one smoke epoch first) and A1 (replay, `weight_pt_head` 0.1, else v3b, 150
    epochs; only if A2 is unstable); reading fixed in an experiment doc before any run; each
    job asked. Agent: 40-epoch runs would not separate the protocols (v1 was at 113.8 at
    epoch 40).
  - Dataset: the owner would add "todos os subsistemas que temos" (some were removed for
    the Na errors); agent: v1–v3 already train on all 20 config types of `consolidado`, Na
    frames included (the removal was in the legacy `pb_t2A2`); the dataset stays fixed in
    the ablations; other subsystems, if any, wait for the owner's list.
  - Paper (no decision): agent's view: cubo222 dynamics feasible (~196 ps/day per V100,
    C5 bench), the 3×3 slab not for dynamics (~42 ps/day); a paper needs DFT single points
    on MLMD frames (out of scope now), ns stability, the window fix and short-time dynamics
    vs AIMD.
- Problems:
  - The rebase rewrote `7f6e324` and `322a76c`, which three runs' `run_info.json` and
    `results/pb-mace-v3b-ep71-conversion/PROVENANCE.json` record; undone before any push
    (both are in the history again). Root cause: the agent proposed the rebase without
    checking the recorded hashes.
  - `src/rdf_compare.py` walked every AIMD system and refused a one-system MLMD run
    ("missing MLMD files"); fixed by `--systems` (`563bbea`).
  - The 2026-12-05 session ended without `/end-session` (no journal entry, commits unpushed).
  - The RDF first-peak window defect above (agent's rule, 2026-11-19); ID-3 held until the
    owner decides.
- Next:
  - When 11767081 ends (~2026-12-07): the stage-2 rule, register, LAMMPS export float64 and
    float32, ID-6, G1, G2 (ask each job).
  - Experiment doc for A2/A1 with the reading fixed; A2 smoke epoch (ask).
  - Owner: the RDF window fix (a new claim) before ID-3; the list of other subsystems; which
    run "nem chegou a evoluir".

## 2026-12-04 — neumann — session recap; neumann queue read (no pb-mace jobs)
- Goal: start-of-session recap on neumann; check which of the owner's jobs run on neumann.
- Done:
  - `/start-session`: clone in sync with `origin/main` at `dc9b005`, no pull; the 11
    registered results pass their checksums; no purge rule on neumann.
  - Queue read (owner's request, read-only): 39 jobs of the owner, none of pb-mace.
  - Ledger: `cost_ledger.py add` added 0 rows (since 2026-11-29); 51 ended jobs outside the
    project skipped.
- Results: none.
- Decisions: none.
- Problems: v3 stage 1 (11767081) runs on SDumont and cannot be seen from neumann; its state
  is unknown here.
- Outside the project (same session): the zn-proton queue holds dependency chains whose
  first job waits on a failed job, and one CP2K job runs on n09; reported to the owner,
  nothing touched. No pb-mace file changed.
- Next:
  - SDumont: check 11767081 and follow the Now list.
  - neumann: the owner chooses between the ID-7 analysis script with tests (agent's
    proposal) and the isolated-H2O check (one CP2K job, ask first).

## 2026-12-02 — sdumont — C3 decided (B); C5 decided (medium, slab 3×3 in float32); v3 training queued
- Goal: read the C3 smoke runs by their rule, fix the training length, check the v3 model
  in LAMMPS (C5) and start the full v3 training.
- Done:
  - `2896867`: C3 decided by its fixed rule: B (`E0s: "estimated"`); smoke results
    registered (`results/mace-v3b-smoke/`, `results/mace-v3a-smoke2/`); stage 1 = 200
    epochs with a continuation rule fixed before training (`docs/mace-v3.md`, Epochs).
  - `4e2023c`, `1ad6b49`, `cc33bb4`: MLMD check configs for C5 (ID-3 systems and 4×4 slab;
    float32 export; 3×3 slab in float64).
  - C5 jobs on `sequana_gpu_dev`: 11766850 (`runs/mlmd-v3b-check`), 11766959
    (`mlmd-v3b-check-3x3`), 11766963 (`mlmd-v3b-check-f32`), 11766975 (`mlmd-v3b-dd4-test`,
    hand-made, 4 GPUs) and 11767064 (`mlmd-v3b-mem3x3-test`, hand-made; its PASS criterion
    fixed in `run_info.json` before the run).
  - `93b63c4`: C5 decided; ADR-0018 accepted; ID-5 withdrawn before any run, ID-7 (the
    same rule on the 3×3) added; `docs/slab-thick.md` changed to the 3×3.
  - Job 11767081: v3 stage 1 (`runs/pb_mace_v3b`, prep at `93b63c4`, `sequana_gpu`, 1
    V100, 4 days), pending at the end of the session.
  - Registered: `results/mlmd-v3b-check/`, `results/mlmd-v3b-check-f32/`,
    `results/mlmd-v3b-mem3x3-test/`.
  - Ledger: 7 rows added (11763961, 11763962, 11766850, 11766959, 11766963, 11766975,
    11767064); 0 ended jobs outside the project skipped.
- Results:
  - C3 (`results/mace-v3b-smoke/`, `results/mace-v3a-smoke2/`): initial RMSE_E per atom A
    430.06 meV (not admissible, limit 400), B 10.55 meV; B wins.
  - C5 (`docs/mace-v3.md`, Results, C5): LAMMPS = MACE PASS on cubo-puro, cubo222 and
    interface-1 in float64, at 5.390, 2.273 and 3.081 timesteps/s (v2: 17.955, 4.871,
    7.013). The float32 export on interface-1: dE 2.763e-6 eV/atom, max dF 1.258e-4 eV/Å,
    3.648 timesteps/s. The 3×3 slab (3699 atoms) in float32 on one V100: PASS, peak 23 940
    MiB ≤ 29 491 MiB (90%), 0.486 timesteps/s.
- Decisions:
  - Owner, "sim, aplica": `max_num_epochs` 200 (stage 1) and the stage-2 rule (1%).
  - Owner, "sim pra todos": the three C5 memory and speed tests.
  - Owner, "pode submeter" after the 90% criterion was explained: test 11767064.
  - Owner, "sim, prossiga": C5 = keep the medium model; slab 3×3 in float32 on one GPU;
    ID-6 in float64 as ID-3 (agent: the medium model fits neither slab in float64; a small
    foundation would mean an older release and redoing C2/C3).
  - Owner, "ok. aplica, commita e submeta": the docs diff, commit `93b63c4` and job
    11767081, with `--time 4-00:00:00` (agent: 200 × 20–22 min ≈ 67–73 h plus the
    post-training metrics; one job instead of a chain).
  - Owner: register the three C5 results above; the two failed tests stay in the journal.
- Problems:
  - 11763961, 11763962 (smoke runs): FAILED, `rc=124`. `timeout` cut the post-training
    `train_pt_head` inference after the models were saved; the full run gets ~20 h of
    margin.
  - 11766850: the 4×4 slab in float64 ran out of GPU memory ("Tried to allocate 7.01 GiB
    … this process has 31.16 GiB memory in use").
  - 11766959: the 3×3 slab in float64 ran out of memory ("Tried to allocate 1.84 GiB …
    30.36 GiB in use"). The agent's estimate of 21–24 GB was wrong.
  - 11766963: the 4×4 slab in float32 ran out of memory ("Tried to allocate 9.34 GiB …
    28.63 GiB in use").
  - 11766975: "slurmstepd: error: pmijobid missing in fullinit command" at MPI_Init.
    LAMMPS was started through `bash -c` inside `srun --mpi=pmi2`; the direct launch was
    not tried.
  - 11767064: the 3×3 in float64 ran out of memory even with
    `expandable_segments:True` (28.08 GiB allocated, 10.51 GiB more requested). The
    float64 Python eval of the 3×3 ran out of memory too, so the 3×3 has no LAMMPS = MACE
    comparison yet.
  - `prep_mlmd.py` refuses `replicas: 1`, even with `--check`; fixed in the config
    (`1ad6b49`).
- Next:
  - When 11767081 ends: the stage-2 rule, register, LAMMPS export in float64 and float32,
    then ID-6, G1 and G2 (ask before each job).
  - Before the slab production: a float32 eval comparison of the 3×3, the 3×3 production
    config, and the ID-7 analysis script with tests.

## 2026-12-02 — neumann — v3 isolated-atom E0s (C3), logged
- Goal: compute the isolated-atom E0s for v3 (C3, `docs/mace-v3.md`) and send them to
  SDumont; this entry logs that work of 2026-11-29, which had no neumann entry.
- Done:
  - `187a649`: `scripts/prep_isolated_e0s.py` (inputs from the qz label input) and
    `src/isolated_e0s.py` (analysis with checks fixed before the runs).
  - `6bd3e4b`: C3 decided by measurement, with the rule fixed before the smoke runs; U
    analysis.
  - 4428: cancelled before it started (queued on EPYC_9734).
  - 4429 (labels' OT SCF): stalled, then collapsed on the isolated C atom; cancelled with
    the owner's ok.
  - SCF tests (`cb68218`, `537b9a5`): 4430 (2PNT) and 4431 (3PNT) hit their 1 h limit;
    4432 (FULL_ALL) hit its 2 h limit. Their lowest 15 Å energies became the reference
    energies.
  - Final settings (`9e8eae1`): OT CG + LINESEARCH 3PNT, FULL_ALL with ENERGY_GAP 0.001,
    EPS_SCF 1e-5. Stage A 4433 (15 Å) and stage B 4434 (18 Å, restart from the 15 Å
    wavefunctions): COMPLETED.
  - Na shift 4435: COMPLETED, after `3f4f48e`. `--grid-from` was needed because the labels'
    PRINT_LEVEL LOW prints no grid; a RUN_TYPE NONE probe gave 240 points.
  - `aaad003`: `data/v3-e0s/` (E0s.json, info.json, SHA256SUMS) and
    `data/v3-e0s-bundle.tar` (sha256 `09e40d58…`) with the SDumont brief. The owner carried
    it; SDumont checked it (journal 2026-11-30).
  - Ledger: rows 4428–4435 in the commits above; `cost_ledger.py add` today added 0 rows
    (29 jobs outside the project skipped).
- Results (`data/v3-e0s/info.json`):
  - All six elements pass at their lowest multiplicity: H 2, C 3, N 4, O 3, Na 2, Fe 5.
  - Box check (18 Å minus 15 Å): at most 0.0754 meV (Na); Fe 0.0612.
  - Reference checks, tolerance 0.1 meV: C +0.0227, O +0.0001, Fe +0.0686 meV.
  - Reported only:
    - E(Fe with U) − E(Fe) = −99.3 meV at both boxes;
    - Na moved by half a grid spacing (240 points, 15 Å): +18.74 meV.
  - Cost: 8 jobs, 463.3244 core-hours (ledger).
- Decisions (owner, 2026-11-29):
  - "vamos de 2": C3 settled by two smoke runs, explicit vs estimated E0s.
  - Fe without U; the U run is reported only.
  - "ok. vamos com 1e-5": EPS_SCF.
  - "ok para as duas": stage B and the Na shift.
- Problems:
  - 4429: the labels' OT settings stall or turn unstable on open-shell atoms (root cause
    of the SCF tests).
  - The Na shift prep found no grid in the labels' output (PRINT_LEVEL LOW); fixed with a
    probe (`3f4f48e`).
  - The analysis raised a KeyError when an atom had no usable point; fixed, its E0 is now
    None.
- Outside the project (same session, 2026-11-30): two literature reviews in
  `pb-mace-store/reports/` (battery eutectics for MLMD; proton transfer in Zn liquids) and
  the new repo `zn-proton`. No pb-mace file changed.
- Next:
  - SDumont: the C3 verdict from smoke B (11763961) and the A repeat (11763962).
  - Agent's proposal, ask first: an isolated H2O at the label settings, to compare
    E − ΣE0 with the known atomization energy. The water at −4.08 eV/atom (SDumont,
    2026-11-30) is the open question.
## 2026-11-30 — sdumont — v3 E0s received; prep and configs; smoke A cut on dev (A inadmissible); smokes queued
- Goal: bring in the v3 E0s, finish the v3 setup (G1 reference, prep script, configs, claim
  ID-6) and run the C3 smoke runs.
- Done:
  - `/start-session`: clean, 8 behind; `git pull --ff-only` to `aaad003` (neumann E0 work,
    `187a649..aaad003`; no neumann journal entry or status update for it).
  - `v3-e0s-bundle.tar` (owner, scp 05:39), sha256 `09e40d58…b81e`. Copied to `data/` and
    `v3-e0s/` extracted with `--keep-old-files`; `sha256sum -c` OK; the brief read from the
    tar.
  - G1 reference (owner: "segue com o pass1, tal como sugerido"): registered
    `results/pb-mace-v2-valid/` (`errors/*`, `run_info.json`; `--check` OK); `docs/mace-v3.md`
    points G1 to it.
  - `1cb32a6` `scripts/prep_mace_train.py`:
    - an `E0s` JSON value is a checked data file;
    - offline replay: `replay_cache_file` is linked as `<run>/cache/mace/mp_traj_combinedxyz`,
      and the job exports `XDG_CACHE_HOME`;
    - it refuses any other `pt_train_file` and a missing pair.
    - Tests: the new ones fail on the old script (3) and pass on the new. Suite 201 OK
      (`mace_env`), and 201 OK with 18 skipped under `/usr/bin/python3` 3.6.8.
    - Built in a scratchpad sandbox and the diff shown first (owner: "aplicar e roda tudo").
  - `eb72b78`:
    - `configs/mace/pb_mace_v3a.yaml` (A, E0s JSON) and `pb_mace_v3b.yaml` (B, `estimated`);
    - claim ID-6 (pending) in `docs/claims.md`;
    - `docs/mace-v3.md`, configs and smoke runs.
    - MACE's `build_default_arg_parser` and `check_args` read both configs with no notes.
  - Smoke A on dev (owner: "submete"): job 11763956, `runs/pb_mace_v3a-smoke`
    (`sequana_gpu_dev`, 20 min, `--max-chain 0`, `--epochs 2`). It was cut by `timeout` after
    15:01 (`rc=124`, FAIL marker).
  - Smokes on `sequana_gpu` (owner: "sim, submeta. nao, prefiro que repita A"), at `eb72b78`,
    01:30:00, `--max-chain 0`, `--epochs 2`: 11763961 `runs/pb_mace_v3b-smoke` and 11763962
    `runs/pb_mace_v3a-smoke2`. PENDING (Priority) at the session end.
  - Ledger: +1 row (11763956 FAILED, 901 s). Glossary: force_mh_ft_lr.
- Results:
  - E0s (eV, `data/v3-e0s/E0s.json`): H −12.6261, C −146.3744, N −265.9252, O −431.6016,
    Na −1283.6448, Fe −3357.3545.
    - Sanity check on `train.xyz`, (E − Σ E0)/N per config_type, medians: water −4.08,
      interfaces −4.93, vacancy −5.14, cubo222 −5.72, cubo-puro −6.00 eV/atom (spread
      ~0.01 within a type).
    - Water at −4.08 eV/atom means ~12.2 eV per molecule. Agent's hypothesis, not a test:
      the SR bases describe the lone atoms worse, which inflates E_int.
  - G1 threshold: 80.82 meV/Å = 1.1 × 73.476 (v2, all 320 valid frames).
  - Smoke A, 11763956 (sdumont8046):
    - heads `Default` and `pt_head`; our E0s from the JSON; pt_head E0s from the foundation;
    - replay of 1066 filtered + 8934 random configurations, split 9000 / 1000;
    - lr 0.0002 and EMA 0.99 applied (the log's "setting learning rate to 0.0001" line is
      printed unconditionally);
    - 11554 updates for 2 epochs;
    - start-up 5.5 min (replay read and filter ~1.2 min), initial evaluations ~1.5 min;
    - 2346 steps at 0.197 s mean, so ~20.5 min per epoch (estimate);
    - GPU memory 23.7 GB; `sacct` MaxRSS 9.26 GB; TotalCPU 23:34 in 15:01.
  - **C3 metric 1, variant A** (initial evaluation on `valid.xyz`, head `Default`):
    RMSE_E_per_atom 430.06 meV, RMSE_F 357.69 meV/Å (pt_head: 90.85 meV, 96.09 meV/Å).
    - By the fixed rule (admissible below 0.4 eV/atom), **A is not admissible**.
    - The C3 verdict waits for B.
  - Queue (`sinfo`, `sprio`):
    - `sequana_gpu` has 83 nodes: 49 alloc, 19 mix, 15 drain or down; 133 jobs pending;
    - 17 mix nodes have all 4 GPUs busy; `sdumont8071` and `sdumont8094` each have 2 free
      GPUs but only 4 free CPUs;
    - our priority is 14785.
  - Full v3 cost, agent's estimate: ~20.5 min per epoch, ~5.5× v2's 223 s, so up to ~137 h
    for 400 epochs before early stopping.
- Decisions (owner):
  - "ok, vamos testar assim, senao retornamos ao seu plano original": the ID-6 and doc
    diffs, `force_mh_ft_lr: True`, `max_num_epochs: 400`, and the dev attempt first.
  - "submete" (dev). "sim, submeta. nao, prefiro que repita A" (B and A again on
    `sequana_gpu`).
  - "nao, deixa como está. esperando na fila até que entrem": no cancel, and no
    `scontrol update` to 4 CPUs (which would fit the 2 free GPUs).
- Problems:
  - Found in the MACE source before any run:
    - a replay given as a file path is read with our `REF_*` keys (avoided by the cache
      route);
    - multihead without `force_mh_ft_lr` silently sets lr 1e-4 and EMA 0.99999.
  - One epoch (~20.5 min) is longer than the 15 min usable in a dev job. Chaining dev jobs
    cannot work: MaxSubmitJobs is 1, and checkpoints are written once per epoch.
  - The owner's shell aliases `cp` to `cp -i`: a sandbox copy waited on a prompt (task
    stopped; `command cp -f` used).
  - Running `tests/test_prep_mace_train.py` alone fails on its import order (it already did
    before); the full suite is fine.
- Next:
  - SDumont, when 11763961/62 end:
    - the C3 rule (A not admissible; B's initial RMSE and final validation loss);
    - the reported-only items;
    - `pair_repulsion_fn` in the saved model;
    - then the full v3 training plan and its cost (ask), and ID-6.
  - neumann: a journal entry and status for the E0 work.

## 2026-11-29 — sdumont — v3 files verified; C2 closed; replay route fixed; E0s brief
- Goal: receive and check the v3 foundation and replay files; close C2; record the facts
  (step 1); write the isolated-atom E0 brief for neumann.
- Done:
  - Owner's download on the laptop and `scp` to `/scratch/acmes/eudes.fileti3/` (10:24–10:31).
    `sha256sum -c` against the laptop's `SHA256SUMS`: OK for both. Copied (originals kept)
    to `data/foundation/v3/mace-mp-0b3-medium.model` and `data/replay/mp_traj_combined.xyz`,
    each with its own `SHA256SUMS` (re-checked OK) and `SOURCE.txt`.
  - MP-0b3 inspected on CPU; replay file counted; MACE source read for the replay route
    (Results).
  - Step 1 (owner: "sim. segue com o passo 1"): `docs/mace-v3.md` (Facts, C1, C2) and
    ADR-0018 (approval and check) updated; still Proposed (C3 open).
  - `data/neumann_brief_v3_e0s.md` (outside git): the isolated-atom E0 calculations for
    neumann, the checks fixed before the runs, and what comes back.
  - Ledger: 0 rows (no job). Glossary: Isolated-atom E0s, Replay cache.
- Results:
  - sha256: `mace-mp-0b3-medium.model` `2f2be696…b012`, `mp_traj_combined.xyz`
    `f4b49a2b…34a2`.
  - MP-0b3 medium: `ScaleShiftMACE`, `pair_repulsion_fn` = `ZBLBasis`, so
    `pair_repulsion` True in a fine-tuned model. Hidden irreps `128x0e+128x1o`, max_ell 3,
    correlation 3, 2 interactions, r_max 6.0, Agnesi transform, float64, 9,063,204
    parameters. It covers H, C, N, O, Na and Fe (89 elements).
  - Replay: 145,923 configurations. 1066 (34,724 atoms) contain only our six elements,
    which is what `combinations` keeps. With `num_samples_pt` 10000, the selection pads with
    8934 random configurations; FPS is not reached.
  - Replay route: a file path makes the pt_head read our `REF_*` keys (`run_train.py:239`),
    which the replay lacks, and skips filter and padding. `--pt_train_file mp` reads
    `energy` / `forces` and filters, and works offline from the replay cache
    (`$XDG_CACHE_HOME/mace/mp_traj_combinedxyz`). The filter needs `--atomic_numbers`.
- Decisions (owner):
  - "sim" to C1-b, `num_samples_pt` 10000 with `filter_type_pt combinations` (agent's
    proposal: all 1066 own-element configurations plus 8934 random ones, ~+67% atoms per
    epoch).
  - C2 closed on the file check: `mace-mp-0b3-medium.model`.
  - Open (C3): U on the isolated Fe (agent: none; U is tied to the Fe(III) site and MACE
    has one Fe E0), the box sizes, and the multiplicity scan (brief).
- Problems:
  - The replay-path pitfall above: it was not visible from the docs and was found in the
    source before any config was written.
  - The originals of the v3 files remain in `/scratch/acmes/eudes.fileti3/` (~640 MB
    duplicate); deleting them is the owner's call.
- Next:
  - Owner: carry `data/neumann_brief_v3_e0s.md` to neumann (scp in the chat); fix U and
    the boxes.
  - neumann: the isolated-atom E0s per the brief (ask before the jobs); send back
    `data/v3-e0s/`.
  - SDumont: G1 reference (register the v2 validation errors; ask which files);
    `prep_mace_train.py` support for the replay cache and the E0s dict, with a test; the v3
    config; claim ID-6 (diff first); smoke runs (ask).

## 2026-11-29 — sdumont — v3 protocol drafted (ADR-0018 proposed); files to bring identified
- Goal: the v3 brief (Tasks A–C); find the foundation and replay files the owner brings.
- Done:
  - `/start-session`: clean, 1 commit behind; `git pull --ff-only` to `d9d8060` (neumann
    journal and status). The brief on SDumont (`/scratch/acmes/eudes.fileti3/sdumont_brief_v3_training.md`,
    09:56) has sha256 `e4ac38e5…45ce8`; the neumann journal records `c7c1a8c7…3ac7`.
    Not resolved.
  - Task A (read-only, `mace_env`; the installed source and `mace_run_train --help`): facts
    in `docs/mace-v3.md`, Facts.
  - Task B: `docs/mace-v3.md` (experiment doc, draft) and
    `docs/decisions/0018-v3-training-protocol.md` (Proposed); ADR index row.
  - Release pages of ACEsuit/mace-mp and mace-foundations read through a web fetch (names,
    sizes, licences; no sha256 digest shown for any asset).
  - Download and scp commands for the owner's laptop given in the chat (`curl -fL` of the two
    URLs in the installed MACE, `shasum -a 256`, scp to `/scratch/acmes/eudes.fileti3/`). The
    files had not arrived at the session end.
  - Ledger: 0 rows (no job). Glossary: pt_head.
- Results:
  - Installed MACE: `0.3.15`, source tree at `v0.3.15-46-g667eee4` (2026-03-01).
    `--weight_pt` is absent (`--weight_pt_head`, 1.0); `--scheduler_patience` 50,
    `--lr_factor` 0.8, `--patience` 2048 by default.
  - A fine-tuned model inherits the foundation's pair repulsion
    (`mace/tools/scripts_utils.py:315`, `model_script_utils.py:328–329`).
  - `estimated` E0s correct the foundation's by min-norm least squares; with the dataset's
    composition rank 3 they keep three directions at the foundation's values. `average` is
    rejected by multihead fine-tuning (assert in `run_train.py`).
  - A foundation given as a path and no `--pt_train_file` turns multihead fine-tuning off
    with a warning only (`run_train.py:191–199`).
  - `fpsample`, needed by `--subselect_pt fps`, is not installed.
  - LAMMPS export of a multihead model needs `--head`; without it, the default is the last
    head.
  - Current foundation: `ScaleShiftMACE`, `128x0e`, max_ell 3, correlation 3, 2 interactions,
    r_max 6.0, no `pair_repulsion_fn`, 32,581,838 bytes. Consistent with the MACE-MP-0 small
    assets (31.1 MB); the exact asset is unknown.
  - Release pages: `mace-mp-0b3-medium.model` 75.8 MB, MIT (README: second generation,
    "core repulsion", recommended for fine-tuning); `mace-mpa-0-medium.model` 75.8 MB, MIT
    (no statement on repulsion or fine-tuning); `mp_traj_combined.xyz` 567 MB.
- Decisions (owner):
  - "Vamos fazer tudo como recomendado. Consulte a pagina e traga os arquivos necessários,
    primeiro pro meu laptop depois para o SD." This approves:
    - C1, multihead replay;
    - C2, a second-generation foundation with repulsion. The agent picked
      `mace-mp-0b3-medium.model` from the README, to be accepted after the file check;
    - C3, explicit isolated-atom E0s at qz, else `estimated`;
    - C4, `scheduler_patience` 10 < `patience` 40;
    - C5, the size after the smoke MD speed;
    - rules ID-6, G1 and G2 as drafted, and the order of the steps.
  - Open: `--subselect_pt random` (agent) vs an `fpsample` install; for C3, U on the
    isolated Fe and the atomic spin states.
- Problems:
  - The brief's sha256 does not match the neumann journal (above).
  - The docs' replay example uses `--weight_pt`, which this MACE does not have.
  - `scripts/prep_mace_train.py` handles no `pt_train_file` or E0s file (`PATH_KEYS`).
- Next:
  - Owner: download and scp (chat); decide random vs `fpsample`, and the C3 settings.
  - SDumont, when the files arrive: `sha256sum -c`; place them in `data/foundation/v3/` and
    `data/replay/` with manifests; inspect the 0b3 file (`pair_repulsion_fn`, elements); then
    register the v2 validation errors (ask which files), extend `prep_mace_train.py` with a
    test, write the v3 config, add claim ID-6 (diff first), and prepare the smoke runs (ask).
  - neumann: the isolated-atom E0s, if the owner fixes the settings.

## 2026-11-29 — neumann — ADR-0017; thick-water slab built; MACE guidance on MD stability
- Goal: act on ID-4's "yes"; build the slab for the MLMD tests; find what in the MACE
  training can cause the v2 instability.
- Done:
  - `/start-session` (08:02): fast-forward pull of `de60cb6` and `9b96e38` (SDumont: the late
    2026-11-21 log; ID-4 run, registered, final yes).
  - `bcce440` (owner "Ok para A e B"):
    - ADR-0017 supersedes ADR-0016 and the Na relabelling clause of ADR-0015. Status lines
      of 0015 and 0016, the index and the `CLAUDE.md` Project line updated (diff shown).
    - Registered `results/na-q1-check/` (`analysis/*`, `run_info.json`,
      `q9-seed-diag/run_info.json`; 5 files; `--check` OK).
  - `ada174d`: `scripts/build_slab_thick.py` + 6 tests, `configs/mlmd/slab100_thick.json`
    (water-bulk, slab100-train-1x1, slab100-thick-1x1, slab100-thick-4x4),
    `docs/slab-thick.md` and claim ID-5 (pending, rule fixed before any MLMD).
    Suite 184 OK.
  - `a3a9f33`: the builder keeps the start path unresolved, so a data/ symlink keeps its
    checksum list beside it.
  - `data/consolidado` on neumann: a symlink to the legacy consolidado dir (agent), so
    `data/consolidado.sha256` checks it as on SDumont.
  - Build at `a3a9f33` into `data/slab100-thick/` (`slab.xyz` sha256 `054cf880…`); `63286da`
    records it in the doc; pushed `9b96e38..63286da`.
  - `data/slab-thick-bundle.tar` (sha256 `62f8547c…a617`) and the brief
    `sdumont_brief_slab_thick.md`. The SDumont session used them (`024b518`).
  - `data/sdumont_brief_v3_training.md` (sha256 `c7c1a8c7…3ac7`): the MACE findings and
    a v3 preparation plan for the SDumont agent (Tasks A–C, no jobs). Updated at the end
    with the facts the SDumont session found.
  - End of session: fast-forward pull of `024b518` (SDumont end-of-session).
- Results:
  - Thick slab (`docs/slab-thick.md`, Results):
    - 1×1: 10.087 × 10.087 × 50.295 Å, 411 atoms, 97 waters (49 from the frame, 29 from
      the block, 19 random, seed 20261129), Fe2/Fe3 8/8;
    - 4×4: 6576 atoms, Fe2/Fe3 128/128;
    - minimum contacts no shorter than in the source frames (H–H 1.703, O–O 2.455 Å).
  - MACE 0.3.15 source (agent, raw GitHub files):
    - the ZBL acts only below the sum of the two covalent radii (N–N 1.42 Å), so it does not
      cover the v2 hole at N–N 1.42–2.38 Å;
    - with `--foundation_model` and no multihead fine-tuning, the architecture is copied
      from the foundation and `--pair_repulsion` is ignored.
  - MACE docs (agent, via web fetches; quotes in the v3 brief):
    - MD-stability failure is worst for naive fine-tuning and least for multihead replay,
      which suppresses holes; ZBL "does not prevent these many-body holes" (Tompa et al.,
      arXiv:2606.12704, cited by the docs);
    - `E0s: average` is to be avoided;
    - second-generation MP models add core repulsion and are recommended for fine-tuning.
  - Papers (agent's reading, not in `references.bib`): Hart et al. 2026 (holes with ZBL);
    Warford et al. 2026 (MP's selective +U inconsistency); Batatia et al. 2025 (forgetting
    ratios). No published MLFF for Prussian blue found.
- Decisions:
  - Owner, "Ok para A e B":
    - A = ADR-0017.
    - B = a v3 with ZBL. The agent withdrew this plan after reading the MACE source: ZBL
      would be ignored in fine-tuning and does not cover the hole.
  - Owner: no LAMMPS repulsive wall ("seria mais difícil de argumentar no artigo").
  - Owner, slab: "uma célula com uma única fatia de PB ao centro ... 35 Å de bulk, 17,5 Å de
    cada lado"; 4×4 lateral; "(b) pode seguir em frente e gerar a slab" (the bulk rule of
    ID-5 was part of that proposal).
  - Owner: (a) targeted DFT data for the hole, "vamos discutir mais"; (c) the order of the
    work, "vamos aguardar".
- Problems:
  - The agent's plan B (v3 = v2 + ZBL) was flawed. It was caught before any file was
    written, by reading the MACE source.
  - The agent stated that v1/v2 started from a first-generation MP model without checking.
    That is not verified; the v3 brief now leaves it open (Task A, item 4).
  - The agent said q1's SCF failed on 3 of 12 frames. It was 2 frames (3 single points);
    ADR-0017 has it right.
  - First build run: "no checksum list" for the legacy consolidado dir. Fixed with the
    data/ symlink and `a3a9f33`.
  - `CLAUDE.md` above ~160 lines.
- Next:
  - SDumont: submit the slab `--check` (owner's ok); the v3 brief (Tasks A–C).
  - Owner: the v3 protocol (C1–C5 in the brief: replay, foundation, E0s, LR schedule,
    size), (a) and (c).

## 2026-11-29 — sdumont — Slab bundle verified, slab check prepared, MACE facts for v3
- Goal: pull the neumann work; verify the slab bundle; Task 1 (prep the slab `--check`) and
  Task 2 (read-only MACE facts) of `sdumont_brief_slab_thick.md`. The owner asked to
  "prepare o novo treino".
- Done:
  - `/start-session`: clean, 4 behind; `git pull --ff-only` `9b96e38..63286da` (`bcce440`
    ADR-0017 and the q1 check registered; `ada174d`, `a3a9f33`, `63286da` thick slab).
  - Bundle `slab-thick-bundle.tar` (owner, scp to `/scratch/acmes/eudes.fileti3/`), sha256
    `62f8547c…a617`; copied to `data/`; only `slab100-thick/` extracted (`--keep-old-files`):
    `sha256sum -c SHA256SUMS` OK, `slab.xyz` `054cf880…`, `info.json` commit `a3a9f33`.
    Suite 184 tests OK.
  - Task 2, read-only with `mace_env`: Results.
  - Task 1: `scripts/prep_mlmd.py configs/mlmd/slab100_thick.json --check --name
    slab100-thick-check-v2 --partition sequana_gpu_dev --exclude sdumont8042` at `63286da`:
    `runs/slab100-thick-check-v2` with 4 systems (water-bulk 384, slab100-train-1x1 267,
    slab100-thick-1x1 411, slab100-thick-4x4 6576 atoms; `kinds.inc` of the 4×4 Fe2/Fe3
    128/128); each runs `run 0` and `run 200`; 20 min, 1 GPU, 6 CPUs. Not submitted.
  - Ledger: 0 rows (no job). Glossary: Multihead replay.
- Results:
  - MACE `0.3.15`. `mace_run_train --help`: `--multiheads_finetuning` (default True),
    `--pt_train_file`, `--num_samples_pt` (10000), `--subselect_pt` {fps, random} (random),
    `--filter_type_pt` {none, combinations, inclusive, exclusive} (none), `--pair_repulsion`
    ("use pair repulsion term with ZBL potential", False), `--E0s` (dict, None),
    `--foundation_model`; `--weight_pt` absent, `--weight_pt_head` (1.0) present. v1 and v2
    configs: `multiheads_finetuning: False`, `E0s: "average"`,
    `data/foundation/mace_mp_small.model`.
  - `data/foundation/`: `mace_mp_small.model` `2ddb079c…` (`SHA256SUMS` OK), `SOURCE.txt`
    `273f5356…`, `SHA256SUMS` `5f24df51…`. Loaded on CPU: class
    `mace.modules.models.ScaleShiftMACE`; no attribute `pair_repulsion` nor
    `pair_repulsion_fn`; r_max 6.0, 2 interactions, 89 elements.
  - Slab check time, agent's estimate (v2's 2.58 katom-step/s on cubo222, not measured):
    4×4 ~9 min for 200 steps, job ~12–15 min of the 20; GPU memory of 6576 atoms in float64
    unknown.
- Decisions: none from the owner. Agent's proposal for v3, not decided: multihead replay
  fine-tuning; a second-generation MP foundation or MP-0 small (one change at a time keeps
  the cause readable); E0s from isolated atoms at qz or `estimated`; no reliance on ZBL; an
  acceptance rule fixed before training (no lost atoms in the ID-3 protocol, validation
  errors vs v2, ID-4 repeated). No training run prepared: the brief holds no training plan
  and the model is undecided (said to the owner before acting).
- Problems:
  - No neumann journal entry nor status update for `bcce440..63286da`.
  - The thick slab starts from `interface_longa` frame 1352, the frame of the Fe56 site of
    the ID-3 blow-ups; the 4×4 holds 16 copies (agent's flag for the production start).
  - `CLAUDE.md` above ~160 lines. Status trimmed: the `q1_check.json` seed-time item left
    (q1 rejected, ADR-0017); decided items left Waiting on owner (ADR-0017).
- Next: owner: submit the slab `--check`; the v3 decisions (replay data and foundation
  download need an ok); where to run the ID-3 RDFs (login node or `salloc` on `*_dev`).

## 2026-11-29 — sdumont — Git reconciled; Na model check (ID-4): yes
- Goal: reconcile the SDumont clone with `origin`; run the Na model check (claim ID-4) from
  the neumann brief.
- Done:
  - `/start-session`: tree dirty (the 2026-11-21 end-of-session was never committed) and 13
    commits behind `origin`, so no pull. All ID-3 jobs had ended (Results).
  - Reconciliation (owner: "ok"): `git stash`, `git pull --ff-only origin main` (to
    `029f668`), then re-applied by hand the 2026-11-21 journal entry (placed by date, marked
    late), 3 glossary terms, the ledger via `cost_ledger.py add` (+3 rows: 11754110–12; 14
    jobs outside the project skipped) and the status block on top of `origin`'s. Commit
    `de60cb6`, pushed (`029f668..de60cb6`); stash dropped (patch copy in the session
    scratchpad).
  - Bundle (owner, scp to `/scratch/acmes/eudes.fileti3/`): sha256 `1ef66d88…f24b3`, as in
    the neumann journal; copied to `data/` and extracted with `--keep-old-files`:
    `data/na-model-check/` (`sha256sum -c SHA256SUMS` OK), `data/sdumont_brief_na_model_check.md`;
    `info.json` commit `28702cc6…`; model sha256 `0a38794d…` as in the brief.
    `git log -- docs/na-model-check.md` shows `28702cc`; suite 178 tests OK.
  - Prep at `de60cb6` (owner: "segue com a preparacao!"): `scripts/prep_mace_eval.py
    runs/pb_mace_v2/MACE_models/pb_mace_v2.model data/na-model-check/frames.xyz --name
    na-model-check-v2 --partition sequana_gpu_dev --exclude sdumont8042`.
  - Job 11763175 `na-model-check-v2` (owner: "submente"): COMPLETED 0:0 in 00:03:12 on
    sdumont8046 (V100, float64, batch 2). `python3 src/na_model_check.py
    runs/na-model-check-v2/eval.xyz data/na-model-check/frames.xyz
    runs/na-model-check-v2/analysis`: `forces.tsv`, `energies.tsv`, `verdict.json`.
  - Registered `results/na-model-check-v2/` (`analysis/*`, `run_info.json`; 4 files,
    `--check` OK; owner's choice). Claim ID-4 set to final by its rule; Results in
    `docs/na-model-check.md`.
  - `data/neumann_brief_na_model_check_result.md` (outside git) for the neumann session.
  - Ledger at this end-session: +1 row (11763175, 192 s); 14 jobs outside the project
    skipped. Glossary: Brief, C2K / REF labels.
- Results:
  - ID-3 (jobs ended 2026-11-21): 11754110 cubo-puro COMPLETED, 5/5 DONE; 11754111 cubo222
    FAILED 1:0 (1:19:57 of 3:15), rep4 UNSTABLE (`ERROR: Lost atoms: original 530 current
    524`, step ~5050, T 6727 K), rep1–3 and rep5 DONE; 11754112 interface-1 FAILED, rep2/3/5
    UNSTABLE (journal 2026-11-21). 4 of 15 replicas lost atoms, between 1.0 and 5.1 ps; by
    the ID-3 rule cubo222 and interface-1 are "no" (applied at registration). cubo222 rep4
    not diagnosed.
  - ID-4 (`results/na-model-check-v2/`): **yes**, "r_Na <= 0.5 and A_Na < B_Na". Na: A 63.0,
    B 364.2, L 373.9 meV/Å, r 0.169, β 0.040; per stratum r EQ 0.136, N3 0.104, TS 0.223, W4
    0.189. Other elements A/B/L: C 43.7/43.7/1.8, Fe 66.2/68.2/18.0, H 21.9/21.9/0.3, N
    60.5/60.6/2.3, O 34.7/45.5/28.8 meV/Å. Energies (reported only): D(MACE, C2K) 105.8,
    D(MACE, REF) 104.7, D(REF, C2K) 21.3 meV.
  - Agent's notes, descriptive: for C, H and N, L ≤ 2.3 meV/Å, so r and β carry no
    information there; on relative energies the model's own error is ~5× the label
    difference. ID-4's yes weakens the agent's 2026-11-21 inference that the Fe56 site is
    soft because of poorly learned Na forces; its cause stays open.
- Decisions (owner):
  - "ok" (reconciliation), "segue com a preparacao!", "submente"; registration files
    "analysis/* + run_info.json".
  - Agent's choices: `--exclude sdumont8042` added to the brief's prep command
    (`sdumont.yaml` rule for GPU jobs, no effect on the result); ID-4 marked "final" (the
    rule gave its verdict; the owner may set "provisional").
- Problems:
  - The 2026-11-21 end-of-session commit was not made: commit and push ran in one call,
    which was aborted ("Tool permission stream closed before response received"). The
    neumann sessions of 2026-11-25 to 2026-11-29 planned without the ID-3 instabilities
    (ADR-0015 slab, slab test as the next SDumont task). Commit and push now run as two calls.
  - The neumann brief's prep command lacked `--exclude sdumont8042`.
  - `CLAUDE.md` is 180 lines (target ~160); the status block grew.
- Next:
  - neumann: the owner copies `data/neumann_brief_na_model_check_result.md` (commands in the
    2026-11-29 chat); decisions: what follows ID-4's yes, q1 / ADR-0016, the v2 MLMD stability
    route (ZBL, short-range DFT data, LAMMPS repulsion), the slab `--check`.
  - SDumont: ID-3 RDFs, `src/rdf_compare.py --unstable cubo222_r4,interface-1_r2,interface-1_r3,interface-1_r5`,
    register, ID-3 rule; diagnose cubo222 rep4.

## 2026-11-29 — neumann — q1 check v2 inconclusive; relabel cost; Na model check (ID-4) prepared
- Goal: read the q1 check by rule v2, choose the Na label fix, and see whether a relabel is
  needed at all.
- Done:
  - `/start-session`: in sync with `origin`. Jobs 4417–4420 COMPLETED: 4418 in 4:59:14, 4419
    in 4:06:51, 4420 in 14:33:59.
  - Ledger +3 rows (4418 478.77, 4419 394.96, 4420 1398.37 core-h), committed in `28702cc`.
  - `python3 src/na_q1_check.py runs/na-q1-check` (rule v2): `analysis/{frames,forces}.tsv`
    and `verdict.json`. Not registered: which files to register is not decided yet.
  - Agent's cost estimate for a relabel at q9 2000/70, built from the legacy labels (per
    `relabel.out`: time × MPI / snapshots, times 3.2–3.8):
    - Na frames 78–93k core-h, non-Na frames 60–71k, all frames 139–165k.
    - That is ~15–18 days of n12 at 384 cores.
  - Literature review (agent; web search; not a formal bibliographic check). Sources are in
    `docs/na-model-check.md`, Background:
    - Hetzel and Stein 2026;
    - O'Neill et al. 2023;
    - Beck and Marsalek 2026;
    - Lam et al. 2026 (PDF supplied by the owner);
    - ANI-1ccx transfer learning;
    - MACE multi-head fine-tuning.
  - `28702cc`: Na model check, claim ID-4 (pending).
    - Files: `docs/na-model-check.md` with the rule fixed before the evaluation,
      `scripts/prep_na_model_check.py`, `src/na_model_check.py`, 10 tests.
    - Suite: 178 tests OK.
  - `data/na-model-check/` (`frames.xyz`, `info.json`, `SHA256SUMS`) at `28702cc`.
    - 12 frames, none dropped. Per frame, the legacy energy, positions and forces match the
      q1 check run.
    - Bundle `data/na-model-check-bundle.tar` (sha256 `1ef66d88…f24b3`) holds that dir and
      the SDumont brief, for the owner's laptop.
  - `~/.claude/CLAUDE.md` (user scope, neumann): neumann and SDumont scp/ssh addresses
    (owner "aplica o diff").
- Results:
  - q1 check v2: **inconclusive**, 8 valid frames < 9 (`docs/na-relabel.md`, Results).
    - Reported: D(q1-c700, q9-c2000) 166.7 meV, D(q1-c2000, q9-c2000) 172.1 meV,
      D(q1-c700, q1-c2000) 5.4 meV.
    - q1 failed on 4 frames: SCF on f03 and f06, the low-spin Fe(II) state on f05 and f07.
  - Agent, descriptive (scratch script, not kept): q1-c2000 − q9-c2000, relative to the
    mean of the two EQ frames.
    - The event frames deviate by 18–197 meV, with both signs. The largest are on W4 (f07
      and f08, about −197), then TS f10 (+116) and TS f11 (−95).
    - The two EQ frames agree within 0.8 meV.
  - On f01 and f10, against q9 2000/70:
    - legacy 700/70: Na force RMS 430.2 and 377.2 meV/Å; error of E(f10) − E(f01) +0.9 meV;
    - q1-c700: Na 74.5 and 81.3, N 35.9 and 45.8 meV/Å; error of E(f10) − E(f01)
      +118.1 meV.
  - Label error L (legacy vs q9 2000/70) on the 12 frames: Na 373.9, O 28.8, Fe 18.0,
    N 2.3, C 1.8, H 0.3 meV/Å.
- Decisions:
  - Owner "vai!": ledger and analysis.
  - Owner: "essa é uma aposta muito alta" (no full relabel without evidence); "Escreve o
    teste agora" (ID-4, after the agent proposed testing the model first);
    "aplica o diff, commita, pusha e fecha a sessão".
  - Pending, owner: reject q1 and supersede ADR-0016 (agent's proposal); which q1-check
    files to register.
- Problems:
  - q1 SCF not converged on f03 (700 and 2000 Ry) and on f06 (700 Ry). Mulliken total spin
    21.9, 30.9 and 49.8, against 40.
  - Web: the JCP paper by Lam et al. was blocked (the owner supplied the PDF). Several
    supplementary files were read only through summaries.
- Next:
  - SDumont: ID-4 evaluation. The owner copies the bundle, and the brief inside it gives
    the steps.
  - neumann, after ID-4: if "no", propose a subset relabel with MACE fine-tuning, with its
    own rule.
  - neumann: propose a GAPW feasibility test on f01 and f10, design and cost first.
  - Owner: the q1 decision.

## 2026-11-27 — neumann — q1 check: seed done, rule v2, the four settings running
- Goal: finish the q1 seed and run the q1 check of the Na relabelling (ADR-0016).
- Done:
  - `/start-session`: in sync with `origin`; the ledger row of 4405 (added 2026-11-25) was
    uncommitted: `aea65a4`, pushed (owner "faça o push").
  - Seed resubmitted from scratch with `sbatch --time=06:00:00 job.sh` (owner "resubmete a
    semente"): job 4415 COMPLETED in 28:49 (46.1 core-h); ledger `ee7afa2`.
  - Diagnostic `runs/na-q1-check/q9-seed-diag` (owner "monta o diagnostico", "submete!"):
    hand-made at `ee7afa2` from the q1 seed dir, Na KIND of the q9 settings; its input
    equals the legacy `rotulagem/b01/relabel.inp` except the geometry; reading fixed in its
    `run_info.json`. Job 4416 COMPLETED in 1:16:45 (122.8 core-h).
  - `10f3511`: q1 check Result v1 and rule v2 in `docs/na-relabel.md`, the relabel's state
    criterion amended to match, `src/na_q1_check.py` state test v2 + 3 tests, ledger 4416
    (owner "ok vamos de v2", "aplica"). Suite: 168 tests OK.
  - Jobs 4417 (q9-c700), 4418 (q9-c2000), 4419 (q1-c700), 4420 (q1-c2000) submitted at
    18:40 on n12, clean tree at `10f3511` (owner "submete"). 4417 COMPLETED in 11:00
    (17.6 core-h); ledger +1 row at session end.
- Results:
  - q1 check v1: inconclusive, the seed check failed (`docs/na-relabel.md`, Result v1).
    - q1 seed: max |Δspin| 0.0223 > 0.01 against the f01 legacy label; total spin 40.000.
    - The 8 high-spin Fe(III) are within 0.002. The deviations are on low-spin Fe(II):
      Fe 61 +0.022, Fe 62 −0.021, Fe 63 +0.011.
  - Diagnostic 4416: SCF not converged (10 × 100 steps); non-physical Mulliken (net charge
    10.3, total spin 58.7). The origin of the 0.022 is not known.
  - Seed speed: 4415 ran ~7 s per SCF step alone on n12, 4405 ~50 s while it shared n12
    with job 4403 (outside the project). Contention suspected, not verified.
  - Interim, read at 22:25 (not a verdict; rule v2 is applied when all four end):
    - q9-c700 reproduction check passes: max |ΔF| f01 0.02, f10 0.00 meV/Å (≤ 10).
    - q9-c2000: the 7 ended frames converged.
    - q1-c700: 6 of 8 ended frames converged. f03 and f06 did not (Mulliken total spin
      21.9 and 49.8).
    - q1-c2000: f01 and f02 converged; f03 still unconverged after 900 steps.
  - The "DFT+U energy contribution is negative" warning is printed at every SCF step of
    every point, converged ones included: it is not a collapse marker.
- Decisions:
  - Owner: "resubmete a semente"; "monta o diagnostico" (after the agent advised the
    diagnostic first: ~46 core-h against the check's ~1.5–4.3k); "ok vamos de v2"
    (state test by Fe spin class and total spin, fixed before any setting ran); "aplica";
    "submete".
  - Agent, in the diff the owner applied: the relabel's Protocol state criterion follows
    rule v2.
- Problems:
  - 4405: TIMEOUT at 2:00:24. Root cause: the agent's 2 h `seed_job_time` in
    `configs/na_relabel/q1_check.json`. The legacy protocol needs 230–281 SCF steps per
    snapshot (`rotulagem/b01`).
  - 4416: "SCF run NOT converged" after the U ramp started. Na q9 with the atomic-guess
    protocol is not robust on f01, while q1 converged on the same frame (238 steps).
  - The first diagnostic input was wrong: the agent's `sed` also changed the H potential
    (GTH-PBE-q1 → q9). The diff caught it before submission; the input was rebuilt by
    replacing only the `&KIND Na` block.
  - q1-c700 f03 and f06: "SCF run NOT converged". Every q1 frame restarts from the q1 seed
    (f01's state) with the full U; the q9 frames restart from `chute.wfn`. Root cause not
    known.
- Next:
  - neumann, when 4418–4420 end: `cost_ledger.py add`; `python3 src/na_q1_check.py
    runs/na-q1-check` (rule v2); register (ask which files, with `q9-seed-diag`); apply the
    verdict to ADR-0016.
  - If the q1 SCF failures leave fewer than 9 valid frames, the verdict is inconclusive by
    the rule. q1 SCF robustness is then a new question for the relabel (owner).

## 2026-11-25 — neumann — Na grid error confirmed (v2); focus on the PB(100) slab; q1 check started
- Goal: read translation test v2 and choose the Na label fix. After the owner moved the focus
  from the nanocube to a PB(100)/water slab: prepare the slab test and the Na relabelling.
- Done:
  - `/start-session`: fast-forward pull of the SDumont session of 2026-11-21 (`7fc9fb5`,
    `98f5a76`).
  - `a6cadb7` `src/na_label_stats.py` + 8 tests: net force of the Na labels per
    config_type, TS vs equilibrium frames, rule fixed before the run (owner "faz a
    checagem"). Run `runs/na-label-stats` at `a6cadb7`, clean tree. Not registered (owner:
    "Nao vamos por esse caminho").
  - Web literature search on Prussian-blue/PBA–water interfaces (agent; not a formal
    bibliographic check; summary in ADR-0015, Context).
  - Jobs 4392–4397 COMPLETED; ledger +6 rows (599 core-h); `src/na_translation.py
    runs/na-translation-test-v2`; registered `results/na-translation-test-v2/`
    (`analysis/*`, `run_info.json`), `e63ab21`.
  - `f9afc7a` `scripts/prep_mlmd.py`: optional `replicate` key; 2 new tests (fail on the old
    script, pass on the new). `configs/mlmd/slab100_test.json`: 3×3 slab. Build check on
    the real frame (train.xyz frame 1352, `interface_longa:1`): 2403 atoms,
    30.261 × 30.261 × 36.002 Å, Fe2/Fe3 72/72 recomputed = copies, closest atoms of
    different copies 0.94 Å.
  - `5bcc028` ADR-0015, ADR-0016, `docs/na-relabel.md` (q1 check rule), v2 result in
    `docs/na-label-grid-error.md`, `CLAUDE.md` Project.
  - `57c4487` `scripts/prep_na_q1_check.py`, `src/na_q1_check.py`,
    `configs/na_relabel/q1_check.json`, 13 tests. `46ca661` eligibility fix (Problems).
    Suite: 165 tests OK.
  - Prep at `46ca661`: `runs/na-q1-check`. Against the legacy inputs only the planned lines
    differ (seed file, one snapshot, cutoff, Na KIND); the geometry and reference forces in
    all 38 frame dirs equal the legacy files; `seed_q9.wfn` sha256 = `chute.wfn`.
  - Job 4405 (q1 seed, n12, 96 MPI × 1) submitted at 16:45; running at session end.
- Results:
  - Translation test v2, by its rule (`docs/na-label-grid-error.md`, Result v2): check
    0.53 meV/Å; diagnosis confirmed (s_Na 289.7 meV/Å, 28.9× the largest host spread);
    q1-c700 fixed (s_Na 0.0), q9-c1600 not fixed (33.4), q9-c2000 fixed (7.2), q9-c2400
    fixed (2.4). Reported only: q1-c700 vs q9-c2400 RMS ΔF Na 59.2, N 22.7, Fe 16.7,
    C 11.4 meV/Å; wall time vs q9-c700: 2.1× (1600), 3.8× (2000), 3.6× (2400), 1.2× (q1).
  - Na label net force, by its rule (monitoring, `runs/na-label-stats/verdict.json`):
    "same". x = |ΣF|/√n_Na: TS n 224, p90 1.011, max 1.541 eV/Å; equilibrium n 134, p90
    0.929, max 1.330; r_p90 1.088, r_max 1.159. The TS labels are not worse than the
    equilibrium ones.
  - The interface-1 cell is already a PB(100) slab with water on both faces; interface-2
    (legacy AIMD, 687 atoms, no Na, AFM) is all Fe(III) by formal count (ADR-0015).
  - Agent's cost estimates: relabelling the 1350 Na frames with q1 ~33–46k core-h; q1 check
    ~1.5–4.3k core-h (`docs/na-relabel.md`).
- Decisions (owner):
  - "acho q poderiamos mudar um pouco o foco ... simular uma interface infinida em 2D, uma
    slab" and "vamos. preparar a slab, e fazer alguns testes iniciais. em paralelo vamos
    focar na nova rotulacao", then "ok" to the five proposals: ADR-0015 (slab is the main
    object, nanocube dropped, Na relabelling in scope, interface-2 later); ADR-0016 (Na q1
    at 700/70, on the q1 check); the q1 check; relabelling in two phases; the 3×3 slab test.
  - "ok pra tudo": diffs applied and committed, v2 registered, the q1-c2000 control kept.
  - "submeta o job": 4405.
  - Agent: the q1 check eligibility was amended before any input was written (doc); the
    reading rule is unchanged.
- Problems:
  - First q1 check prep stopped: "eventos/interface-1np/N3/rotulos/j01/relabel.out snapshot
    11: input differs beyond ['LAST_SNAPSHOT', 'SEED', 'STEPS']". Root cause: 3 legacy label
    jobs (N3 j01, one W4a, one longa) used another state protocol (atomic guess or
    USE_PREV_WF); the draw now takes only seeded origins (`46ca661`).
- Next:
  - neumann, when 4405 ends: `cost_ledger.py add`; seed check (SCF converged, Fe spins
    within 0.01 of f01's legacy label); then ask to submit the four settings in
    `runs/na-q1-check`.
  - After those end: `python3 src/na_q1_check.py runs/na-q1-check`, register, apply the rule
    to ADR-0016.
  - SDumont: ID-3 jobs; slab test `prep_mlmd.py configs/mlmd/slab100_test.json --check`
    (ask), then the NVT.

## 2026-11-21 — sdumont — Nanocube box checked; interface-1 MLMD unstable at one Fe site
- Recorded late (2026-11-29, SDumont): the end-of-session commit of this session was not
  made (the commit + push call was aborted); the entry is as written on 2026-11-21.
- Goal: check the owner's nanocube files and the Packmol box; revise the solvation; diagnose
  the unstable interface-1 replicas of the ID-3 MLMD.
- Done:
  - `/start-session`: in sync at `98f5a76`, tree clean; 11754110–12 RUNNING.
  - `data/nanocubo/` (owner's copy, 06:37; cube files rewritten 06:57 with the same sha256):
    `nanocubo.pdb` `445e8889…`, `nanocubo_vac.pdb` `af00b363…`, `nanocubo.xyz` `7b56b2c8…`,
    `transplanta_vacancia.py` `0b143498…` (full sha256 in the 2026-11-21 chat; owner: no
    comparison with neumann). Checks (scratchpad scripts): 1124 atoms in each structure;
    xyz = ideal pdb (≤ 0.001 Å); `nanocubo_vac` vs `nanocubo`: 42 atoms moved (14 O, 28 H),
    max 3.271 Å; Fe 116, C 324, N 324, Na 30, O 110, H 220; Fe span 20.340 Å, all-atom extent
    26.46 Å, centre (28, 28, 28); Fe motifs (nC,nN,nO) (6,0,0) 54, (0,3,3) 24, (0,5,1) 30,
    (0,6,0) 8; 54 terminal N; 102 Fe-bound + 8 free waters; every Na 2.594 Å from its nearest
    N; formal charge 0; shortest intermolecular contacts H···O 1.627, O–O 2.477 Å.
  - Water count: training water 0.03330 Å⁻³ (`agua_350K`, 0.996 g/cm³) × free volume (0.4 Å
    grid, minus the Fe box and a sphere of radius r around each cube atom). L 46.46 Å (20 Å
    between images): 2598/2528/2464 waters for r 2.5/2.8/3.1 Å (16 Å: 1810/1740/1676; 24 Å:
    3535/3465/3401). Proposed `pack.inp`: tolerance 2.0, cube COM at 23.25, water inside box
    1.0–45.5, outside box 13.05–33.45.
  - `nanocubo_agua.pdb` (owner, Packmol, 06:57): 8708 atoms, 2528 waters first, cube last;
    cube rigidly translated by (−4.755, −4.749, −4.758) Å (rms 0.0000); waters in [1.0, 45.5];
    0 water atoms in the Fe box; under PBC with L = 46.5 Å (assumed, no CRYST1) no contact
    < 2.0 Å with the cube and 49 water–water pairs at 1.999–2.0 Å, none across the boundary;
    O–H 0.949–0.959 Å.
  - Interface-1 instability diagnosis (owner: "Ok, segue o diagnostico"; scratchpad
    scripts, not kept): Results.
  - Ledger: 2 rows added (11754110 COMPLETED 1616 s, 11754112 FAILED 2240 s); 0 jobs outside
    the project skipped. Glossary: Extrapolation hole, Training NN range, ZBL.
- Results (monitoring, not claims):
  - 11754110 cubo-puro COMPLETED, 5/5 DONE. 11754112 interface-1 FAILED 1:0: rep1, rep4
    DONE; rep2, rep3, rep5 UNSTABLE, `ERROR: Lost atoms: original 267 current 265` (rep2,
    step 4940), `current 227` (rep3, step 1040), `current 243` (rep5, step 2170), after T
    rose to 3000–11400 K in 20–50 steps. 11754111 cubo222 RUNNING, rep1–3 DONE at the end.
  - Training NN range (train + valid): N–N 2.382, Na–N 2.172, Fe–N 1.807, Fe–C 1.701, C–N
    1.114, Na–O 2.041 Å. First large excursion is in the framework, Na pairs later: rep3 N–N
    1.584 Å at step 740 (300 steps before the end), rep2 Fe–N 1.22 Å at 4770 (170), rep5
    Fe–N 1.64 Å at 2130 (40). Stable replicas (interface-1 rep1/rep4, cubo-puro 1–5,
    cubo222 rep1/rep2): at most ~0.05 Å below a training minimum (Fe–O, Fe–Na, Na–O, C–Na).
  - All three at one site: Fe56 (Fe(III), N6, interior layer at z ≈ 9 Å; ligands N13,
    N64–N68), with 5 of the 8 Na next to its N (Na262–266). Sequence: two ligand N collapse
    (N–N ~2.7 → ~1.0 Å in 10–30 steps), a Na at 1.2–1.9 Å from a ligand N, Fe56–N 2.6–3.8 Å.
  - The site in the labels: `interface_longa` (105 frames) Fe56–N max 2.14–2.59 Å (median
    2.29), closest Na to its N 2.28 Å (median 2.47); `interface_aimd` (29) Fe56–N max
    2.01–2.25 Å. In the stable MLMD replicas v2 goes further: Fe56–N up to 2.81 Å (rep1), Na–N
    down to 2.09 Å (rep4).
  - Agent's reading (inference, not a test): an extrapolation hole at N–N < 2.38 Å, reached
    from a soft, Na-crowded site; the softness is consistent with the poorly learned Na
    forces (slope 0.18), not proven. By the ID-3 rule (fixed before the runs) an unstable
    replica makes its system "no" in every group: interface-1 "no", applied at registration.
- Decisions (owner):
  - "nao, vamos por outro caminho hoje": nanocube work instead of the dump fix (already done
    in the morning session, `7fc9fb5`); "ignore 1": no sha256 comparison with neumann.
  - "Ok, segue o diagnostico": the instability diagnosis.
  - Open: the agent's proposal to replace the classical GROMACS NPT (no topology exists;
    owner: "nao sei se seria facil ou vantajoso") by packing at the training-water density
    plus a density-profile check after the first MACE NVT. The owner built the box with that
    count; no "ok" yet.
  - Agent's recommendation, not decided: no nanocube MD with v2; v3 with corrected Na labels
    and a short-range repulsion (ZBL; protocol choice, ADR).
- Problems:
  - interface-1: 3 of 5 replicas unstable (above); not a node or wall-time failure, so no
    resubmission.
  - The SDumont session of 2026-11-20 evening (read-only: failure diagnosis, an alert-hook
    proposal) ended without `/end-session`; the hook was not applied.
  - `nanocubo_agua.pdb` has no CRYST1 (box assumed 46.5 Å); `pack.inp`, `water.pdb` and the
    Packmol version are not in `data/nanocubo/`.
  - The agent's first box check took the cube's 110 waters (resname SOL) for Packmol waters;
    redone by position (Packmol waters first, cube last).
- Next:
  - SDumont: 11754111 (cubo222 rep4–5), then the MLMD RDFs, `src/rdf_compare.py`, register,
    ID-3 rule (interface-1 "no" by instability).
  - Owner: "ok" or not on packing without GROMACS; `pack.inp` (L, seed), `water.pdb`,
    Packmol version into `data/nanocubo/`; the model route for the nanocube (v3: Na relabel
    + ZBL?); committee; the MLMD question and temperature.
  - neumann: translation test v2 (jobs 4392–4397) as in its Now.

## 2026-11-21 — sdumont — ID-3 MLMD fixed and resubmitted; nanocube proposed
- Goal: read the MLMD production jobs 11753217–19 and get the ID-3 MLMD running; assess the
  owner's nanocube (`nanocubo_vac.pdb`, neumann) as the main MLMD object.
- Done:
  - `/start-session`: in sync with origin at `d59e0d2`, tree clean, no pull. Jobs
    11753217/18/19 FAILED 1:0 on 2026-11-20 13:31 after 36–37 s; 0 of 5 replicas DONE each.
  - `7fc9fb5` `scripts/prep_mlmd.py` IN_PROD: `dump_modify ... format line "%s %.6f %.6f
    %.6f"`; `tests/test_prep_mlmd.py` asserts the full line and no `format float` (fails on
    the old line, checked with `git stash`). Suite: 142 tests OK (`python3` 3.10.20 and
    `mace_env`).
  - Re-prep at `7fc9fb5` with the 2026-11-20 arguments (sequana_gpu, exclude sdumont8042, 6
    CPUs, 1:30/3:15/2:15): `runs/mlmd-v2-{cubo-puro,cubo222,interface-1}-r2`. Against the
    failed dirs only the commit, job name, `RUN=` and the dump_modify line differ
    (`start.data`, `kinds.inc`, model and config sha256 identical). Failed dirs kept.
  - Input check on the login node (it has 2 V100 GPUs; the CUDA path ran) in
    `runs/mlmd-v2-r2-skiprun/` (commit recorded): `lmp -skiprun` parsed the three inputs
    with no ERROR but skips `run` entirely in LAMMPS 10 Sep 2025; a test copy with `run 20`
    (`in_short.lmp`): rc=0, no ERROR/WARNING, 3 frames each, every atom line with 6
    decimals; `src/rdf.py` `iter_xyz` reads them (60/530/267 atoms, step × dt right).
  - Jobs 11754110 `mlmd-v2-cubo-puro-r2`, 11754111 `mlmd-v2-cubo222-r2`, 11754112
    `mlmd-v2-interface-1-r2` on sequana_gpu, RUNNING since 2026-11-21 06:20; after ~5 min
    rep1 at step 7560/8666, 1500/5500, 2370/5500, no ERROR.
  - Nanocube coverage in `data/consolidado/train.xyz` (scratchpad scripts, not kept):
    Results. SDumont has GROMACS modules (2023.2, 2024.1, 2026.0 builds, among others); no
    Packmol module, none in `mace_env`. `data/nanocubo/` created, empty, for the owner's copy.
  - Ledger: 3 rows added (11753217–19, FAILED, 36/37/36 s); 0 jobs outside the project
    skipped. Glossary: Committee, Fe motif, Nanocube, Receptive field.
- Results (monitoring, not claims):
  - 11753217–19, all 15 replicas: `ERROR: Unknown dump_modify format keyword: float
    (src/dump.cpp:1219)`; dump xyz takes only `format line` or `format none`.
    `mlmd-v2-check` runs IN_CHECK (dump custom, where `format float` is valid), so IN_PROD
    had never been parsed by LAMMPS.
  - Training Fe motifs (nC, nN, nO within 2.6 Å): (0,3,3), the 24 nanocube edge Fe(III):
    0 (at most 2 O on an Fe(III), `vacancia_*`); Fe(II) with 2 terminal CN (12 edge sites of
    a 5×5×5 lattice without corners): 15 of 13 755; covered: (0,5,1) 4429, (0,6,0) 7272,
    Fe(II) with 1 terminal CN 3215 (`interface_*`). So ~36 of the 116 nanocube Fe sit in
    environments absent from training; ID-3 (periodic systems) does not test them.
  - Every `interface_*` config_type has Na; the Na-free framework config_types are
    `vacancia_*` only. Na nearest-N distance per config_type: median 2.51–2.66 Å; the
    owner reports 2.59 Å for all nanocube Na.
  - `pb_mace_v2` receptive field: r_max 6 Å × 2 layers = 12 Å (LAMMPS log).
  - Nanocube from the owner's description (file not read yet): 62×3 + 54×2 − 324 = −30,
    closed by 30 Na⁺; 1124 atoms. Agent's estimates, not measured: 0.8/1.0/1.2 nm of water
    → box ~42/46/50 Å, ~6.8k/9k/12k atoms; cube rotation ~10–15° in 100 ps
    (Stokes–Einstein–Debye, radius ~13 Å, real-water viscosity), enough at 0.8 nm to bring
    the cube–image gap below 12 Å.
- Decisions (owner):
  - "commit. aplica o diff": `7fc9fb5`. "ok rode o ID-3": the three resubmissions. The
    doc's failure rule covers model and node/wall-time failures only; this was an input
    error with 0 MD steps and no output read, so the ID-3 rule is unchanged (agent).
  - "O modelo deve ser o v2": ID-3 and the nanocube MLMD with `pb_mace_v2`.
  - "ADR ok": ADR-0015 for the nanocube, from the agent's proposal: keep the 30 Na
    (without them the system is −30 or has 30 Fe(II)→Fe(III), and its surfaces are Na-free,
    unlike every training interface); 1.0 nm of water (20 Å between images) with a
    density-profile check after the NPT; remove the cube's rotation in LAMMPS (`fix
    momentum N angular rescale` on the cube; COLVARS orientation if available); water
    density from a classical GROMACS NPT with the cube restrained (no stress in the model);
    the edges need a committee or a declared limit (open).
  - Nanocube work on SDumont (owner's proposal; the agent agreed: model, LAMMPS and MLMD
    are here; the original stays on neumann).
  - Input test on the login node in `/scratch`, not in a queue (owner asked why not a normal
    queue; agent: a queued test waits as long as the production, and a bad input fails the
    production in ~40 s anyway); owner: "segue o teste".
- Problems:
  - 11753217–19 FAILED, root cause above. Not caught by `mlmd-v2-check` nor by the unit
    test (it asserted only the start of the dump_modify line). The two 2026-11-20 neumann
    sessions carried "production submitted" after the jobs had failed at 13:31.
  - `lmp -skiprun` does not run setup or write a dump in this LAMMPS; a short-run copy was
    needed.
  - The nanocube and the October solvation inputs (Packmol, GROMACS topology, `.mdp`) are
    on neumann only; Na count not checked. neumann login: YAML `eudes@172.20.22.62`, the
    owner's prompt `fileti@neumann`.
  - The agent first gave the training Na–N median as 2.60–2.66 Å; the output gives
    2.51 (`interface_aimd`) to 2.66.
- Next:
  - SDumont: 11754110–12 (DONE/UNSTABLE/FAIL per replica), then the MLMD RDFs, `src/rdf_compare.py`,
    register, ID-3 rule.
  - Nanocube: the owner copies neumann → Mac → `data/nanocubo/` (tar over ssh; manifest
    `nanocubo.sha256` made on the Mac with `shasum -a 256`); then `sha256sum -c`, element
    counts (expected Fe 116, C 324, N 324, Na 30, O 110, H 220), and the ADR-0015 draft
    after the owner's answers (committee; `gmx solvate` + envelope filter vs a Packmol env;
    path of the October files; the nanocube MLMD's question and temperature).
  - neumann: translation test v2 (jobs 4392–4397) as in its Now.

## 2026-11-20 — neumann — Translation test v1 inconclusive; v2 (state held) submitted
- Goal: read the translation test v1 (jobs 4385–4391) and run the v2 (owner: "aprovo v2.
  Submeta").
- Done:
  - `/start-session`: in sync with origin at `50818f4`; tree dirty (4 untracked files), so
    no pull. Jobs 4385–4391 all COMPLETED 0:0 on n12 (ended 14:21–14:56).
  - Found unlogged activity after `50818f4` (14:08): `src/na_translation.py
    runs/na-translation-test` run at 15:04 (`analysis/`); `cost_ledger.py add` at 15:05
    (rows 4385–4391); v2 prep, test and config written 15:16–15:17. Read, then committed:
    `6eaf0a6` (ledger), `d1af820` (`scripts/prep_na_translation_v2.py`,
    `configs/na_translation/translation_test_v2.json`, `tests/test_prep_na_translation_v2.py`).
  - Checks before submission: seeds in the label's state (max |Fe spin − label|: the
    cubo_puro-q9-c1600 v1 output 0.001 at shift 0, 0.000 at the last shift; vacancia-q9-c700
    0.000 and 0.001); prep at `d1af820` passed all checks (`runs/na-translation-test-v2/`);
    inputs differ from the legacy ones only by PRINT_LEVEL, CUTOFF, `SCF_GUESS RESTART` +
    `WFN_RESTART_FILE_NAME seed.wfn`, no `INIT_U_RAMPING_EACH_SCF`, `U_RAMPING 0.0` and one
    snapshot; `cp2k.psmp --check` rc=0 on the 7 inputs (6 `shift_0` + q1 `seed_gen`).
  - Jobs on n12 (`EPYC_9734`), 28 MPI x 2 OpenMP, submitted 2026-11-20 16:02:
    4392 cubo_puro-q9-c2400, 4393 cubo_puro-q9-c2000, 4394 cubo_puro-q9-c1600,
    4395 vacancia-q9-c700, 4396 cubo_puro-q9-c700 (RUNNING at the session end);
    4397 cubo_puro-q1-c700 (PENDING, Resources).
  - `264c1c6` v2 section and reading in `docs/na-label-grid-error.md`, after submission,
    before any v2 output was read.
  - `1ff35f8` `src/na_translation.py` reads the v2 per-shift layout (dispatch on the
    run_info layout) + `tests/test_na_translation_v2.py` (6 tests); `reading()` no longer
    divides by a zero host spread. Rerun on the v1 data: `verdict.json` and `summary.tsv`
    identical. Suite: 142 tests OK (conda python), 142 OK, 18 skipped (`/usr/bin/python3`
    3.6.8).
  - Registered `results/na-translation-test-v1/` (`analysis/*`, `run_info.json`; 4 files,
    `--check` OK).
  - Ledger: `cost_ledger.py add`: 0 rows added (4385–4391 already in); 1 ended job outside
    the project skipped.
- Results:
  - v1, by its fixed rule (`results/na-translation-test-v1/analysis/verdict.json`):
    inconclusive. Shift 0 of cubo_puro-q9-c700 vs the legacy label: max |ΔF| 266.5 meV/Å
    (limit 10); diagnosis and remedies not read.
  - v1 cubo_puro-q9-c700 shift 0 sits 0.099 (max |Fe spin − label|) from the label's state;
    the shifts of q9-c700 and q9-c1200 changed state inside the 0.3 gate (ΔE −270 and
    −367 meV; dspin 0.099 and 0.135).
- Decisions (owner):
  - "aprovo v2. Submeta": the v2 and its 6 jobs. Agent's assessment given before: v2 holds
    the state but does not by itself explain the v1 shift-0 miss; it proposed a
    reading-only comparison first; the owner chose to submit.
  - "ok": the v2 reading (`264c1c6`): v1 thresholds unchanged; valid shift = Fe spins
    within 0.01 of the reference state (v1's 0.3 let changes of 0.07–0.13 through);
    ≥ 6 of 8 valid; reference = legacy label (q9) or `seed_gen` (q1); q1 vs q9-c2400
    reported only.
  - Owner's choices at the end: register v1 `analysis/*` + `run_info.json`; apply the v2
    analysis support.
- Problems:
  - Unlogged activity 15:04–15:17 after the end-of-session commit `50818f4` (analysis,
    ledger, v2 prep): no commit and no journal until this session.
  - v1's validity gate (Fe spin within 0.3 of shift 0) did not catch electronic-state
    changes of 0.07–0.13 with ΔE −270/−367 meV; those shifts counted as valid.
  - v2 reading fixed after submission (owner asked to submit first); no v2 output was read
    before it.
  - `reading()` of `src/na_translation.py` raised ZeroDivisionError on a zero host spread
    (found by the new synthetic tests; the v1 data were unaffected).
  - The harness denied a command containing `rm -rf` (project deny rule); redone without it.
  - v2 c2000 and c2400 use N from `grid_points()` (288, 300), not from CP2K outputs; if
    CP2K picks another N, the 8 shifts do not span exactly 7/8 of a grid period (the
    analysis reports the real phases).
- Next: when 4392–4397 end: `cost_ledger.py add`, `python3 src/na_translation.py
  runs/na-translation-test-v2`, apply the v2 reading, register (ask which files). If shift 0
  of v2 q9-c700 still misses the label: compare it with the label (spins, energy, atoms with
  the largest ΔF) before the scope decision (relabel; q9 at a higher cutoff vs Na q1).
  SDumont: as before (MLMD production 11753217–19, then the MLMD RDFs).

## 2026-11-20 — neumann — Na label cause read from the inputs; translation test submitted
- Goal: find why the Na labels make the model fail (owner: "Precisamos determinar pq a
  rotulagem do Na levou a resultados tao ruins no modelo ML"): step 1 (reading) and the
  translation test of `docs/na-label-grid-error.md`.
- Done:
  - `/start-session`: clone 18 commits behind origin, clean; `git pull --ff-only` 1264b44 →
    `c31ba17`.
  - Read, no runs: the qz inputs of all `consolidado/` sources, the AIMD input, the label
    filter, the basis/potential files and the owner's legacy cutoff test (Results).
  - `fe35fc2` `scripts/prep_na_translation.py`, `configs/na_translation/translation_test.json`
    and tests; `2b2f93f` reading rule of the translation test in
    `docs/na-label-grid-error.md`, before submission; `ba4214c` `src/na_translation.py`
    (analysis that applies that rule) and tests. Suite: 126 tests OK (18 skipped).
  - Run dir `runs/na-translation-test/` prepared at `fe35fc2` (all prep checks passed);
    `cp2k.psmp --check` SUCCESS on the 7 inputs (negative control: an invalid enum and an
    unknown keyword give rc=1). Inputs differ from the legacy ones only in the setting,
    `PRINT_LEVEL MEDIUM`, `EXTRAPOLATION USE_PREV_WF` and the REFTRAJ on 4 shifts.
  - Jobs on n12 (`EPYC_9734`), 28 MPI x 2 OpenMP each, submitted 2026-11-20 14:02:
    4385 vacancia-q9-c700, 4386 cubo_puro-q9-c1600, 4387 cubo_puro-q9-c700,
    4388 vacancia-q9-c400, 4389 cubo_puro-q9-c1200 (RUNNING at the session end);
    4390 cubo_puro-q9-c400, 4391 cubo_puro-q1-c700 (PENDING, Resources).
  - Ledger: `cost_ledger.py add --since 2026-11-17`: 0 rows added (no project job ended);
    10 ended jobs outside the project skipped.
- Results (reading of the inputs; inference, the translation test is the direct check):
  - The 391 source dirs of `consolidado/` share CUTOFF 700, REL_CUTOFF 70, default NGRIDS,
    no `&XC_GRID` and DZVP-MOLOPT-SR bases, with and without Na (legacy water:
    `agua-pura/REFTRAJ.inp`, also 700/70). CP2K 2024.1 (cubo-puro b01 header).
  - Na is `GTH-PBE-q9` (2s2p semicore) with `DZVP-MOLOPT-SR-GTH-q9`: nonlocal projector
    radii 0.144/0.130 bohr (other elements ≥ 0.21) and the largest basis exponent of the
    system, 23.52 bohr⁻² (O 10.39, H 10.07, Fe 8.42, N 7.34, C 5.61). Proxy for how well the
    700 Ry grid resolves the tightest product Gaussian, exp(−E/(8α)): Na 2.4e-2, O 2.2e-4,
    H 1.7e-4, Fe 3.1e-5; Na needs ~1600 Ry for the resolution O has at 700 Ry. Every Na q9
    basis in the CP2K 2024.1 data dir has α_max 23.5–23.8; the UZH Na q1 basis has 0.56.
  - AIMD (`cubo-puro-new/aimd.inp`): same Na q9, CUTOFF 400 / REL_CUTOFF 60 (proxy 1.2e-1).
  - Label filter (`filtra_relabel.py`): SCF converged and Fe spin gate; unconverged SCF is
    not the cause.
  - The 700/70 choice came from the owner's cutoff test (`conv_test/conv/`, stages A and
    C) on `interface-1@207/357`, the old interface without Na (48 C, 16 Fe, 100 H, 48 N,
    50 O). It was never rechecked after Na entered the `-new` systems.
  - An energy ripple of 4.5 meV per Na gives the fitted 0.45 eV/Å at h = 0.0628 Å
    (F = 2πΔE/h): energies fit (2 meV/atom), Na forces do not.
  - qz wall time per frame (one batch each): cubo-puro 233 s (56 MPI, n12), cubo222 2224 s
    (56), interface-1 longa 509 s (96), vacancia-14wat c01 1251 s (128, n09).
  - `BASIS_MOLOPT`, `POTENTIAL`, `dftd3.dat`: same sha256 in `cubo-puro-new/`,
    `vacancia-14wat/` and the CP2K 2024.1 data dir.
  - CP2K finest grids (test outputs): 162, 216, 256 points at 700, 1200, 1600 Ry
    (10.170 Å); 160 and 120 at 700 and 400 Ry (9.910 Å). Shift 0 positions: frames
    `cubo-puro-new/rotulagem/b01` #1 and `vacancia-14wat/relabel_qz/c01` #1, both train.
- Decisions (owner):
  - "Sim, segue": step 1 of the Na doc, reading only.
  - "mote o teste ... Vamos ver o resultado do teste antes": the relabel/scope decision
    waits for the test.
  - "ok": the reading rule (`2b2f93f`) and the 7 jobs. Agent's choices in the setup:
    training-side frames only; `USE_PREV_WF` for shifts k > 0 (same electronic state;
    shift 0 starts as the labels did); 28 x 2 layout from the owner's `pb_conv.py`; no
    vacancia run at 1600 Ry (the non-Na cutoff error is already in `conv_test/`).
- Problems:
  - `grid_points()` of the prep expected 250 points at 1600 Ry; CP2K chose 256, so the
    1600 Ry shifts span 0.77 of a grid period instead of 0.75. The analysis reads N from
    the output. The same CP2K choice explains the 256 quoted for 400 Ry in the Na doc.
  - The harness denied a command containing `rm -rf` (project deny rule); redone in a new
    scratchpad dir.
  - n12 is the only node free for CP2K (n09–n11 run the owner's `aimd_xgnt`); 8 jobs of
    another user (112 CPUs each) are held on `EPYC_9734` and would compete if released.
- Next: when 4385–4391 end: `cost_ledger.py add`, `python3 src/na_translation.py
  runs/na-translation-test`, apply the reading, register (ask which files), then the
  owner's scope decision (relabel; q9 at a higher cutoff vs Na q1). SDumont: as before
  (MLMD production 11753217–19, then the MLMD RDFs).

## 2026-11-20 — sdumont — MLMD production submitted; Na label context for neumann
- Goal: start the MLMD production for claim ID-3; write up the Na label (grid) error so
  that it can be worked on neumann.
- Done:
  - `/start-session`: in sync with origin at `8a21143`. Found the three production run
    dirs `runs/mlmd-v2-{cubo-puro,cubo222,interface-1}` prepared 2026-11-20 06:32 at
    `8a21143` (`prep_mlmd.py`, mode production), not submitted and not logged. Checked
    against claim ID-3 and `docs/rdf-mlmd-vs-aimd.md`: model and config sha256, nsteps × dt
    = AIMD length (13.0/5.5/5.5 ps), frame interval (10.5/10/10 fs), wall time ≈ 2× the
    estimate.
  - `4981216` `docs/na-label-grid-error.md` (evidence, affected frames and sources on
    neumann, unknowns, proposed plan) and the status-block line pointing to it; pushed.
  - Jobs 11753217 `mlmd-v2-cubo-puro` (1:30), 11753218 `mlmd-v2-cubo222` (3:15), 11753219
    `mlmd-v2-interface-1` (2:15) submitted on `sequana_gpu` from their run dirs; PENDING
    (Priority) at the session end. The run dirs record `8a21143`; `8a21143..4981216`
    changes docs only.
  - Ledger: 0 rows added; 0 jobs outside the project skipped.
- Results (monitoring, training-side data only; `docs/na-label-grid-error.md`):
  - `pb_mace_v2` on `valid.xyz`, force RMSE in frames without / with Na: H 16.3/22.5,
    C 26.8/44.3, N 29.3/81.1, O 35.0/48.4, Fe 40.2/99.0 meV/Å; Na 390.1. The other elements
    err 1.4–2.8× more in Na frames; cause unknown.
  - Reference labels (train + valid): median |ΣF| 1.05–3.15 eV/Å in the 11 Na config_types,
    0.16–0.45 eV/Å without Na; median |F| component of Na 0.24–0.30 eV/Å, below the fitted
    ripple amplitude (0.45 eV/Å).
  - 1350 of 3047 frames carry Na (train 1141, valid 150, test 59).
  - Grid spacing L/N: 0.062–0.063 Å at 700 Ry, 0.080–0.081 Å at 400 Ry. Limit 7 of the RDF
    doc quotes 0.083 Å for the ripple period: matches neither; to recheck.
- Decisions (owner):
  - "ok, commit e push": the Na doc and its status-block line.
  - "sim submete!": the three production jobs, from the run dirs prepared at `8a21143`.
  - Agent's assessment, given to the owner, not yet a decision: a relabel is a scope change
    (labelling out of scope since 2026-11-17) and needs an ADR; a translation test on one
    frame comes first; a global CP2K change may force relabelling all 3047 frames; the
    MLMD production goes ahead (framework and water groups do not rest on the Na labels).
- Problems:
  - Unlogged activity on 2026-11-20 06:31–06:32 (no commit, no journal): test metrics and
    parity written (`runs/pb_mace_v2-test/{errors,parity}/`, `runs/pb_mace_v1-test/parity/`)
    and the three production dirs prepared. The test outputs were not read this session.
  - The owner thought the production had run; sacct (since 2026-10-01) and the empty
    replica dirs showed it had never been submitted.
  - The 2026-11-19 grid-fit scripts (session scratchpad) are lost; the fit of limit 7
    cannot be rerun. The tables of this session also came from scratchpad scripts.
- Next: SDumont: watch 11753217–19 (DONE/UNSTABLE/FAIL per replica; resubmit node or
  wall-time failures only), then MLMD RDFs, `src/rdf_compare.py`, register, claim ID-3.
  neumann: the owner's scope decision on relabelling, then the reading and the translation
  test of `docs/na-label-grid-error.md`.

## 2026-11-19 — sdumont — v2 chosen, Na label grid error, MLMD vs AIMD RDF set up
- Goal: close the 2026-11-18 gap, read the convergence and the validation parity of the
  models, decide whether the MLMD can start, and set up the MLMD vs AIMD RDF test.
- Done:
  - 2026-11-18 (no end-of-session that day; rebuilt from git, sacct and run dirs):
    `f6f2e85` pb_mace_v2 continuation of v1 and claim ID-2 pending; `7efbb64` ID-1 metrics
    script (`src/mace_errors.py`) and eval prep. Jobs 11745412 `pb_mace_v1` COMPLETED
    (44 945 s), 11747460 `pb_mace_v2` COMPLETED (45 528 s), 11747493 `pb_mace_v1-test`
    COMPLETED (164 s; `runs/pb_mace_v1-test/errors/` written, not registered).
  - `bb775db` glossary terms of 2026-11-18; `c654e6f` `src/plot_training.py` and
    `src/plot_parity.py` (+ tests; parity checked on a synthetic set).
  - Jobs 11750727 `pb_mace_v2-valid` (194 s) and 11750733 `pb_mace_v2-test` (23 s),
    COMPLETED, in turn (`sequana_gpu_dev`: MaxSubmitJobs 1 per user). Validation errors and
    parity in `runs/pb_mace_v2-valid/{errors,parity}/`; the v2 test output is not analysed.
  - `mace_create_lammps_model runs/pb_mace_v2/MACE_models/pb_mace_v2.model --dtype float64
    --head Default` (login node, 12 s): `pb_mace_v2.model-lammps.pt`, sha256 `1bec5180…`
    (full in claim ID-3).
  - `3f1007c` `scripts/prep_mlmd.py`, `src/compare_lammps_eval.py`, `src/rdf_compare.py`,
    `src/rdf.py` (LAMMPS xyz, per-block curves), configs `configs/mlmd/pb_mace_v2_rdf.json`
    and `configs/rdf/mlmd_pb_mace_v2.json` (+ tests). `e44ecab` MLMD protocol and reading
    rule in `docs/rdf-mlmd-vs-aimd.md`, claim ID-3 pending.
  - Job 11750830 `mlmd-v2-check` (`runs/mlmd-v2-check`, commit `e44ecab`), COMPLETED in
    299 s: LAMMPS vs `mace_eval_configs` on the 3 start frames and a 200-step benchmark.
  - Ledger: 6 rows added (11745412, 11747460, 11747493, 11750727, 11750733, 11750830); 0
    jobs outside the project skipped.
- Results (monitoring, not claims):
  - Convergence (`src/plot_training.py` on the v1 and v2 `_train.txt`): v1 saved its last
    epoch (199, validation loss 0.3002); v2 saved epoch 390 of 199–398 (0.2171), so v2 is
    the MLMD model by the rule of `docs/mace-training.md`. Validation force RMSE 85.3, 79.1,
    76.5, 74.4, 73.5 meV/Å at 200, 250, 300, 350, 392 epochs trained. Learning rate 2e-4
    throughout (scheduler state in the checkpoints of epochs 199 and 390).
  - v2 on `valid.xyz` (`runs/pb_mace_v2-valid/errors/errors.tsv`): forces 73.5 meV/Å RMSE
    (47.2 without Na atoms), energy 2.06 meV/atom; per element H 19.3, C 41.4, O 41.5,
    N 73.7, Fe 89.2, Na 390.1 meV/Å; slope of prediction on reference ≥ 0.99 for all but
    Na (0.18, r 0.41). Energy errors are a constant offset per composition (RMSE ≈ MAE per
    config_type): no effect at fixed composition.
  - Na: the reference forces carry a CP2K grid (egg-box) error (numbers and checks in
    `docs/rdf-mlmd-vs-aimd.md`, limit 7): the net reference force of Na frames equals the
    sum of the Na residuals; the Na residual is periodic in the absolute position with the
    700 Ry grid (best fit at N = 162, 576, 324 on all 9 axes). The 400/60 AIMD Na positions
    are non-uniform modulo the 400 Ry grid. Scripts in the session scratchpad, not kept.
  - AIMD timestep from the registered trajectory headers: 1.5 fs (cubo-puro), 1.0 fs
    (cubo222, interface-1). Fe2/Fe3 from geometry equals the AIMD counts (4/4, 30/32, 8/8).
  - Check (`runs/mlmd-v2-check/check.tsv`): LAMMPS = `mace_eval_configs` on the 3 start
    frames, PASS (|ΔE|/N ≤ 1.7e-12 eV/atom, max |ΔF| 5.0e-9 eV/Å), cells < 12 Å and the Na
    map included. Timesteps/s on 1 V100: cubo-puro 17.955, cubo222 4.871, interface-1 7.013.
    Production estimate (5 replicas × nsteps / rate + start-up from the check logs):
    cubo-puro 0.69 h, cubo222 1.57 h, interface-1 1.09 h; 3.35 GPU-h in all.
- Decisions (owner):
  - "ok, vamos seguir com o teste de RDF"; "ok, no rascunho": MLMD protocol and reading
    rule of `docs/rdf-mlmd-vs-aimd.md` (agent's proposal, reasons in the doc).
  - "vamos prosseguir sem as trajetorias da neumann…": start frame from `train.xyz`,
    Fe2/Fe3 from geometry, σ from the replicas only; "ok, faça tudo e estime a duracao do
    teste" (before any MLMD run).
  - v2 for the MLMD; no LR-decay stage now (agent's recommendation: the validation-loss
    plateau is largely the Na label floor). Test outputs not used for any choice.
- Problems:
  - The 2026-11-18 session ended without `/end-session` (journal, status, ledger, push).
  - Agent's errors, corrected before approval: a g1 verdict in the first RDF rule (twice
    the AIMD block error exceeds 10 % of g1 in 9 of 26 pairs); the claim that the AIMD Na
    pairs may be biased (the grid ripple averages out on the g(r) scale; argument, not a
    test). At the session start the agent printed the first lines of
    `runs/pb_mace_v1-test/errors/errors.tsv` (format check); not used.
  - LAMMPS build: no `fix temp/csvr` (Nosé–Hoover instead of the AIMD's CSVR); `lmp` needs
    `libcudart.so.11.0` from `shared/cuda-links/cuda-11.4` (legacy jobs inherited it from
    the login shell; now explicit in the config, checked with `ldd`).
  - Owner's shell: `rm` is `rm -i` (a command waited on the prompt and was stopped).
- Next: the 3 production jobs (ask first; wall time about twice the estimate), MLMD RDFs,
  `src/rdf_compare.py`, register, claim ID-3.
  Owner: ID-1/ID-2 registration and the Na limit for them; Na basis/pseudopotential.

## 2026-11-17 — sdumont — Training monitoring, manuscript V7
- Goal: follow the training of `pb_mace_v1` (job 11745412) and document the training in
  the owner's manuscript (Methodology and SI), version 7, before the chat is lost.
- Done:
  - Job 11745412 running on sdumont8019 (22 epochs at 13:15, 224 s per epoch); no job
    submitted or ended since `d530e0d`; ledger: 0 rows added.
  - `d0a93db` claim ID-1 Limits: test split coverage per config_type (below), added
    before any test evaluation.
  - Manuscript V7: the owner copied `manuscript-v6.docx` from the Mac (scp) to
    `/scratch/acmes/eudes.fileti3/projects/pb-mace-store/manuscript/` (outside git, like
    the V7). V7 built there by editing `word/document.xml` of V6 (stdlib script in the
    session scratchpad, not kept): header; Section 3.6 (new Table 6: frames per
    config_type and split, groups); Section 4 with 4.1–4.5 (training data; architecture
    from the log; E0s; new Table 7; compute and duration; convergence control; results
    `[PENDING]`); Section 5, 5.1, 8 and Table 10 corrected. sha256:
    ```
    b88e04ee54d576c10bfa8a037fbc7035c4db2be3febfeeb42c04c833de7ede75  manuscript-v6.docx
    da743462b4bd0ebd1cf85b931b06cf1dfa68b4f46a524a9a324e9f32f09c648d  manuscript-v7.docx
    ```
    Checked: every part well-formed XML, same parts as V6. Not rendered nor
    schema-validated (no LibreOffice, pandoc, lxml or defusedxml on SDumont): the owner
    opens it in Word.
- Results (monitoring, not a claim):
  - Training log: `Using heads: ['Default']`; architecture from the foundation model:
    hidden irreps 128x0e, 2 layers, correlation 3, l ≤ 3, r_max 6.0 Å; 255 400 optimizer
    steps for 200 epochs; first 7 epochs 223 s each → about 12.4 h for 200 epochs.
  - Convergence speed of the validation force RMSE over the same window of optimizer steps
    (about 1.2k–6.5k), against the legacy pb_t2A2 log (A2): −1.35 % per 1000 steps vs
    −0.72 % (−4.6 % vs −2.1 % per 10 min). Different validation sets and frame sizes:
    describes the training runs, not the quality of the models.
  - `consolidado/` split (`frames.tsv`): 208 groups (173 train, 23 valid, 12 test). The
    test split has one group (11–20 frames) for 12 of the 20 config_types and none for
    cubo222, interface_aimd, interface_longa, vacancia_P1 and the interface TS windows.
- Decisions (owner: "OK"):
  - Manuscript V7 scope: training sections 4.1–4.5 plus the corrections of V6 that
    contradict the training (E0s, test independence, 300 → 200 epochs, per-atom energy
    metric, stress labels); other sections untouched.
  - Not in V7: early-epoch RMSE (monitoring) and the comparison with A2 (V6 reports no A2
    numbers; different validation sets). Computational numbers only.
  - Manuscript files in `pb-mace-store/manuscript/`, outside git; the owner keeps the copy
    on the Mac (`/scratch` purge rule unknown).
  - ID-1 Limits extended with the test coverage (owner: "OK"), before the result.
- Problems:
  - The `pt_head` concern of the previous entry was wrong: `skip_evaluate_heads='pt_head'`
    is a default option; the model has one head (`Default`).
  - Learning rate: MACE's `ReduceLROnPlateau` (factor 0.8, patience 50, relative threshold
    1e-4) has a longer patience than early stopping (40), so the learning rate stays at
    2e-4 for most or all of the run; the agent had told the owner it "starts falling after
    50 epochs". Same settings as pb_t2A2 (its log not checked). The training log does not
    record the learning rate. Not changed for this model.
  - The previous entry's split rule "20 consecutive AIMD frames" does not fit
    `interface_aimd` (29 frames in one group); the AIMD block length is unknown (V7
    `[CONFIRM]`). Event groups match the windows of V6 Table 5 (W1 12, W2v 12, P1 8).
  - Owner's shell: `cp` is `cp -i` (a background command waited on a prompt and was
    stopped); `rm -rf` is denied by the project settings.
  - V7 sections outside the agreed scope are now stale (Table 5 still "planned" for W4a/b
    and N3, which are in the dataset; 3.1 and 3.5 status lines).
- Next: next SDumont session: job 11745412 (DONE or FAIL, ledger), then the ID-1 metrics
  script and the test evaluation. Owner: open V7 in Word and answer its new `[CONFIRM]`s
  (b/TS/TSr variants and interface_aimd/longa; gate of all frames; AIMD block length;
  per-system energy std as a separate analysis).

## 2026-11-17 — sdumont — Setup, smoke run, MACE training submitted
- Goal: set up the SDumont clone (status Now), fix the MACE training design and start the
  training of `pb_mace_v1`.
- Two agent sessions on SDumont today. The first (clone 09:42, `5936029` 10:22, smoke run
  dir 10:23) ended without `/end-session` (cause unknown); its items below come from git,
  the reflog, file times and the docs it wrote. What those do not record is unknown.
- Done (first session):
  - Clone from GitHub over the alias `github-pb-mace` into
    `/scratch/acmes/eudes.fileti3/projects/pb-mace` (ADR-0014); deploy key fingerprint
    unknown (not recorded); `core.hooksPath .githooks`; store
    `/scratch/acmes/eudes.fileti3/projects/pb-mace-store/{data,runs,logs}` + symlinks.
  - `data/consolidado/` from the owner's Mac; `data/consolidado.sha256` = the sha256 list
    of the 2026-11-17 neumann entry. `data/foundation/mace_mp_small.model` copied from
    `zncl2/mace_sr/training/` (`SOURCE.txt`, `SHA256SUMS`).
  - Legacy training setup used as the starting point: `pb_t2A2` in
    `/scratch/acmes/eudes.fileti3/projects/pb/treino_v1/` (read-only, ADR-0008;
    `docs/mace-training.md`).
  - `5936029` MACE training setup: `docs/mace-training.md` (design and reading rule fixed
    with the owner), `configs/mace/pb_mace_v1.yaml`, `scripts/prep_mace_train.py` + tests,
    claim ID-1 pending, `sdumont.yaml` (`conda_sh`, LAMMPS+MACE build, GPU partitions,
    `sdumont8042` exclusion).
  - `runs/pb_mace_v1-smoke/` prepared at `5936029` (30 min on `sequana_gpu_dev`).
- Done (this session):
  - Start checks: `consolidado/` sha256 6/6 OK, foundation OK; `detect` → sdumont;
    Python 3.10.20; 68 tests OK.
  - `54cba16` the first session's uncommitted doc edit (E0s composition check, time estimate).
  - `00ba18b` `envs/sdumont.environment.yml`: record of `mace_env` (Python 3.10.20,
    mace-torch 0.3.15, torch 2.2.0+cu121).
  - Smoke: job 11745176 (`runs/pb_mace_v1-smoke/`) cancelled while pending (Problems);
    `7ca6665` doc step 3 at 20 min; job 11745195 (`runs/pb_mace_v1-smoke2/`, prepared at
    `7ca6665`) on sdumont8093, 902 s.
  - `5812181` ledger: 2 rows (11745176, 11745195), cost unknown (unit unknown).
  - Training: `runs/pb_mace_v1/` prepared at `5812181` (`sequana_gpu`, 1 GPU, `-c 12`,
    24 h, max chain 2, `--exclude=sdumont8042`); job 11745412 running on sdumont8019 since
    2026-11-17T11:49:25.
  - `22cd989` `sdumont.yaml`: max wall time per job per partition (sacctmgr), GPU model.
- Results (smoke run, toy; no claim):
  - `conda_sh` and `mace_env` work on a compute node; the config with Na runs (atomic
    numbers [1, 6, 7, 8, 11, 26]); `E0s: average` gives E0(C) = E0(N) and
    E0(H) = 2·E0(O), as the doc predicted from the composition rank.
  - Times (log timestamps, job 11745195): setup 4 min 42 s (start 10:50:07, training
    10:54:49); epoch 0 224 s, epoch 1 212 s (each with its validation); post-training
    metrics on train and valid about 2 min. 200 epochs ≈ 12 h (200 × 218 s; the doc
    estimated 10 h): fits one 24 h job.
  - GPU Tesla V100-SXM2-32GB; peak 14004 of 32768 MiB (`gpu_usage.log`, one sample per minute).
- Decisions:
  - Smoke run on `sequana_gpu_dev` replaces the toy job on `sequana_cpu_dev` (agent: it
    checks compute-node mounts, `conda_sh`, the env and the ledger in one job). Owner: "Ok
    pra tudo, mete ficha" (also for: commit the pending doc edit, env record, smoke run,
    training).
  - Smoke at 20 min, the account's limit on `*_dev` (agent, under that ok). Cancelling
    11745176, a never-runnable job of the agent, was done under the same ok, without a
    separate ask.
- Problems:
  - The first session ended without `/end-session`: no journal, status or push until this
    session (cause unknown; the login node's `ulimit -t 1800` is a hypothesis, not checked).
  - 11745176 pending with `AssocMaxWallDurationPerJobLimit`: the smoke asked 30 min; the
    association `acmes` caps `*_dev` at 00:20:00 (sacctmgr). Root cause: the limit was not
    checked when the doc was written. Fixed in `7ca6665`.
  - 11745195 FAILED (`mace_run_train rc=124`, the job's own `timeout`): training ended and
    the models were saved at 11:02:34; `timeout` stopped MACE at 11:05:07 during the
    post-training plot inference (`plot=True`, MACE default; last log line
    `Running inference on train_Default dataset`). A limit of the 20 min smoke, not a
    training error.
  - Chain caveat (MACE source, `mace/tools/train.py`): with `save_all_checkpoints: False`
    a checkpoint is written only when the validation loss improves, so a job resubmitted
    with `restart_latest` resumes from the best epoch and restarts its patience count.
    Not expected to matter (about 12 h in a 24 h job).
  - Smoke log: `Skipping evaluation for heads: ['pt_head']` with
    `multiheads_finetuning: False`; the final model's heads are to be checked before MLMD.
  - Commit author on SDumont is `fileti-fileti` (git config); on neumann `Eudes Fileti`.
- Next: next SDumont session: job 11745412 (DONE or FAIL, chain jobs, ledger). Then the
  metrics script in `src/` (+ tests) before the test evaluation; `eval_configs` on
  `test.xyz` (ask first; `*_dev` max 20 min); register the result; apply the ID-1 rule.

## 2026-11-17 — neumann — Project start
- Goal: start pb-mace from lab-template (`docs/new-project.md` steps 1–5) and leave the first
  SDumont session ready. Added during the session: locate the training dataset; compute the
  AIMD reference RDFs.
- Interview summary (approved by the owner: "Aprovado!"; later answers folded in):
  - Goal: train a MACE MLFF on an existing, already labelled Prussian-blue dataset; test and
    validate it; run MLMD with it and compare its RDFs with the AIMD RDFs.
  - Out of scope now: dataset generation, CP2K runs, active learning.
  - Data: energies and forces; no stress/virial (owner: "strain" = stress/virial, not
    available for Prussian blue). Other training files are on SDumont; the owner shows their
    path at the first SDumont session. The dataset reaches SDumont from the owner's Mac.
  - Machines: training and MLMD on SDumont; neumann for setup and the AIMD RDFs.
  - Compute: training partition chosen with the owner on SDumont; cost unit unknown; ask
    before every job.
  - Confidentiality: nothing confidential, but unpublished: private repo.
  - Language: ADR-0006 defaults.
  - Validation plan (owner): short MLMD runs of interface-1, cubo222 and cubo-puro; their
    RDFs compared with AIMD RDFs of the same systems.
- Done:
  - Repos (step 2): `origin` renamed `template` (`~/git/lab-template.git`); `origin` =
    `git@github-pb-mace:fileti-fileti/pb-mace.git` (private, created by the owner on the web);
    deploy key `pb-mace@neumann` (`SHA256:DIlHM3ZK4icobonV67LUciWUtaocQZZFIowRlNUZYT8`),
    alias appended to `~/.ssh/config` by the owner; `core.hooksPath .githooks`.
  - Store (step 3): `/home/eudes/pb-mace-store/{data,runs,logs}` + symlinks, all ignored.
  - Checks (step 5): 52 tests OK; `detect` → neumann; `session_facts.py` readable.
  - `757f3cb` project start (Project section, status block, ADR-0013, ADR-0001 accepted,
    glossary); `8440102` ADR-0014 and validation plan; `git push -u origin main`
    (origin/main = `8440102`). `c0f6bfb` neumann address from the Mac (YAML comment).
  - Dataset located (owner confirmed): `~/prussian-blue/cubo/dataset/consolidado/`
    (2026-11-16 22:38). From `MANIFEST.txt`: train 2554, valid 320, test 173 frames
    (`todos.xyz` 3047); `REF_energy`/`REF_forces` in eV, eV/Å; protocol qz; split by groups
    (20 consecutive AIMD frames; event windows), stratified by config_type, seed 2026,
    val 0.10, test 0.05. The files match the MANIFEST md5s, and `consolida_dataset.py`
    matches its recorded md5. `dataset_final/` (2026-10-19, 3288 frames, keys
    `energy`/`forces`, no split) is an earlier version. sha256 (also in
    `/home/eudes/pb-mace-store/data/consolidado.sha256`):
    ```
    7842446de21f1585f5107ea1fa63e0d3f4f94077e6f8c0f0ec49656afd047a9a  frames.tsv
    51dbb49e6dd527885e2ad9ba73a68a092587c1231d4fd3b84b2d53fac5edb97d  MANIFEST.txt
    80c3704e956c797779d90ecced763dc1b15bd8281c0e2b751d8eddfbb1ba626d  test.xyz
    a3d30b35cfa6b4e3e03f1b1ea48df733b8b80ba7e8cc2f4c92a30f735cf10930  todos.xyz
    ecbe54ed332f214890dc62d4bb6dec3c381fdc7a50aa58804f2c856ef397dc18  train.xyz
    c7bd603d822d0a7a32e7a07ad71fc6396a351c5d06af0bcf1f01feb80193a139  valid.xyz
    ```
  - `e888154` experiment doc `docs/rdf-mlmd-vs-aimd.md`, `src/rdf.py`,
    `configs/rdf/aimd_reference.json`, `tests/test_rdf.py` (5 tests, skipped without numpy).
    Cross-check against MDAnalysis 2.10.0 `InterRDF` on cubo-puro Fe3–N and Na–C:
    max |Δg| 7.03e-07. `c2757f0` fix: the block check reports the maximum of g(r).
  - AIMD reference RDFs, interactive on the headnode (`analysis` env) at `c2757f0`, run dir
    `runs/aimd-rdf-reference/`: cubo-puro 1143 frames (steps 672–8666, stride 7), cubo222
    501 (steps 500–5500, stride 10), interface-1 501 (steps 500–5500, stride 10; stitched
    from 47 pieces of `interface-1np-new/longa/`). `3f65ae6` registered
    `results/aimd-rdf-reference/` (26 `.dat` + `run_info.json`; `--check` OK). The PNG
    plots stay in the run dir.
  - Ledger: `cost_ledger.py add --since 2026-11-17`: 0 rows added, 6 ended jobs outside
    the project skipped (no Slurm job this session).
- Results: AIMD reference RDFs (descriptive, no claim) in `results/aimd-rdf-reference/`.
  Block check (`run_info.json`): for several pairs (e.g. cubo222 C–N and O–H) the error at
  the maximum of g grows with the block length, so the 5-block error is a lower bound there.
- Decisions:
  - ADR-0013 lighter decision process and ADR-0001 accepted (owner: "Aprovado!");
    ADR-0014 SDumont clone in `/scratch` (owner: "ok").
  - Dataset = `consolidado/` (owner).
  - `docs/rdf-mlmd-vs-aimd.md`: pairs (owner: "Os pares escolhidos são perfeitos! Os mesmos
    devem ser escolhidos na análise das MLMD!"); generation at 400/60 and labels at 700/70
    by design (owner); stitched trajectories are fine for static properties (owner);
    reference = the `-new` AIMD runs (the May–July runs have no +U, no Na and ran at 300 K).
  - Not decided: MLMD cells. The doc says the same cell as the AIMD (agent's proposal: a
    fair comparison needs the same system); the owner raised replicating the small cells or
    testing on cubo222 only.
  - Plan B (git bundle carried through the Mac) dropped once GitHub worked.
- Problems:
  - The "bootstrap kit" cited in `docs/new-project.md` and the template status does not
    exist in the template's files: SDumont follows step 6 (clone from GitHub).
  - The harness denied the agent's write to `~/.ssh/config`; the owner appended the alias
    (the same will apply on SDumont).
  - `ssh -T github-pb-mace`: "Permission denied (publickey)" twice; `ssh -v` showed the
    right key offered and refused. Root cause: the deploy key was not saved on GitHub (the
    owner's 2FA login failed: SMS codes not arriving). Fixed by the owner.
  - No `gh` on neumann, and a deploy key cannot create repos: the owner created the repo.
  - The first RDF run labelled argmax(g) as the "first peak" (cubo222 Na–O maximum at
    8.25 Å): fixed in `c2757f0` and rerun; the registered files come from `c2757f0`.
  - `interface-1np-new/longa/`: 38 of 85 `parte_*` dirs hold no trajectory; steps 0–110
    are absent (inside the discarded 0.5 ps).
- Next: the SDumont session (status block, Now). Before any MLMD run: MLMD cells, protocol
  and agreement criterion in `docs/rdf-mlmd-vs-aimd.md`, plus the pending claim. Before
  training: the experiment doc for MACE training and test.

