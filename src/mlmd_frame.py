#!/usr/bin/env python3
"""One frame of a LAMMPS dump xyz as an MLMD start set for scripts/prep_mlmd.py (ADR-0023,
restart test).

    python3 src/mlmd_frame.py TRAJ START_DATA STEP OUTDIR --config-type NAME

Clean tree. Takes the frame at STEP of TRAJ (LAMMPS dump xyz, sorted by id; the run's atom
order) and the orthorhombic cell of START_DATA (the run's start.data; its elements by atom
id must match the frame). Writes OUTDIR (new): start.xyz (one extxyz frame: Lattice,
pbc "T T T", config_type NAME, source_step STEP), SHA256SUMS (start.xyz, as prep_mlmd.py
needs) and info.json (inputs with sha256, step, frame index, commit).
Standard library only; runs on Python >= 3.6.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import na_pair_scan as nps  # noqa: E402  (iter_lammps_xyz, read_box, sha256, git_commit)
import na_restraint as nr  # noqa: E402  (read_data, frame_positions)


class FrameError(Exception):
    pass


def build(traj, start, step, outdir, config_type, commit=None):
    commit = commit or nps.git_commit()
    if os.path.exists(outdir):
        raise FrameError("{}: exists".format(outdir))
    if not config_type or any(c.isspace() or c in '"=' for c in config_type):
        raise FrameError("--config-type {!r}: one word, no quotes or '='".format(config_type))
    traj, start = os.path.abspath(traj), os.path.abspath(start)
    box, _, atoms = nr.read_data(start)
    idx, sym, pos = nr.frame_positions(traj, step, len(atoms))
    if sym != [el for _, el, _ in atoms]:
        raise FrameError("{} step {}: elements differ from {}".format(traj, step, start))
    lat = "{!r} 0.0 0.0 0.0 {!r} 0.0 0.0 0.0 {!r}".format(*box)
    out = [str(len(sym)),
           'Lattice="{}" Properties=species:S:1:pos:R:3 config_type={} source_step={} '
           'pbc="T T T"'.format(lat, config_type, step)]
    out += ["{} {:.6f} {:.6f} {:.6f}".format(s, *p) for s, p in zip(sym, pos)]
    os.makedirs(outdir)
    path = os.path.join(outdir, "start.xyz")
    with open(path, "w") as f:
        f.write("\n".join(out) + "\n")
    with open(os.path.join(outdir, "SHA256SUMS"), "w") as f:
        f.write("{}  start.xyz\n".format(nps.sha256(path)))
    info = {"commit": commit, "config_type": config_type, "step": step, "frame_index": idx,
            "n_atoms": len(sym), "cell": list(box),
            "traj": {"path": traj, "sha256": nps.sha256(traj)},
            "start_data": {"path": start, "sha256": nps.sha256(start)},
            "start_xyz_sha256": nps.sha256(path)}
    with open(os.path.join(outdir, "info.json"), "w") as f:
        json.dump(info, f, indent=2)
        f.write("\n")
    return info


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("traj")
    ap.add_argument("start")
    ap.add_argument("step", type=int)
    ap.add_argument("outdir")
    ap.add_argument("--config-type", required=True)
    a = ap.parse_args(argv)
    try:
        info = build(a.traj, a.start, a.step, a.outdir, a.config_type)
    except (FrameError, nr.RestraintError, nps.ScanError, OSError, ValueError) as e:
        print("ERROR: {}".format(e), file=sys.stderr)
        return 1
    print("wrote {}/start.xyz: step {} (frame {}), {} atoms, sha256 {}".format(
        a.outdir, info["step"], info["frame_index"], info["n_atoms"], info["start_xyz_sha256"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
