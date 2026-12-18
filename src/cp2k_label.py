#!/usr/bin/env python3
"""CP2K qz label inputs for a frame set (docs/label-protocol.md, ADR-0021).

    python3 src/cp2k_label.py build CONFIG OUTDIR

Clean tree. CONFIG (configs/dc1/*.json; paths relative to the repo; unknown keys refused):
  set_dir         a dc1_frames set: frames.xyz, manifest.tsv, SHA256SUMS (checked);
  legacy_dir      the registered legacy inputs (results/legacy-label-protocol-qz);
  label_template  legacy REFTRAJ label input (SCF_GUESS RESTART), relative to legacy_dir;
  prep_template   legacy ENERGY_FORCE prep input (SCF_GUESS ATOMIC), relative to legacy_dir;
  kinds           legacy COORD.inc, relative to legacy_dir: its kind labels (Fe3, Fe2, ...)
                  are given to the frame atoms by index;
  copy            files copied next to every input, relative to legacy_dir (basis, potential);
  d3_parameters   {path, sha256}: the D3 parameter file (too large to register); read in
                  place, its absolute path goes into the inputs;
  chute_wfn       {path, sha256}: the legacy interface wavefunction, the guess of "chute"
                  blocks; read in place, its absolute path goes into the label input;
  gate            {f3min, f2max}: the acceptance gate for the reading (filtra_relabel.py,
                  PORTAO_F3MIN / PORTAO_F2MAX), recorded in run_info.json;
  blocks          [{name, indices, guess}]: indices are manifest indices; the frames of a
                  block have the same elements and cell. guess "chute": the label restarts
                  from chute_wfn, as the legacy interface labels. guess "prep": an ATOMIC prep
                  (prep_template) on the block's first frame, then the label restarts from
                  the prep's wavefunction;
  job             {name, partition, node, ntasks, time[, share_node]}: share_node true leaves
                  out --mem=0, so several jobs share the node (the owner's n12 label jobs:
                  4 x 112 ranks); absent or false: --mem=0, the whole node's memory;
  outer_max_scf   optional {label, prep} (either or both), positive ints: the MAX_SCF of
                  the template's &OUTER_SCF section, in place of the template's value
                  (ADR-0026); the inner MAX_SCF is not touched. Absent: the template's.
Per block, OUTDIR/<name>/:
  - relabel.inp: the label template with the cell, the guess file, the D3 file, STEPS,
    LAST_SNAPSHOT and outer_max_scf.label set; every other line verbatim;
  - prep.inp (guess "prep"): the prep template with the cell, the D3 file and
    outer_max_scf.prep set;
  - COORD.inc: the legacy kinds by index for its atoms, then the element; positions of the
    block's first frame, verbatim;
  - pool_lote.xyz: the block's frames, plain xyz, positions verbatim; indices.txt;
  - the copied files.
Checks: the elements of a frame start with those of the legacy kinds; every kind has a
&KIND in the templates; MULTIPLICITY = 5 x n(Fe3) + 1 (high-spin Fe(III), low-spin Fe(II),
as the legacy interface: 41 = 5 x 8 + 1); orthorhombic cell, pbc "T T T".
OUTDIR/job.sbatch runs the blocks in order on one node, one MPI rank per CPU and one thread,
as the legacy eventos/sp_batch.sh; a prep block's label runs only if its prep ended.
OUTDIR/run_info.json: commit, inputs with sha256, blocks, gate, job, CP2K module.
Standard library only; runs on Python >= 3.6.
"""
import argparse
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.join(REPO, "scripts"))
import dc1_frames as dc  # noqa: E402  (check_sums, frame_blocks, MANIFEST_HEAD)
import na_pair_scan as nps  # noqa: E402  (sha256, git_commit)
import machine_config as mc  # noqa: E402

CONFIG_KEYS = {"description", "set_dir", "legacy_dir", "label_template", "prep_template",
               "kinds", "copy", "d3_parameters", "chute_wfn", "gate", "blocks", "job"}
CONFIG_OPTIONAL = {"outer_max_scf"}
BLOCK_KEYS = {"name", "indices", "guess"}
JOB_KEYS = {"name", "partition", "node", "ntasks", "time"}
JOB_OPTIONAL = {"share_node"}
FILE_KEYS = {"path", "sha256"}
NAME_RE = re.compile(r"^[A-Za-z0-9._-]+$")
NODE_RE = re.compile(r"^[a-z0-9\[\],-]+$")
TIME_RE = re.compile(r"^(\d+-)?\d+(:\d\d){0,2}$")
PROPS = "species:S:1:pos:R:3"


class LabelError(Exception):
    pass


def load_config(path, root=REPO):
    with open(path) as f:
        cfg = json.load(f)
    if not isinstance(cfg, dict):
        raise LabelError("{}: not a JSON object".format(path))
    unknown = sorted(set(cfg) - CONFIG_KEYS - CONFIG_OPTIONAL)
    missing = sorted(CONFIG_KEYS - {"description"} - set(cfg))
    if unknown or missing:
        raise LabelError("{}: unknown keys {}, missing keys {}".format(path, unknown, missing))
    for k in ("d3_parameters", "chute_wfn"):
        if not isinstance(cfg[k], dict) or set(cfg[k]) != FILE_KEYS:
            raise LabelError("{}: {} has exactly the keys {}".format(path, k, sorted(FILE_KEYS)))
        cfg[k]["path"] = os.path.join(root, cfg[k]["path"])
    o = cfg.get("outer_max_scf")
    if "outer_max_scf" in cfg and (
            not isinstance(o, dict) or not o or not set(o) <= {"label", "prep"} or not all(
                isinstance(v, int) and not isinstance(v, bool) and v > 0 for v in o.values())):
        raise LabelError("{}: outer_max_scf is {{label, prep}} (either or both), positive ints"
                         .format(path))
    g = cfg["gate"]
    if not isinstance(g, dict) or set(g) != {"f3min", "f2max"} or not all(
            isinstance(v, (int, float)) and not isinstance(v, bool) for v in g.values()):
        raise LabelError("{}: gate is {{f3min, f2max}}, numbers".format(path))
    j = cfg["job"]
    if (not isinstance(j, dict) or set(j) - JOB_OPTIONAL != JOB_KEYS
            or not isinstance(j.get("share_node", False), bool)):
        raise LabelError("{}: job has the keys {} and may have {} (true/false)".format(
            path, sorted(JOB_KEYS), sorted(JOB_OPTIONAL)))
    if not (NAME_RE.match(str(j["name"])) and NODE_RE.match(str(j["node"]))
            and TIME_RE.match(str(j["time"])) and isinstance(j["ntasks"], int)
            and not isinstance(j["ntasks"], bool) and j["ntasks"] > 0):
        raise LabelError("{}: job: bad name, node, time or ntasks".format(path))
    if not isinstance(cfg["blocks"], list) or not cfg["blocks"]:
        raise LabelError("{}: blocks must be a non-empty list".format(path))
    names, seen = set(), set()
    for b in cfg["blocks"]:
        if not isinstance(b, dict) or set(b) != BLOCK_KEYS:
            raise LabelError("{}: each block has exactly the keys {}".format(
                path, sorted(BLOCK_KEYS)))
        if not NAME_RE.match(str(b["name"])) or b["name"] in names:
            raise LabelError("{}: block name {!r}: letters, digits, '.', '_', '-'; unique".format(
                path, b["name"]))
        names.add(b["name"])
        if b["guess"] not in ("chute", "prep"):
            raise LabelError("{}: block {}: guess is 'chute' or 'prep'".format(path, b["name"]))
        idx = b["indices"]
        if (not isinstance(idx, list) or not idx
                or not all(isinstance(i, int) and not isinstance(i, bool) for i in idx)
                or len(set(idx)) != len(idx) or seen & set(idx)):
            raise LabelError("{}: block {}: indices: a non-empty list of ints, each used once"
                             .format(path, b["name"]))
        seen |= set(idx)
    cfg["set_dir"] = os.path.join(root, cfg["set_dir"])
    cfg["legacy_dir"] = os.path.join(root, cfg["legacy_dir"])
    return cfg


def checked(entry, what):
    path = os.path.abspath(entry["path"])
    if not os.path.isfile(path):
        raise LabelError("{} {}: not a file".format(what, path))
    if nps.sha256(path) != entry["sha256"]:
        raise LabelError("{} {}: sha256 differs from the config".format(what, path))
    return path


def sub_once(text, pattern, repl, where):
    rx = re.compile(pattern, re.M)
    n = len(rx.findall(text))
    if n != 1:
        raise LabelError("{}: {} lines match {!r}, need 1".format(where, n, pattern))
    return rx.sub(lambda m: m.group(1) + repl, text)


def one(text, pattern, where):
    hits = re.findall(pattern, text, re.M)
    if len(hits) != 1:
        raise LabelError("{}: {} lines match {!r}, need 1".format(where, len(hits), pattern))
    return hits[0]


def set_outer_max_scf(text, n, where):
    """The template with the MAX_SCF of its one &OUTER_SCF section set to n."""
    sec = re.findall(r"^[ \t]*&OUTER_SCF\b.*?^[ \t]*&END[ \t]+OUTER_SCF[ \t]*$", text,
                     re.M | re.S)
    if len(sec) != 1:
        raise LabelError("{}: {} &OUTER_SCF sections, need 1".format(where, len(sec)))
    new = sub_once(sec[0], r"^([ \t]*)MAX_SCF[ \t]+\d+[ \t]*$", "MAX_SCF {}".format(n),
                   where + " &OUTER_SCF")
    return text.replace(sec[0], new, 1)


def template_facts(text, where, guess_line):
    if not re.search(r"^[ \t]*@INCLUDE[ \t]+COORD\.inc[ \t]*$", text, re.M):
        raise LabelError("{}: no '@INCLUDE COORD.inc'".format(where))
    if not re.search(r"^[ \t]*SCF_GUESS[ \t]+{}[ \t]*$".format(guess_line), text, re.M):
        raise LabelError("{}: no 'SCF_GUESS {}'".format(where, guess_line))
    mult = int(one(text, r"^[ \t]*MULTIPLICITY[ \t]+(\d+)[ \t]*$", where))
    project = one(text, r"^[ \t]*PROJECT[ \t]+(\S+)[ \t]*$", where)
    kinds = set(re.findall(r"^[ \t]*&KIND[ \t]+(\S+)[ \t]*$", text, re.M))
    return mult, project, kinds


def read_kinds(path):
    with open(path) as f:
        return [line.split()[0] for line in f if len(line.split()) >= 4]


def element(kind):
    return re.sub(r"\d+$", "", kind)


def parse_frame(lines, where):
    head = lines[1]
    lat = re.search(r'Lattice="([^"]*)"', head)
    props = re.search(r"Properties=(\S+)", head)
    pbc = re.search(r'pbc="([^"]*)"', head)
    if not (lat and props and pbc) or props.group(1) != PROPS or pbc.group(1).split() != [
            "T", "T", "T"]:
        raise LabelError("{}: need Lattice, Properties={} and pbc=\"T T T\"".format(where, PROPS))
    v = [float(x) for x in lat.group(1).split()]
    if len(v) != 9 or any(v[k] != 0.0 for k in (1, 2, 3, 5, 6, 7)):
        raise LabelError("{}: cell is not orthorhombic".format(where))
    atoms = [line.split() for line in lines[2:]]
    if any(len(t) != 4 for t in atoms):
        raise LabelError("{}: atom lines need 4 columns".format(where))
    return (v[0], v[4], v[8]), atoms


def block_kinds(species, legacy, kinds_ok, where):
    if len(species) < len(legacy) or [element(k) for k in legacy] != species[:len(legacy)]:
        raise LabelError("{}: elements do not start with those of the legacy kinds".format(where))
    kinds = legacy + species[len(legacy):]
    missing = sorted(set(kinds) - kinds_ok)
    if missing:
        raise LabelError("{}: kinds {} have no &KIND in the templates".format(where, missing))
    return kinds


def job_script(cfg, outdir, module, commit):
    j = cfg["job"]
    out = ["#!/bin/bash",
           "#SBATCH -J {}".format(j["name"]),
           "#SBATCH -p {}".format(j["partition"]),
           "#SBATCH -w {}".format(j["node"]),
           "#SBATCH -N 1",
           "#SBATCH -n {}".format(j["ntasks"]),
           "#SBATCH --cpus-per-task=1",
           ] + ([] if j.get("share_node") else ["#SBATCH --mem=0"]) + [
           "#SBATCH --time={}".format(j["time"]),
           "#SBATCH --output=slurm-%j.out",
           "# Written by src/cp2k_label.py at commit {}: one MPI rank per CPU, one thread,"
           .format(commit),
           "# as the legacy eventos/sp_batch.sh (docs/label-protocol.md).",
           "module purge",
           "module load {}".format(module),
           "export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 STACKSIZE=1G LIBXSMM_DEFAULT_QUANTIZATION=1",
           "N=$SLURM_NTASKS",
           "RUN={}".format(os.path.abspath(outdir)),
           "run_cp2k() {  # input output",
           "  echo \"[$(date '+%F %T')] $PWD $1 start\"",
           "  mpirun -np $N --bind-to none --mca opal_set_max_sys_limits 1 --mca btl ^openib \\",
           "    -x OMP_NUM_THREADS cp2k.psmp -i $1 -o $2 > mpi_${1%.inp}.log 2>&1",
           "  rc=$?",
           "  echo \"[$(date '+%F %T')] $PWD $1 end rc=$rc\"",
           "  return $rc",
           "}",
           "ended() { grep -q 'PROGRAM ENDED' $1; }"]
    for b in cfg["blocks"]:
        if b["guess"] == "chute":
            out.append("cd $RUN/{} && run_cp2k relabel.inp relabel.out".format(b["name"]))
        else:
            out.append("cd $RUN/{} && run_cp2k prep.inp prep.out && ended prep.out && "
                       "run_cp2k relabel.inp relabel.out".format(b["name"]))
    out.append("echo \"[$(date '+%F %T')] done\"")
    return "\n".join(out) + "\n"


def build(cfg, outdir, module, partitions, commit=None):
    commit = commit or nps.git_commit(REPO)
    if os.path.exists(outdir):
        raise LabelError("{}: exists".format(outdir))
    if cfg["job"]["partition"] not in partitions:
        raise LabelError("job partition {!r} is not in this machine's partitions {}".format(
            cfg["job"]["partition"], partitions))
    if not module or module == "unknown":
        raise LabelError("no CP2K module in this machine's config")
    leg = cfg["legacy_dir"]
    sums = dc.check_sums(cfg["set_dir"])
    with open(os.path.join(cfg["set_dir"], "manifest.tsv")) as f:
        man = [line.rstrip("\n").split("\t") for line in f]
    if man[0] != dc.MANIFEST_HEAD:
        raise LabelError("{}/manifest.tsv: not a dc1 manifest".format(cfg["set_dir"]))
    blocks = dc.frame_blocks(os.path.join(cfg["set_dir"], "frames.xyz"))
    if len(blocks) != len(man) - 1:
        raise LabelError("{}: frames.xyz and manifest.tsv differ in length".format(cfg["set_dir"]))
    by_index = {int(r[0]): (r, blk) for r, blk in zip(man[1:], blocks)}

    src = {k: os.path.join(leg, cfg[k]) for k in ("label_template", "prep_template", "kinds")}
    with open(src["label_template"]) as f:
        label_t = f.read()
    with open(src["prep_template"]) as f:
        prep_t = f.read()
    l_mult, _, l_kinds = template_facts(label_t, src["label_template"], "RESTART")
    p_mult, p_project, p_kinds = template_facts(prep_t, src["prep_template"], "ATOMIC")
    if re.search(r"^[ \t]*WFN_RESTART_FILE_NAME", prep_t, re.M):
        raise LabelError("{}: an ATOMIC prep must not name a restart file".format(
            src["prep_template"]))
    outer = cfg.get("outer_max_scf", {})
    if "label" in outer:
        label_t = set_outer_max_scf(label_t, outer["label"], src["label_template"])
    if "prep" in outer:
        prep_t = set_outer_max_scf(prep_t, outer["prep"], src["prep_template"])
    legacy = read_kinds(src["kinds"])
    d3 = checked(cfg["d3_parameters"], "d3_parameters")
    chute = checked(cfg["chute_wfn"], "chute_wfn")
    copies = [os.path.join(leg, c) for c in cfg["copy"]]

    plan = []
    for b in cfg["blocks"]:
        frames = []
        for i in b["indices"]:
            if i not in by_index:
                raise LabelError("block {}: index {} is not in the manifest".format(b["name"], i))
            row, blk = by_index[i]
            cell, atoms = parse_frame(blk, "frame {}".format(i))
            if int(row[-1]) != len(atoms):
                raise LabelError("frame {}: n_atoms differs from the manifest".format(i))
            frames.append((i, cell, atoms))
        cell0, atoms0 = frames[0][1], frames[0][2]
        species = [t[0] for t in atoms0]
        for i, cell, atoms in frames[1:]:
            if cell != cell0 or [t[0] for t in atoms] != species:
                raise LabelError("block {}: frame {} differs from the first in cell or elements"
                                 .format(b["name"], i))
        guess_ok = l_kinds & p_kinds if b["guess"] == "prep" else l_kinds
        kinds = block_kinds(species, legacy, guess_ok, "block {}".format(b["name"]))
        n_fe3 = kinds.count("Fe3")
        for mult, where in [(l_mult, "label")] + ([(p_mult, "prep")] if b["guess"] == "prep"
                                                    else []):
            if mult != 5 * n_fe3 + 1:
                raise LabelError("block {}: {} MULTIPLICITY {} != 5 x {} Fe3 + 1".format(
                    b["name"], where, mult, n_fe3))
        plan.append((b, frames, kinds, n_fe3))

    abc = r"ABC {:.6f} {:.6f} {:.6f}"
    os.makedirs(outdir)
    info_blocks = []
    for b, frames, kinds, n_fe3 in plan:
        d = os.path.join(outdir, b["name"])
        os.makedirs(d)
        cell, atoms0 = frames[0][1], frames[0][2]
        where = "block {} label".format(b["name"])
        wfn = chute if b["guess"] == "chute" else "{}-RESTART.wfn".format(p_project)
        t = sub_once(label_t, r"^([ \t]*)ABC[ \t]+.*$", abc.format(*cell), where)
        t = sub_once(t, r"^([ \t]*)WFN_RESTART_FILE_NAME[ \t]+\S+[ \t]*$",
                     "WFN_RESTART_FILE_NAME " + wfn, where)
        t = sub_once(t, r"^([ \t]*)PARAMETER_FILE_NAME[ \t]+\S+[ \t]*$", "PARAMETER_FILE_NAME " + d3,
                     where)
        t = sub_once(t, r"^([ \t]*)STEPS[ \t]+\d+[ \t]*$", "STEPS {}".format(len(frames)), where)
        t = sub_once(t, r"^([ \t]*)LAST_SNAPSHOT[ \t]+\d+[ \t]*$",
                     "LAST_SNAPSHOT {}".format(len(frames)), where)
        one(t, r"^[ \t]*(FIRST_SNAPSHOT[ \t]+1)[ \t]*$", where)
        written = {"relabel.inp": t}
        if b["guess"] == "prep":
            where = "block {} prep".format(b["name"])
            p = sub_once(prep_t, r"^([ \t]*)ABC[ \t]+.*$", abc.format(*cell), where)
            p = sub_once(p, r"^([ \t]*)PARAMETER_FILE_NAME[ \t]+\S+[ \t]*$", "PARAMETER_FILE_NAME " + d3,
                         where)
            written["prep.inp"] = p
        written["COORD.inc"] = "".join("  {:<4s} {} {} {}\n".format(k, *a[1:])
                                       for k, a in zip(kinds, atoms0))
        pool = []
        for n, (_, _, atoms) in enumerate(frames, 1):
            pool += [str(len(atoms)), " i = {}".format(n)] + [" ".join(a) for a in atoms]
        written["pool_lote.xyz"] = "\n".join(pool) + "\n"
        written["indices.txt"] = "".join("{}\n".format(i) for i, _, _ in frames)
        for name, text in written.items():
            with open(os.path.join(d, name), "w") as f:
                f.write(text)
        for c in copies:
            shutil.copyfile(c, os.path.join(d, os.path.basename(c)))
        files = sorted(written) + sorted(os.path.basename(c) for c in copies)
        info_blocks.append({
            "name": b["name"], "guess": b["guess"], "indices": [i for i, _, _ in frames],
            "n_atoms": len(atoms0), "cell": list(cell), "n_fe3": n_fe3,
            "n_fe2": kinds.count("Fe2"), "multiplicity": 5 * n_fe3 + 1,
            "wfn_restart": wfn,
            "sha256": {n: nps.sha256(os.path.join(d, n)) for n in files}})
    with open(os.path.join(outdir, "job.sbatch"), "w") as f:
        f.write(job_script(cfg, outdir, module, commit))
    info = {"commit": commit, "set_dir": os.path.abspath(cfg["set_dir"]), "set_sha256": sums,
            "legacy": {k: {"path": os.path.abspath(v), "sha256": nps.sha256(v)}
                       for k, v in sorted(src.items())},
            "copied": {os.path.basename(c): nps.sha256(c) for c in copies},
            "d3_parameters": {"path": d3, "sha256": cfg["d3_parameters"]["sha256"]},
            "chute_wfn": {"path": chute, "sha256": cfg["chute_wfn"]["sha256"]},
            "gate": cfg["gate"], "outer_max_scf": outer, "job": cfg["job"], "module": module,
            "blocks": info_blocks,
            "job_sbatch_sha256": nps.sha256(os.path.join(outdir, "job.sbatch"))}
    with open(os.path.join(outdir, "run_info.json"), "w") as f:
        json.dump(info, f, indent=2)
        f.write("\n")
    return info


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd")
    b = sub.add_parser("build")
    b.add_argument("config")
    b.add_argument("outdir")
    a = ap.parse_args(argv)
    if a.cmd != "build":
        ap.print_help()
        return 2
    try:
        m = mc.load(mc.detect(REPO), REPO)
        cfg = load_config(a.config)
        info = build(cfg, a.outdir, m["modules"].get("cp2k"), m["partitions"])
    except (LabelError, dc.FramesError, nps.ScanError, mc.ConfigError, OSError,
            ValueError, KeyError) as e:
        print("ERROR: {}".format(e), file=sys.stderr)
        return 1
    for blk in info["blocks"]:
        print("{}: {} frame(s), {} atoms, cell {}, Fe3 {}, Fe2 {}, MULTIPLICITY {}, guess {} ({})"
              .format(blk["name"], len(blk["indices"]), blk["n_atoms"],
                      " ".join("{:.6f}".format(x) for x in blk["cell"]), blk["n_fe3"],
                      blk["n_fe2"], blk["multiplicity"], blk["guess"], blk["wfn_restart"]))
    print("wrote {}/job.sbatch and run_info.json (commit {})".format(a.outdir, info["commit"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
