#!/usr/bin/env python3
"""Frame sets of the directed cycle, iteration 1 (docs/directed-cycle-1.md, ADR-0022).

    python3 src/dc1_frames.py set-a CONFIG OUTDIR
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

pick (clean tree): frames of a set-a output by manifest index, e.g. a labelling batch.
SETDIR's SHA256SUMS must hold; each picked frame is copied verbatim and its dc1_source and
dc1_step must match its manifest row. OUTDIR (new): frames.xyz (in index order),
manifest.tsv (the picked rows, original index kept), SHA256SUMS and info.json (SETDIR
with its checksums, indices, commit).
Standard library only; runs on Python >= 3.6.
"""
import argparse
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
    p = sub.add_parser("pick")
    p.add_argument("setdir")
    p.add_argument("outdir")
    p.add_argument("indices", type=int, nargs="+")
    a = ap.parse_args(argv)
    if a.cmd not in ("set-a", "pick"):
        ap.print_help()
        return 2
    try:
        if a.cmd == "pick":
            info, rows = pick(a.setdir, a.outdir, a.indices)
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
