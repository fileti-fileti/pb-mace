#!/usr/bin/env python3
"""Na model check (docs/na-model-check.md): are the model's Na forces closer to the
converged labels (Na q9, 2000/70) than to the legacy 700/70 labels it was trained on?

Usage: python3 src/na_model_check.py EVAL_XYZ FRAMES_XYZ OUT_DIR
EVAL_XYZ: mace_eval_configs output on FRAMES_XYZ (MACE_energy, MACE_forces).
FRAMES_XYZ: scripts/prep_na_model_check.py output (REF_* = legacy, C2K_* = converged).
Writes OUT_DIR/{forces.tsv, energies.tsv, verdict.json} and prints the verdict.

Reading rule (fixed 2026-11-29 in docs/na-model-check.md, before the model is evaluated):
- Per element, over all force components of the frames (meV/A):
  A = RMS(F_MACE - F_C2K), B = RMS(F_MACE - F_REF), L = RMS(F_REF - F_C2K); r = A / L.
- Check (a failure makes it inconclusive): eval and frame files match (count, species,
  positions within 1e-6 A); L_Na >= 100 meV/A (the label error is there to be removed).
- yes (the model removes most of the Na label error): r_Na <= 0.5 and A_Na < B_Na.
  no (the model keeps most of it): r_Na >= 0.8. inconclusive: otherwise.
- Reported only: A, B, L, r for every element; A, B, L, r of Na per stratum;
  beta = sum (F_MACE - F_C2K).(F_REF - F_C2K) / sum |F_REF - F_C2K|^2 per element (1: the
  model follows the label error, 0: it ignores it); per-frame energies relative to the
  frame mean and D(X, Y) = max |dE_X - dE_Y| (meV) for the three pairs.
Standard library only; runs on Python >= 3.6.
"""
import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mace_errors as me  # noqa: E402  (extxyz reader)

RULE_DATE = "2026-11-29"
L_MIN = 100.0             # meV/A
YES_R, NO_R = 0.5, 0.8
POS_TOL = 1e-6            # A
PRIMARY = "Na"
SETS = ("MACE", "REF", "C2K")


class CheckError(Exception):
    pass


def pair_frames(ev, fr):
    """Check the eval and frame files match -> list of (frame info, species, {set: forces})."""
    if len(ev) != len(fr) or not fr:
        raise CheckError("{} eval frames vs {} frames".format(len(ev), len(fr)))
    out = []
    for k, (e, f) in enumerate(zip(ev, fr)):
        where = "frame {}".format(k)
        if e["species"] != f["species"]:
            raise CheckError("{}: species differ".format(where))
        for a, b in zip(e["arrays"]["pos"], f["arrays"]["pos"]):
            if max(abs(x - y) for x, y in zip(a, b)) > POS_TOL:
                raise CheckError("{}: positions differ".format(where))
        forces = {"MACE": me.need(e, "MACE_forces", "array", where),
                  "REF": me.need(f, "REF_forces", "array", where),
                  "C2K": me.need(f, "C2K_forces", "array", where)}
        energy = {"MACE": me.need(e, "MACE_energy", "info", where),
                  "REF": me.need(f, "REF_energy", "info", where),
                  "C2K": me.need(f, "C2K_energy", "info", where)}
        out.append({"info": f["info"], "species": f["species"], "forces": forces,
                    "energy": energy})
    return out


def force_stats(frames, select=None):
    """-> {el: {n, A, B, L, r, beta}} (meV/A) over the frames with select(info) true."""
    acc = {}
    for fr in frames:
        if select and not select(fr["info"]):
            continue
        F = fr["forces"]
        for k, el in enumerate(fr["species"]):
            s = acc.setdefault(el, {"n": 0, "aa": 0.0, "bb": 0.0, "ll": 0.0, "al": 0.0})
            for c in range(3):
                m, r, v = (F[x][k][c] * 1000.0 for x in SETS)
                s["n"] += 1
                s["aa"] += (m - v) ** 2
                s["bb"] += (m - r) ** 2
                s["ll"] += (r - v) ** 2
                s["al"] += (m - v) * (r - v)
    out = {}
    for el, s in acc.items():
        a, b, l = (math.sqrt(s[x] / s["n"]) for x in ("aa", "bb", "ll"))
        out[el] = {"n": s["n"], "A": a, "B": b, "L": l, "r": a / l if l else None,
                   "beta": s["al"] / s["ll"] if s["ll"] else None}
    return out


def energy_stats(frames):
    """-> (per frame {set: dE meV}, {pair: D meV}); dE relative to the mean over the frames."""
    mean = {x: sum(f["energy"][x] for f in frames) / len(frames) for x in SETS}
    rel = [{x: (f["energy"][x] - mean[x]) * 1000.0 for x in SETS} for f in frames]
    pairs = (("MACE", "C2K"), ("REF", "C2K"), ("MACE", "REF"))
    D = {"{}_vs_{}".format(a, b): max(abs(d[a] - d[b]) for d in rel) for a, b in pairs}
    return rel, D


def reading(frames):
    st = force_stats(frames)
    strata = sorted({f["info"].get("stratum", "") for f in frames})
    by_stratum = {s: force_stats(frames, lambda i, s=s: i.get("stratum", "") == s).get(PRIMARY)
                  for s in strata}
    rel, D = energy_stats(frames)
    na = st.get(PRIMARY)
    if na is None:
        verdict, why = "inconclusive", "no {} atoms".format(PRIMARY)
    elif na["L"] < L_MIN:
        verdict, why = "inconclusive", "L_Na {:.1f} < {} meV/A".format(na["L"], L_MIN)
    elif na["r"] <= YES_R and na["A"] < na["B"]:
        verdict, why = "yes", "r_Na <= {} and A_Na < B_Na".format(YES_R)
    elif na["r"] >= NO_R:
        verdict, why = "no", "r_Na >= {}".format(NO_R)
    else:
        verdict, why = "inconclusive", "{} < r_Na < {}, or A_Na >= B_Na".format(YES_R, NO_R)
    return {"rule_date": RULE_DATE, "verdict": verdict, "why": why, "n_frames": len(frames),
            "forces_meV_A": st, "na_by_stratum": by_stratum, "energy_D_meV": D,
            "energy_rel_meV": [dict(r, check_id=f["info"].get("check_id"),
                                    stratum=f["info"].get("stratum")) for r, f in zip(rel, frames)]}


def fmt(x, nd=1):
    return "" if x is None else "{:.{}f}".format(x, nd)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("eval_xyz")
    ap.add_argument("frames_xyz")
    ap.add_argument("out_dir")
    a = ap.parse_args(argv)
    try:
        frames = pair_frames(me.read_extxyz(a.eval_xyz), me.read_extxyz(a.frames_xyz))
    except (CheckError, me.MetricsError) as e:
        r = {"rule_date": RULE_DATE, "verdict": "inconclusive", "why": "check failed: {}".format(e)}
        print(json.dumps(r, indent=1))
        return 1
    r = reading(frames)
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rows = ["scope\telement\tn\tA_meV_A\tB_meV_A\tL_meV_A\tr\tbeta"]
    for el, v in sorted(r["forces_meV_A"].items()):
        rows.append("all\t{}\t{}\t{}\t{}\t{}\t{}\t{}".format(
            el, v["n"], fmt(v["A"]), fmt(v["B"]), fmt(v["L"]), fmt(v["r"], 3), fmt(v["beta"], 3)))
    for s, v in sorted(r["na_by_stratum"].items()):
        if v:
            rows.append("{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}".format(
                s, PRIMARY, v["n"], fmt(v["A"]), fmt(v["B"]), fmt(v["L"]), fmt(v["r"], 3),
                fmt(v["beta"], 3)))
    (out / "forces.tsv").write_text("\n".join(rows) + "\n")
    erows = ["check_id\tstratum\tdE_MACE_meV\tdE_REF_meV\tdE_C2K_meV"]
    for e in r["energy_rel_meV"]:
        erows.append("{}\t{}\t{}\t{}\t{}".format(e["check_id"], e["stratum"], fmt(e["MACE"]),
                                                 fmt(e["REF"]), fmt(e["C2K"])))
    (out / "energies.tsv").write_text("\n".join(erows) + "\n")
    (out / "verdict.json").write_text(json.dumps(r, indent=1, sort_keys=True) + "\n")
    print((out / "forces.tsv").read_text())
    print((out / "energies.tsv").read_text())
    print(json.dumps({k: r[k] for k in ("verdict", "why", "n_frames", "energy_D_meV")},
                     indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
