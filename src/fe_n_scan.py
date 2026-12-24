#!/usr/bin/env python3
"""Fe-N breathing scan of MACE models around one FeN6 site of labelled frames.

    python3 src/fe_n_scan.py build CONFIG
    python3 src/fe_n_scan.py read SCAN_DIR OUT.tsv NAME=EVAL.xyz [NAME=EVAL.xyz ...]
    python3 src/fe_n_scan.py pick SCAN_DIR OUTDIR SITE:DELTA [SITE:DELTA ...]

build (clean tree): CONFIG (configs/fe_n_scan/*.json; paths relative to the repo) names a
labelled extxyz (source, orthorhombic cells), sites (0-based frame, its config_type, 0-based
index of an Fe with exactly six N within R_FEN) and a grid of delta (it must hold 0). Per
delta each of the six C-N ligands moves rigidly by delta along its own Fe->N direction, so
Fe-N changes by delta and C-N is kept; every other atom stays fixed (the C ends get closer
to, or farther from, the neighbouring Fe: d_FeC_min in the output). Each site gets a
control: the FeN6 Fe of the same frame farthest from it that shares no ligand with it.
Writes OUT/scan.xyz, OUT/SHA256SUMS (for scripts/prep_mace_eval.py) and OUT/info.json.

read: EVAL.xyz is mace_eval_configs on SCAN_DIR/scan.xyz, one per model. Writes OUT.tsv,
one row per frame: E - E_DFT(delta = 0) in eV per cell, the largest |F| over the Fe and its
six N, and the mean force on the six ligands along Fe->N (positive: outwards), per model.
Prints, per model and site, the deltas with that |F| above F_SPIKE. There is no DFT along
the scan: only delta = 0 has a label (its |F| is in the dft column).
pick (clean tree): scan frames as a frame set of src/dc1_frames.py's format, the input of
src/cp2k_label.py (DFT labels along the scan). SITE is a 0-based index of info.json's
sites, DELTA a value of its grid. SCAN_DIR's SHA256SUMS must hold, and each picked frame's
header must carry its scan_site and scan_delta. OUTDIR (new): frames.xyz (the picked
frames verbatim, in argument order), manifest.tsv (dc1_frames.MANIFEST_HEAD; source = the
scan dir's name, frame = the scan frame index, group site<SITE>, d_A = the site's mean
Fe-N at that delta, NA where a column does not apply), SHA256SUMS (frames.xyz,
manifest.tsv) and info.json (scan with its sha256, the picks, commit).
OUT, OUT.tsv and OUTDIR must not exist. Standard library only; runs on Python >= 3.6.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dc1_frames as dc  # noqa: E402  (MANIFEST_HEAD, frame_blocks, FramesError)
import mace_errors as me  # noqa: E402  (extxyz reader)
import na_pair_scan as nps  # noqa: E402  (minimum image, sha256, git, frame writer)

R_FEN = 2.6      # A: Fe-N shell
R_CN = 1.4       # A: C-N bond
F_SPIKE = 20.0   # eV/A: about 3x the largest DFT force of the source frames' outliers (6.4)
ScanError = nps.ScanError


def cell(info):
    v = [float(x) for x in info["Lattice"].split()]
    if any(abs(v[i]) > 1e-9 for i in (1, 2, 3, 5, 6, 7)):
        raise ScanError("cell is not orthorhombic")
    return (v[0], v[4], v[8])


def dist(p, q, box):
    return nps.norm(nps.vec(p, q, box))


def shell(sym, pos, box, fe):
    """The (N, C) ligands of Fe with N within R_FEN; C is the atom bonded to that N."""
    out = []
    for i, s in enumerate(sym):
        if s != "N" or dist(pos[fe], pos[i], box) > R_FEN:
            continue
        cs = [j for j, t in enumerate(sym) if t == "C" and dist(pos[i], pos[j], box) < R_CN]
        if len(cs) != 1:
            raise ScanError("N {}: {} C within {} A".format(i, len(cs), R_CN))
        out.append((i, cs[0]))
    return out


def control(sym, pos, box, fe, lig):
    """The FeN6 Fe farthest from fe that shares no ligand with it."""
    best = None
    for i, s in enumerate(sym):
        if s != "Fe" or i == fe:
            continue
        other = shell(sym, pos, box, i)
        if len(other) != 6 or set(other) & set(lig):
            continue
        d = dist(pos[fe], pos[i], box)
        if best is None or d > best[0]:
            best = (d, i, other)
    if best is None:
        raise ScanError("Fe {}: no control FeN6 in the frame".format(fe))
    return best[1], best[2]


def breathe(pos, box, fe, lig, delta):
    p = [list(x) for x in pos]
    for n, c in lig:
        v = nps.vec(pos[fe], pos[n], box)
        d = nps.norm(v)
        for a in (n, c):
            p[a] = [pos[a][k] + delta * v[k] / d for k in range(3)]
    return p


def grid(g):
    n = int(round((g["stop"] - g["start"]) / g["step"]))
    ds = [round(g["start"] + k * g["step"], 6) for k in range(n + 1)]
    if n < 1 or abs(ds[-1] - g["stop"]) > 1e-6 or 0.0 not in ds:
        raise ScanError("grid: stop - start must be a multiple of step, and hold 0")
    return ds


def build(config, root=nps.REPO, commit=None):
    with open(config) as f:
        cfg = json.load(f)
    src, out = os.path.join(root, cfg["source"]), os.path.join(root, cfg["out"])
    if os.path.exists(out):
        raise ScanError("{}: exists".format(out))
    ds = grid(cfg["delta"])
    frames = me.read_extxyz(src)
    sites, blocks = [], []
    for s in cfg["sites"]:
        fr = frames[s["frame"]]
        sym, pos, box = fr["species"], fr["arrays"]["pos"], cell(fr["info"])
        if fr["info"].get("config_type") != s["config_type"] or sym[s["fe"]] != "Fe":
            raise ScanError("frame {}: config_type or Fe index does not match".format(s["frame"]))
        lig = shell(sym, pos, box, s["fe"])
        if len(lig) != 6:
            raise ScanError("frame {} Fe {}: {} N in the shell".format(
                s["frame"], s["fe"], len(lig)))
        c_fe, c_lig = control(sym, pos, box, s["fe"], lig)
        for kind, fe, l in (("site", s["fe"], lig), ("control", c_fe, c_lig)):
            forces = fr["arrays"]["REF_forces"]
            sites.append({
                "frame": s["frame"], "config_type": s["config_type"], "kind": kind, "fe": fe,
                "ligands": l, "box": box, "E_dft": float(fr["info"]["REF_energy"]),
                "Fmax_dft": max(nps.norm(forces[a]) for a in [fe] + [n for n, _ in l]),
                "d_FeN": [round(dist(pos[fe], pos[n], box), 4) for n, _ in l]})
            for d in ds:
                blocks.append((len(sites) - 1, d, sym, breathe(pos, box, fe, l, d), box))
    os.makedirs(out)
    scan = os.path.join(out, "scan.xyz")
    with open(scan, "w") as f:
        for k, d, sym, p, box in blocks:
            nps.write_frame(f, sym, p, box, "config_type=fe_n_scan scan_site={} "
                            "scan_delta={:.6f}".format(k, d))
    with open(os.path.join(out, "SHA256SUMS"), "w") as f:
        f.write("{}  scan.xyz\n".format(nps.sha256(scan)))
    with open(os.path.join(out, "info.json"), "w") as f:
        json.dump({"config": nps.cfg_rel(config, root), "source": cfg["source"],
                   "source_sha256": nps.sha256(src), "grid": ds, "sites": sites,
                   "commit": commit}, f, indent=1)
    for s in sites:
        print("frame {frame} {kind}: Fe {fe}, Fe-N {d_FeN}, DFT |F|max {Fmax_dft:.2f}".format(**s))
    print("{}: {} frames".format(scan, len(blocks)))
    return out


def read(scan_dir, out, evals):
    if os.path.exists(out):
        raise ScanError("{}: exists".format(out))
    with open(os.path.join(scan_dir, "info.json")) as f:
        sites = json.load(f)["sites"]
    ref = me.read_extxyz(os.path.join(scan_dir, "scan.xyz"))
    models = [(name, me.read_extxyz(path)) for name, path in evals]
    rows, spikes = [], {}
    for name, ev in models:
        if len(ev) != len(ref):
            raise ScanError("{}: {} frames, scan has {}".format(name, len(ev), len(ref)))
    for k, r in enumerate(ref):
        i, delta = int(r["info"]["scan_site"]), float(r["info"]["scan_delta"])
        s, sym, pos = sites[i], r["species"], r["arrays"]["pos"]
        box, fe, lig = s["box"], s["fe"], s["ligands"]
        fes = [j for j, t in enumerate(sym) if t == "Fe"]
        row = [s["frame"], s["kind"], fe, "{:.2f}".format(delta),
               "{:.4f}".format(sum(dist(pos[fe], pos[n], box) for n, _ in lig) / 6),
               "{:.4f}".format(min(dist(pos[c], pos[j], box) for _, c in lig for j in fes)),
               "{:.2f}".format(s["Fmax_dft"]) if delta == 0 else "NA"]
        for name, ev in models:
            e = ev[k]
            if e["species"] != sym or any(dist(p, q, box) > nps.POS_TOL
                                          for p, q in zip(pos, e["arrays"]["pos"])):
                raise ScanError("{} frame {}: not the scan frame".format(name, k))
            F = e["arrays"]["MACE_forces"]
            fmax = max(nps.norm(F[a]) for a in [fe] + [n for n, _ in lig])
            radial = 0.0
            for n, c in lig:
                v = nps.vec(pos[fe], pos[n], box)
                radial += sum((F[n][x] + F[c][x]) * v[x] for x in range(3)) / nps.norm(v) / 6
            row += ["{:.4f}".format(float(e["info"]["MACE_energy"]) - s["E_dft"]),
                    "{:.2f}".format(fmax), "{:.3f}".format(radial)]
            hit = spikes.setdefault((name, i), [])
            if fmax > F_SPIKE:
                hit.append(delta)
        rows.append(row)
    head = ["frame", "kind", "fe", "delta_A", "d_FeN_mean", "d_FeC_min", "dft_Fmax"]
    for name, _ in models:
        head += [name + "_dE_eV", name + "_Fmax", name + "_F_radial"]
    with open(out, "w") as f:
        for row in [head] + rows:
            f.write("\t".join(str(x) for x in row) + "\n")
    for (name, i), hit in spikes.items():
        s = sites[i]
        print("{} frame {} {} Fe {}: |F| > {:g} eV/A at {}".format(
            name, s["frame"], s["kind"], s["fe"], F_SPIKE,
            ", ".join("{:+.2f}".format(d) for d in hit) or "no delta"))
    return rows


def pick(scan_dir, outdir, picks, commit=None):
    """Scan frames [(site, delta)] -> a dc1 frame set (src/cp2k_label.py's input)."""
    if os.path.exists(outdir):
        raise ScanError("{}: exists".format(outdir))
    if not picks or len(set(picks)) != len(picks):
        raise ScanError("picks: give at least one SITE:DELTA, no repeats")
    scan = os.path.join(scan_dir, "scan.xyz")
    with open(os.path.join(scan_dir, "SHA256SUMS")) as f:
        sums = [line.rstrip("\n").split("  ", 1) for line in f if line.strip()]
    if [s[1] for s in sums] != ["scan.xyz"] or nps.sha256(scan) != sums[0][0]:
        raise ScanError("{}: scan.xyz does not match SHA256SUMS".format(scan_dir))
    with open(os.path.join(scan_dir, "info.json")) as f:
        info = json.load(f)
    sites, ds = info["sites"], info["grid"]
    blocks = dc.frame_blocks(scan)
    if len(blocks) != len(sites) * len(ds):
        raise ScanError("{}: {} frames, info.json gives {}".format(
            scan, len(blocks), len(sites) * len(ds)))
    rows, out, chosen = [], [], []
    for n, (i, d) in enumerate(picks):
        js = [j for j, x in enumerate(ds) if abs(x - d) < 1e-9]
        if not 0 <= i < len(sites) or not js:
            raise ScanError("pick {}:{:g}: no such site or delta".format(i, d))
        k = i * len(ds) + js[0]
        lines = blocks[k]
        head = lines[1].split()
        if ("scan_site={}".format(i) not in head
                or "scan_delta={:.6f}".format(ds[js[0]]) not in head):
            raise ScanError("scan frame {}: header is not site {} delta {:g}".format(k, i, d))
        s = sites[i]
        pos = [[float(x) for x in line.split()[1:4]] for line in lines[2:]]
        mean = sum(dist(pos[s["fe"]], pos[a], s["box"]) for a, _ in s["ligands"]) / 6
        rows.append([str(n), os.path.basename(os.path.normpath(scan_dir)), str(k), "NA", "NA",
                     "site{}".format(i), "fe_n_scan", "Fe-N", "{:.4f}".format(mean), "NA",
                     "NA", "NA", "NA", "NA", str(len(pos))])
        out.append(lines)
        chosen.append({"index": n, "scan_frame": k, "site": i, "kind": s["kind"],
                       "frame": s["frame"], "config_type": s["config_type"], "fe": s["fe"],
                       "delta": ds[js[0]], "d_FeN_mean": round(mean, 4)})
    os.makedirs(outdir)
    fx, mf = os.path.join(outdir, "frames.xyz"), os.path.join(outdir, "manifest.tsv")
    with open(fx, "w") as f:
        f.write("\n".join(line for b in out for line in b) + "\n")
    with open(mf, "w") as f:
        f.write("\n".join("\t".join(r) for r in [dc.MANIFEST_HEAD] + rows) + "\n")
    with open(os.path.join(outdir, "SHA256SUMS"), "w") as f:
        f.write("{}  frames.xyz\n{}  manifest.tsv\n".format(nps.sha256(fx), nps.sha256(mf)))
    with open(os.path.join(outdir, "info.json"), "w") as f:
        json.dump({"commit": commit, "scan_dir": os.path.abspath(scan_dir),
                   "scan_sha256": sums[0][0], "scan_config": info.get("config"),
                   "source": info.get("source"), "source_sha256": info.get("source_sha256"),
                   "picks": chosen, "frames_xyz_sha256": nps.sha256(fx),
                   "manifest_sha256": nps.sha256(mf)}, f, indent=1)
        f.write("\n")
    for c in chosen:
        print("{index}: scan frame {scan_frame}, frame {frame} {kind} Fe {fe}, delta {delta:+.2f}, "
              "mean Fe-N {d_FeN_mean:.4f}".format(**c))
    return chosen


def site_delta(text):
    i, d = text.split(":", 1)
    return int(i), float(d)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd")
    b = sub.add_parser("build")
    b.add_argument("config")
    r = sub.add_parser("read")
    r.add_argument("scan_dir")
    r.add_argument("out")
    r.add_argument("evals", nargs="+", metavar="NAME=EVAL.xyz")
    p = sub.add_parser("pick")
    p.add_argument("scan_dir")
    p.add_argument("outdir")
    p.add_argument("picks", nargs="+", type=site_delta, metavar="SITE:DELTA")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "build":
            build(a.config, commit=nps.git_commit())
        elif a.cmd == "read":
            read(a.scan_dir, a.out, [tuple(e.split("=", 1)) for e in a.evals])
        elif a.cmd == "pick":
            pick(a.scan_dir, a.outdir, a.picks, commit=nps.git_commit())
        else:
            ap.error("build, read or pick")
    except (ScanError, dc.FramesError, me.MetricsError, OSError) as e:
        print("ERROR: {}".format(e), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
