#!/usr/bin/env python3
"""Build the frame file of the Na model check (docs/na-model-check.md).

Usage (neumann, clean work tree):
  prep_na_model_check.py RUN_DIR LEGACY_XYZ LEGACY_SUMS OUT_DIR
RUN_DIR: the q1 check run (runs/na-q1-check: run_info.json, q9-c2000/fNN/).
LEGACY_XYZ: the consolidado todos.xyz; LEGACY_SUMS: its sha256 list (data/consolidado.sha256).
OUT_DIR (new): frames.xyz, info.json, SHA256SUMS. frames.xyz has one frame per q1-check
frame whose q9-c2000 point passes the q1-check state test, in run_info order: the legacy
lattice, species and positions, REF_energy/REF_forces = the legacy 700/70 labels (verbatim),
C2K_energy/C2K_forces = the Na q9 2000/70 labels (eV, eV/A), check_id, stratum,
config_type, grupo.
Checks: clean tree (commit recorded); LEGACY_XYZ sha256 = its line in LEGACY_SUMS; per
frame: legacy REF_energy = run_info legacy_E_eV (1e-5 eV); species and positions = the
q9-c2000 pool.xyz (1e-5 A); legacy REF_forces = ref_frc.xyz (Ha/bohr) within 1e-5 eV/A.
Standard library only; runs on Python >= 3.6.
"""
import argparse
import datetime
import json
import socket
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))
import prep_mace_train as pm  # noqa: E402  (git, sha256, PrepError)
import prep_na_translation as pt  # noqa: E402  (force reader, Ha/bohr -> eV/A)
import mace_errors as me  # noqa: E402  (extxyz comment and Properties parser)
import na_q1_check as q  # noqa: E402  (read_point, point_ok: the q1-check state test)

SETTING = "q9-c2000"
E_TOL, POS_TOL, F_TOL = 1e-5, 1e-5, 1e-5      # eV, A, eV/A
PROPS = "species:S:1:pos:R:3:REF_forces:R:3:C2K_forces:R:3"


def legacy_frames(path, wanted):
    """1-based frame numbers -> {n: (info, [atom lines split])} from an extxyz file."""
    out, n = {}, 0
    with open(str(path)) as f:
        for first in f:
            if not first.strip():
                continue
            n += 1
            nat = int(first)
            comment = next(f)
            lines = [next(f).split() for _ in range(nat)]
            if n in wanted:
                out[n] = (me.parse_comment(comment), lines)
    missing = sorted(set(wanted) - set(out))
    if missing:
        raise pm.PrepError("{}: no frames {}".format(path, missing))
    return out


def listed_sha(sums, name):
    for line in Path(sums).read_text().splitlines():
        t = line.split()
        if len(t) == 2 and t[1].lstrip("*") == name:
            return t[0]
    raise pm.PrepError("{}: {} not listed".format(sums, name))


def build_frame(fr, info, lines, pool, ref, c2k_e_ha, c2k_f):
    """-> extxyz text of one frame, after the per-frame checks."""
    where = fr["id"]
    if me.parse_properties(info.get("Properties"), where) != [
            ("species", "S", 1), ("pos", "R", 3), ("REF_forces", "R", 3)]:
        raise pm.PrepError("{}: legacy Properties {!r}".format(where, info.get("Properties")))
    if abs(float(info["REF_energy"]) - fr["legacy_E_eV"]) > E_TOL:
        raise pm.PrepError("{}: legacy REF_energy {} != run_info {}".format(
            where, info["REF_energy"], fr["legacy_E_eV"]))
    if not (len(lines) == len(pool) == len(ref) == len(c2k_f)):
        raise pm.PrepError("{}: atom counts differ".format(where))
    rows = []
    for k, (t, p, r, c) in enumerate(zip(lines, pool, ref, c2k_f)):
        if not (t[0] == p[0] == r[0] == c[0]):
            raise pm.PrepError("{} atom {}: species differ".format(where, k + 1))
        if max(abs(float(t[1 + j]) - p[1 + j]) for j in range(3)) > POS_TOL:
            raise pm.PrepError("{} atom {}: positions differ from pool.xyz".format(where, k + 1))
        if max(abs(float(t[4 + j]) - r[1 + j] * pt.HA_BOHR_TO_EV_A) for j in range(3)) > F_TOL:
            raise pm.PrepError("{} atom {}: legacy forces differ from ref_frc.xyz".format(
                where, k + 1))
        rows.append(" ".join(t[:7] + ["{:.8f}".format(c[1 + j] * pt.HA_BOHR_TO_EV_A)
                                      for j in range(3)]))
    head = ('Lattice="{}" Properties={} REF_energy={} C2K_energy={:.8f} config_type={} '
            'grupo={} check_id={} stratum={} pbc="T T T"').format(
        info["Lattice"], PROPS, info["REF_energy"], c2k_e_ha * q.nt.HA_TO_MEV / 1000.0,
        fr["config_type"], fr["grupo"], fr["id"], fr["stratum"])
    return "{}\n{}\n{}\n".format(len(rows), head, "\n".join(rows))


def prepare(repo, run_dir, legacy_xyz, legacy_sums, out_dir, now=None):
    repo, run_dir, out_dir = Path(repo), Path(run_dir), Path(out_dir)
    if pm.git(repo, "status", "--porcelain").strip():
        raise pm.PrepError("work tree not clean: commit first (the frame file records its commit)")
    commit = pm.git(repo, "rev-parse", "HEAD").strip()
    if out_dir.exists():
        raise pm.PrepError("{}: exists; pick another OUT_DIR".format(out_dir))
    want = listed_sha(legacy_sums, Path(legacy_xyz).name)
    got = pm.sha256(legacy_xyz)
    if got != want:
        raise pm.PrepError("{}: sha256 {} != {} ({})".format(legacy_xyz, got, want, legacy_sums))
    info = json.loads((run_dir / "run_info.json").read_text())
    ff = info["forces_file"]
    frames = [f for f in info["frames"] if f["id"] in info["settings"][SETTING]["frames"]]
    legacy = legacy_frames(legacy_xyz, {f["i"] for f in frames})
    texts, kept, dropped = [], [], []
    for fr in frames:
        sd = run_dir / SETTING / fr["id"]
        p = q.read_point(sd, ff)
        ok, _ = q.point_ok(p, fr["legacy_fe_spins"])
        if not ok:
            dropped.append(fr["id"])
            continue
        _, _, pool = pt.read_xyz_frame((sd / "pool.xyz").read_text(), 1, str(sd / "pool.xyz"))
        ref = pt.read_forces((sd / "ref_frc.xyz").read_text(), 1, str(sd / "ref_frc.xyz"))
        linfo, lines = legacy[fr["i"]]
        texts.append(build_frame(fr, linfo, lines, pool, ref, p["step"]["energy"], p["forces"]))
        kept.append({k: fr[k] for k in ("id", "i", "stratum", "config_type", "grupo")})
    if not kept:
        raise pm.PrepError("no frame passed the q9-c2000 state test")
    out_dir.mkdir(parents=True)
    (out_dir / "frames.xyz").write_text("".join(texts))
    meta = {"created": (now or datetime.datetime.now()).isoformat(timespec="seconds"),
            "host": socket.gethostname(), "commit": commit,
            "run_dir": str(run_dir.resolve()), "run_commit": info["commit"], "setting": SETTING,
            "legacy_xyz": {"path": str(Path(legacy_xyz).resolve()), "sha256": got,
                           "list": str(Path(legacy_sums).resolve())},
            "units": {"energy": "eV", "forces": "eV/A", "Ha_bohr_to_eV_A": pt.HA_BOHR_TO_EV_A,
                      "Ha_to_eV": q.nt.HA_TO_MEV / 1000.0},
            "frames": kept, "dropped": dropped}
    (out_dir / "info.json").write_text(json.dumps(meta, indent=1) + "\n")
    (out_dir / "SHA256SUMS").write_text("".join(
        "{}  {}\n".format(pm.sha256(out_dir / n), n) for n in ("frames.xyz", "info.json")))
    return out_dir, meta


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--repo", default=str(HERE.parent), help=argparse.SUPPRESS)
    ap.add_argument("run_dir")
    ap.add_argument("legacy_xyz")
    ap.add_argument("legacy_sums")
    ap.add_argument("out_dir")
    a = ap.parse_args(argv)
    try:
        out, meta = prepare(a.repo, a.run_dir, a.legacy_xyz, a.legacy_sums, a.out_dir)
    except (pm.PrepError, OSError, KeyError, ValueError) as e:
        print("error: {}".format(e), file=sys.stderr)
        return 1
    print("wrote {} ({} frames; dropped {})".format(out, len(meta["frames"]), meta["dropped"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
