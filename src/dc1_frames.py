#!/usr/bin/env python3
"""Frame sets of the directed cycle, iteration 1 (docs/directed-cycle-1.md, ADR-0022).

    python3 src/dc1_frames.py set-a CONFIG OUTDIR
    python3 src/dc1_frames.py set-b3 CONFIG OUTDIR
    python3 src/dc1_frames.py set-b2 CONFIG OUTDIR
    python3 src/dc1_frames.py set-b1 CONFIG OUTDIR
    python3 src/dc1_frames.py pick SETDIR OUTDIR INDEX [INDEX ...]

set-a (clean tree): set A, the flagged frames of the A3 1x1 runs (labelable as they are).
CONFIG (configs/dc1/*.json; paths relative to the repo; unknown keys refused):
  train_tsv   the coverage_screen train table the flags were made against;
  dt_fs       MD timestep; the in.lmp next to each start must say the same (metal units);
  spacing_ps  minimum time between two frames kept from the same source;
  block_ps    split-group length: group <name>_b<k>, k = floor(t / block_ps);
  sources     [{name, flags, traj, start}]: flags is coverage_screen's flags.tsv of traj
              (LAMMPS dump xyz, sorted by id), start the run's start.data (orthorhombic
              box; elements by atom id must match every kept frame).
Per source: anchors first, the frame of the deepest flag of each pair kind (ties: the
earliest), kept whatever their spacing; then the other flagged frames deepest first
(largest relative exit of the frame, then time), each kept if it is at least spacing_ps
from every frame already kept. So the deepest exit of every pair kind of every source is
kept; anchor pairs closer than spacing_ps are counted and reported.
Per kept frame:
  - every flag of the frame is recomputed (coverage_screen.pair_minima on the traj frame)
    and must match flags.tsv: distance within D_TOL, same atom ids, same training minimum
    as train_tsv; a mismatch means the flags belong to another run or table;
  - its pair is the flag with the largest relative exit 1 - d/d_train (a pair kind with no
    training pair within RC counts as the largest); config_type dc1_A_<pair>.
OUTDIR (new): frames.xyz (extxyz: Lattice, pbc "T T T", config_type, dc1_set=A,
dc1_source, dc1_step, dc1_group; atoms in the traj's order), manifest.tsv (one row per
frame), SHA256SUMS (frames.xyz, manifest.tsv) and info.json (inputs with sha256,
parameters, counts, commit).

set-b3 (clean tree): set B3, Na motifs of a large cell's flagged frames transplanted into
host frames of a labelable cell (docs/directed-cycle-1.md, section 1, decision 7 and D1-D3).
CONFIG keys (paths relative to the repo; unknown keys refused):
  train_tsv, dt_fs, spacing_ps  as set-a;
  na_pairs        pair kinds that make a motif (subset of Fe-Na, C-Na, N-Na, Na-Na);
  water_radius_A  a motif takes the water molecules whose O is closer than this to its Na;
  host_min_ps     hosts are drawn from frames at or after this time;
  seed            string or integer: hosts in the order of sha256("seed:host:frame");
  lattice         start.data of the large cell: its atom id i sits on the site of host
                  atom (i - 1) % n + 1 (same element, same position modulo the host cell
                  within SITE_TOL; checked against host_start);
  sources         [{name, flags, traj, start, frames [lo, hi]}]: as set-a, plus the frame
                  range read; start has the lattice's elements and cell;
  host_start      start.data of the host runs;
  hosts           [{name, flags, traj}]: host runs (LAMMPS dump xyz) with their flags.tsv.
Per source: the flags of na_pairs kinds within frames lo..hi, selected as set-a (anchors,
then deepest first, spacing_ps). Every flag of a kept frame is re-checked as in set-a.
Depth caps: per na_pairs kind, the smallest flagged distance over every source's range
(the training minimum if none).
Motifs per kept frame: the Na of each of its na_pairs flags, merged when they share a Na,
plus the water molecules (H to its nearest O) whose O is within water_radius_A of a motif
Na. Reference Fe: the Fe nearest to a motif Na. Hosts: the frames at or after host_min_ps
that flags.tsv does not list, in sha256 order; one per motif, none used twice; each drawn
host frame is re-checked to have no flag.
Build (D1: the host's atoms, count and order): every motif atom keeps its minimum-image
vector from the reference Fe and is placed at the host's atom on that Fe site; each motif
Na takes the slot of the nearest free host Na. Host waters with any atom closer to a motif
atom than the training minimum of that pair kind clash; if more clash than the motif has,
the frame is dropped; else the host waters nearest to the motif are added until the counts
match, and the motif waters take their slots (O to O, H to H, in index order). The motif
Na's distances to its reference Fe (below half the shortest host edge) and to each other
are kept within KEEP_TOL.
Checks, in order; a frame that fails is dropped and counted with its reason:
  waters    as above;
  depth     (D2) a motif Na closer to a non-motif atom of a na_pairs kind than its cap;
  coverage  a pair that does not involve a motif Na below its training minimum (periodic
            images included; coverage_screen.pair_minima).
Each built frame: config_type dc1_B3_<pair> (its motif's largest relative exit), its own
group <source>_f<frame>_na<ids>. OUTDIR (new): frames.xyz (extxyz as set-a, plus dc1_host
and dc1_motif_na), manifest.tsv (set-a columns; the pick and cp2k_label readers take it),
SHA256SUMS and info.json (caps, per-motif record of built and dropped frames, counts).

set-b2 (clean tree): set B2, a symmetric Na-Na scan of one MLMD frame for DFT labels
(docs/directed-cycle-1.md, section 1, decision 3). CONFIG keys (paths relative to the repo;
unknown keys refused): train_tsv and dt_fs as set-a; name (the source); traj (LAMMPS dump
xyz) and start (its start.data); frame (0-based) and the step it must carry; pair, two Na
LAMMPS ids; d_expected and d_tol (their distance in the frame, checked); grid {start, stop,
step} in A (every d > 0 and below half the shortest cell edge). Per d the two Na move
symmetrically about their midpoint along the line joining them (minimum image), as
src/na_pair_scan.py build; every other atom stays fixed. The unmodified frame is not
written. Each frame: config_type dc1_B2_Na-Na, dc1_scan_d, one group B2_<name>_f<frame>.
OUTDIR (new): frames.xyz, manifest.tsv (set-a columns; d_A is the scan d, d_train_A the
training Na-Na minimum, no flags), SHA256SUMS and info.json (inputs with sha256, pair,
original distance, unit vector, midpoint, grid, the nearest other atom to the pair per d).

set-b1 (clean tree): set B1, frames of the driven windows of a src/dc1_windows.py
production run (docs/directed-cycle-1.md, section 1, decision 2). CONFIG keys (paths
relative to the repo; unknown keys refused): train_tsv as set-a; run_dir (its
run_info.json gives dt_fs, dump_every, ramp_steps, hold_steps and the windows; DONE in the
run dir and in every window dir); first_ps (after the ramp) and spacing_ps, both whole
numbers of dumps; breakup_ratio (below 1); d0_tol_A. Per window, every frame of its traj.xyz
is read (step k x dump_every, elements of start.data, the full ramp + hold): its breakup is
its first frame with a FRAMEWORK pair below breakup_ratio x its training minimum (ID-13).
Kept: the frames at first_ps, then every spacing_ps to the end of the hold, before the
breakup. Each kept frame's restrained pair (minimum image) must be within d0_tol_A of d0.
Each frame: config_type dc1_B1_<kind>, dc1_d0, one group B1_<window> per window.
OUTDIR (new): frames.xyz, manifest.tsv (set-a columns; pair and d_A are the restrained
pair; flags as coverage_screen, d < training minimum or no training pair), SHA256SUMS and
info.json (inputs with sha256, per window: breakup, smallest framework ratio, kept steps).

pick (clean tree): frames of a set-a output by manifest index, e.g. a labelling batch.
SETDIR's SHA256SUMS must hold; each picked frame is copied verbatim and its dc1_source and
dc1_step must match its manifest row. OUTDIR (new): frames.xyz (in index order),
manifest.tsv (the picked rows, original index kept), SHA256SUMS and info.json (SETDIR
with its checksums, indices, commit).
Standard library only; runs on Python >= 3.6.
"""
import argparse
import hashlib
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import coverage_screen as cs  # noqa: E402  (pair_minima, read_train, PAIRS, RC)
import na_pair_scan as nps  # noqa: E402  (iter_lammps_xyz, write_frame, sha256, git_commit)
import na_restraint as nr  # noqa: E402  (read_data)

D_TOL = 6e-5  # A: flags.tsv prints 4 decimals
T_TOL = 1e-9  # ps
CONFIG_KEYS = {"description", "train_tsv", "dt_fs", "spacing_ps", "block_ps", "sources"}
SOURCE_KEYS = {"name", "flags", "traj", "start"}
NAME_RE = re.compile(r"^[A-Za-z0-9.-]+$")
FLAGS_HEAD = ["frame", "step", "pair", "d_A", "d_train_A", "i", "j"]
B3_KEYS = {"description", "train_tsv", "dt_fs", "spacing_ps", "na_pairs", "water_radius_A",
           "host_min_ps", "seed", "lattice", "sources", "host_start", "hosts"}
B3_SOURCE_KEYS = {"name", "flags", "traj", "start", "frames"}
HOST_KEYS = {"name", "flags", "traj"}
B2_KEYS = {"description", "train_tsv", "dt_fs", "name", "traj", "start", "frame", "step",
           "pair", "d_expected", "d_tol", "grid"}
GRID_KEYS = {"start", "stop", "step"}
B1_KEYS = {"description", "train_tsv", "run_dir", "first_ps", "spacing_ps", "breakup_ratio",
           "d0_tol_A"}
FRAMEWORK = ("Fe-Fe", "Fe-C", "Fe-N", "C-C", "C-N", "N-N")  # ID-13's breakup pairs
NA_PAIRS = ("Fe-Na", "C-Na", "N-Na", "Na-Na")
SITE_TOL = 1e-6   # A: lattice and host start agree on every site
KEEP_TOL = 1e-6   # A: the placement keeps the motif's own distances
H_CUT = 1.6       # A: an H farther than this from every O is in no water molecule
MANIFEST_HEAD = ["index", "source", "frame", "step", "time_ps", "group", "config_type",
                 "pair", "d_A", "d_train_A", "rel_exit", "n_flags", "flagged_pairs",
                 "anchor_of", "n_atoms"]


class FramesError(Exception):
    pass


def load_config(path, root):
    with open(path) as f:
        cfg = json.load(f)
    if not isinstance(cfg, dict):
        raise FramesError("{}: not a JSON object".format(path))
    unknown = sorted(set(cfg) - CONFIG_KEYS)
    missing = sorted(CONFIG_KEYS - {"description"} - set(cfg))
    if unknown or missing:
        raise FramesError("{}: unknown keys {}, missing keys {}".format(path, unknown, missing))
    for k in ("dt_fs", "spacing_ps", "block_ps"):
        if not isinstance(cfg[k], (int, float)) or isinstance(cfg[k], bool) or cfg[k] <= 0:
            raise FramesError("{}: {} must be a positive number".format(path, k))
    if not isinstance(cfg["sources"], list) or not cfg["sources"]:
        raise FramesError("{}: sources must be a non-empty list".format(path))
    names = set()
    for s in cfg["sources"]:
        if not isinstance(s, dict) or set(s) != SOURCE_KEYS:
            raise FramesError("{}: each source has exactly the keys {}".format(
                path, sorted(SOURCE_KEYS)))
        if not NAME_RE.match(str(s["name"])) or s["name"] in names:
            raise FramesError("{}: source name {!r}: letters, digits, '.', '-'; unique".format(
                path, s["name"]))
        names.add(s["name"])
        for k in ("flags", "traj", "start"):
            s[k] = os.path.join(root, s[k])
    cfg["train_tsv"] = os.path.join(root, cfg["train_tsv"])
    return cfg


def read_flags(path):
    """flags.tsv -> {frame: (step, [(pair, d, d_train or None, i, j)])}."""
    out = {}
    with open(path) as f:
        head = f.readline().rstrip("\n").split("\t")
        if head != FLAGS_HEAD:
            raise FramesError("{}: not a coverage_screen flags table".format(path))
        for n, line in enumerate(f, 2):
            t = line.rstrip("\n").split("\t")
            if len(t) != len(FLAGS_HEAD) or t[2] not in cs.PAIRS:
                raise FramesError("{} line {}: bad row".format(path, n))
            frame, step = int(t[0]), int(t[1])
            if frame in out and out[frame][0] != step:
                raise FramesError("{} line {}: frame {} has two steps".format(path, n, frame))
            out.setdefault(frame, (step, []))[1].append(
                (t[2], float(t[3]), None if t[4] == "NA" else float(t[4]), int(t[5]), int(t[6])))
    return out


def check_timestep(start, dt_fs):
    """The in.lmp next to start must be metal units with timestep dt_fs; returns its path."""
    inp = os.path.join(os.path.dirname(start), "in.lmp")
    with open(inp) as f:
        text = f.read()
    if not re.search(r"^\s*units\s+metal\s*$", text, re.M):
        raise FramesError("{}: not 'units metal'".format(inp))
    m = re.findall(r"^\s*timestep\s+(\S+)", text, re.M)
    if len(m) != 1 or abs(float(m[0]) * 1000.0 - dt_fs) > 1e-9:
        raise FramesError("{}: timestep {} ps, config dt_fs {}".format(inp, m, dt_fs))
    return inp


def rel_exit(d, d_train):
    return math.inf if d_train is None else 1.0 - d / d_train


def best_flag(flags):
    """The flag of the largest relative exit (ties: PAIRS order)."""
    return sorted(flags, key=lambda f: (-rel_exit(f[1], f[2]), cs.PAIRS.index(f[0])))[0]


def select(flags, dt_fs, spacing_ps):
    """(frames kept in time order, {anchor frame: [pair kinds]}, anchor pairs closer than
    spacing_ps). Anchors: the deepest flag of each pair kind; then deepest first, each frame
    at least spacing_ps from every frame already kept."""
    def time(k):
        return flags[k][0] * dt_fs / 1000.0

    def depth(k):
        f = best_flag(flags[k][1])
        return rel_exit(f[1], f[2])
    deepest = {}
    for k in sorted(flags):
        for pair, d, _, _, _ in flags[k][1]:
            if pair not in deepest or d < deepest[pair][0]:
                deepest[pair] = (d, k)
    anchors = {}
    for pair in sorted(deepest, key=cs.PAIRS.index):
        anchors.setdefault(deepest[pair][1], []).append(pair)
    a = sorted(anchors)
    close = sum(1 for x in range(len(a)) for y in range(x + 1, len(a))
                if abs(time(a[x]) - time(a[y])) < spacing_ps - T_TOL)
    kept = list(a)
    for k in sorted(flags, key=lambda k: (-depth(k), k)):
        if k not in anchors and all(abs(time(k) - time(j)) >= spacing_ps - T_TOL for j in kept):
            kept.append(k)
    return sorted(kept), anchors, close


def check_flags(where, flags, minima, dtr):
    for pair, d, d_train, i, j in flags:
        key = cs.PAIRS.index(pair)
        if key not in minima:
            raise FramesError("{}: {} flagged, no such pair within RC".format(where, pair))
        dm, im, jm = minima[key]
        if abs(dm - d) > D_TOL or (im + 1, jm + 1) != (i, j):
            raise FramesError("{}: {} recomputed {:.4f} A ({}, {}), flags.tsv {} A ({}, {})"
                              .format(where, pair, dm, im + 1, jm + 1, d, i, j))
        tr = dtr[key]
        if (tr is None) != (d_train is None) or (tr is not None and abs(tr - d_train) > D_TOL):
            raise FramesError("{}: {} d_train {} in flags.tsv, {} in train_tsv".format(
                where, pair, d_train, tr))


def set_a(config, outdir, root=REPO, commit=None):
    commit = commit or nps.git_commit(root)
    if os.path.exists(outdir):
        raise FramesError("{}: exists".format(outdir))
    cfg = load_config(config, root)
    dtr = cs.read_train(cfg["train_tsv"])
    dt, frames, rows, srcinfo = cfg["dt_fs"], [], [], []
    for src in cfg["sources"]:
        name = src["name"]
        inp = check_timestep(src["start"], dt)
        box, _, atoms = nr.read_data(src["start"])
        els = [el for _, el, _ in atoms]
        flags = read_flags(src["flags"])
        keep, anchors, close = select(flags, dt, cfg["spacing_ps"])
        want, got = set(keep), {}
        for k, (step, sym, pos) in enumerate(nps.iter_lammps_xyz(src["traj"])):
            if k in want:
                if step != flags[k][0]:
                    raise FramesError("{} frame {}: step {}, flags.tsv {}".format(
                        src["traj"], k, step, flags[k][0]))
                if sym != els:
                    raise FramesError("{} frame {}: elements differ from {}".format(
                        src["traj"], k, src["start"]))
                got[k] = (step, sym, pos)
                if len(got) == len(want):
                    break
        if set(got) != want:
            raise FramesError("{}: frames {} of flags.tsv not in the traj".format(
                src["traj"], sorted(want - set(got))))
        for k in keep:
            step, sym, pos = got[k]
            fl = flags[k][1]
            check_flags("{} frame {}".format(name, k), fl, cs.pair_minima(sym, pos, box), dtr)
            pair, d, d_train, _, _ = best_flag(fl)
            t = step * dt / 1000.0
            group = "{}_b{:02d}".format(name, int(math.floor(t / cfg["block_ps"] + T_TOL)))
            ct = "dc1_A_" + pair
            extra = "config_type={} dc1_set=A dc1_source={} dc1_step={} dc1_group={}".format(
                ct, name, step, group)
            frames.append((sym, pos, box, extra))
            rex = rel_exit(d, d_train)
            rows.append([len(rows), name, k, step, "{:.4f}".format(t), group, ct, pair,
                         cs.fmt(d), cs.fmt(d_train), "inf" if rex == math.inf else
                         "{:.4f}".format(rex), len(fl), ",".join(sorted(f[0] for f in fl)),
                         ",".join(anchors.get(k, [])) or "-", len(sym)])
        srcinfo.append({"name": name, "n_flagged_frames": len(flags), "n_kept": len(keep),
                        "n_anchor_frames": len(anchors), "n_close_anchor_pairs": close,
                        "n_atoms": len(els), "cell": list(box),
                        "flags": {"path": src["flags"], "sha256": nps.sha256(src["flags"])},
                        "traj": {"path": src["traj"], "sha256": nps.sha256(src["traj"])},
                        "start": {"path": src["start"], "sha256": nps.sha256(src["start"])},
                        "in_lmp": {"path": inp, "sha256": nps.sha256(inp)}})
    os.makedirs(outdir)
    fx, mf = os.path.join(outdir, "frames.xyz"), os.path.join(outdir, "manifest.tsv")
    with open(fx, "w") as f:
        for sym, pos, box, extra in frames:
            nps.write_frame(f, sym, pos, box, extra)
    with open(mf, "w") as f:
        f.write("\t".join(MANIFEST_HEAD) + "\n")
        for r in rows:
            f.write("\t".join(str(x) for x in r) + "\n")
    with open(os.path.join(outdir, "SHA256SUMS"), "w") as f:
        f.write("{}  frames.xyz\n{}  manifest.tsv\n".format(nps.sha256(fx), nps.sha256(mf)))
    info = {"commit": commit, "set": "A", "selection": "anchors, then deepest first",
            "config": {"path": os.path.abspath(config), "sha256": nps.sha256(config)},
            "train_tsv": {"path": cfg["train_tsv"], "sha256": nps.sha256(cfg["train_tsv"])},
            "dt_fs": dt, "spacing_ps": cfg["spacing_ps"], "block_ps": cfg["block_ps"],
            "d_tol_A": D_TOL, "n_frames": len(rows), "sources": srcinfo,
            "frames_xyz_sha256": nps.sha256(fx), "manifest_sha256": nps.sha256(mf)}
    with open(os.path.join(outdir, "info.json"), "w") as f:
        json.dump(info, f, indent=2)
        f.write("\n")
    return info, rows


class Drop(Exception):
    """A built frame that fails a check: dropped and counted."""


def positive(v, zero=False):
    ok = isinstance(v, (int, float)) and not isinstance(v, bool)
    return ok and (v >= 0 if zero else v > 0)


def load_config_b3(path, root):
    with open(path) as f:
        cfg = json.load(f)
    if not isinstance(cfg, dict):
        raise FramesError("{}: not a JSON object".format(path))
    unknown = sorted(set(cfg) - B3_KEYS)
    missing = sorted(B3_KEYS - {"description"} - set(cfg))
    if unknown or missing:
        raise FramesError("{}: unknown keys {}, missing keys {}".format(path, unknown, missing))
    for k in ("dt_fs", "spacing_ps", "water_radius_A"):
        if not positive(cfg[k]):
            raise FramesError("{}: {} must be a positive number".format(path, k))
    if not positive(cfg["host_min_ps"], zero=True):
        raise FramesError("{}: host_min_ps must be a number >= 0".format(path))
    kinds = cfg["na_pairs"]
    if (not isinstance(kinds, list) or not kinds or len(set(kinds)) != len(kinds)
            or not set(kinds) <= set(NA_PAIRS)):
        raise FramesError("{}: na_pairs must be distinct kinds of {}".format(path, NA_PAIRS))
    if isinstance(cfg["seed"], bool) or not isinstance(cfg["seed"], (str, int)) \
            or str(cfg["seed"]) == "":
        raise FramesError("{}: seed must be a non-empty string or an integer".format(path))
    for key, keys in (("sources", B3_SOURCE_KEYS), ("hosts", HOST_KEYS)):
        if not isinstance(cfg[key], list) or not cfg[key]:
            raise FramesError("{}: {} must be a non-empty list".format(path, key))
        names = set()
        for s in cfg[key]:
            if not isinstance(s, dict) or set(s) != keys:
                raise FramesError("{}: each of {} has exactly the keys {}".format(
                    path, key, sorted(keys)))
            if not NAME_RE.match(str(s["name"])) or s["name"] in names:
                raise FramesError("{}: {} name {!r}: letters, digits, '.', '-'; unique".format(
                    path, key, s["name"]))
            names.add(s["name"])
            for k in ("flags", "traj", "start"):
                if k in s:
                    s[k] = os.path.join(root, s[k])
    for s in cfg["sources"]:
        fr = s["frames"]
        if (not isinstance(fr, list) or len(fr) != 2
                or not all(isinstance(x, int) and not isinstance(x, bool) for x in fr)
                or not 0 <= fr[0] <= fr[1]):
            raise FramesError("{}: source {}: frames must be [lo, hi], 0 <= lo <= hi".format(
                path, s["name"]))
    for k in ("train_tsv", "lattice", "host_start"):
        cfg[k] = os.path.join(root, cfg[k])
    return cfg


def site_map(lattice, host_start):
    """Lattice atom i (1-based) sits on the site of host atom (i - 1) % n + 1: same element
    and the same position modulo the host cell. -> (lattice box, host box, host elements,
    largest site mismatch in A)."""
    lbox, _, lat = nr.read_data(lattice)
    hbox, _, host = nr.read_data(host_start)
    n = len(host)
    if len(lat) % n:
        raise FramesError("{}: {} atoms, not a multiple of the host's {}".format(
            lattice, len(lat), n))
    for k in range(3):
        r = lbox[k] / hbox[k]
        if round(r) < 1 or abs(r - round(r)) > 1e-9:
            raise FramesError("{}: cell {} is not a multiple of the host cell {}".format(
                lattice, lbox, hbox))
    worst = 0.0
    for i, el, p in lat:
        _, hel, q = host[(i - 1) % n]
        if el != hel:
            raise FramesError("lattice atom {} is {}, host atom {} is {}".format(
                i, el, (i - 1) % n + 1, hel))
        worst = max(worst, nps.norm(nps.vec(p, q, hbox)))
    if worst > SITE_TOL:
        raise FramesError("{} and {}: site mismatch up to {:.3g} A".format(
            lattice, host_start, worst))
    return lbox, hbox, [el for _, el, _ in host], worst


def dist(p, q, box):
    return nps.norm(nps.vec(p, q, box))


def train_min(dtr, a, b):
    d = dtr[cs.PAIR_OF[(cs.EL[a], cs.EL[b])]]
    if d is None:
        raise FramesError("no training minimum for {}-{}".format(a, b))
    return d


def water_hydrogens(sym, pos, box, oxygens):
    """-> {O: [H]} (0-based) for the given O: the H whose nearest O (minimum image) it is."""
    all_o = [k for k, s in enumerate(sym) if s == "O"]
    out = {o: [] for o in oxygens}
    for h, s in enumerate(sym):
        if s != "H" or not any(dist(pos[o], pos[h], box) < H_CUT for o in oxygens):
            continue
        near = min(all_o, key=lambda o: (dist(pos[o], pos[h], box), o))
        if near in out:
            out[near].append(h)
    return out


def motifs(rows, sym):
    """Flags of one frame -> [(Na set (0-based), flags)], merged on shared Na, by first Na."""
    groups = []
    for f in rows:
        nas = {x - 1 for x in f[3:5] if sym[x - 1] == "Na"}
        if not nas:
            raise FramesError("flag {} {} {}: no Na".format(f[0], f[3], f[4]))
        g = [set(nas), [f]]
        for h in [h for h in groups if h[0] & nas]:
            g[0] |= h[0]
            g[1] += h[1]
            groups.remove(h)
        groups.append(g)
    return sorted(((frozenset(g[0]), g[1]) for g in groups), key=lambda g: min(g[0]))


def transplant(src, nas, host, n_host, cfg, dtr, caps):
    """One motif into one host frame -> (positions, record); Drop if a check fails.
    src and host are (sym, pos, box); nas the motif's Na (0-based, source indices)."""
    ssym, spos, sbox = src
    hsym, hpos, hbox = host
    nas = sorted(nas)
    fe = [k for k, s in enumerate(ssym) if s == "Fe"]
    d_ref, ref = min((dist(spos[n], spos[f], sbox), f) for n in nas for f in fe)
    o_m = sorted(o for o, s in enumerate(ssym) if s == "O" and
                 min(dist(spos[n], spos[o], sbox) for n in nas) < cfg["water_radius_A"])
    hw = water_hydrogens(ssym, spos, sbox, o_m)
    rec = {"motif_na": [n + 1 for n in nas], "motif_water_o": [o + 1 for o in o_m],
           "ref_fe": ref + 1, "ref_fe_d_A": round(d_ref, 6), "host_fe": ref % n_host + 1}
    for o in o_m:
        if len(hw[o]) != 2:
            raise Drop("motif water: O {} has {} H".format(o + 1, len(hw[o])))
    motif = [(n, "Na") for n in nas] + [(a, ssym[a]) for o in o_m for a in [o] + sorted(hw[o])]
    origin = hpos[ref % n_host]
    placed = {}
    for a, _ in motif:
        v = nps.vec(spos[ref], spos[a], sbox)
        placed[a] = [(origin[k] + v[k]) % hbox[k] for k in range(3)]
    half = min(hbox) / 2.0
    kept = [(n, ref, spos[ref], origin) for n in nas if dist(spos[n], spos[ref], sbox) < half]
    kept += [(a, b, spos[b], placed[b]) for x, a in enumerate(nas) for b in nas[x + 1:]]
    for a, b, p_src, p_host in kept:
        if abs(dist(spos[a], p_src, sbox) - dist(placed[a], p_host, hbox)) > KEEP_TOL:
            raise FramesError("motif atoms {} {}: distance not kept".format(a + 1, b + 1))
    free = [k for k, s in enumerate(hsym) if s == "Na"]
    slot = {}
    for n in nas:
        if not free:
            raise FramesError("host has fewer Na than motif {}".format(rec["motif_na"]))
        k = min(free, key=lambda k: (dist(placed[n], hpos[k], hbox), k))
        slot[n] = k
        free.remove(k)
    # waters (D1: host atom count and order kept)
    host_o = [k for k, s in enumerate(hsym) if s == "O"]
    hh = water_hydrogens(hsym, hpos, hbox, host_o)
    if any(len(hh[o]) != 2 for o in host_o) or \
            sum(len(v) for v in hh.values()) != hsym.count("H"):
        raise Drop("host water: not every O has 2 H, or an H is in no water")
    mol = {o: [o] + sorted(hh[o]) for o in host_o}

    def gap(o):
        return min(dist(placed[m], hpos[a], hbox) - train_min(dtr, hsym[a], el)
                   for a in mol[o] for m, el in motif)
    clash = sorted(o for o in host_o if gap(o) < 0)
    if len(clash) > len(o_m):
        raise Drop("waters: {} host waters clash, the motif has {}".format(len(clash), len(o_m)))

    def near(o):
        return (min(dist(placed[m], hpos[a], hbox) for a in mol[o] for m, _ in motif), o)
    extra = sorted((o for o in host_o if o not in clash), key=near)[:len(o_m) - len(clash)]
    gone = sorted(clash + extra)
    pos = [list(p) for p in hpos]
    for n in nas:
        pos[slot[n]] = placed[n]
    for o_src, o_host in zip(o_m, gone):
        for a, b in zip([o_src] + sorted(hw[o_src]), mol[o_host]):
            pos[b] = placed[a]
    rec.update({"na_slots": [slot[n] + 1 for n in nas], "host_waters_clash": len(clash),
                "host_waters_extra": len(extra), "water_slots_o": [o + 1 for o in gone]})
    mna = {slot[n] for n in nas}
    for n in nas:
        k = slot[n]
        for kind in cfg["na_pairs"]:
            a, b = kind.split("-")
            other = a if b == "Na" else b
            for q, s in enumerate(hsym):
                if s == other and q not in mna:
                    d = dist(pos[k], pos[q], hbox)
                    if d < caps[kind] - D_TOL:
                        raise Drop("depth: {} {:.4f} A < cap {:.4f} (atoms {} {})".format(
                            kind, d, caps[kind], k + 1, q + 1))
    keep = [k for k in range(len(pos)) if k not in mna]
    mins = cs.pair_minima([hsym[k] for k in keep], [pos[k] for k in keep], hbox)
    for key in sorted(mins):
        d, i, j = mins[key]
        tr = dtr[key]
        if tr is None or d < tr:
            raise Drop("coverage: {} {:.4f} A < {} (atoms {} {})".format(
                cs.PAIRS[key], d, cs.fmt(tr), keep[i] + 1, keep[j] + 1))
    return pos, rec


def host_order(seed, cands):
    """Candidates (host, frame) in the order of sha256("seed:host:frame")."""
    def key(c):
        return hashlib.sha256("{}:{}:{}".format(seed, c[0], c[1]).encode()).hexdigest()
    return sorted(cands, key=key)


def set_b3(config, outdir, root=REPO, commit=None):
    commit = commit or nps.git_commit(root)
    if os.path.exists(outdir):
        raise FramesError("{}: exists".format(outdir))
    cfg = load_config_b3(config, root)
    dtr = cs.read_train(cfg["train_tsv"])
    dt, kinds = cfg["dt_fs"], cfg["na_pairs"]
    lbox, hbox, hels, worst = site_map(cfg["lattice"], cfg["host_start"])
    _, _, lat = nr.read_data(cfg["lattice"])
    lels, n_host = [el for _, el, _ in lat], len(hels)
    h_inp = check_timestep(cfg["host_start"], dt)

    # sources: Na-kind flags in range, selection, depth caps
    caps, cap_from, picked, srcinfo = {}, {}, [], []
    for src in cfg["sources"]:
        inp = check_timestep(src["start"], dt)
        box, _, atoms = nr.read_data(src["start"])
        if [el for _, el, _ in atoms] != lels or any(abs(box[k] - lbox[k]) > 1e-9
                                                     for k in range(3)):
            raise FramesError("{}: elements or cell differ from the lattice".format(src["start"]))
        lo, hi = src["frames"]
        allflags, fl = read_flags(src["flags"]), {}
        for k, (step, rows) in allflags.items():
            rows = [r for r in rows if r[0] in kinds]
            if lo <= k <= hi and rows:
                fl[k] = (step, rows)
                for r in rows:
                    if r[0] not in caps or r[1] < caps[r[0]]:
                        caps[r[0]], cap_from[r[0]] = r[1], "{} frame {}".format(src["name"], k)
        keep, anchors, close = select(fl, dt, cfg["spacing_ps"])
        want, got = set(keep), {}
        for k, (step, sym, pos) in enumerate(nps.iter_lammps_xyz(src["traj"])):
            if k in want:
                if step != fl[k][0] or sym != lels:
                    raise FramesError("{} frame {}: step or elements differ from flags.tsv or "
                                      "the start".format(src["traj"], k))
                got[k] = (step, sym, pos)
                if len(got) == len(want):
                    break
        if set(got) != want:
            raise FramesError("{}: frames {} of flags.tsv not in the traj".format(
                src["traj"], sorted(want - set(got))))
        n_motifs = 0
        for k in keep:
            step, sym, pos = got[k]
            check_flags("{} frame {}".format(src["name"], k), allflags[k][1],
                        cs.pair_minima(sym, pos, box), dtr)
            for nas, rows in motifs(fl[k][1], sym):
                picked.append((src["name"], k, step, (sym, pos, box), nas, rows,
                               [p for p in anchors.get(k, []) if p in {r[0] for r in rows}]))
                n_motifs += 1
        srcinfo.append({"name": src["name"], "frames": [lo, hi], "n_flagged_frames": len(fl),
                        "n_kept": len(keep), "n_anchor_frames": len(anchors),
                        "n_close_anchor_pairs": close, "n_motifs": n_motifs,
                        "flags": {"path": src["flags"], "sha256": nps.sha256(src["flags"])},
                        "traj": {"path": src["traj"], "sha256": nps.sha256(src["traj"])},
                        "start": {"path": src["start"], "sha256": nps.sha256(src["start"])},
                        "in_lmp": {"path": inp, "sha256": nps.sha256(inp)}})
    for kind in kinds:
        if kind not in caps:
            caps[kind], cap_from[kind] = train_min(dtr, *kind.split("-")), "training minimum"

    # hosts: unflagged frames at or after host_min_ps, sha256 order, one per motif
    cands, hostinfo = [], []
    for h in cfg["hosts"]:
        hflags = read_flags(h["flags"])
        n = 0
        for k, (step, _, _) in enumerate(nps.iter_lammps_xyz(h["traj"])):
            n += 1
            if k not in hflags and step * dt / 1000.0 >= cfg["host_min_ps"] - T_TOL:
                cands.append((h["name"], k))
        hostinfo.append({"name": h["name"], "n_frames": n, "n_flagged": len(hflags),
                         "flags": {"path": h["flags"], "sha256": nps.sha256(h["flags"])},
                         "traj": {"path": h["traj"], "sha256": nps.sha256(h["traj"])}})
    n_cands = len(cands)
    order = host_order(cfg["seed"], cands)
    if len(order) < len(picked):
        raise FramesError("{} host frames for {} motifs".format(len(order), len(picked)))
    use = order[:len(picked)]
    frames_of = {}
    for h in cfg["hosts"]:
        need = {k for name, k in use if name == h["name"]}
        for k, (step, sym, pos) in enumerate(nps.iter_lammps_xyz(h["traj"])):
            if k in need:
                if sym != hels:
                    raise FramesError("{} frame {}: elements differ from host_start".format(
                        h["traj"], k))
                bad = [cs.PAIRS[key] for key, (d, _, _) in cs.pair_minima(sym, pos, hbox).items()
                       if dtr[key] is None or d < dtr[key]]
                if bad:
                    raise FramesError("{} frame {}: flagged ({}) but not in its flags.tsv".format(
                        h["traj"], k, ",".join(bad)))
                frames_of[(h["name"], k)] = (step, sym, pos)

    # build
    frames, rows, built, dropped = [], [], [], []
    for (name, k, step, src, nas, fl_m, anc), hkey in zip(picked, use):
        hstep, hsym, hpos = frames_of[hkey]
        where = {"source": name, "frame": k, "step": step, "host": hkey[0], "host_frame": hkey[1],
                 "host_step": hstep}
        try:
            pos, rec = transplant(src, nas, (hsym, hpos, hbox), n_host, cfg, dtr, caps)
        except Drop as e:
            where.update({"motif_na": sorted(n + 1 for n in nas), "reason": str(e)})
            dropped.append(where)
            continue
        pair, d, d_train, _, _ = best_flag(fl_m)
        t = step * dt / 1000.0
        ids = "-".join(str(n) for n in rec["motif_na"])
        group = "{}_f{:03d}_na{}".format(name, k, ids)
        ct = "dc1_B3_" + pair
        extra = ("config_type={} dc1_set=B3 dc1_source={} dc1_step={} dc1_group={} "
                 "dc1_host={}:{} dc1_motif_na={}".format(ct, name, step, group, hkey[0], hstep, ids))
        frames.append((hsym, pos, hbox, extra))
        rex = rel_exit(d, d_train)
        rows.append([len(rows), name, k, step, "{:.4f}".format(t), group, ct, pair, cs.fmt(d),
                     cs.fmt(d_train), "inf" if rex == math.inf else "{:.4f}".format(rex),
                     len(fl_m), ",".join(sorted({f[0] for f in fl_m})), ",".join(anc) or "-",
                     len(hsym)])
        where.update(rec)
        where["index"] = len(rows) - 1
        built.append(where)
    os.makedirs(outdir)
    fx, mf = os.path.join(outdir, "frames.xyz"), os.path.join(outdir, "manifest.tsv")
    with open(fx, "w") as f:
        for sym, pos, box, extra in frames:
            nps.write_frame(f, sym, pos, box, extra)
    with open(mf, "w") as f:
        f.write("\t".join(MANIFEST_HEAD) + "\n")
        for r in rows:
            f.write("\t".join(str(x) for x in r) + "\n")
    with open(os.path.join(outdir, "SHA256SUMS"), "w") as f:
        f.write("{}  frames.xyz\n{}  manifest.tsv\n".format(nps.sha256(fx), nps.sha256(mf)))
    reasons = {}
    for d in dropped:
        r = d["reason"].split(":")[0]
        reasons[r] = reasons.get(r, 0) + 1
    info = {"commit": commit, "set": "B3",
            "config": {"path": os.path.abspath(config), "sha256": nps.sha256(config)},
            "train_tsv": {"path": cfg["train_tsv"], "sha256": nps.sha256(cfg["train_tsv"])},
            "lattice": {"path": cfg["lattice"], "sha256": nps.sha256(cfg["lattice"])},
            "host_start": {"path": cfg["host_start"], "sha256": nps.sha256(cfg["host_start"]),
                           "in_lmp": {"path": h_inp, "sha256": nps.sha256(h_inp)}},
            "site_mismatch_A": worst, "dt_fs": dt, "spacing_ps": cfg["spacing_ps"],
            "na_pairs": kinds, "water_radius_A": cfg["water_radius_A"],
            "host_min_ps": cfg["host_min_ps"], "seed": cfg["seed"],
            "caps_A": {k: caps[k] for k in kinds}, "caps_from": {k: cap_from[k] for k in kinds},
            "d_tol_A": D_TOL, "keep_tol_A": KEEP_TOL, "sources": srcinfo, "hosts": hostinfo,
            "n_host_candidates": n_cands, "n_motifs": len(picked), "n_frames": len(rows),
            "n_dropped": len(dropped), "dropped_by_reason": reasons, "built": built,
            "dropped": dropped, "frames_xyz_sha256": nps.sha256(fx),
            "manifest_sha256": nps.sha256(mf)}
    with open(os.path.join(outdir, "info.json"), "w") as f:
        json.dump(info, f, indent=2)
        f.write("\n")
    return info, rows


def load_config_b2(path, root):
    with open(path) as f:
        cfg = json.load(f)
    if not isinstance(cfg, dict):
        raise FramesError("{}: not a JSON object".format(path))
    unknown = sorted(set(cfg) - B2_KEYS)
    missing = sorted(B2_KEYS - {"description"} - set(cfg))
    if unknown or missing:
        raise FramesError("{}: unknown keys {}, missing keys {}".format(path, unknown, missing))
    if not NAME_RE.match(str(cfg["name"])):
        raise FramesError("{}: name {!r}: letters, digits, '.', '-'".format(path, cfg["name"]))
    for k in ("dt_fs", "d_expected", "d_tol"):
        if not positive(cfg[k]):
            raise FramesError("{}: {} must be a positive number".format(path, k))
    for k in ("frame", "step"):
        if not isinstance(cfg[k], int) or isinstance(cfg[k], bool) or cfg[k] < 0:
            raise FramesError("{}: {} must be an integer >= 0".format(path, k))
    pr = cfg["pair"]
    if (not isinstance(pr, list) or len(pr) != 2 or pr[0] == pr[1]
            or not all(isinstance(x, int) and not isinstance(x, bool) and x >= 1 for x in pr)):
        raise FramesError("{}: pair must be two different LAMMPS ids >= 1".format(path))
    g = cfg["grid"]
    if not isinstance(g, dict) or set(g) != GRID_KEYS or not all(positive(g[k]) for k in g):
        raise FramesError("{}: grid must be {{start, stop, step}}, positive numbers".format(path))
    for k in ("train_tsv", "traj", "start"):
        cfg[k] = os.path.join(root, cfg[k])
    return cfg


def scan_grid(g, box):
    n = int(round((g["stop"] - g["start"]) / g["step"]))
    if n < 1 or abs(g["start"] + n * g["step"] - g["stop"]) > nps.GRID_TOL:
        raise FramesError("grid: stop - start is not a positive multiple of step")
    ds = [round(g["start"] + k * g["step"], 6) for k in range(n + 1)]
    if ds[-1] >= min(box) / 2.0:
        raise FramesError("grid: d {} is not below half the shortest cell edge".format(ds[-1]))
    return ds


def set_b2(config, outdir, root=REPO, commit=None):
    commit = commit or nps.git_commit(root)
    if os.path.exists(outdir):
        raise FramesError("{}: exists".format(outdir))
    cfg = load_config_b2(config, root)
    dtr = cs.read_train(cfg["train_tsv"])
    dt, name = cfg["dt_fs"], cfg["name"]
    inp = check_timestep(cfg["start"], dt)
    box, _, atoms = nr.read_data(cfg["start"])
    ds = scan_grid(cfg["grid"], box)
    frame = None
    for k, fr in enumerate(nps.iter_lammps_xyz(cfg["traj"])):
        if k == cfg["frame"]:
            frame = fr
            break
    if frame is None:
        raise FramesError("{}: no frame {}".format(cfg["traj"], cfg["frame"]))
    step, sym, pos = frame
    if step != cfg["step"] or sym != [el for _, el, _ in atoms]:
        raise FramesError("{} frame {}: step {} (config {}) or elements differ from {}".format(
            cfg["traj"], cfg["frame"], step, cfg["step"], cfg["start"]))
    a, b = cfg["pair"][0] - 1, cfg["pair"][1] - 1
    if max(a, b) >= len(sym) or sym[a] != "Na" or sym[b] != "Na":
        raise FramesError("pair {}: two Na ids of the frame needed".format(cfg["pair"]))
    v = nps.vec(pos[a], pos[b], box)
    d_orig = nps.norm(v)
    if abs(d_orig - cfg["d_expected"]) > cfg["d_tol"]:
        raise FramesError("pair distance {:.4f} A, expected {} +- {}".format(
            d_orig, cfg["d_expected"], cfg["d_tol"]))
    u = [x / d_orig for x in v]
    mid = [pos[a][i] + 0.5 * v[i] for i in range(3)]
    d_train = dtr[cs.PAIRS.index("Na-Na")]
    t = step * dt / 1000.0
    group, ct = "B2_{}_f{:03d}".format(name, cfg["frame"]), "dc1_B2_Na-Na"
    frames, rows, nearest = [], [], []
    for d in ds:
        p = [list(x) for x in pos]
        p[a] = [mid[i] - 0.5 * d * u[i] for i in range(3)]
        p[b] = [mid[i] + 0.5 * d * u[i] for i in range(3)]
        dn, q = min((nps.norm(nps.vec(p[m], p[q], box)), q) for m in (a, b)
                    for q in range(len(p)) if q not in (a, b))
        nearest.append({"d_A": d, "nearest_other": sym[q], "id": q + 1, "distance_A": round(dn, 6)})
        frames.append((sym, p, box, "config_type={} dc1_set=B2 dc1_source={} dc1_step={} "
                       "dc1_group={} dc1_scan_d={:.6f}".format(ct, name, step, group, d)))
        rex = rel_exit(d, d_train)
        rows.append([len(rows), name, cfg["frame"], step, "{:.4f}".format(t), group, ct, "Na-Na",
                     cs.fmt(d), cs.fmt(d_train), "inf" if rex == math.inf else
                     "{:.4f}".format(rex), 0, "-", "-", len(sym)])
    os.makedirs(outdir)
    fx, mf = os.path.join(outdir, "frames.xyz"), os.path.join(outdir, "manifest.tsv")
    with open(fx, "w") as f:
        for sym_, p, box_, extra in frames:
            nps.write_frame(f, sym_, p, box_, extra)
    with open(mf, "w") as f:
        f.write("\t".join(MANIFEST_HEAD) + "\n")
        for r in rows:
            f.write("\t".join(str(x) for x in r) + "\n")
    with open(os.path.join(outdir, "SHA256SUMS"), "w") as f:
        f.write("{}  frames.xyz\n{}  manifest.tsv\n".format(nps.sha256(fx), nps.sha256(mf)))
    info = {"commit": commit, "set": "B2",
            "config": {"path": os.path.abspath(config), "sha256": nps.sha256(config)},
            "train_tsv": {"path": cfg["train_tsv"], "sha256": nps.sha256(cfg["train_tsv"])},
            "traj": {"path": cfg["traj"], "sha256": nps.sha256(cfg["traj"])},
            "start": {"path": cfg["start"], "sha256": nps.sha256(cfg["start"])},
            "in_lmp": {"path": inp, "sha256": nps.sha256(inp)},
            "name": name, "frame": cfg["frame"], "step": step, "time_ps": t, "box": list(box),
            "pair": cfg["pair"], "d_orig_A": d_orig, "u": u, "midpoint": mid, "grid_A": ds,
            "nearest": nearest, "n_frames": len(rows), "n_atoms": len(sym),
            "frames_xyz_sha256": nps.sha256(fx), "manifest_sha256": nps.sha256(mf)}
    with open(os.path.join(outdir, "info.json"), "w") as f:
        json.dump(info, f, indent=2)
        f.write("\n")
    return info, rows


def load_config_b1(path, root):
    with open(path) as f:
        cfg = json.load(f)
    if not isinstance(cfg, dict):
        raise FramesError("{}: not a JSON object".format(path))
    unknown = sorted(set(cfg) - B1_KEYS)
    missing = sorted(B1_KEYS - {"description"} - set(cfg))
    if unknown or missing:
        raise FramesError("{}: unknown keys {}, missing keys {}".format(path, unknown, missing))
    for k in ("first_ps", "spacing_ps", "breakup_ratio", "d0_tol_A"):
        if not positive(cfg[k]):
            raise FramesError("{}: {} must be a positive number".format(path, k))
    if cfg["breakup_ratio"] >= 1:
        raise FramesError("{}: breakup_ratio must be below 1".format(path))
    for k in ("train_tsv", "run_dir"):
        cfg[k] = os.path.join(root, cfg[k])
    return cfg


def b1_steps(cfg, ri):
    """Kept steps of every window: first_ps, then every spacing_ps, to the end of the hold."""
    dt, every = ri["system"]["dt_fs"], ri["system"]["dump_every"]
    ramp, last = ri["ramp_steps"], ri["ramp_steps"] + ri["hold_steps"]
    s = {}
    for k in ("first_ps", "spacing_ps"):
        s[k] = int(round(cfg[k] * 1000.0 / dt))
        if abs(s[k] * dt / 1000.0 - cfg[k]) > T_TOL or s[k] % every:
            raise FramesError("{} {}: not a whole number of dumps ({} steps of {} fs)".format(
                k, cfg[k], every, dt))
    if not ramp < s["first_ps"] <= last:
        raise FramesError("first_ps {}: step {} not after the ramp (step {}) and within the "
                          "hold (to step {})".format(cfg["first_ps"], s["first_ps"], ramp, last))
    return list(range(s["first_ps"], last + 1, s["spacing_ps"]))


def kind_of(x, y):
    return cs.PAIRS[cs.PAIR_OF[(cs.EL[x], cs.EL[y])]]


def set_b1(config, outdir, root=REPO, commit=None):
    commit = commit or nps.git_commit(root)
    if os.path.exists(outdir):
        raise FramesError("{}: exists".format(outdir))
    cfg = load_config_b1(config, root)
    dtr = cs.read_train(cfg["train_tsv"])
    run = cfg["run_dir"]
    ri_path = os.path.join(run, "run_info.json")
    with open(ri_path) as f:
        ri = json.load(f)
    if ri.get("mode") != "production" or not os.path.exists(os.path.join(run, "DONE")):
        raise FramesError("{}: not a production run with DONE".format(run))
    dt, every = ri["system"]["dt_fs"], ri["system"]["dump_every"]
    n_want = (ri["ramp_steps"] + ri["hold_steps"]) // every + 1
    steps = b1_steps(cfg, ri)
    start = os.path.join(run, "start.data")
    box, _, atoms = nr.read_data(start)
    els = [el for _, el, _ in atoms]
    fw = []
    for p in FRAMEWORK:
        if dtr[cs.PAIRS.index(p)] is None:
            raise FramesError("{}: no training minimum for {}".format(cfg["train_tsv"], p))
        fw.append((p, cs.PAIRS.index(p)))
    frames, rows, winfo = [], [], []
    for w in ri["windows"]:
        name, kind, d0 = w["dir"], w["kind"], w["d0"]
        a, b = w["i"] - 1, w["j"] - 1
        wdir = os.path.join(run, name)
        if not NAME_RE.match(name) or not os.path.exists(os.path.join(wdir, "DONE")):
            raise FramesError("{}: window not DONE".format(wdir))
        if not (0 <= a < len(els) and 0 <= b < len(els)) or kind_of(els[a], els[b]) != kind:
            raise FramesError("{}: ids {} {} are not a {} pair of {}".format(
                name, w["i"], w["j"], kind, start))
        inp = check_timestep(os.path.join(wdir, "in.lmp"), dt)
        traj = os.path.join(wdir, "traj.xyz")
        breakup, fwmin, got, n = None, None, {}, 0
        for k, (step, sym, pos) in enumerate(nps.iter_lammps_xyz(traj)):
            if step != k * every or sym != els:
                raise FramesError("{} frame {}: step {} (want {}) or elements differ from {}"
                                  .format(traj, k, step, k * every, start))
            mins = cs.pair_minima(sym, pos, box)
            for p, key in fw:
                if key in mins:
                    r = mins[key][0] / dtr[key]
                    if fwmin is None or r < fwmin[0]:
                        fwmin = (r, p, k)
                    if breakup is None and r < cfg["breakup_ratio"]:
                        breakup = {"frame": k, "step": step, "pair": p, "d_A": mins[key][0],
                                   "ids": [mins[key][1] + 1, mins[key][2] + 1]}
            if step in steps and breakup is None:
                got[step] = (k, sym, pos, mins)
            n += 1
        if n != n_want:
            raise FramesError("{}: {} frames, want {}".format(traj, n, n_want))
        key, ds = cs.PAIRS.index(kind), []
        for step in sorted(got):
            k, sym, pos, mins = got[step]
            d = nps.norm(nps.vec(pos[a], pos[b], box))
            if abs(d - d0) > cfg["d0_tol_A"]:
                raise FramesError("{} frame {}: {} {}-{} at {:.4f} A, d0 {} +- {}".format(
                    name, k, kind, w["i"], w["j"], d, d0, cfg["d0_tol_A"]))
            ds.append(d)
            fl = sorted(cs.PAIRS[x] for x, v in mins.items() if dtr[x] is None or v[0] < dtr[x])
            t = step * dt / 1000.0
            group, ct = "B1_" + name, "dc1_B1_" + kind
            frames.append((sym, pos, box, "config_type={} dc1_set=B1 dc1_source={} dc1_step={} "
                           "dc1_group={} dc1_d0={}".format(ct, name, step, group, d0)))
            rex = rel_exit(d, dtr[key])
            rows.append([len(rows), name, k, step, "{:.4f}".format(t), group, ct, kind,
                         cs.fmt(d), cs.fmt(dtr[key]), "inf" if rex == math.inf else
                         "{:.4f}".format(rex), len(fl), ",".join(fl) or "-", "-", len(sym)])
        winfo.append({"dir": name, "kind": kind, "i": w["i"], "j": w["j"], "d0": d0,
                      "n_frames_traj": n, "breakup": breakup,
                      "framework_min": {"ratio": fwmin[0], "pair": fwmin[1], "frame": fwmin[2]}
                      if fwmin else None,
                      "kept_steps": sorted(got), "d_A": [min(ds), max(ds)] if ds else None,
                      "traj": {"path": traj, "sha256": nps.sha256(traj)},
                      "in_lmp": {"path": inp, "sha256": nps.sha256(inp)}})
    os.makedirs(outdir)
    fx, mf = os.path.join(outdir, "frames.xyz"), os.path.join(outdir, "manifest.tsv")
    with open(fx, "w") as f:
        for sym, pos, box_, extra in frames:
            nps.write_frame(f, sym, pos, box_, extra)
    with open(mf, "w") as f:
        f.write("\t".join(MANIFEST_HEAD) + "\n")
        for r in rows:
            f.write("\t".join(str(x) for x in r) + "\n")
    with open(os.path.join(outdir, "SHA256SUMS"), "w") as f:
        f.write("{}  frames.xyz\n{}  manifest.tsv\n".format(nps.sha256(fx), nps.sha256(mf)))
    info = {"commit": commit, "set": "B1",
            "selection": "first_ps, then every spacing_ps, before the window's first "
                         "framework pair below breakup_ratio x its training minimum",
            "config": {"path": os.path.abspath(config), "sha256": nps.sha256(config)},
            "train_tsv": {"path": cfg["train_tsv"], "sha256": nps.sha256(cfg["train_tsv"])},
            "run_info": {"path": ri_path, "sha256": nps.sha256(ri_path),
                         "commit": ri.get("commit"), "model": ri.get("model")},
            "start": {"path": start, "sha256": nps.sha256(start)}, "box": list(box),
            "dt_fs": dt, "dump_every": every, "ramp_steps": ri["ramp_steps"],
            "hold_steps": ri["hold_steps"], "first_ps": cfg["first_ps"],
            "spacing_ps": cfg["spacing_ps"], "breakup_ratio": cfg["breakup_ratio"],
            "d0_tol_A": cfg["d0_tol_A"], "framework": list(FRAMEWORK), "windows": winfo,
            "n_frames": len(rows), "n_atoms": len(els),
            "frames_xyz_sha256": nps.sha256(fx), "manifest_sha256": nps.sha256(mf)}
    with open(os.path.join(outdir, "info.json"), "w") as f:
        json.dump(info, f, indent=2)
        f.write("\n")
    return info, rows


def check_sums(setdir):
    """SETDIR/SHA256SUMS -> {name: sha256}, after checking every listed file."""
    sums = {}
    with open(os.path.join(setdir, "SHA256SUMS")) as f:
        for line in f:
            h, name = line.rstrip("\n").split("  ", 1)
            if nps.sha256(os.path.join(setdir, name)) != h:
                raise FramesError("{}/{}: sha256 differs from SHA256SUMS".format(setdir, name))
            sums[name] = h
    if sorted(sums) != ["frames.xyz", "manifest.tsv"]:
        raise FramesError("{}/SHA256SUMS: lists {}".format(setdir, sorted(sums)))
    return sums


def frame_blocks(path):
    """extxyz -> list of frames, each its lines (count, comment, atoms) verbatim."""
    blocks = []
    with open(path) as f:
        lines = f.read().splitlines()
    k = 0
    while k < len(lines) and lines[k].strip():
        n = int(lines[k])
        if k + 2 + n > len(lines):
            raise FramesError("{}: file ends inside frame {}".format(path, len(blocks)))
        blocks.append(lines[k:k + 2 + n])
        k += 2 + n
    return blocks


def pick(setdir, outdir, indices, commit=None):
    commit = commit or nps.git_commit(REPO)
    if os.path.exists(outdir):
        raise FramesError("{}: exists".format(outdir))
    if not indices or len(set(indices)) != len(indices):
        raise FramesError("indices: give at least one, no repeats")
    sums = check_sums(setdir)
    with open(os.path.join(setdir, "manifest.tsv")) as f:
        man = [line.rstrip("\n").split("\t") for line in f]
    if man[0] != MANIFEST_HEAD:
        raise FramesError("{}/manifest.tsv: not a set-a manifest".format(setdir))
    rows = man[1:]
    blocks = frame_blocks(os.path.join(setdir, "frames.xyz"))
    if len(blocks) != len(rows) or [r[0] for r in rows] != [str(i) for i in range(len(rows))]:
        raise FramesError("{}: frames.xyz and manifest.tsv do not match".format(setdir))
    out_rows, out_blocks = [], []
    for i in sorted(indices):
        if not 0 <= i < len(rows):
            raise FramesError("index {}: the set has {} frames".format(i, len(rows)))
        r, head = rows[i], blocks[i][1].split()
        want = ["dc1_source=" + r[1], "dc1_step=" + r[3]]
        if any(w not in head for w in want):
            raise FramesError("frame {}: header does not match its manifest row".format(i))
        out_rows.append(r)
        out_blocks.append(blocks[i])
    os.makedirs(outdir)
    fx, mf = os.path.join(outdir, "frames.xyz"), os.path.join(outdir, "manifest.tsv")
    with open(fx, "w") as f:
        f.write("\n".join(line for b in out_blocks for line in b) + "\n")
    with open(mf, "w") as f:
        f.write("\n".join("\t".join(r) for r in [MANIFEST_HEAD] + out_rows) + "\n")
    with open(os.path.join(outdir, "SHA256SUMS"), "w") as f:
        f.write("{}  frames.xyz\n{}  manifest.tsv\n".format(nps.sha256(fx), nps.sha256(mf)))
    info = {"commit": commit, "set_dir": os.path.abspath(setdir), "set_sha256": sums,
            "indices": sorted(indices), "n_frames": len(out_rows),
            "n_atoms": [int(r[-1]) for r in out_rows],
            "frames_xyz_sha256": nps.sha256(fx), "manifest_sha256": nps.sha256(mf)}
    with open(os.path.join(outdir, "info.json"), "w") as f:
        json.dump(info, f, indent=2)
        f.write("\n")
    return info, out_rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("set-a")
    p.add_argument("config")
    p.add_argument("outdir")
    p = sub.add_parser("set-b3")
    p.add_argument("config")
    p.add_argument("outdir")
    p = sub.add_parser("set-b2")
    p.add_argument("config")
    p.add_argument("outdir")
    p = sub.add_parser("set-b1")
    p.add_argument("config")
    p.add_argument("outdir")
    p = sub.add_parser("pick")
    p.add_argument("setdir")
    p.add_argument("outdir")
    p.add_argument("indices", type=int, nargs="+")
    a = ap.parse_args(argv)
    if a.cmd not in ("set-a", "set-b3", "set-b2", "set-b1", "pick"):
        ap.print_help()
        return 2
    try:
        if a.cmd == "pick":
            info, rows = pick(a.setdir, a.outdir, a.indices)
        elif a.cmd == "set-b3":
            info, rows = set_b3(a.config, a.outdir)
        elif a.cmd == "set-b2":
            info, rows = set_b2(a.config, a.outdir)
        elif a.cmd == "set-b1":
            info, rows = set_b1(a.config, a.outdir)
        else:
            info, rows = set_a(a.config, a.outdir)
    except (FramesError, cs.ScreenError, nps.ScanError, nr.RestraintError, OSError,
            ValueError, KeyError) as e:
        print("ERROR: {}".format(e), file=sys.stderr)
        return 1
    if a.cmd == "pick":
        for r in rows:
            print("index {}: {} frame {} (step {}), {} {} A, {} atoms".format(
                r[0], r[1], r[2], r[3], r[7], r[8], r[-1]))
        print("wrote {}/frames.xyz (sha256 {})".format(a.outdir, info["frames_xyz_sha256"]))
        return 0
    if a.cmd == "set-b2":
        print("{} frame {} (step {}): Na {} at {:.4f} A; {} frames, d {} to {} A".format(
            info["name"], info["frame"], info["step"], info["pair"], info["d_orig_A"],
            info["n_frames"], info["grid_A"][0], info["grid_A"][-1]))
        for x in info["nearest"]:
            print("  d {:.2f}: nearest other {} {} at {:.4f} A".format(
                x["d_A"], x["nearest_other"], x["id"], x["distance_A"]))
        print("wrote {}/frames.xyz (sha256 {})".format(a.outdir, info["frames_xyz_sha256"]))
        return 0
    if a.cmd == "set-b1":
        for w in info["windows"]:
            fm, bk = w["framework_min"], w["breakup"]
            print("{:<10} {} {}-{} d0 {}: {} frames; framework min {}; "
                  "breakup {}; kept {}{}".format(
                      w["dir"], w["kind"], w["i"], w["j"], w["d0"], w["n_frames_traj"],
                      "{:.4f} ({}, frame {})".format(fm["ratio"], fm["pair"], fm["frame"])
                      if fm else "none",
                      "frame {} {} {:.4f} A".format(bk["frame"], bk["pair"], bk["d_A"])
                      if bk else "none", len(w["kept_steps"]),
                      ", d {:.4f}-{:.4f} A".format(*w["d_A"]) if w["d_A"] else ""))
        print("set B1: {} frames of {} atoms".format(info["n_frames"], info["n_atoms"]))
        print("wrote {}/frames.xyz (sha256 {})".format(a.outdir, info["frames_xyz_sha256"]))
        return 0
    if a.cmd == "set-b3":
        for s in info["sources"]:
            print("{:<16} frames {}-{}: {} flagged, {} kept, {} motifs".format(
                s["name"], s["frames"][0], s["frames"][1], s["n_flagged_frames"], s["n_kept"],
                s["n_motifs"]))
        print("caps: " + ", ".join("{} {:.4f} ({})".format(k, v, info["caps_from"][k])
                                   for k, v in info["caps_A"].items()))
        print("hosts: {} candidate frames".format(info["n_host_candidates"]))
        print("set B3: {} motifs, {} built, {} dropped {}".format(
            info["n_motifs"], info["n_frames"], info["n_dropped"], info["dropped_by_reason"]))
        print("wrote {}/frames.xyz (sha256 {})".format(a.outdir, info["frames_xyz_sha256"]))
        return 0
    for s in info["sources"]:
        print("{:<16} {} atoms: {} flagged frames, {} kept ({} anchors, {} anchor pairs "
              "closer than spacing)".format(s["name"], s["n_atoms"], s["n_flagged_frames"],
                                             s["n_kept"], s["n_anchor_frames"],
                                             s["n_close_anchor_pairs"]))
    by_ct = {}
    for r in rows:
        by_ct[r[6]] = by_ct.get(r[6], 0) + 1
    print("set A: {} frames; ".format(info["n_frames"]) + ", ".join(
        "{} {}".format(k, by_ct[k]) for k in sorted(by_ct)))
    print("wrote {}/frames.xyz (sha256 {})".format(a.outdir, info["frames_xyz_sha256"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
