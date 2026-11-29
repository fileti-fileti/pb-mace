#!/usr/bin/env python3
"""Isolated-atom E0s of the v3 model from the runs of scripts/prep_isolated_e0s.py
(C3, ADR-0018, docs/mace-v3.md; brief data/neumann_brief_v3_e0s.md, section 3).

Usage: python3 src/isolated_e0s.py RUN_DIR [RUN_DIR ...] --out DIR [--references FILE]
Writes DIR/E0s.json ({"Z": E0 in eV} for the elements that pass), DIR/info.json (every
point, the checks, the choice) and DIR/SHA256SUMS. DIR must not exist.

Checks (fixed 2026-11-29 before the runs; inputs to training, not a claim):
- A point is usable if its CP2K run ended with one step, the SCF converged (outer loop
  or SCF converged message: the labels' IGNORE_CONVERGENCE_FAILURE lets CP2K go on
  otherwise) and its Mulliken total spin is within 0.01 of MULTIPLICITY - 1.
- Per element (report_only atoms aside): the state is the lowest-energy usable point at
  the largest box over the multiplicities tried. The element passes if that point is
  usable, the same multiplicity at the smallest box is usable and within 1 meV of it,
  and it is also the lowest usable multiplicity at the smallest box.
- E0 = its energy at the largest box x 27.211386245988 eV/Ha (the labels' factor).
- References (--references; added 2026-11-29 before the final runs, owner "ok. vamos com
  1e-5"): each listed point dir must be usable with E - E_ref <= tolerance (0.1 meV): the
  lowest energies of the SCF tests at 15 A (the method is variational). A failed or missing
  reference point fails its element. The SCF criterion is the one in the inputs (final
  runs: EPS_SCF 1e-5, docs/mace-v3.md, C3 on neumann).
- Reported only: every point's energy, spin, SCF steps and time; Fe with U; the Na shift
  (energy of the x-shifted Na minus the centred one, same box, meV); the Fe Mulliken
  block with the orbital populations (PRINT_GOP), verbatim.
Standard library only; runs on Python >= 3.6.
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import na_q1_check as q  # noqa: E402  (read_point: energy, convergence, total spin)

HA_TO_EV = 27.211386245988
SPIN_TOL = 0.01
BOX_TOL_MEV = 1.0
Z = {"H": 1, "C": 6, "N": 7, "O": 8, "Na": 11, "Fe": 26}
VERSION_RE = re.compile(r"CP2K\| version string:\s+(.*)$", re.M)


def mulliken_block(text):
    """The last Mulliken block, verbatim (header to the total line)."""
    i = text.rfind("Mulliken Population Analysis")
    if i < 0:
        return None
    j = text.find("# Total charge", i)
    return text[i:text.find("\n", j) if j >= 0 else len(text)]


def read_run(run_dir):
    run_dir = Path(run_dir)
    info = json.loads((run_dir / "run_info.json").read_text())
    pts = []
    for p in info["points"]:
        sd = run_dir / p["dir"]
        r = q.read_point(sd, info["forces_file"])
        st = r["step"]
        text = (sd / "relabel.out").read_text() if (sd / "relabel.out").is_file() else ""
        v = VERSION_RE.findall(text)
        row = dict(p)
        row.update({
            "run": str(run_dir), "ended": st is not None,
            "converged": bool(st and st["converged"]),
            "energy_Ha": st["energy"] if st else None,
            "energy_eV": st["energy"] * HA_TO_EV if st else None,
            "total_spin": r["total_spin"], "two_s": r["two_s"],
            "scf_steps": r["scf_steps"], "time_s": r["time_s"],
            "cp2k_version": v[-1].strip() if v else None,
            "mulliken": mulliken_block(text) if p["element"] == "Fe" else None})
        row["usable"] = bool(row["converged"] and r["total_spin"] is not None and
                             r["two_s"] is not None and
                             abs(r["total_spin"] - r["two_s"]) <= SPIN_TOL)
        pts.append(row)
    return info, pts


def reference_checks(points, refs):
    """-> {dir: {"ok", "dE_meV", "E_ref_Ha", "source"}} for the points named in refs."""
    tol = refs["tolerance_meV"]
    by_dir = {p["dir"]: p for p in points if not p["shift_x_A"]}
    out = {}
    for d, r in sorted(refs["points"].items()):
        p = by_dir.get(d)
        if p is None or not p["usable"]:
            out[d] = {"ok": False, "dE_meV": None, "E_ref_Ha": r["energy_Ha"],
                      "source": r["source"], "why": "missing or not usable"}
            continue
        de = (p["energy_Ha"] - r["energy_Ha"]) * HA_TO_EV * 1000.0
        out[d] = {"ok": de <= tol, "dE_meV": de, "E_ref_Ha": r["energy_Ha"],
                  "source": r["source"], "atom": p["atom"]}
    return out


def choose(points, refs=None):
    """-> {atom: {"ok", "why", "chosen", "box_check_meV", ...}}."""
    rc = reference_checks(points, refs) if refs else {}
    out = {}
    for atom in sorted({p["atom"] for p in points}):
        ps = [p for p in points if p["atom"] == atom and not p["shift_x_A"]]
        if any(p["report_only"] for p in ps):
            out[atom] = {"report_only": True}
            continue
        boxes = sorted({p["box_A"] for p in ps})
        big, small = boxes[-1], boxes[0]
        use_big = [p for p in ps if p["box_A"] == big and p["usable"]]
        use_small = [p for p in ps if p["box_A"] == small and p["usable"]]
        res = {"report_only": False, "element": ps[0]["element"], "boxes_A": boxes,
               "multiplicities_tried": sorted({p["multiplicity"] for p in ps}),
               "not_usable": [p["dir"] for p in ps if not p["usable"]]}
        if not use_big:
            res.update(ok=False, why="no usable point at {} A".format(big), E0_eV=None)
            out[atom] = res
            continue
        best = min(use_big, key=lambda p: p["energy_Ha"])
        res["chosen"] = best["dir"]
        res["multiplicity"] = best["multiplicity"]
        twin = [p for p in use_small if p["multiplicity"] == best["multiplicity"]]
        if len(boxes) < 2:
            res.update(ok=False, why="one box only")
        elif not twin:
            res.update(ok=False, why="multiplicity {} not usable at {} A".format(
                best["multiplicity"], small))
        else:
            d = (best["energy_Ha"] - twin[0]["energy_Ha"]) * HA_TO_EV * 1000.0
            res["box_check_meV"] = d
            low_small = min(use_small, key=lambda p: p["energy_Ha"])
            if abs(d) > BOX_TOL_MEV:
                res.update(ok=False, why="box dependence {:.3f} meV > {}".format(d, BOX_TOL_MEV))
            elif low_small["multiplicity"] != best["multiplicity"]:
                res.update(ok=False, why="lowest multiplicity differs between boxes")
            else:
                res.update(ok=True, why="passed")
        bad = [d for d, r in rc.items() if r.get("atom", d.split("-m")[0]) == atom and not r["ok"]]
        if res["ok"] and bad:
            res.update(ok=False, why="reference check failed: {}".format(bad))
        res["E0_eV"] = best["energy_eV"] if res["ok"] else None
        out[atom] = res
    return out


def na_shift(points):
    """-> list of {shift dir, centred dir, dE meV} for the x-shifted Na points."""
    out = []
    for s in (p for p in points if p["shift_x_A"]):
        c = [p for p in points if p["dir"] == s["dir"].replace("-xshift", "") and not p["shift_x_A"]]
        if c and s["usable"] and c[0]["usable"]:
            out.append({"shift": s["dir"], "centred": c[0]["dir"], "shift_x_A": s["shift_x_A"],
                        "grid_points": s.get("grid_points"),
                        "dE_meV": (s["energy_Ha"] - c[0]["energy_Ha"]) * HA_TO_EV * 1000.0})
        else:
            out.append({"shift": s["dir"], "dE_meV": None, "why": "missing or not usable"})
    return out


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("run_dirs", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--references")
    a = ap.parse_args(argv)
    refs = json.loads(Path(a.references).read_text()) if a.references else None
    out = Path(a.out)
    if out.exists():
        print("error: {} exists".format(out), file=sys.stderr)
        return 1
    runs, points = [], []
    for rd in a.run_dirs:
        info, pts = read_run(rd)
        runs.append({"run": rd, "commit": info["commit"], "template": info["template"],
                     "template_sha256": info["template_sha256"], "module": info["module"]})
        points += pts
    choice = choose(points, refs)
    e0 = {str(Z[c["element"]]): c["E0_eV"] for c in choice.values()
          if not c["report_only"] and c["ok"]}
    out.mkdir(parents=True)
    (out / "E0s.json").write_text(json.dumps(e0, indent=1, sort_keys=True) + "\n")
    (out / "info.json").write_text(json.dumps(
        {"rule": "src/isolated_e0s.py docstring (fixed 2026-11-29)", "Ha_to_eV": HA_TO_EV,
         "runs": runs, "choice": choice, "na_shift": na_shift(points), "points": points,
         "references": refs, "reference_checks": reference_checks(points, refs) if refs else {}},
        indent=1, sort_keys=True) + "\n")
    (out / "SHA256SUMS").write_text("".join(
        "{}  {}\n".format(sha(out / n), n) for n in ("E0s.json", "info.json")))
    for atom, c in sorted(choice.items()):
        if c["report_only"]:
            continue
        print("{:4s} {:6s} m={} E0={} eV box_check={} meV".format(
            atom, "ok" if c["ok"] else "FAIL", c.get("multiplicity"),
            "{:.6f}".format(c["E0_eV"]) if c["E0_eV"] is not None else "-",
            "{:.3f}".format(c["box_check_meV"]) if c.get("box_check_meV") is not None else "-"),
            "" if c["ok"] else c["why"])
    print("E0s.json:", json.dumps(e0, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
