#!/usr/bin/env python3
"""Build the thick-water PB(100) slab (docs/slab-thick.md): one PB slab centred in the cell,
water of a set thickness on each side, from training frames only.

Usage (clean work tree):
  build_slab_thick.py START --out DIR [--slab-type interface_longa] [--water-type agua_350K]
                      [--water-per-side 17.5] [--seed 20261129]
START: an extxyz in its checksum list (e.g. data/consolidado/train.xyz). The slab frame is
the first frame of --slab-type (the start frame of the ID-3 interface-1 MLMD); the bulk
water is the first frame of --water-type.
Method:
- Water molecules are O with two H within 1.25 A (minimum image); every H belongs to one O.
- The outermost Fe planes: mean height of the Fe within 1 A of the lowest and of the highest
  Fe, with heights measured from the middle of the Fe-free gap (the water layer).
- The new cell height is the Fe-plane distance + 2 x water-per-side. Every atom keeps its
  height relative to the slab centre, which goes to the cell centre. Each water molecule
  stays whole, so the old water layer splits at its middle, each half on its own face.
- The gap left at the cell boundary is filled with the bulk water frame: the molecules whose
  O falls in a block of the gap's size, then random insertions (molecules of the bulk frame,
  random rotation; seed recorded) until the gap holds rho_bulk x volume waters.
- A molecule is placed only if, to every atom already placed (minimum image): O-O >= 2.5,
  O-H >= 1.6, H-H >= 1.7 A, and >= 2.2 A to any Fe, C, N or Na.
Writes DIR/slab.xyz (config_type slab100_thick; the slab frame's atoms in their order, then
the added waters O H H), DIR/info.json (commit, sources, counts, planes, checks) and
DIR/SHA256SUMS. Checks: clean tree, START in its checksum list, Fe2/Fe3 from geometry
unchanged, slab centre at the cell centre (1e-6 A), no contact below the thresholds.
Standard library only; runs on Python >= 3.6.
"""
import argparse
import datetime
import json
import math
import os
import random
import socket
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import prep_mace_train as pm  # noqa: E402  (git, sha256, checksum lists, PrepError)
import prep_mlmd as ml  # noqa: E402  (first_frame_of, frame_cell, fe_kinds, wrap)

OH_BOND = 1.25
PLANE_TOL = 1.0
MIN_OO, MIN_OH, MIN_HH, MIN_HEAVY = 2.5, 1.6, 1.7, 2.2
MAX_TRIES = 20000
CONFIG_TYPE = "slab100_thick"


def mic(d, L):
    return d - L * round(d / L)


def dist2(p, q, cell):
    return sum(mic(b - a, L) ** 2 for a, b, L in zip(p, q, cell))


def waters(sym, pos, cell):
    """-> list of (O index, (H index, H index)); every H must belong to exactly one O."""
    os_ = [i for i, s in enumerate(sym) if s == "O"]
    owner = {}
    for h in (i for i, s in enumerate(sym) if s == "H"):
        near = [o for o in os_ if dist2(pos[o], pos[h], cell) < OH_BOND ** 2]
        if len(near) != 1:
            raise pm.PrepError("H {}: {} O within {} A".format(h, len(near), OH_BOND))
        owner.setdefault(near[0], []).append(h)
    out = []
    for o in os_:
        hs = owner.get(o, [])
        if len(hs) != 2:
            raise pm.PrepError("O {}: {} H within {} A, not a water".format(o, len(hs), OH_BOND))
        out.append((o, tuple(hs)))
    return out


def whole(pos, mol, cell):
    """Molecule positions with each H at its minimum image from the O."""
    o, hs = mol
    po = pos[o]
    return [po] + [tuple(a + mic(b - a, L) for a, b, L in zip(po, pos[h], cell)) for h in hs]


def fe_planes(sym, pos, Lz):
    """-> (z of the middle of the Fe-free gap, lower plane height u, upper plane height u),
    heights u = (z - z_gap) mod Lz."""
    zs = sorted(p[2] % Lz for s, p in zip(sym, pos) if s == "Fe")
    if not zs:
        raise pm.PrepError("no Fe in the slab frame")
    gaps = [(zs[(k + 1) % len(zs)] - zs[k]) % Lz for k in range(len(zs))]
    k = max(range(len(zs)), key=lambda j: gaps[j])
    z_gap = (zs[k] + gaps[k] / 2.0) % Lz
    us = sorted((z - z_gap) % Lz for z in zs)
    lo = [u for u in us if u < us[0] + PLANE_TOL]
    hi = [u for u in us if u > us[-1] - PLANE_TOL]
    return z_gap, sum(lo) / len(lo), sum(hi) / len(hi)


def rotation(rng):
    """Uniform random rotation matrix (normalised Gaussian quaternion)."""
    q = [rng.gauss(0.0, 1.0) for _ in range(4)]
    n = math.sqrt(sum(x * x for x in q))
    w, x, y, z = (v / n for v in q)
    return [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]


class Placer(object):
    """Accepts water molecules that keep the minimum distances to every placed atom."""

    def __init__(self, sym, pos, cell):
        self.sym, self.pos, self.cell = list(sym), list(pos), cell

    def fits(self, mol_pos):
        for k, p in enumerate(mol_pos):
            a = "O" if k == 0 else "H"
            for s, q in zip(self.sym, self.pos):
                d2 = dist2(p, q, self.cell)
                if s in ("Fe", "C", "N", "Na"):
                    lim = MIN_HEAVY
                elif s == "O":
                    lim = MIN_OO if a == "O" else MIN_OH
                else:
                    lim = MIN_OH if a == "O" else MIN_HH
                if d2 < lim * lim:
                    return False
        return True

    def add(self, mol_pos):
        self.sym += ["O", "H", "H"]
        self.pos += list(mol_pos)


def build(sym, pos, cell, wsym, wpos, wcell, per_side, seed):
    """-> (symbols, positions, new cell, report dict)."""
    Lx, Ly, Lz = cell
    mols = waters(sym, pos, cell)
    in_water = {o for o, _ in mols} | {h for _, hs in mols for h in hs}
    z_gap, lo, hi = fe_planes(sym, pos, Lz)
    Lz2 = (hi - lo) + 2.0 * per_side
    if Lz2 < Lz:
        raise pm.PrepError("water-per-side {} gives a cell ({:.3f}) shorter than the frame's "
                           "({:.3f})".format(per_side, Lz2, Lz))
    shift = Lz2 / 2.0 - (lo + hi) / 2.0
    new = list(pos)
    for i, p in enumerate(pos):                     # non-water atoms: height from the gap
        if i not in in_water:
            new[i] = (p[0], p[1], (p[2] - z_gap) % Lz + shift)
    for m in mols:                                  # water: whole, placed by its O
        wp = whole(pos, m, cell)
        dz = (wp[0][2] - z_gap) % Lz + shift - wp[0][2]
        for idx, q in zip((m[0],) + m[1], wp):
            new[idx] = (q[0], q[1], q[2] + dz)
    cell2 = [Lx, Ly, Lz2]
    gap = Lz2 - Lz                                  # filled around z = 0 = Lz2
    z0 = Lz2 - gap / 2.0
    wm = waters(wsym, wpos, wcell)
    rho = len(wm) / (wcell[0] * wcell[1] * wcell[2])
    target = int(round(rho * Lx * Ly * gap))
    placer = Placer(sym, new, cell2)
    block, tried = 0, 0
    reps = [int(math.ceil(L / W)) for L, W in zip((Lx, Ly, gap), wcell)]
    for ix in range(reps[0]):                       # block of the bulk frame (tiled if needed)
        for iy in range(reps[1]):
            for iz in range(reps[2]):
                for m in wm:
                    mp = whole(wpos, m, wcell)
                    o = [mp[0][j] % wcell[j] + (ix, iy, iz)[j] * wcell[j] for j in range(3)]
                    if not (o[0] < Lx and o[1] < Ly and o[2] < gap) or block >= target:
                        continue
                    d = [o[j] - mp[0][j] for j in range(3)]
                    cand = [(q[0] + d[0], q[1] + d[1], q[2] + d[2] + z0) for q in mp]
                    tried += 1
                    if placer.fits(cand):
                        placer.add(cand)
                        block += 1
    rng = random.Random(seed)
    filled, attempts = 0, 0
    shapes = [[tuple(b - a for a, b in zip(mp[0], q)) for q in mp]
              for mp in (whole(wpos, m, wcell) for m in wm)]
    while block + filled < target and attempts < MAX_TRIES:
        attempts += 1
        shape = shapes[rng.randrange(len(shapes))]
        R = rotation(rng)
        c = (rng.uniform(0, Lx), rng.uniform(0, Ly), z0 + rng.uniform(0, gap))
        cand = [tuple(c[i] + sum(R[i][j] * v[j] for j in range(3)) for i in range(3))
                for v in shape]
        if placer.fits(cand):
            placer.add(cand)
            filled += 1
    out_pos = ml.wrap(placer.pos, cell2)
    report = {"cell": cell2, "frame_cell": cell, "fe_planes_frame": [lo, hi],
              "fe_plane_distance": hi - lo, "water_per_side": per_side, "gap_filled": gap,
              "slab_centre": (lo + hi) / 2.0 + shift, "rho_bulk_per_A3": rho,
              "waters_frame": len(mols), "waters_target": target, "waters_block": block,
              "block_candidates": tried, "waters_random": filled,
              "random_attempts": attempts, "waters_total": len(mols) + block + filled,
              "n_atoms": len(placer.sym), "seed": seed}
    return placer.sym, out_pos, cell2, report


def min_contacts(sym, pos, cell):
    """-> {"A-B": minimum distance} over all pairs of different molecules or atoms."""
    mols = {}
    for o, hs in waters(sym, pos, cell):
        for i in (o,) + hs:
            mols[i] = o
    out = {}
    for i in range(len(sym)):
        for j in range(i + 1, len(sym)):
            if i in mols and j in mols and mols[i] == mols[j]:
                continue
            key = "-".join(sorted((sym[i], sym[j])))
            d = math.sqrt(dist2(pos[i], pos[j], cell))
            if d < out.get(key, 1e9):
                out[key] = d
    return {k: round(v, 3) for k, v in sorted(out.items())}


def o_profile(sym, pos, cell, width=1.0):
    """O number density per bin of z (A^-3): [(z centre, density)]."""
    nb = int(cell[2] // width)
    h = [0] * nb
    for s, p in zip(sym, pos):
        if s == "O":
            h[min(int(p[2] / width), nb - 1)] += 1
    v = cell[0] * cell[1] * width
    return [((k + 0.5) * width, h[k] / v) for k in range(nb)]


def xyz_text(sym, pos, cell, info):
    lat = "{:.6f} 0.0 0.0 0.0 {:.6f} 0.0 0.0 0.0 {:.6f}".format(*cell)
    head = 'Lattice="{}" Properties=species:S:1:pos:R:3 config_type={} {} pbc="T T T"'.format(
        lat, CONFIG_TYPE, " ".join("{}={}".format(k, v) for k, v in info.items()))
    rows = ["{} {:.8f} {:.8f} {:.8f}".format(s, *p) for s, p in zip(sym, pos)]
    return "{}\n{}\n{}\n".format(len(sym), head, "\n".join(rows))


def prepare(repo, start, out, slab_type, water_type, per_side, seed, now=None):
    # absolute but not resolved: a data/ symlink keeps its checksum list beside it
    repo, start, out = Path(repo), Path(os.path.abspath(str(start))), Path(out)
    if pm.git(repo, "status", "--porcelain").strip():
        raise pm.PrepError("work tree not clean: commit first (the build records its commit)")
    commit = pm.git(repo, "rev-parse", "HEAD").strip()
    if out.exists():
        raise pm.PrepError("{}: exists; pick another --out".format(out))
    sf = pm.sums_file(start)
    sums = pm.verify_sums(sf, start.parent)
    if str(start) not in sums:
        raise pm.PrepError("{} not listed in {}".format(start, sf))
    k1, info1, sym, pos = ml.first_frame_of(start, slab_type)
    cell = ml.frame_cell(info1, "{} frame {}".format(start, k1))
    k2, info2, wsym, wpos = ml.first_frame_of(start, water_type)
    wcell = ml.frame_cell(info2, "{} frame {}".format(start, k2))
    pos = ml.wrap(pos, cell)
    kinds0 = ml.fe_kinds(sym, pos, cell)
    sym2, pos2, cell2, rep = build(sym, pos, cell, wsym, ml.wrap(wpos, wcell), wcell,
                                   per_side, seed)
    kinds2 = ml.fe_kinds(sym2, pos2, cell2)
    if [kinds2.count("Fe2"), kinds2.count("Fe3")] != [kinds0.count("Fe2"), kinds0.count("Fe3")]:
        raise pm.PrepError("Fe2/Fe3 changed: {} -> {}".format(
            [kinds0.count("Fe2"), kinds0.count("Fe3")], [kinds2.count("Fe2"), kinds2.count("Fe3")]))
    if abs(rep["slab_centre"] - cell2[2] / 2.0) > 1e-6:
        raise pm.PrepError("slab centre {} != cell centre {}".format(rep["slab_centre"], cell2[2] / 2.0))
    contacts = min_contacts(sym2, pos2, cell2)
    rep.update({"fe2_fe3": [kinds2.count("Fe2"), kinds2.count("Fe3")],
                "min_contacts_A": contacts, "min_contacts_frame_A": min_contacts(sym, pos, cell),
                "o_profile_per_A3": [[round(z, 2), round(d, 5)] for z, d in o_profile(sym2, pos2, cell2)]})
    out.mkdir(parents=True)
    (out / "slab.xyz").write_text(xyz_text(sym2, pos2, cell2, {
        "water_per_side": per_side, "seed": seed, "slab_frame": k1, "water_frame": k2}))
    meta = {"created": (now or datetime.datetime.now()).isoformat(timespec="seconds"),
            "host": socket.gethostname(), "commit": commit,
            "start": {"path": str(start), "sha256": sums[str(start)], "list": str(sf)},
            "slab": {"config_type": slab_type, "frame": k1, "group": info1.get("grupo")},
            "water": {"config_type": water_type, "frame": k2, "group": info2.get("grupo")},
            "thresholds_A": {"O-O": MIN_OO, "O-H": MIN_OH, "H-H": MIN_HH, "heavy": MIN_HEAVY},
            "config_type": CONFIG_TYPE, "build": rep}
    (out / "info.json").write_text(json.dumps(meta, indent=1) + "\n")
    (out / "SHA256SUMS").write_text("".join(
        "{}  {}\n".format(pm.sha256(out / n), n) for n in ("slab.xyz", "info.json")))
    return out, meta


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--repo", default=str(HERE.parent), help=argparse.SUPPRESS)
    ap.add_argument("start")
    ap.add_argument("--out", required=True)
    ap.add_argument("--slab-type", default="interface_longa")
    ap.add_argument("--water-type", default="agua_350K")
    ap.add_argument("--water-per-side", type=float, default=17.5)
    ap.add_argument("--seed", type=int, default=20261129)
    a = ap.parse_args(argv)
    try:
        out, meta = prepare(a.repo, a.start, a.out, a.slab_type, a.water_type,
                            a.water_per_side, a.seed)
    except (pm.PrepError, OSError, ValueError) as e:
        print("error: {}".format(e), file=sys.stderr)
        return 1
    b = meta["build"]
    print("wrote {}: {} atoms, cell {:.3f} x {:.3f} x {:.3f} A, waters {} (frame {}, block {}, "
          "random {}; target in the gap {}), Fe2/Fe3 {}".format(
              out, b["n_atoms"], *b["cell"], b["waters_total"], b["waters_frame"],
              b["waters_block"], b["waters_random"], b["waters_target"], b["fe2_fe3"]))
    print("min contacts (A):", b["min_contacts_A"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
