#!/usr/bin/env python3
"""Na-Na pair scan of a MACE model on one MLMD frame, and Na distance reports (claim ID-11,
docs/a3-na-na.md).

    python3 src/na_pair_scan.py build CONFIG
    python3 src/na_pair_scan.py read SCAN_DIR EVAL.xyz OUTDIR
    python3 src/na_pair_scan.py track TRAJ START_DATA OUT.tsv
    python3 src/na_pair_scan.py coverage EXTXYZ OUT.tsv

build (clean tree): CONFIG (configs/na_pair_scan/*.json; paths relative to the repo) names
a LAMMPS dump xyz (traj), its start.data (orthorhombic box), a 0-based frame index and the
step it must carry, two 0-based atom indices (both Na), their expected distance in that
frame (checked within d_tol) and a grid of separations d (start, stop, step; it must hold
D_REF and every d of the rule window). Per d the two atoms are moved symmetrically about
their midpoint along the line joining them (minimum image); every other atom stays fixed.
Writes OUT/scan.xyz (extxyz: first the unmodified frame, scan_kind=orig, then one frame per
d, scan_kind=scan), OUT/SHA256SUMS (scan.xyz, as scripts/prep_mace_eval.py needs) and
OUT/info.json (inputs with sha256, pair, d_orig, unit vector, grid, commit). OUT must not
exist.

read: EVAL.xyz is mace_eval_configs on SCAN_DIR/scan.xyz (same frames in the same order;
species equal, positions within POS_TOL under the minimum image). The rule, fixed in
docs/a3-na-na.md before the evaluation:
  dE(d) = E(d) - E(D_REF); dE_min = min of dE(d) over D_LO <= d <= D_HI;
  yes (no short-range barrier) if dE_min <= YES_MAX; no if dE_min >= NO_MIN;
  inconclusive otherwise.
Reported only: F_sep(d) = (F_b - F_a).u / 2 in eV/A (u points from atom a to atom b, so
F_sep > 0 pushes the pair apart), the nearest other atom to either moved atom, and
E(orig) - E(D_REF). Writes OUTDIR/scan.tsv and OUTDIR/verdict.json; OUTDIR must not exist.

track: per frame of TRAJ, the minimum Na-Na, Na-C and Na-N distances (minimum image in the
start.data box) -> OUT.tsv (frame, step, d_NaNa, d_NaC, d_NaN); prints the minimum of each.
A truncated last frame (run killed while writing) is dropped with a warning.
coverage: the same minima per frame of an extxyz with an orthorhombic Lattice and full pbc
(e.g. data/consolidado/train.xyz); frames without Na are skipped -> OUT.tsv (frame,
config_type, n_Na, d_NaNa, d_NaC, d_NaN); prints the minima overall and per config_type.
NA where a pair type is absent. OUT.tsv must not exist.
Standard library only; runs on Python >= 3.6.
"""
import argparse
import datetime
import hashlib
import json
import math
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import mace_errors as me  # noqa: E402  (extxyz reader)

D_REF = 2.5      # A: the reference separation of the rule
D_LO = 1.0       # A: rule window, lower end
D_HI = 2.0       # A: rule window, upper end
YES_MAX = 0.5    # eV: dE_min at or below it -> yes (no short-range barrier)
NO_MIN = 2.0     # eV: dE_min at or above it -> no
POS_TOL = 1e-6   # A: eval positions vs scan positions
GRID_TOL = 1e-6  # A
STEP_RE = re.compile(r"Timestep:\s*(\d+)")
PAIRS = (("NaNa", "Na"), ("NaC", "C"), ("NaN", "N"))


class ScanError(Exception):
    pass


# ---------------------------------------------------------------- helpers

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git_commit(repo=REPO):
    dirty = subprocess.check_output(["git", "-C", repo, "status", "--porcelain"]).decode()
    if dirty.strip():
        raise ScanError("dirty tree: commit first (results record the exact commit)\n" + dirty)
    return subprocess.check_output(["git", "-C", repo, "rev-parse", "HEAD"]).decode().strip()


def mic(x, L):
    return x - L * round(x / L)


def vec(p, q, box):
    """Minimum-image vector from p to q."""
    return [mic(q[i] - p[i], box[i]) for i in range(3)]


def norm(v):
    return math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])


def min_dist(P, Q, box, same=False):
    """Smallest minimum-image distance between a point of P and a point of Q (None if no
    pair). same=True: P is Q, pairs i<j only."""
    Lx, Ly, Lz = box
    best = None
    for i, p in enumerate(P):
        px, py, pz = p
        for q in (Q[i + 1:] if same else Q):
            dx = q[0] - px
            dx -= Lx * round(dx / Lx)
            dy = q[1] - py
            dy -= Ly * round(dy / Ly)
            dz = q[2] - pz
            dz -= Lz * round(dz / Lz)
            d2 = dx * dx + dy * dy + dz * dz
            if best is None or d2 < best:
                best = d2
    return None if best is None else math.sqrt(best)


def na_minima(sym, pos, box):
    """-> {'NaNa': d or None, 'NaC': ..., 'NaN': ...}, n_Na."""
    by = {}
    for s, p in zip(sym, pos):
        by.setdefault(s, []).append(p)
    na = by.get("Na", [])
    out = {}
    for key, el in PAIRS:
        if el == "Na":
            out[key] = min_dist(na, na, box, same=True)
        else:
            out[key] = min_dist(na, by.get(el, []), box)
    return out, len(na)


def fmt(x, digits=4):
    return "NA" if x is None else "{:.{}f}".format(x, digits)


def read_box(path):
    """start.data -> (Lx, Ly, Lz); refuses a triclinic box."""
    box = {}
    with open(path) as f:
        for line in f:
            t = line.split()
            if len(t) >= 4 and t[2:4] in (["xlo", "xhi"], ["ylo", "yhi"], ["zlo", "zhi"]):
                box[t[2][0]] = float(t[1]) - float(t[0])
            if len(t) >= 6 and t[3:6] == ["xy", "xz", "yz"]:
                raise ScanError("{}: triclinic box".format(path))
            if t[:1] == ["Atoms"]:
                break
    if sorted(box) != ["x", "y", "z"]:
        raise ScanError("{}: box lines not found".format(path))
    return (box["x"], box["y"], box["z"])


def iter_lammps_xyz(path):
    """Yield (step, symbols, positions) per frame of a LAMMPS dump xyz."""
    with open(path) as f:
        while True:
            line = f.readline()
            if not line.strip():
                return
            n = int(line.split()[0])
            head = f.readline()
            m = STEP_RE.search(head)
            if not m:
                raise ScanError("{}: no Timestep in {!r}".format(path, head.strip()))
            step = int(m.group(1))
            sym, pos = [], []
            for _ in range(n):
                t = f.readline().split()
                if len(t) < 4:
                    print("warning: truncated frame at step {} in {}: dropped".format(step, path),
                          file=sys.stderr)
                    return
                sym.append(t[0])
                pos.append([float(x) for x in t[1:4]])
            yield step, sym, pos


def write_frame(f, sym, pos, box, extra):
    f.write("{}\n".format(len(sym)))
    f.write('Lattice="{:.6f} 0.0 0.0 0.0 {:.6f} 0.0 0.0 0.0 {:.6f}" '
            'Properties=species:S:1:pos:R:3 {} pbc="T T T"\n'.format(box[0], box[1], box[2], extra))
    for s, p in zip(sym, pos):
        f.write("{} {:.8f} {:.8f} {:.8f}\n".format(s, p[0], p[1], p[2]))


def grid(g):
    n = int(round((g["stop"] - g["start"]) / g["step"]))
    if n < 1 or abs(g["start"] + n * g["step"] - g["stop"]) > GRID_TOL:
        raise ScanError("grid: stop - start is not a multiple of step")
    ds = [round(g["start"] + k * g["step"], 6) for k in range(n + 1)]
    if ds[0] <= 0:
        raise ScanError("grid: d must be > 0")
    if not any(abs(d - D_REF) <= GRID_TOL for d in ds):
        raise ScanError("grid: no point at D_REF = {}".format(D_REF))
    if ds[0] > D_LO + GRID_TOL or ds[-1] < D_HI - GRID_TOL:
        raise ScanError("grid: does not cover the rule window [{}, {}]".format(D_LO, D_HI))
    return ds


# ---------------------------------------------------------------- build

def build(config, root=REPO, commit=None):
    with open(config) as f:
        cfg = json.load(f)
    traj = os.path.join(root, cfg["traj"])
    start = os.path.join(root, cfg["start_data"])
    out = os.path.join(root, cfg["out"])
    if os.path.exists(out):
        raise ScanError("{}: exists".format(out))
    ds = grid(cfg["grid"])
    box = read_box(start)
    frame = None
    for k, fr in enumerate(iter_lammps_xyz(traj)):
        if k == cfg["frame"]:
            frame = fr
            break
    if frame is None:
        raise ScanError("{}: no frame {}".format(traj, cfg["frame"]))
    step, sym, pos = frame
    if step != cfg["step"]:
        raise ScanError("frame {}: step {} != {}".format(cfg["frame"], step, cfg["step"]))
    a, b = cfg["pair"]
    if a == b or sym[a] != "Na" or sym[b] != "Na":
        raise ScanError("pair {}: species {}, {} (two distinct Na needed)".format(
            cfg["pair"], sym[a], sym[b]))
    v = vec(pos[a], pos[b], box)
    d_orig = norm(v)
    if abs(d_orig - cfg["d_expected"]) > cfg["d_tol"]:
        raise ScanError("pair distance {:.4f} A, expected {} +- {}".format(
            d_orig, cfg["d_expected"], cfg["d_tol"]))
    u = [x / d_orig for x in v]
    mid = [pos[a][i] + 0.5 * v[i] for i in range(3)]
    os.makedirs(out)
    scan = os.path.join(out, "scan.xyz")
    with open(scan, "w") as f:
        write_frame(f, sym, pos, box,
                    "config_type=na_pair_scan scan_kind=orig scan_d={:.6f}".format(d_orig))
        for d in ds:
            p = [list(x) for x in pos]
            p[a] = [mid[i] - 0.5 * d * u[i] for i in range(3)]
            p[b] = [mid[i] + 0.5 * d * u[i] for i in range(3)]
            write_frame(f, sym, p, box,
                        "config_type=na_pair_scan scan_kind=scan scan_d={:.6f}".format(d))
    with open(os.path.join(out, "SHA256SUMS"), "w") as f:
        f.write("{}  scan.xyz\n".format(sha256(scan)))
    info = {
        "config": {"path": cfg_rel(config, root), "sha256": sha256(config)},
        "traj": {"path": cfg["traj"], "sha256": sha256(traj)},
        "start_data": {"path": cfg["start_data"], "sha256": sha256(start)},
        "frame": cfg["frame"], "step": step, "pair": [a, b], "box": list(box),
        "d_orig": d_orig, "u": u, "midpoint": mid, "grid": ds,
        "rule": {"D_REF": D_REF, "D_LO": D_LO, "D_HI": D_HI, "YES_MAX": YES_MAX,
                 "NO_MIN": NO_MIN},
        "commit": commit,
        "created": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    with open(os.path.join(out, "info.json"), "w") as f:
        json.dump(info, f, indent=1)
    print("{}: {} frames (orig + {} d from {} to {} A); pair {} at {:.4f} A".format(
        scan, len(ds) + 1, len(ds), ds[0], ds[-1], [a, b], d_orig))
    return out


def cfg_rel(path, root):
    try:
        return os.path.relpath(os.path.abspath(path), os.path.abspath(root))
    except ValueError:
        return path


# ---------------------------------------------------------------- read

def verdict_of(de_min):
    if de_min <= YES_MAX:
        return "yes"
    if de_min >= NO_MIN:
        return "no"
    return "inconclusive"


def read(scan_dir, eval_path, outdir, commit=None):
    if os.path.exists(outdir):
        raise ScanError("{}: exists".format(outdir))
    with open(os.path.join(scan_dir, "info.json")) as f:
        info = json.load(f)
    scan_path = os.path.join(scan_dir, "scan.xyz")
    ref = me.read_extxyz(scan_path)
    ev = me.read_extxyz(eval_path)
    if len(ref) != len(ev):
        raise ScanError("{} frames in eval, {} in scan".format(len(ev), len(ref)))
    box = info["box"]
    a, b = info["pair"]
    u = info["u"]
    rows = []
    for k, (r, e) in enumerate(zip(ref, ev)):
        if r["species"] != e["species"]:
            raise ScanError("frame {}: species differ".format(k))
        rp, ep = r["arrays"]["pos"], e["arrays"]["pos"]
        for p, q in zip(rp, ep):
            if norm(vec(p, q, box)) > POS_TOL:
                raise ScanError("frame {}: positions differ from scan.xyz".format(k))
        if "MACE_energy" not in e["info"] or "MACE_forces" not in e["arrays"]:
            raise ScanError("frame {}: no MACE_energy or MACE_forces".format(k))
        E = float(e["info"]["MACE_energy"])
        F = e["arrays"]["MACE_forces"]
        f_sep = 0.5 * sum((F[b][i] - F[a][i]) * u[i] for i in range(3))
        others = [(s, p) for j, (s, p) in enumerate(zip(r["species"], rp)) if j not in (a, b)]
        near = None
        for s, p in others:
            dd = min(norm(vec(rp[a], p, box)), norm(vec(rp[b], p, box)))
            if near is None or dd < near[1]:
                near = (s, dd)
        rows.append({"kind": r["info"].get("scan_kind"), "d": float(r["info"]["scan_d"]),
                     "E": E, "F_sep": f_sep, "near_el": near[0], "near_d": near[1]})
    scan_rows = [x for x in rows if x["kind"] == "scan"]
    ref_rows = [x for x in scan_rows if abs(x["d"] - D_REF) <= GRID_TOL]
    if len(ref_rows) != 1:
        raise ScanError("no single frame at D_REF = {}".format(D_REF))
    e_ref = ref_rows[0]["E"]
    win = [x for x in scan_rows if D_LO - GRID_TOL <= x["d"] <= D_HI + GRID_TOL]
    if not win:
        raise ScanError("no frame in the rule window")
    for x in rows:
        x["dE"] = x["E"] - e_ref
    lo = min(win, key=lambda x: x["dE"])
    orig = [x for x in rows if x["kind"] == "orig"]
    verdict = verdict_of(lo["dE"])
    os.makedirs(outdir)
    with open(os.path.join(outdir, "scan.tsv"), "w") as f:
        f.write("kind\td_A\tE_eV\tdE_eV\tF_sep_eV_per_A\tnearest_other\td_nearest_A\n")
        for x in rows:
            f.write("{}\t{:.4f}\t{:.6f}\t{:.6f}\t{:.6f}\t{}\t{:.4f}\n".format(
                x["kind"], x["d"], x["E"], x["dE"], x["F_sep"], x["near_el"], x["near_d"]))
    out = {
        "rule": {"D_REF": D_REF, "D_LO": D_LO, "D_HI": D_HI, "YES_MAX": YES_MAX,
                 "NO_MIN": NO_MIN},
        "dE_min_eV": lo["dE"], "d_at_min_A": lo["d"], "verdict": verdict,
        "E_ref_eV": e_ref, "n_window": len(win), "n_scan": len(scan_rows),
        "reported": {"dE_orig_eV": orig[0]["dE"] if orig else None,
                     "d_orig_A": orig[0]["d"] if orig else None},
        "inputs": {"scan.xyz": sha256(scan_path), "eval.xyz": sha256(eval_path),
                   "info.json": sha256(os.path.join(scan_dir, "info.json"))},
        "commit": commit,
    }
    with open(os.path.join(outdir, "verdict.json"), "w") as f:
        json.dump(out, f, indent=1)
    print("dE_min = {:.4f} eV at d = {:.2f} A (window {}-{} A, ref {} A): {}".format(
        lo["dE"], lo["d"], D_LO, D_HI, D_REF, verdict))
    return out


# ---------------------------------------------------------------- track, coverage

def track(traj, start, out):
    if os.path.exists(out):
        raise ScanError("{}: exists".format(out))
    box = read_box(start)
    rows = []
    for k, (step, sym, pos) in enumerate(iter_lammps_xyz(traj)):
        m, _ = na_minima(sym, pos, box)
        rows.append((k, step, m))
    with open(out, "w") as f:
        f.write("frame\tstep\td_NaNa\td_NaC\td_NaN\n")
        for k, step, m in rows:
            f.write("{}\t{}\t{}\t{}\t{}\n".format(k, step, *(fmt(m[key]) for key, _ in PAIRS)))
    summary = {}
    for key, _ in PAIRS:
        vals = [(m[key], k) for k, _, m in rows if m[key] is not None]
        summary[key] = min(vals) if vals else None
    print("{}: {} frames; ".format(traj, len(rows)) + "; ".join(
        "min {} {} (frame {})".format(key, fmt(v[0], 2), v[1]) if v else "min {} NA".format(key)
        for key, v in summary.items()))
    return rows


def iter_extxyz_pos(path):
    """Yield (info, species, positions) per frame; only species and pos are parsed."""
    with open(path) as f:
        k = 0
        while True:
            line = f.readline()
            if not line.strip():
                return
            n = int(line)
            info = me.parse_comment(f.readline())
            props = me.parse_properties(info.get("Properties"), "{} frame {}".format(path, k))
            col, i_sp, i_pos = 0, None, None
            for name, _, c in props:
                if name == "species":
                    i_sp = col
                elif name == "pos":
                    i_pos = col
                col += c
            if i_sp is None or i_pos is None:
                raise ScanError("{} frame {}: no species or pos".format(path, k))
            sym, pos = [], []
            for _ in range(n):
                t = f.readline().split()
                sym.append(t[i_sp])
                pos.append([float(x) for x in t[i_pos:i_pos + 3]])
            yield info, sym, pos
            k += 1


def ortho_box(info, where):
    lat = [float(x) for x in info.get("Lattice", "").split()]
    if len(lat) != 9 or any(lat[i] != 0.0 for i in (1, 2, 3, 5, 6, 7)):
        raise ScanError("{}: Lattice is not orthorhombic".format(where))
    pbc = info.get("pbc", "T T T").split()
    if pbc != ["T", "T", "T"]:
        raise ScanError("{}: pbc is not T T T".format(where))
    return (lat[0], lat[4], lat[8])


def coverage(path, out):
    if os.path.exists(out):
        raise ScanError("{}: exists".format(out))
    rows = []
    for k, (info, sym, pos) in enumerate(iter_extxyz_pos(path)):
        if "Na" not in sym:
            continue
        box = ortho_box(info, "{} frame {}".format(path, k))
        m, n_na = na_minima(sym, pos, box)
        rows.append((k, info.get("config_type", "NA"), n_na, m))
    with open(out, "w") as f:
        f.write("frame\tconfig_type\tn_Na\td_NaNa\td_NaC\td_NaN\n")
        for k, ct, n_na, m in rows:
            f.write("{}\t{}\t{}\t{}\t{}\t{}\n".format(
                k, ct, n_na, *(fmt(m[key]) for key, _ in PAIRS)))

    def minima(sel):
        res = []
        for key, _ in PAIRS:
            vals = [(m[key], k) for k, _, _, m in sel if m[key] is not None]
            res.append("{} {}".format(key, fmt(min(vals)[0], 2) if vals else "NA"))
        return ", ".join(res)

    print("{}: {} frames with Na; min {}".format(path, len(rows), minima(rows)))
    for ct in sorted(set(r[1] for r in rows)):
        sel = [r for r in rows if r[1] == ct]
        print("  {:<28} {:>5} frames  {}".format(ct, len(sel), minima(sel)))
    return rows


# ---------------------------------------------------------------- main

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("build")
    p.add_argument("config")
    p = sub.add_parser("read")
    p.add_argument("scan_dir")
    p.add_argument("eval_xyz")
    p.add_argument("outdir")
    p = sub.add_parser("track")
    p.add_argument("traj")
    p.add_argument("start_data")
    p.add_argument("out")
    p = sub.add_parser("coverage")
    p.add_argument("extxyz")
    p.add_argument("out")
    args = ap.parse_args(argv)
    try:
        if args.cmd == "build":
            build(args.config, REPO, git_commit())
        elif args.cmd == "read":
            read(args.scan_dir, args.eval_xyz, args.outdir, git_commit())
        elif args.cmd == "track":
            track(args.traj, args.start_data, args.out)
        elif args.cmd == "coverage":
            coverage(args.extxyz, args.out)
        else:
            ap.print_help()
            return 2
    except (ScanError, me.MetricsError) as e:
        print("error: {}".format(e), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
