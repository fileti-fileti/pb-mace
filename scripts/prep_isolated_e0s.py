#!/usr/bin/env python3
"""Prepare the isolated-atom E0 single points of the v3 model (C3, ADR-0018,
docs/mace-v3.md; brief data/neumann_brief_v3_e0s.md).

Usage (neumann, clean work tree; nothing is submitted, the command is printed):
  prep_isolated_e0s.py CONFIG --name RUN
  prep_isolated_e0s.py CONFIG --name RUN --na-shift-from runs/<run>/<Na point dir>

CONFIG (configs/v3_e0s/*.json): the qz label input used as template (path and sha256),
the box edges, the atoms (element, kind of the template, multiplicities, report_only)
and the Slurm layout.
Each point is one atom at the centre of a cubic box, computed exactly as the labels
(REFTRAJ over a one-frame pool, same DFT, XC, D3(BJ), SCF and grid settings). The template
changes only in: WFN_RESTART_FILE_NAME removed; SCF_GUESS RESTART -> ATOMIC (no
wavefunction exists for a lone atom); MULTIPLICITY; Mulliken PRINT_GOP T (printing only:
orbital populations); ABC; the COORD include -> the one atom; the KIND blocks -> the
atom's kind only (verbatim; Fe without U = the labels' Fe2 kind, Fe with U = Fe3);
STEPS, LAST_SNAPSHOT and TRAJ_FILE_NAME for the one-frame pool; plus, if the config has
scf_line_replacements, those exact SCF lines (the labels' OT settings stall on open-shell
atoms: journal 2026-11-29). CHARGE 0 is checked.
Every input is checked against the template: the lines that differ must be exactly these.
--na-shift-from: one more point, the Na of that point dir moved along x by half a grid
spacing, h = box / points of grid 1 read from its relabel.out, or from --grid-from (a CP2K
output that prints PW_GRID, e.g. a RUN_TYPE NONE probe at PRINT_LEVEL MEDIUM: the labels'
PRINT_LEVEL LOW does not print it; the file is copied into the run dir as grid_probe.out).
--restart-from RUN: each point starts from the converged wavefunction of the same atom and
multiplicity in RUN (its <PROJECT>-RESTART.wfn, copied as seed.wfn; the Gaussian basis is
atom-centred, so it does not depend on the box): WFN_RESTART_FILE_NAME seed.wfn and the
template's SCF_GUESS RESTART are kept instead of the atomic guess.
Writes runs/RUN/: data files (from the template dir), one dir per point, job.sh,
run_info.json. Checks: machine, CP2K module and partition in its YAML; clean tree;
template sha256; run dir new.
Standard library only; runs on Python >= 3.6.
"""
import argparse
import datetime
import difflib
import json
import re
import socket
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))
import machine_config as mc  # noqa: E402
import prep_mace_train as pm  # noqa: E402  (git, sha256, PrepError)
import prep_na_q1_check as pq  # noqa: E402  (job template)
import na_translation as nt  # noqa: E402  (parse_out: grid points)

PrepError = pm.PrepError
DATA_FILES = ("BASIS_MOLOPT", "POTENTIAL", "dftd3.dat")
TOP_KEYS = {"description", "template", "template_sha256", "boxes_A", "atoms", "slurm", "time"}
OPTIONAL_KEYS = {"scf_line_replacements"}
ATOM_KEYS = {"element", "kind", "multiplicities", "report_only"}
KIND_RE = re.compile(r"^    &KIND (\S+)\n.*?^    &END KIND\n", re.M | re.S)
BODY = "for d in {dirs}; do cp2k_in $d; done"


def load_config(path):
    cfg = json.loads(Path(path).read_text())
    if not TOP_KEYS <= set(cfg) <= TOP_KEYS | OPTIONAL_KEYS:
        raise PrepError("{}: keys must be {} (optional {})".format(
            path, sorted(TOP_KEYS), sorted(OPTIONAL_KEYS)))
    for r in cfg.get("scf_line_replacements", []):
        if len(r) != 2 or not all(isinstance(x, str) and x.strip() for x in r):
            raise PrepError("{}: scf_line_replacements: pairs of lines".format(path))
    if not cfg["boxes_A"] or any(b <= 0 for b in cfg["boxes_A"]):
        raise PrepError("{}: bad boxes_A".format(path))
    for name, a in cfg["atoms"].items():
        if set(a) != ATOM_KEYS or not a["multiplicities"]:
            raise PrepError("{}: atom {}: keys must be {}".format(path, name, sorted(ATOM_KEYS)))
    return cfg


def sub1(text, pattern, repl, where):
    new, n = re.subn(pattern, repl, text, flags=re.M)
    if n != 1:
        raise PrepError("{}: {} matches for {!r} (expected 1)".format(where, n, pattern))
    return new


def atom_input(tpl, kind, mult, box, pos, where, scf=(), restart=False):
    """Template -> the input of one atom (see the module docstring); scf: (old line, new
    text) pairs, each old line must occur exactly once (SCF method of the atoms); restart:
    start from seed.wfn instead of the atomic guess."""
    if not re.search(r"^    CHARGE 0$", tpl, re.M):
        raise PrepError("{}: template has no 'CHARGE 0'".format(where))
    if restart:
        t = sub1(tpl, r"^    WFN_RESTART_FILE_NAME .*$", "    WFN_RESTART_FILE_NAME seed.wfn", where)
        if not re.search(r"^      SCF_GUESS RESTART$", t, re.M):
            raise PrepError("{}: template has no 'SCF_GUESS RESTART'".format(where))
    else:
        t = sub1(tpl, r"^    WFN_RESTART_FILE_NAME .*\n", "", where)
        t = sub1(t, r"^      SCF_GUESS RESTART$", "      SCF_GUESS ATOMIC", where)
    t = sub1(t, r"^    MULTIPLICITY \d+$", "    MULTIPLICITY {}".format(mult), where)
    t = sub1(t, r"^      &MULLIKEN ON$", "      &MULLIKEN ON\n        PRINT_GOP T", where)
    t = sub1(t, r"^      ABC .*$", "      ABC {0} {0} {0}".format(box), where)
    t = sub1(t, r"^      @INCLUDE COORD\.inc$",
             "      {} {:.10f} {:.10f} {:.10f}".format(kind, *pos), where)
    kinds = {m.group(1): m.group(0) for m in KIND_RE.finditer(t)}
    if kind not in kinds:
        raise PrepError("{}: template has no &KIND {}".format(where, kind))
    t = KIND_RE.sub(lambda m: m.group(0) if m.group(1) == kind else "", t)
    t = sub1(t, r"^    STEPS \d+$", "    STEPS 1", where)
    t = sub1(t, r"^      LAST_SNAPSHOT \d+$", "      LAST_SNAPSHOT 1", where)
    t = sub1(t, r"^      TRAJ_FILE_NAME \S+$", "      TRAJ_FILE_NAME pool.xyz", where)
    for old, new in scf:
        t = sub1(t, "^" + re.escape(old) + "$", new.replace("\\", "\\\\"), where)
    return t


def changed_lines(tpl, new):
    """-> (removed, added): non-blank lines that differ, KIND blocks of other kinds aside."""
    a = [l for l in tpl.splitlines() if l.strip()]
    b = [l for l in new.splitlines() if l.strip()]
    rem, add = [], []
    for op in difflib.ndiff(a, b):
        if op.startswith("- "):
            rem.append(op[2:])
        elif op.startswith("+ "):
            add.append(op[2:])
    return rem, add


def check_changes(tpl, new, kind, where, scf=()):
    """Only the planned lines may differ (plus the SCF replacements, if any)."""
    other = "".join(m.group(0) for m in KIND_RE.finditer(tpl) if m.group(1) != kind)
    other_lines = [l for l in other.splitlines() if l.strip()]
    rem, add = changed_lines(tpl, new)
    planned_rem = re.compile(r"^\s+(WFN_RESTART_FILE_NAME|SCF_GUESS RESTART|MULTIPLICITY|ABC|"
                             r"@INCLUDE COORD\.inc|STEPS|LAST_SNAPSHOT|TRAJ_FILE_NAME)\b")
    planned_add = re.compile(r"^\s+(SCF_GUESS ATOMIC|WFN_RESTART_FILE_NAME seed\.wfn$|MULTIPLICITY|PRINT_GOP T|ABC|STEPS|"
                             r"LAST_SNAPSHOT|TRAJ_FILE_NAME|{} )\b".format(re.escape(kind)))
    rem_left = list(rem)
    for l in other_lines:
        if l in rem_left:
            rem_left.remove(l)
    scf_old = {o for o, _ in scf}
    scf_new = {l for _, n in scf for l in n.splitlines()}
    bad = [l for l in rem_left if not planned_rem.match(l) and l not in scf_old] + \
          [l for l in add if not planned_add.match(l) and l not in scf_new]
    if bad:
        raise PrepError("{}: unplanned changes: {}".format(where, bad))
    return rem_left, add


def pool(element, pos):
    return "1\n isolated {}\n{} {:.10f} {:.10f} {:.10f}\n".format(element, element, *pos)


def points(cfg):
    """-> list of point dicts in run order."""
    out = []
    for box in cfg["boxes_A"]:
        for name, a in cfg["atoms"].items():
            for m in a["multiplicities"]:
                out.append({"dir": "{}-m{}-L{:g}".format(name, m, box), "atom": name,
                            "element": a["element"], "kind": a["kind"], "multiplicity": m,
                            "box_A": box, "report_only": a["report_only"], "shift_x_A": 0.0})
    return out


def restart_sources(src_run, pts):
    """For each point, the point of src_run with the same atom and multiplicity -> its wfn."""
    info = json.loads((src_run / "run_info.json").read_text())
    proj = "rqz"
    out = {}
    for p in pts:
        m = [s for s in info["points"] if s["atom"] == p["atom"] and
             s["multiplicity"] == p["multiplicity"] and not s["shift_x_A"]]
        if len(m) != 1:
            raise PrepError("{}: {} points for {} m{} (expected 1)".format(
                src_run, len(m), p["atom"], p["multiplicity"]))
        d = src_run / m[0]["dir"]
        if "PROGRAM ENDED" not in ((d / "relabel.out").read_text() if (d / "relabel.out").is_file() else ""):
            raise PrepError("{}: relabel.out did not end".format(d))
        w = d / "{}-RESTART.wfn".format(proj)
        if not w.is_file() or w.stat().st_size == 0:
            raise PrepError("{}: missing or empty".format(w))
        out[p["dir"]] = w
    return out


def prepare(repo, cfg_path, name, na_shift_from=None, machine=None, mcfg=None, now=None,
            restart_from=None, grid_from=None):
    repo = Path(repo).resolve()
    cfg_path = Path(cfg_path)
    cfg_path = (cfg_path if cfg_path.is_absolute() else repo / cfg_path).resolve()
    if machine is None:
        machine = mc.detect(repo)
        mcfg = mc.load(machine, repo)
    if pm.git(repo, "status", "--porcelain").strip():
        raise PrepError("work tree not clean: commit first (runs record their commit)")
    commit = pm.git(repo, "rev-parse", "HEAD").strip()
    cfg = load_config(cfg_path)
    sl = cfg["slurm"]
    module = mcfg.get("modules", {}).get("cp2k", mc.UNKNOWN)
    if module == mc.UNKNOWN:
        raise PrepError("modules.cp2k unknown in the {} YAML".format(machine))
    if sl["partition"] not in mcfg["partitions"]:
        raise PrepError("partition {!r} not in the {} YAML".format(sl["partition"], machine))
    tpl_path = Path(cfg["template"])
    if pm.sha256(tpl_path) != cfg["template_sha256"]:
        raise PrepError("{}: sha256 differs from the config".format(tpl_path))
    tpl = tpl_path.read_text()
    out = repo / "runs" / name
    if out.exists():
        raise PrepError("{}: exists (runs are never overwritten)".format(out))

    if na_shift_from:
        src = Path(na_shift_from)
        src = src if src.is_absolute() else repo / src
        sinfo = json.loads((src.parent / "run_info.json").read_text())
        p0 = [p for p in sinfo["points"] if p["dir"] == src.name]
        if not p0 or p0[0]["element"] != "Na":
            raise PrepError("{}: not a Na point of its run_info.json".format(src))
        p0 = dict(p0[0])
        gsrc = Path(grid_from) if grid_from else src / "relabel.out"
        grid_n = nt.parse_out(gsrc.read_text())["grid_n"]
        if not grid_n:
            raise PrepError("{}: no grid points (PW_GRID) in it".format(gsrc))
        p0["shift_x_A"] = p0["box_A"] / grid_n / 2.0
        p0["grid_points"] = grid_n
        p0["grid_from"] = str(gsrc)
        p0["shift_of"] = str(src)
        p0["dir"] = p0["dir"] + "-xshift"
        pts = [p0]
    else:
        pts = points(cfg)
    wfns = {}
    if restart_from:
        src = Path(restart_from)
        wfns = restart_sources(src if src.is_absolute() else repo / src, pts)

    files = {}
    out.mkdir(parents=True)
    if na_shift_from and grid_from:
        (out / "grid_probe.out").write_bytes(Path(grid_from).read_bytes())
    for f in DATA_FILES:
        s = (tpl_path.parent / f).resolve()
        (out / f).write_bytes(s.read_bytes())
        files[f] = {"source": str(s), "sha256": pm.sha256(out / f)}
    for p in pts:
        c = p["box_A"] / 2.0
        pos = (c + p["shift_x_A"], c, c)
        where = "{} ({})".format(p["dir"], tpl_path)
        scf = [tuple(r) for r in cfg.get("scf_line_replacements", [])]
        text = atom_input(tpl, p["kind"], p["multiplicity"], p["box_A"], pos, where, scf,
                          restart=p["dir"] in wfns)
        rem, add = check_changes(tpl, text, p["kind"], where, scf)
        p["changed"] = {"removed": rem, "added": add}
        d = out / p["dir"]
        d.mkdir()
        if p["dir"] in wfns:
            (d / "seed.wfn").write_bytes(wfns[p["dir"]].read_bytes())
            p["restart_from"] = {"wfn": str(wfns[p["dir"]]), "sha256": pm.sha256(d / "seed.wfn")}
        (d / "relabel.inp").write_text(text)
        (d / "pool.xyz").write_text(pool(p["element"], pos))
        for f in DATA_FILES:
            (d / f).symlink_to("../" + f)
    job = pq.JOB.format(commit=commit, ntasks=sl["ntasks"], cpt=sl["cpus_per_task"],
                        layout_source=sl["layout_source"], partition=sl["partition"],
                        nodelist=sl["nodelist"], time=cfg["time"], module=module,
                        jobname="e0s-" + name[-8:],
                        body=BODY.format(dirs=" ".join(p["dir"] for p in pts)))
    job = job.replace("prep_na_q1_check.py", "prep_isolated_e0s.py")
    (out / "job.sh").write_text(job)
    info = {"created": (now or datetime.datetime.now()).isoformat(timespec="seconds"),
            "host": socket.gethostname(), "machine": machine, "commit": commit,
            "config": str(cfg_path), "config_sha256": pm.sha256(cfg_path),
            "template": str(tpl_path), "template_sha256": cfg["template_sha256"],
            "data_files": files, "module": module, "slurm": sl, "time": cfg["time"],
            "scf_line_replacements": cfg.get("scf_line_replacements", []),
            "forces_file": "rqz-frc-1.xyz", "points": pts}
    (out / "run_info.json").write_text(json.dumps(info, indent=1) + "\n")
    return out, info


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--repo", default=str(mc.DEFAULT_REPO), help=argparse.SUPPRESS)
    ap.add_argument("config")
    ap.add_argument("--name", required=True)
    ap.add_argument("--na-shift-from")
    ap.add_argument("--restart-from")
    ap.add_argument("--grid-from")
    a = ap.parse_args(argv)
    try:
        out, info = prepare(a.repo, a.config, a.name, a.na_shift_from, restart_from=a.restart_from,
                            grid_from=a.grid_from)
    except (PrepError, OSError, KeyError, ValueError) as e:
        print("error: {}".format(e), file=sys.stderr)
        return 1
    print("wrote {}: {} points".format(out, len(info["points"])))
    print("submit (ask first): cd {} && sbatch job.sh".format(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
