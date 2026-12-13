#!/usr/bin/env python3
"""Water of the PB(100)/water slab against bulk water: the ID-7 reading rule
(docs/slab-thick.md, fixed 2026-11-29; ID-7 since 2026-12-02; implementation points,
owner "ok" 2026-12-13).

    <env>/bin/python src/slab_water.py --ref RUN --slab RUN [--reported RUN]... OUTDIR

RUN: a prep_mlmd.py production run dir (run_info.json, repK/traj.xyz, repK/DONE for every
replica). --ref: water-bulk (the reference). --slab: the system read by the rule (the
3x3; its start must have the rule's geometry, a midplane at 17.5 A). --reported (one flag per
run): other slabs, profiles only (the 1x1 lateral checks).

Method (frames with t >= 20 ps; every replica):
- d: distance along z from the nearest outermost Fe plane. Plane members: the Fe within 1 A
  of the lowest and of the highest Fe in the start frame (step 0), heights measured from the
  middle of the Fe-free gap (scripts/build_slab_thick.py); per frame, a plane's height is
  the mean z of its members. Midplane d_mid = (Lz - plane distance) / 2, per frame. Atoms
  between the two planes are inside the slab: left out of the profiles and counted.
- Windows of d: [0, 0.5), [0.5, 1.5), ..., [e_top, d_mid], e_top the largest k + 0.5 <=
  d_mid(start) - 0.5 (16.5 for the 3x3); the top window ends at each frame's midplane and its
  volume is that frame's. Volume of a window: 2 faces x Lx x Ly x width. Band: d >= 12.5.
- Water: each H goes to its nearest O (minimum image). rho_O counts every O; <cos theta>
  only O with exactly 2 H: theta between the sum of its two O->H vectors and the outward
  normal of its nearest face.
- O-O RDF: centres the band's O (water-bulk: every O), neighbours every O; dr 0.02 A, up to
  the water-bulk half edge (and the slab's half shortest edge). r1 and n1 as
  src/rdf_compare.py (ADR-0019), in the window up to the first minimum of water-bulk's g.
- Values from all frames pooled (ratio of sums); errors from 10 contiguous blocks (5 per
  replica): SE = sd / sqrt(10).
Verdict (--slab only): inconclusive if SE(band rho_O) > 1 % of rho_ref (0.03330 A^-3); else
yes if |band rho_O - rho_ref| <= 2 % rho_ref, |<cos theta>| <= 2 SE in every band window,
|dr1| <= 0.05 A and |dn1| <= 5 % of water-bulk's n1; no otherwise. D (every slab): the
lowest window edge from which every window up to the midplane has rho_O within 5 % of
rho_ref and |<cos theta>| <= 2 SE; none if the top window fails.
Writes OUTDIR/reading.tsv, profile_<system>.tsv, rdf_OO_<system>.dat (r, g, g_se, n; the
slab's band, water-bulk's every O), its _blocks.dat, and slab_water_info.json (commit,
inputs, frames, counts). Refuses a dirty tree, an existing OUTDIR and a replica without DONE.
Needs numpy (the mace_env).
"""
import argparse
import bisect
import hashlib
import json
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rdf  # noqa: E402  (iter_xyz, bin_edges)
import rdf_compare as rc  # noqa: E402  (first-peak window and quantities, ADR-0019)

REPO = os.path.dirname(HERE)
RHO_REF = 0.03330        # A^-3, O number density of the training water (the rule's value)
DISCARD_FS = 20000.0     # first 20 ps of every replica
BLOCKS_PER_REPLICA = 5
BAND_LO = 12.5           # A: the central band is d >= 12.5
D_TOP = 17.5             # A: the --slab start's midplane (rule geometry)
D_TOP_TOL = 0.05         # A
PLANE_TOL = 1.0          # A, as scripts/build_slab_thick.py
DR = 0.02                # A, as the ID-10 RDFs
TOL_BAND_RHO = 0.02      # fraction of rho_ref
TOL_D_RHO = 0.05         # fraction of rho_ref
TOL_SE_RHO = 0.01        # fraction of rho_ref: above it, inconclusive
N_SE_COS = 2.0
TOL_R1 = rc.TOL_R1       # 0.05 A
TOL_N1 = rc.TOL_N1       # fraction of the reference n1


class SlabError(Exception):
    pass


# ---------------------------------------------------------------- geometry

def fe_gap_middle(z_fe, Lz):
    """z of the middle of the largest Fe-free gap along z (periodic)."""
    zs = np.sort(np.mod(z_fe, Lz))
    gaps = np.mod(np.roll(zs, -1) - zs, Lz)
    if len(zs) == 1:
        gaps = np.array([Lz])
    k = int(np.argmax(gaps))
    return float(np.mod(zs[k] + gaps[k] / 2.0, Lz))


def plane_members(z_fe, Lz):
    """-> (lower, upper): indices into z_fe of the outermost planes' Fe (within PLANE_TOL of
    the lowest and of the highest Fe, heights from the Fe-free gap's middle)."""
    u = np.mod(np.asarray(z_fe) - fe_gap_middle(z_fe, Lz), Lz)
    lo = np.where(u < u.min() + PLANE_TOL)[0]
    hi = np.where(u > u.max() - PLANE_TOL)[0]
    if len(np.intersect1d(lo, hi)):
        raise SlabError("lower and upper Fe planes overlap")
    return lo, hi


def plane_heights(z_fe, Lz, lo, hi):
    """-> (z_gap, u_lo, u_hi): the planes' mean heights u = (z - z_gap) mod Lz."""
    zg = fe_gap_middle(z_fe, Lz)
    u = np.mod(np.asarray(z_fe) - zg, Lz)
    return zg, float(u[lo].mean()), float(u[hi].mean())


def slab_coords(z, Lz, zg, u_lo, u_hi):
    """-> (d, up, inside, d_mid) for atoms at heights z: d from the nearest outermost plane,
    up: that plane is the upper one (outward normal +z), inside: between the planes."""
    u = np.mod(np.asarray(z) - zg, Lz)
    inside = (u >= u_lo) & (u <= u_hi)
    d_up = np.mod(u - u_hi, Lz)
    d_dn = np.mod(u_lo - u, Lz)
    up = d_up <= d_dn
    d = np.where(up, d_up, d_dn)
    return d, up, inside, (Lz - (u_hi - u_lo)) / 2.0


def window_edges(d_mid0):
    """Lower edges [0, 0.5, 1.5, ..., e_top]; the top window ends at the frame's midplane."""
    if d_mid0 < 1.0:
        raise SlabError("midplane at {:.3f} A: no water windows".format(d_mid0))
    top = np.floor(d_mid0 - 0.5 - 0.5 + 1e-9) + 0.5
    return np.concatenate([[0.0], np.arange(0.5, top + 1e-9, 1.0)])


def mic(d, L):
    return d - L * np.round(d / L)


def water_dipoles(pos, io, ih, cell):
    """-> (nH per O, sum of its O->H vectors): every H to its nearest O (minimum image)."""
    L = np.asarray(cell, dtype=float)
    v = mic(pos[ih][:, None, :] - pos[io][None, :, :], L)          # (nH, nO, 3)
    owner = np.argmin((v * v).sum(axis=-1), axis=1)
    nh = np.bincount(owner, minlength=len(io))
    dip = np.zeros((len(io), 3))
    np.add.at(dip, owner, v[np.arange(len(ih)), owner])
    return nh, dip


def pair_hist(pos, centres, neigh, cell, edges):
    """Histogram of centre-neighbour distances (minimum image; a centre is not its own
    neighbour). centres, neigh: indices into pos."""
    L = np.asarray(cell, dtype=float)
    if len(centres) == 0:
        return np.zeros(len(edges) - 1)
    v = mic(pos[neigh][None, :, :] - pos[centres][:, None, :], L)
    r = np.sqrt((v * v).sum(axis=-1))
    same = centres[:, None] == neigh[None, :]
    return np.histogram(r[~same], bins=edges)[0].astype(float)


# ---------------------------------------------------------------- per frame

def slab_frame(pos, el, cell, planes, edges, rdf_edges):
    """Per-frame sums of one slab frame: dict of arrays (per window) and scalars."""
    Lx, Ly, Lz = cell
    ife, io, ih, ina = planes["fe"], el["O"], el["H"], el["Na"]
    zg, u_lo, u_hi = plane_heights(pos[ife, 2], Lz, planes["lo"], planes["hi"])
    d, up, inside, d_mid = slab_coords(pos[io, 2], Lz, zg, u_lo, u_hi)
    if d_mid <= edges[-1]:
        raise SlabError("midplane {:.3f} A below the top window's edge {}".format(
            d_mid, edges[-1]))
    nw = len(edges)
    width = np.append(np.diff(edges), d_mid - edges[-1])
    area2 = 2.0 * Lx * Ly
    w = np.searchsorted(edges, d, side="right") - 1
    out = {"vol": area2 * width, "d_mid": d_mid, "o_inside": int(inside.sum())}
    water = ~inside
    out["nO"] = np.bincount(w[water], minlength=nw).astype(float)
    nh, dip = water_dipoles(pos, io, ih, cell)
    ok = water & (nh == 2)
    out["o_not_2h"] = int((nh != 2).sum())
    norm = np.sqrt((dip * dip).sum(axis=1))
    cos = np.where(up, 1.0, -1.0) * dip[:, 2] / np.where(norm > 0, norm, 1.0)
    out["cos_sum"] = np.bincount(w[ok], weights=cos[ok], minlength=nw)
    out["cos_n"] = np.bincount(w[ok], minlength=nw).astype(float)
    if len(ina):
        dn, _, inside_na, _ = slab_coords(pos[ina, 2], Lz, zg, u_lo, u_hi)
        wn = np.searchsorted(edges, dn, side="right") - 1
        out["nNa"] = np.bincount(wn[~inside_na], minlength=nw).astype(float)
        out["na_inside"] = int(inside_na.sum())
    else:
        out["nNa"], out["na_inside"] = np.zeros(nw), 0
    band = water & (d >= BAND_LO)
    out["band_nO"] = float(band.sum())
    out["band_vol"] = area2 * max(d_mid - BAND_LO, 0.0)
    if rdf_edges is not None:
        out["rdf"] = pair_hist(pos, io[band], io, cell, rdf_edges)
        out["rdf_centres"] = float(band.sum())
    out["planes"] = (u_lo, u_hi)
    return out


def bulk_frame(pos, el, cell, rdf_edges):
    io = el["O"]
    return {"rdf": pair_hist(pos, io, io, cell, rdf_edges), "rdf_centres": float(len(io))}


# ---------------------------------------------------------------- runs

def load_run(run_dir):
    """-> (name, system info, replica traj paths) of a production run dir."""
    with open(os.path.join(run_dir, "run_info.json")) as f:
        ri = json.load(f)
    if ri.get("mode") != "production" or len(ri["systems"]) != 1:
        raise SlabError("{}: not a one-system production run".format(run_dir))
    name, sy = next(iter(ri["systems"].items()))
    reps = [os.path.join(run_dir, "rep{}".format(k)) for k in range(1, ri["replicas"] + 1)]
    missing = [r for r in reps if not os.path.isfile(os.path.join(r, "DONE"))]
    if missing:
        raise SlabError("{}: replicas without DONE: {}".format(
            name, ", ".join(os.path.basename(r) for r in missing)))
    return name, sy, ri, [os.path.join(r, "traj.xyz") for r in reps]


def elements(sym):
    s = np.array(sym)
    return {e: np.where(s == e)[0] for e in ("Fe", "O", "H", "Na")}


def replica_frames(path, dt_fs, fn):
    """fn(pos, step) on every frame of one replica, in run order; after a restart from an
    earlier step the last branch wins (as src/rdf.py stitch). -> (steps, times, records)."""
    steps, times, recs = [], [], []
    for step, t, sym, pos in rdf.iter_xyz(path, dt_fs):
        if steps and step <= steps[-1]:
            k = bisect.bisect_left(steps, step)
            del steps[k:], times[k:], recs[k:]
        steps.append(step)
        times.append(t)
        recs.append(fn(sym, pos, step))
    return np.array(steps), np.array(times), recs


def analyse_run(run_dir, kind, rdf_edges_ref, d_top_check=False):
    """kind 'slab' or 'bulk' -> dict: name, per-replica kept records, frames info."""
    name, sy, ri, trajs = load_run(run_dir)
    cell = [float(x) for x in sy["cell"]]
    dt = float(sy["dt_fs"])
    state = {}
    rdf_edges = rdf_edges_ref
    if kind == "slab":
        half = min(cell) / 2.0
        rdf_edges = rdf_edges_ref[rdf_edges_ref <= half + 1e-9]

    def fn(sym, pos, step):
        if "el" not in state:
            state["el"] = elements(sym)
        el = state["el"]
        if kind == "bulk":
            return bulk_frame(pos, el, cell, rdf_edges)
        if step == 0 and "planes" not in state:
            lo, hi = plane_members(pos[el["Fe"], 2], cell[2])
            planes = {"fe": el["Fe"], "lo": lo, "hi": hi}
            zg, u_lo, u_hi = plane_heights(pos[el["Fe"], 2], cell[2], lo, hi)
            d_mid0 = (cell[2] - (u_hi - u_lo)) / 2.0
            if d_top_check and abs(d_mid0 - D_TOP) > D_TOP_TOL:
                raise SlabError("{}: start midplane {:.3f} A, not the rule's {} A".format(
                    name, d_mid0, D_TOP))
            state.update(planes=planes, d_mid0=d_mid0, edges=window_edges(d_mid0),
                         band=d_mid0 > BAND_LO + 1.0)
        if "planes" not in state:
            raise SlabError("{}: trajectory does not start at step 0".format(name))
        return slab_frame(pos, el, cell, state["planes"], state["edges"],
                          rdf_edges if state["band"] else None)

    reps, frames = [], []
    for k, tr in enumerate(trajs, 1):
        steps, times, recs = replica_frames(tr, dt, fn)
        keep = times >= DISCARD_FS
        kept = [r for r, kk in zip(recs, keep) if kk]
        if len(kept) < BLOCKS_PER_REPLICA:
            raise SlabError("{} rep{}: {} frames after {} fs".format(
                name, k, len(kept), DISCARD_FS))
        reps.append(kept)
        frames.append({"replica": k, "traj": tr, "sha256": sha256(tr),
                       "frames": len(kept), "first_step": int(steps[keep][0]),
                       "last_step": int(steps[keep][-1]),
                       "step_strides": sorted(set(np.diff(steps[keep]).tolist()))})
    out = {"name": name, "kind": kind, "cell": cell, "dt_fs": dt, "reps": reps,
           "frames": frames, "rdf_edges": rdf_edges,
           "run_info": {"dir": os.path.abspath(run_dir), "commit": ri.get("commit"),
                        "config": ri.get("config"), "model": ri.get("model")}}
    if kind == "slab":
        out.update(edges=state["edges"], d_mid0=state["d_mid0"], band=state["band"],
                   plane_sizes=[len(state["planes"]["lo"]), len(state["planes"]["hi"])])
    return out


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------- statistics

def blocks(reps):
    """10 contiguous blocks (5 per replica) of per-frame records -> list of record lists."""
    out = []
    for recs in reps:
        idx = np.array_split(np.arange(len(recs)), BLOCKS_PER_REPLICA)
        out += [[recs[i] for i in ix] for ix in idx]
    return out


def ratio(recs, num, den):
    """sum(num) / sum(den) over records (arrays or scalars); NaN where den is 0."""
    n = np.sum([np.asarray(r[num], dtype=float) for r in recs], axis=0)
    d = np.sum([np.asarray(r[den], dtype=float) for r in recs], axis=0)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(d > 0, n / np.where(d > 0, d, 1.0), np.nan)


def pooled_and_se(reps, fn):
    """-> (fn over all records, SE of fn over the blocks)."""
    allrecs = [r for rr in reps for r in rr]
    vals = np.array([fn(b) for b in blocks(reps)], dtype=float)
    se = np.std(vals, axis=0, ddof=1) / np.sqrt(len(vals))
    return np.asarray(fn(allrecs), dtype=float), se


def rdf_curves(recs, edges, rho):
    """-> (r, g, n): g per centre normalised by rho; n at each bin's upper edge."""
    counts = np.sum([r["rdf"] for r in recs], axis=0)
    centres = float(sum(r["rdf_centres"] for r in recs))
    per = counts / centres
    shell = 4.0 / 3.0 * np.pi * (edges[1:] ** 3 - edges[:-1] ** 3)
    r = 0.5 * (edges[1:] + edges[:-1])
    return r, per / (rho * shell), np.cumsum(per)


def bulk_rho(res):
    """(N_O - 1) / V of water-bulk: its g matches src/rdf.py."""
    c = res["cell"]
    n_o = res["reps"][0][0]["rdf_centres"]
    return (n_o - 1.0) / (c[0] * c[1] * c[2])


def rdf_with_blocks(res, rho):
    edges = res["rdf_edges"]
    allrecs = [r for rr in res["reps"] for r in rr]
    r, g, n = rdf_curves(allrecs, edges, rho)
    gb, nb = zip(*[rdf_curves(b, edges, rho)[1:] for b in blocks(res["reps"])])
    gb, nb = np.array(gb), np.array(nb)
    gse = np.std(gb, axis=0, ddof=1) / np.sqrt(len(gb))
    return r, g, gse, n, gb, nb


def peak(r, g, n, jmin):
    return rc.peak_quantities(r, g, n, jmin)


def reference_window(r, g):
    imax, jmin = rc.first_peak_window(g, rc.ext_bins(r))
    if imax is None or jmin is None:
        raise SlabError("water-bulk O-O g: no first maximum or minimum")
    return jmin


# ---------------------------------------------------------------- profiles and rule

def profile(res):
    """-> dict of per-window arrays: rho_O, rho_O_se, cos, cos_se, cos_n, rho_Na, ..."""
    reps = res["reps"]
    p = {"lo": res["edges"], "hi": np.append(res["edges"][1:], np.nan)}
    p["rho_O"], p["rho_O_se"] = pooled_and_se(reps, lambda b: ratio(b, "nO", "vol"))
    p["cos"], p["cos_se"] = pooled_and_se(reps, lambda b: ratio(b, "cos_sum", "cos_n"))
    p["rho_Na"], p["rho_Na_se"] = pooled_and_se(reps, lambda b: ratio(b, "nNa", "vol"))
    allrecs = [r for rr in reps for r in rr]
    p["cos_n"] = np.sum([r["cos_n"] for r in allrecs], axis=0)
    p["width_mean"] = np.mean([r["vol"] for r in allrecs], axis=0) / (
        2.0 * res["cell"][0] * res["cell"][1])
    p["pass_D"] = window_pass_D(p["rho_O"], p["cos"], p["cos_se"])
    return p


def window_pass_D(rho, cos, cos_se):
    with np.errstate(invalid="ignore"):
        return (np.abs(rho - RHO_REF) <= TOL_D_RHO * RHO_REF) & (
            np.abs(cos) <= N_SE_COS * cos_se)


def distance_D(lo, passes):
    """Lowest edge from which every window up to the top passes; None if the top fails."""
    D = None
    for k in range(len(lo) - 1, -1, -1):
        if not passes[k]:
            break
        D = float(lo[k])
    return D


def read_rule(band_rho, band_se, band_cos, band_cos_se, r1, r1_ref, n1, n1_ref):
    """-> (verdict, rows of (criterion, value, limit, pass))."""
    rows = [("band rho_O SE", band_se, TOL_SE_RHO * RHO_REF, band_se <= TOL_SE_RHO * RHO_REF)]
    if not rows[0][3]:
        return "inconclusive", rows
    dr = band_rho - RHO_REF
    rows.append(("band rho_O - rho_ref", dr, TOL_BAND_RHO * RHO_REF,
                 abs(dr) <= TOL_BAND_RHO * RHO_REF))
    ok_cos = [abs(c) <= N_SE_COS * s for c, s in zip(band_cos, band_cos_se)]
    rows.append(("band windows |cos| <= 2 SE", sum(ok_cos), len(ok_cos), all(ok_cos)))
    rows.append(("r1 - r1_ref (A)", r1 - r1_ref, TOL_R1, abs(r1 - r1_ref) <= TOL_R1))
    rows.append(("n1 - n1_ref", n1 - n1_ref, TOL_N1 * abs(n1_ref),
                 abs(n1 - n1_ref) <= TOL_N1 * abs(n1_ref)))
    return ("yes" if all(r[3] for r in rows[1:]) else "no"), rows


def analyse(ref_dir, slab_dir, reported=()):
    """-> dict with everything written by write_outputs."""
    _, ref_sy, _, _ = load_run(ref_dir)
    edges0 = rdf.bin_edges([float(x) for x in ref_sy["cell"]], DR)
    ref = analyse_run(ref_dir, "bulk", edges0)
    r, g, gse, n, gb, nb = rdf_with_blocks(ref, bulk_rho(ref))
    jmin = reference_window(r, g)
    ref["rdf"] = (r, g, gse, n, gb, nb)
    ref["peak"] = peak(r, g, n, jmin)
    ref["peak_se"] = peak_se(r, gb, nb, jmin)
    slabs = [analyse_run(slab_dir, "slab", edges0, d_top_check=True)]
    slabs += [analyse_run(d, "slab", edges0) for d in reported]
    for s in slabs:
        s["profile"] = profile(s)
        s["D"] = distance_D(s["profile"]["lo"], s["profile"]["pass_D"])
        s["counts"] = counts(s)
        if s["band"]:
            s["band_rho"], s["band_rho_se"] = pooled_and_se(
                s["reps"], lambda b: ratio(b, "band_nO", "band_vol"))
            if len(s["rdf_edges"]) - 1 <= jmin:
                raise SlabError("{}: RDF range below water-bulk's first minimum".format(
                    s["name"]))
            rs, gs, gss, ns, gbs, nbs = rdf_with_blocks(s, RHO_REF)
            s["rdf"] = (rs, gs, gss, ns, gbs, nbs)
            s["peak"] = peak(rs, gs, ns, jmin)
            s["peak_se"] = peak_se(rs, gbs, nbs, jmin)
    main_s = slabs[0]
    if not main_s["band"]:
        raise SlabError("{}: no central band".format(main_s["name"]))
    pr = main_s["profile"]
    inband = pr["lo"] >= BAND_LO - 1e-9
    verdict, rows = read_rule(float(main_s["band_rho"]), float(main_s["band_rho_se"]),
                              pr["cos"][inband], pr["cos_se"][inband],
                              main_s["peak"]["r1"], ref["peak"]["r1"],
                              main_s["peak"]["n1"], ref["peak"]["n1"])
    return {"ref": ref, "slabs": slabs, "jmin": jmin, "r_c": float(r[jmin]),
            "verdict": verdict, "rows": rows}


def peak_se(r, gb, nb, jmin):
    vals = [peak(r, gb[k], nb[k], jmin) for k in range(len(gb))]
    return {q: float(np.std([v[q] for v in vals], ddof=1) / np.sqrt(len(vals)))
            for q in ("r1", "n1", "g1")}


def counts(s):
    allrecs = [r for rr in s["reps"] for r in rr]
    dm = np.array([r["d_mid"] for r in allrecs])
    pl = np.array([r["planes"] for r in allrecs])
    return {"d_mid_mean": float(dm.mean()), "d_mid_min": float(dm.min()),
            "d_mid_max": float(dm.max()),
            "plane_distance_mean": float((pl[:, 1] - pl[:, 0]).mean()),
            "o_inside_mean": float(np.mean([r["o_inside"] for r in allrecs])),
            "o_inside_max": int(max(r["o_inside"] for r in allrecs)),
            "na_inside_mean": float(np.mean([r["na_inside"] for r in allrecs])),
            "o_not_2h_mean": float(np.mean([r["o_not_2h"] for r in allrecs])),
            "o_not_2h_max": int(max(r["o_not_2h"] for r in allrecs))}


# ---------------------------------------------------------------- output

def fmt(x):
    if x is None:
        return "NA"
    if isinstance(x, (bool, np.bool_)):
        return "yes" if x else "no"
    if isinstance(x, (float, np.floating)):
        return "NA" if not np.isfinite(x) else "{:.6g}".format(float(x))
    return str(x)


def write_rdf(path, rdfdata, head):
    r, g, gse, n, gb, nb = rdfdata
    np.savetxt(path, np.column_stack([r, g, gse, n]), fmt="%.6f",
               header=head + "\nr_A g g_se n_within_r_upper")
    np.savetxt(path[:-4] + "_blocks.dat", np.column_stack([r] + list(gb) + list(nb)),
               fmt="%.6f", header=head + "\nr_A " + " ".join(
                   ["g_b{}".format(k + 1) for k in range(len(gb))]
                   + ["n_b{}".format(k + 1) for k in range(len(nb))]))


def write_outputs(outdir, res, commit):
    os.makedirs(outdir)
    ref, slabs = res["ref"], res["slabs"]
    write_rdf(os.path.join(outdir, "rdf_OO_{}.dat".format(ref["name"])), ref["rdf"],
              "{}: O-O, every O as centre, g by (N_O - 1)/V, dr {}".format(ref["name"], DR))
    for s in slabs:
        if s["band"]:
            write_rdf(os.path.join(outdir, "rdf_OO_{}.dat".format(s["name"])), s["rdf"],
                      "{}: O-O, centres O with d >= {} A, g by rho_ref {}, dr {}".format(
                          s["name"], BAND_LO, RHO_REF, DR))
        p = s["profile"]
        with open(os.path.join(outdir, "profile_{}.tsv".format(s["name"])), "w") as f:
            f.write("d_lo\td_hi\twidth_mean\trho_O\trho_O_se\trho_O_over_ref\tcos\tcos_se\t"
                    "cos_molecule_frames\trho_Na\trho_Na_se\tpass_D\n")
            for k in range(len(p["lo"])):
                f.write("\t".join(fmt(x) for x in (
                    float(p["lo"][k]), "midplane" if k == len(p["lo"]) - 1 else
                    float(p["hi"][k]), float(p["width_mean"][k]), float(p["rho_O"][k]),
                    float(p["rho_O_se"][k]), float(p["rho_O"][k] / RHO_REF),
                    float(p["cos"][k]), float(p["cos_se"][k]), int(p["cos_n"][k]),
                    float(p["rho_Na"][k]), float(p["rho_Na_se"][k]),
                    bool(p["pass_D"][k]))) + "\n")
    m = slabs[0]
    with open(os.path.join(outdir, "reading.tsv"), "w") as f:
        f.write("system\tquantity\tvalue\tlimit\tpass\n")
        for name, v, lim, ok in res["rows"]:
            f.write("\t".join([m["name"], name, fmt(v), fmt(lim), fmt(ok)]) + "\n")
        f.write("\t".join([m["name"], "verdict", res["verdict"], "", ""]) + "\n")
        for s in slabs:
            f.write("\t".join([s["name"], "D (A)", fmt(s["D"]), "", ""]) + "\n")
            if s["band"]:
                f.write("\t".join([s["name"], "band rho_O", fmt(float(s["band_rho"])),
                                   "se " + fmt(float(s["band_rho_se"])), ""]) + "\n")
                for q in ("r1", "n1", "g1"):
                    f.write("\t".join([s["name"], q, fmt(s["peak"][q]),
                                       "se " + fmt(s["peak_se"][q]), ""]) + "\n")
        for q in ("r1", "n1", "g1"):
            f.write("\t".join([ref["name"], q, fmt(ref["peak"][q]),
                               "se " + fmt(ref["peak_se"][q]), ""]) + "\n")
    info = {"commit": commit, "verdict": res["verdict"], "r_c_A": res["r_c"],
            "constants": {"rho_ref": RHO_REF, "discard_fs": DISCARD_FS,
                          "blocks_per_replica": BLOCKS_PER_REPLICA, "band_lo": BAND_LO,
                          "d_top": D_TOP, "plane_tol": PLANE_TOL, "dr": DR,
                          "tol_band_rho": TOL_BAND_RHO, "tol_D_rho": TOL_D_RHO,
                          "tol_se_rho": TOL_SE_RHO, "n_se_cos": N_SE_COS,
                          "tol_r1": TOL_R1, "tol_n1": TOL_N1,
                          "extremum_halfwidth_A": rc.EXT_HALF, "smooth_bins": rc.SMOOTH},
            "reference": {"name": ref["name"], "run": ref["run_info"],
                          "frames": ref["frames"]},
            "slabs": [{"name": s["name"], "role": "verdict" if i == 0 else "reported",
                       "run": s["run_info"], "frames": s["frames"],
                       "d_mid_start": s["d_mid0"], "plane_sizes": s["plane_sizes"],
                       "window_edges": [float(e) for e in s["edges"]], "band": s["band"],
                       "D": s["D"], "counts": s["counts"]} for i, s in enumerate(slabs)]}
    with open(os.path.join(outdir, "slab_water_info.json"), "w") as f:
        json.dump(info, f, indent=1)


def git_commit():
    dirty = subprocess.check_output(["git", "-C", REPO, "status", "--porcelain"]).decode()
    if dirty.strip():
        sys.exit("dirty tree: commit first (results record the exact commit)\n" + dirty)
    return subprocess.check_output(["git", "-C", REPO, "rev-parse", "HEAD"]).decode().strip()


def parse_args(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--ref", required=True)
    ap.add_argument("--slab", required=True)
    ap.add_argument("--reported", action="append", default=[])
    ap.add_argument("outdir")
    return ap.parse_args(argv)


def main(argv=None):
    a = parse_args(argv)
    if os.path.exists(a.outdir):
        sys.exit("{}: exists; pick a new OUTDIR".format(a.outdir))
    commit = git_commit()
    try:
        res = analyse(a.ref, a.slab, a.reported)
    except SlabError as e:
        sys.exit("slab_water: {}".format(e))
    write_outputs(a.outdir, res, commit)
    for name, v, lim, ok in res["rows"]:
        print("{:28s} {:>12s} {:>12s} {}".format(name, fmt(v), fmt(lim), fmt(ok)))
    print("verdict: {}".format(res["verdict"]))
    for s in res["slabs"]:
        print("{}: D = {} A".format(s["name"], fmt(s["D"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
