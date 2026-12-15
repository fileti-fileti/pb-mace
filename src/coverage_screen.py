#!/usr/bin/env python3
"""Pair-distance coverage screen: the first detector of the directed cycle (ADR-0022).

    python3 src/coverage_screen.py train EXTXYZ OUT.tsv
    python3 src/coverage_screen.py traj TRAJ START_DATA TRAIN.tsv OUTDIR

For each element pair (elements of ELEMENT_ORDER), the smallest minimum-image distance
below RC = 6.0 A (A3's r_max) in a frame. Orthorhombic cells only; a cell list keeps it
linear in the number of atoms.
train: minima over every frame of EXTXYZ (pbc T T T). OUT.tsv (new): pair, d_min_A (NA if
no pair of that kind within RC in any frame), frame, config_type, i, j (0-based).
traj: minima per frame of a LAMMPS dump xyz (sorted by id; box from START_DATA). A pair
kind is flagged in a frame when its minimum there is below the training minimum (strict),
or when the training has no pair of that kind within RC. OUTDIR (new):
  frames.tsv   frame, step, one column per pair kind (NA: none within RC);
  flags.tsv    frame, step, pair, d, d_train, LAMMPS ids i j of the closest pair;
  summary.tsv  pair, d_train, run minimum and its frame, frames flagged, first flagged
               frame and step.
Reported only; it reads no rule. Standard library only; runs on Python >= 3.6.
"""
import argparse
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import na_pair_scan as nps  # noqa: E402  (readers: extxyz, LAMMPS xyz, box; ScanError)

RC = 6.0
ELEMENT_ORDER = ("Fe", "C", "N", "Na", "O", "H")
EL = {e: k for k, e in enumerate(ELEMENT_ORDER)}
PAIRS = ["{}-{}".format(ELEMENT_ORDER[a], ELEMENT_ORDER[b])
         for a in range(len(ELEMENT_ORDER)) for b in range(a, len(ELEMENT_ORDER))]
PAIR_OF = {}
for _a in range(len(ELEMENT_ORDER)):
    for _b in range(len(ELEMENT_ORDER)):
        PAIR_OF[(_a, _b)] = PAIRS.index("{}-{}".format(ELEMENT_ORDER[min(_a, _b)],
                                                       ELEMENT_ORDER[max(_a, _b)]))


class ScreenError(Exception):
    pass


def pair_minima(sym, pos, box, rc=RC):
    """-> {pair index: (d, i, j)} for pairs closer than rc (minimum image, i < j)."""
    try:
        kind = [EL[s] for s in sym]
    except KeyError as e:
        raise ScreenError("element {} not in {}".format(e, ELEMENT_ORDER))
    L = box
    # cells at least rc wide; with fewer than 3 per axis the neighbour set is every cell
    n = [max(1, int(L[k] // rc)) for k in range(3)]
    X = [p[0] % L[0] for p in pos]
    Y = [p[1] % L[1] for p in pos]
    Z = [p[2] % L[2] for p in pos]
    cells = {}
    for i in range(len(pos)):
        c = (min(int(X[i] / L[0] * n[0]), n[0] - 1), min(int(Y[i] / L[1] * n[1]), n[1] - 1),
             min(int(Z[i] / L[2] * n[2]), n[2] - 1))
        cells.setdefault(c, []).append(i)
    Lx, Ly, Lz = L
    hx, hy, hz = Lx / 2, Ly / 2, Lz / 2
    rc2 = rc * rc
    best = {}
    for (a, b, c), members in cells.items():
        neigh = set(((a + da) % n[0], (b + db) % n[1], (c + dc) % n[2])
                    for da in (-1, 0, 1) for db in (-1, 0, 1) for dc in (-1, 0, 1))
        cand = [j for nc in neigh for j in cells.get(nc, ())]
        for i in members:
            xi, yi, zi, ki = X[i], Y[i], Z[i], kind[i]
            for j in cand:
                if j <= i:
                    continue
                dx = X[j] - xi
                if dx > hx:
                    dx -= Lx
                elif dx < -hx:
                    dx += Lx
                dy = Y[j] - yi
                if dy > hy:
                    dy -= Ly
                elif dy < -hy:
                    dy += Ly
                dz = Z[j] - zi
                if dz > hz:
                    dz -= Lz
                elif dz < -hz:
                    dz += Lz
                d2 = dx * dx + dy * dy + dz * dz
                if d2 < rc2:
                    key = PAIR_OF[(ki, kind[j])]
                    old = best.get(key)
                    if old is None or d2 < old[0]:
                        best[key] = (d2, i, j)
    return {k: (math.sqrt(v[0]), v[1], v[2]) for k, v in best.items()}


def fmt(x):
    return "NA" if x is None else "{:.4f}".format(x)


def train(path, out):
    if os.path.exists(out):
        raise ScreenError("{}: exists".format(out))
    best = {}
    nf = 0
    for k, (info, sym, pos) in enumerate(nps.iter_extxyz_pos(path)):
        box = nps.ortho_box(info, "{} frame {}".format(path, k))
        for key, (d, i, j) in pair_minima(sym, pos, box).items():
            if key not in best or d < best[key][0]:
                best[key] = (d, k, info.get("config_type", "NA"), i, j)
        nf += 1
    with open(out, "w") as f:
        f.write("pair\td_min_A\tframe\tconfig_type\ti\tj\n")
        for key, name in enumerate(PAIRS):
            v = best.get(key)
            f.write("{}\t{}\n".format(name, "\t".join(
                ["NA"] * 5 if v is None else [fmt(v[0]), str(v[1]), v[2], str(v[3]), str(v[4])])))
    print("{}: {} frames; {} of {} pair kinds within {} A".format(path, nf, len(best),
                                                                   len(PAIRS), RC))
    return best


def read_train(path):
    out = {}
    with open(path) as f:
        head = f.readline().rstrip("\n").split("\t")
        if head[:2] != ["pair", "d_min_A"]:
            raise ScreenError("{}: not a coverage_screen train table".format(path))
        for line in f:
            t = line.rstrip("\n").split("\t")
            if t[0] not in PAIRS:
                raise ScreenError("{}: unknown pair {}".format(path, t[0]))
            out[PAIRS.index(t[0])] = None if t[1] == "NA" else float(t[1])
    if len(out) != len(PAIRS):
        raise ScreenError("{}: {} pairs, want {}".format(path, len(out), len(PAIRS)))
    return out


def traj(path, start, train_tsv, outdir):
    if os.path.exists(outdir):
        raise ScreenError("{}: exists".format(outdir))
    dtr = read_train(train_tsv)
    box = nps.read_box(start)
    rows, flags = [], []
    for k, (step, sym, pos) in enumerate(nps.iter_lammps_xyz(path)):
        m = pair_minima(sym, pos, box)
        rows.append((k, step, m))
        for key, (d, i, j) in sorted(m.items()):
            if dtr[key] is None or d < dtr[key]:
                flags.append((k, step, key, d, i + 1, j + 1))
    os.makedirs(outdir)
    with open(os.path.join(outdir, "frames.tsv"), "w") as f:
        f.write("frame\tstep\t" + "\t".join(PAIRS) + "\n")
        for k, step, m in rows:
            f.write("{}\t{}\t{}\n".format(k, step, "\t".join(
                fmt(m[key][0]) if key in m else "NA" for key in range(len(PAIRS)))))
    with open(os.path.join(outdir, "flags.tsv"), "w") as f:
        f.write("frame\tstep\tpair\td_A\td_train_A\ti\tj\n")
        for k, step, key, d, i, j in flags:
            f.write("{}\t{}\t{}\t{}\t{}\t{}\t{}\n".format(k, step, PAIRS[key], fmt(d),
                                                         fmt(dtr[key]), i, j))
    summary = []
    for key, name in enumerate(PAIRS):
        vals = [(m[key][0], k) for k, _, m in rows if key in m]
        fl = [r for r in flags if r[2] == key]
        summary.append((name, fmt(dtr[key]), fmt(min(vals)[0]) if vals else "NA",
                        str(min(vals)[1]) if vals else "NA", str(len(fl)),
                        str(fl[0][0]) if fl else "NA", str(fl[0][1]) if fl else "NA"))
    with open(os.path.join(outdir, "summary.tsv"), "w") as f:
        f.write("pair\td_train_A\td_run_min_A\trun_min_frame\tn_flagged\tfirst_frame\t"
                "first_step\n")
        for s in summary:
            f.write("\t".join(s) + "\n")
    print("{}: {} frames, {} flags".format(path, len(rows), len(flags)))
    for s in summary:
        if s[4] != "0":
            print("  {:<6} train {}  run min {} (frame {})  flagged {} frames from frame {} "
                  "(step {})".format(*s))
    return rows, flags


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("train")
    p.add_argument("extxyz")
    p.add_argument("out")
    p = sub.add_parser("traj")
    p.add_argument("traj")
    p.add_argument("start")
    p.add_argument("train_tsv")
    p.add_argument("outdir")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "train":
            train(a.extxyz, a.out)
        elif a.cmd == "traj":
            traj(a.traj, a.start, a.train_tsv, a.outdir)
        else:
            ap.print_help()
            return 2
    except (ScreenError, nps.ScanError, OSError, ValueError) as e:
        print("ERROR: {}".format(e), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
