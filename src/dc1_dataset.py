#!/usr/bin/env python3
"""dc1 labels -> MACE extxyz (docs/directed-cycle-1.md, §2-3; ADR-0021, ADR-0022).

    python3 src/dc1_dataset.py labels OUTDIR RUN_DIR [RUN_DIR ...] --gate F3MIN F2MAX [--dry-run]

RUN_DIR: a label run dir written by src/cp2k_label.py build (run_info.json with set_dir and
set_sha256; one sub-dir per block with indices.txt, relabel.inp and COORD.inc). The set's
SHA256SUMS must hold and match run_info.json, so the frames are those that were labelled.
Per block, frame k of relabel.out (each 'ENERGY| Total FORCE_EVAL') is manifest index k of
indices.txt. Its status, with the gate of the legacy filtra_relabel.py
(results/legacy-label-protocol-qz/): NAO_CONV if any SCF of the frame did not converge, else
OK if Fe3 min Mulliken spin >= F3MIN and |Fe2| max <= F2MAX, else ESTADO. A block with no
relabel.out (its prep stopped at the outer SCF cap, ADR-0026) gives NO_LABEL; indices past
the frames written (node failure) give NOT_DONE.
OK frames go to OUTDIR/labels.xyz in the format of consolidado (consolida_dataset.py):
positions and forces from rqz-pos-1.xyz / rqz-frc-1.xyz, energy from relabel.out, Ha -> eV
and Ha/bohr -> eV/A with CODATA 2018, cell from the &CELL ABC of relabel.inp, pbc "T T T",
REF_energy / REF_forces, config_type and grupo (the manifest's group), plus dc1_index.
Frames sorted by (set, index); the set is the config_type prefix (dc1_A, dc1_B1, ...).
Checks (refused, nothing written): the pos and frc files hold one frame per energy, in
order, with that energy (within 1e-8 Ha); their species are the set frame's elements; the
positions equal the set frame's (within 1e-5 A) and the cell its Lattice; the OK indices of
a block equal its aceitos.txt (the registered gate run), when it exists; an index is OK at
most once over all run dirs.
OUTDIR (new): labels.xyz, frames.tsv (one row per frame tried), info.json (commit, gate,
inputs with sha256, counts), SHA256SUMS. Clean tree (the commit is recorded); --dry-run
prints the counts and writes nothing.

    python3 src/dc1_dataset.py assemble CONFIG OUTDIR [--dry-run]

CONFIG (configs/dc1/consolidado_dc1.json; paths relative to the repo; unknown keys refused):
base_dir with base_sha256 {train.xyz, valid.xyz}; labels_dir with labels_sha256
{labels.xyz} (a `labels` output); set_a_manifest; valid_draw {set, n_groups, prefix};
split {set tag: train | valid | draw}, one "draw" set, the valid_draw set. Every input's
sha256 must match. The draw ranks every group of set_a_manifest by sha256(prefix + group)
and sends the first n_groups to valid; the labels are not read for it (decision 5).
OUTDIR (new): train.xyz and valid.xyz = the base file verbatim, then its dc1 frames verbatim
in labels.xyz order; draw.tsv (every group: rank, sha256, dest, OK frames); split.tsv (every
dc1 frame: dest); info.json; SHA256SUMS. The base test set is not copied.
Standard library only; runs on Python >= 3.6.
"""
import argparse
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import dc1_frames as dc  # noqa: E402  (check_sums, frame_blocks, MANIFEST_HEAD)
import na_pair_scan as nps  # noqa: E402  (sha256, git_commit)

HA_EV = 27.211386245988               # CODATA 2018, as consolida_dataset.py
HAB_EVA = HA_EV / 0.529177210903
E_TOL_HA = 1e-8
POS_TOL_A = 1e-5
STATUSES = ("OK", "ESTADO", "NAO_CONV", "NO_LABEL", "NOT_DONE")
TSV_HEAD = ["set", "index", "config_type", "group", "n_atoms", "status", "E_eV", "Fe3min",
            "Fe2max", "run", "block", "frame"]


class DatasetError(Exception):
    pass


def set_tag(config_type):
    m = re.match(r"^(dc1_[A-Za-z0-9]+)_", config_type)
    if not m:
        raise DatasetError("config_type {!r}: no dc1 set prefix".format(config_type))
    return m.group(1)


def read_cell(inp):
    with open(inp) as f:
        text = f.read()
    m = re.findall(r"^[ \t]*ABC[ \t]+(\S+)[ \t]+(\S+)[ \t]+(\S+)[ \t]*$", text, re.M)
    if len(m) != 1:
        raise DatasetError("{}: need exactly one ABC line".format(inp))
    if not re.search(r"^[ \t]*@INCLUDE[ \t]+COORD\.inc[ \t]*$", text, re.M):
        raise DatasetError("{}: coordinates are not @INCLUDE COORD.inc".format(inp))
    return tuple(float(x) for x in m[0])


def read_kinds(path):
    with open(path) as f:
        return [line.split()[0] for line in f if len(line.split()) >= 4]


def out_frames(path, kinds, f3min, f2max):
    """relabel.out -> [{E_ha, status, f3, f2}], the logic of filtra_relabel.py."""
    frames, ev, mul, in_mul = [], [], {}, False
    with open(path, errors="replace") as f:
        for line in f:
            if "Mulliken Population Analysis" in line:
                mul, in_mul = {}, True
                continue
            if in_mul:
                t = line.split()
                if line.lstrip().startswith("# Total charge"):
                    in_mul = False
                elif len(t) == 7 and t[0].isdigit():
                    mul[int(t[0])] = float(t[6])
                continue
            if "SCF run converged" in line or "outer SCF loop converged" in line:
                ev.append("ok")
            elif "NOT converged" in line or "FAILED to converge" in line:
                ev.append("falha")
            elif "ENERGY| Total FORCE_EVAL" in line:
                conv = "falha" not in ev and "ok" in ev
                f3 = [s for i, s in mul.items() if kinds[i - 1] == "Fe3"]
                f2 = [abs(s) for i, s in mul.items() if kinds[i - 1] == "Fe2"]
                f3 = min(f3) if f3 else float("nan")
                f2 = max(f2) if f2 else float("nan")
                if not conv:
                    st = "NAO_CONV"
                elif (f3 != f3 or f3 >= f3min) and (f2 != f2 or f2 <= f2max):
                    st = "OK"
                else:
                    st = "ESTADO"
                frames.append(dict(E_ha=float(line.split()[-1]), status=st, f3=f3, f2=f2))
                ev, mul = [], {}
    return frames


def read_xmol(path):
    """CP2K xyz trajectory -> [(E_ha, species, rows of 3 floats)]."""
    with open(path) as f:
        lines = f.read().splitlines()
    out, k = [], 0
    while k < len(lines) and lines[k].strip():
        n = int(lines[k].split()[0])
        m = re.search(r"E\s*=\s*(-?\d+\.\d+)", lines[k + 1])
        if not m or k + 2 + n > len(lines):
            raise DatasetError("{}: bad frame {}".format(path, len(out)))
        rows = [lines[k + 2 + i].split() for i in range(n)]
        out.append((float(m.group(1)), [r[0] for r in rows],
                    [[float(x) for x in r[1:4]] for r in rows]))
        k += 2 + n
    return out


def load_set(run_dir):
    with open(os.path.join(run_dir, "run_info.json")) as f:
        info = json.load(f)
    set_dir = info["set_dir"]
    sums = dc.check_sums(set_dir)
    if sums != info["set_sha256"]:
        raise DatasetError("{}: set {} changed since the labels were built".format(
            run_dir, set_dir))
    with open(os.path.join(set_dir, "manifest.tsv")) as f:
        man = [line.rstrip("\n").split("\t") for line in f]
    if man[0] != dc.MANIFEST_HEAD:
        raise DatasetError("{}/manifest.tsv: not a dc1 manifest".format(set_dir))
    blocks = dc.frame_blocks(os.path.join(set_dir, "frames.xyz"))
    if len(blocks) != len(man) - 1:
        raise DatasetError("{}: frames.xyz and manifest.tsv differ in length".format(set_dir))
    rows = {}
    for r, blk in zip(man[1:], blocks):
        row = dict(zip(man[0], r))
        lat = [float(x) for x in re.search(r'Lattice="([^"]*)"', blk[1]).group(1).split()]
        atoms = [t.split() for t in blk[2:]]
        rows[int(row["index"])] = dict(row=row, cell=(lat[0], lat[4], lat[8]),
                                       species=[t[0] for t in atoms],
                                       pos=[[float(x) for x in t[1:4]] for t in atoms])
    return set_dir, sums, rows


def run_frames(run_dir, gate):
    """One run dir -> (records, inputs). A record per frame tried; OK records carry the label."""
    set_dir, sums, rows = load_set(run_dir)
    run = os.path.basename(os.path.normpath(run_dir))
    recs, inputs = [], {"set_dir": set_dir, "set_sha256": sums, "blocks": {}}
    names = sorted(d for d in os.listdir(run_dir)
                   if os.path.isfile(os.path.join(run_dir, d, "indices.txt")))
    if not names:
        raise DatasetError("{}: no block with indices.txt".format(run_dir))
    for b in names:
        d = os.path.join(run_dir, b)
        where = "{}/{}".format(run, b)
        with open(os.path.join(d, "indices.txt")) as f:
            idx = [int(x) for x in f.read().split()]
        for i in idx:
            if i not in rows:
                raise DatasetError("{}: index {} is not in {}".format(where, i, set_dir))

        def rec(i, k, status, fr=None):
            row = rows[i]["row"]
            r = dict(set=set_tag(row["config_type"]), index=i, config_type=row["config_type"],
                     group=row["group"], n_atoms=int(row["n_atoms"]), status=status,
                     run=run, block=b, frame=k)
            if fr:
                r.update(E_ha=fr["E_ha"], f3=fr["f3"], f2=fr["f2"])
            return r

        out = os.path.join(d, "relabel.out")
        if not os.path.isfile(out):
            recs += [rec(i, k + 1, "NO_LABEL") for k, i in enumerate(idx)]
            continue
        kinds = read_kinds(os.path.join(d, "COORD.inc"))
        cell = read_cell(os.path.join(d, "relabel.inp"))
        frames = out_frames(out, kinds, *gate)
        if len(frames) > len(idx):
            raise DatasetError("{}: {} energies for {} indices".format(where, len(frames), len(idx)))
        used = {"relabel.out": nps.sha256(out)}
        ok = [k for k, fr in enumerate(frames) if fr["status"] == "OK"]
        if ok:
            pos = read_xmol(os.path.join(d, "rqz-pos-1.xyz"))
            frc = read_xmol(os.path.join(d, "rqz-frc-1.xyz"))
            for name, traj in (("rqz-pos-1.xyz", pos), ("rqz-frc-1.xyz", frc)):
                if len(traj) != len(frames):
                    raise DatasetError("{}/{}: {} frames for {} energies".format(
                        where, name, len(traj), len(frames)))
                for k, fr in enumerate(frames):
                    if abs(traj[k][0] - fr["E_ha"]) > E_TOL_HA:
                        raise DatasetError("{}/{}: frame {} energy differs from relabel.out"
                                           .format(where, name, k + 1))
                used[name] = nps.sha256(os.path.join(d, name))
        acc = os.path.join(d, "aceitos.txt")
        if os.path.isfile(acc):
            with open(acc) as f:
                want = sorted(int(x) for x in f.read().split())
            if sorted(idx[k] for k in ok) != want:
                raise DatasetError("{}: OK indices {} differ from aceitos.txt {}".format(
                    where, sorted(idx[k] for k in ok), want))
            used["aceitos.txt"] = nps.sha256(acc)
        for k, fr in enumerate(frames):
            i = idx[k]
            r = rec(i, k + 1, fr["status"], fr)
            if fr["status"] == "OK":
                ref = rows[i]
                _, sp, x = pos[k]
                _, spf, fo = frc[k]
                if sp != ref["species"] or spf != ref["species"] or len(kinds) != len(sp):
                    raise DatasetError("{}: frame {} species differ from the set".format(where, k + 1))
                if any(abs(a - c) > 1e-6 for a, c in zip(cell, ref["cell"])):
                    raise DatasetError("{}: cell {} differs from the set's {}".format(
                        where, cell, ref["cell"]))
                dmax = max(abs(a - c) for p, q in zip(x, ref["pos"]) for a, c in zip(p, q))
                if dmax > POS_TOL_A:
                    raise DatasetError("{}: frame {} positions differ from the set by {:.2e} A"
                                       .format(where, k + 1, dmax))
                r.update(species=sp, pos=x, forces=[[v * HAB_EVA for v in row] for row in fo],
                         E_ev=fr["E_ha"] * HA_EV, cell=cell)
            recs.append(r)
        recs += [rec(i, k + 1, "NOT_DONE") for k, i in enumerate(idx) if k >= len(frames)]
        inputs["blocks"][b] = used
    return recs, inputs


def extxyz(r):
    a, b, c = r["cell"]
    txt = [str(len(r["species"])),
           'Lattice="{:.6f} 0.0 0.0 0.0 {:.6f} 0.0 0.0 0.0 {:.6f}" '
           "Properties=species:S:1:pos:R:3:REF_forces:R:3 REF_energy={:.8f} config_type={} "
           'grupo={} dc1_index={} pbc="T T T"'.format(a, b, c, r["E_ev"], r["config_type"],
                                                     r["group"], r["index"])]
    txt += ["{:2s} {:14.8f} {:14.8f} {:14.8f} {:14.8f} {:14.8f} {:14.8f}".format(s, *(p + f))
            for s, p, f in zip(r["species"], r["pos"], r["forces"])]
    return "\n".join(txt) + "\n"


def collect(run_dirs, gate):
    recs, inputs = [], {}
    for rd in run_dirs:
        rr, inp = run_frames(rd, gate)
        recs += rr
        inputs[os.path.basename(os.path.normpath(rd))] = inp
    if len(inputs) != len(run_dirs):
        raise DatasetError("run dirs: repeated names")
    seen = {}
    for r in recs:
        if r["status"] == "OK":
            key = (r["set"], r["index"])
            if key in seen:
                raise DatasetError("{} {} is OK in {} and in {}/{}".format(
                    r["set"], r["index"], seen[key], r["run"], r["block"]))
            seen[key] = "{}/{}".format(r["run"], r["block"])
    return recs, inputs


def counts(recs):
    by = {}
    for r in recs:
        c = by.setdefault(r["config_type"], dict((s, 0) for s in STATUSES))
        c[r["status"]] += 1
    return by


def report(recs):
    by = counts(recs)
    lines = ["{:22s} ".format("config_type") + " ".join("{:>8s}".format(s) for s in STATUSES)]
    tot = dict((s, 0) for s in STATUSES)
    for ct in sorted(by):
        lines.append("{:22s} ".format(ct) + " ".join("{:8d}".format(by[ct][s]) for s in STATUSES))
        for s in STATUSES:
            tot[s] += by[ct][s]
    lines.append("{:22s} ".format("TOTAL") + " ".join("{:8d}".format(tot[s]) for s in STATUSES))
    ok = [r for r in recs if r["status"] == "OK"]
    lines.append("OK frames {}, atoms {}".format(len(ok), sum(r["n_atoms"] for r in ok)))
    return "\n".join(lines)


def fmt(v, spec):
    return "NA" if v is None or v != v else format(v, spec)


def labels(outdir, run_dirs, gate, dry_run=False, commit=None):
    if not dry_run:
        commit = commit or nps.git_commit(REPO)
        if os.path.exists(outdir):
            raise DatasetError("{}: exists".format(outdir))
    recs, inputs = collect(run_dirs, gate)
    text = report(recs)
    if dry_run:
        return text
    ok = sorted((r for r in recs if r["status"] == "OK"), key=lambda r: (r["set"], r["index"]))
    os.makedirs(outdir)
    with open(os.path.join(outdir, "labels.xyz"), "w") as f:
        for r in ok:
            f.write(extxyz(r))
    with open(os.path.join(outdir, "frames.tsv"), "w") as f:
        f.write("\t".join(TSV_HEAD) + "\n")
        for r in sorted(recs, key=lambda r: (r["set"], r["index"], r["run"], r["block"])):
            e = r.get("E_ha")
            f.write("\t".join([r["set"], str(r["index"]), r["config_type"], r["group"],
                               str(r["n_atoms"]), r["status"],
                               fmt(e * HA_EV if e is not None else None, ".6f"),
                               fmt(r.get("f3"), ".2f"), fmt(r.get("f2"), ".2f"), r["run"],
                               r["block"], str(r["frame"])]) + "\n")
    info = dict(commit=commit, gate=dict(f3min=gate[0], f2max=gate[1]),
                units=dict(ha_ev=HA_EV, ha_bohr_ev_a=HAB_EVA),
                run_dirs=[os.path.abspath(rd) for rd in run_dirs], inputs=inputs,
                counts=counts(recs), n_ok=len(ok), n_ok_atoms=sum(r["n_atoms"] for r in ok))
    with open(os.path.join(outdir, "info.json"), "w") as f:
        json.dump(info, f, indent=1, sort_keys=True)
        f.write("\n")
    with open(os.path.join(outdir, "SHA256SUMS"), "w") as f:
        for name in ("frames.tsv", "info.json", "labels.xyz"):
            f.write("{}  {}\n".format(nps.sha256(os.path.join(outdir, name)), name))
    return text


ASM_KEYS = {"description", "base_dir", "base_sha256", "labels_dir", "labels_sha256",
            "set_a_manifest", "valid_draw", "split"}
DRAW_KEYS = {"set", "n_groups", "prefix"}
DESTS = ("train", "valid", "draw")
HEX64 = re.compile(r"^[0-9a-f]{64}$")


def load_assemble_config(path, root=REPO):
    with open(path) as f:
        cfg = json.load(f)
    if not isinstance(cfg, dict):
        raise DatasetError("{}: not a JSON object".format(path))
    unknown = sorted(set(cfg) - ASM_KEYS)
    missing = sorted(ASM_KEYS - {"description"} - set(cfg))
    if unknown or missing:
        raise DatasetError("{}: unknown keys {}, missing keys {}".format(path, unknown, missing))
    for k, names in (("base_sha256", ["train.xyz", "valid.xyz"]),
                     ("labels_sha256", ["labels.xyz"])):
        v = cfg[k]
        if not isinstance(v, dict) or sorted(v) != names or not all(
                isinstance(h, str) and HEX64.match(h) for h in v.values()):
            raise DatasetError("{}: {} must map {} to sha256 hex".format(path, k, names))
    d = cfg["valid_draw"]
    if not isinstance(d, dict) or set(d) != DRAW_KEYS:
        raise DatasetError("{}: valid_draw needs keys {}".format(path, sorted(DRAW_KEYS)))
    if not isinstance(d["n_groups"], int) or isinstance(d["n_groups"], bool) or d["n_groups"] < 1:
        raise DatasetError("{}: valid_draw.n_groups must be a positive int".format(path))
    if not isinstance(d["prefix"], str) or not d["prefix"]:
        raise DatasetError("{}: valid_draw.prefix must be a non-empty string".format(path))
    s = cfg["split"]
    if not isinstance(s, dict) or not s or any(v not in DESTS for v in s.values()):
        raise DatasetError("{}: split maps set tags to one of {}".format(path, DESTS))
    if [k for k, v in s.items() if v == "draw"] != [d["set"]]:
        raise DatasetError("{}: split must draw exactly the valid_draw set {!r}".format(
            path, d["set"]))
    for k in ("base_dir", "labels_dir", "set_a_manifest"):
        cfg[k] = os.path.join(root, cfg[k])
    return cfg


def draw_valid(groups, n, prefix):
    """Rank groups by sha256(prefix + group); the first n go to valid."""
    ranked = sorted(set(groups), key=lambda g: (
        hashlib.sha256((prefix + g).encode()).hexdigest(), g))
    if n > len(ranked):
        raise DatasetError("valid_draw: {} groups asked, {} exist".format(n, len(ranked)))
    return ranked, set(ranked[:n])


def frame_info(lines, where):
    head = lines[1]
    out = {}
    for k in ("config_type", "grupo", "dc1_index"):
        m = re.search(r"(?:^| ){}=(\S+)".format(k), head)
        if not m:
            raise DatasetError("{}: no {}".format(where, k))
        out[k] = m.group(1)
    return out


def assemble(cfg, outdir, dry_run=False, commit=None, config_path=None):
    if not dry_run:
        commit = commit or nps.git_commit(REPO)
        if os.path.exists(outdir):
            raise DatasetError("{}: exists".format(outdir))
    for d, sums in ((cfg["base_dir"], cfg["base_sha256"]), (cfg["labels_dir"], cfg["labels_sha256"])):
        for name, h in sums.items():
            if nps.sha256(os.path.join(d, name)) != h:
                raise DatasetError("{}/{}: sha256 differs from the config".format(d, name))
    with open(cfg["set_a_manifest"]) as f:
        man = [line.rstrip("\n").split("\t") for line in f]
    if man[0] != dc.MANIFEST_HEAD:
        raise DatasetError("{}: not a dc1 manifest".format(cfg["set_a_manifest"]))
    draw = cfg["valid_draw"]
    rows = [dict(zip(man[0], r)) for r in man[1:]]
    bad = sorted({r["config_type"] for r in rows if set_tag(r["config_type"]) != draw["set"]})
    if bad:
        raise DatasetError("{}: config_types {} are not set {}".format(
            cfg["set_a_manifest"], bad, draw["set"]))
    ranked, valid_groups = draw_valid([r["group"] for r in rows], draw["n_groups"],
                                      draw["prefix"])
    lab = os.path.join(cfg["labels_dir"], "labels.xyz")
    split, dc1 = [], {"train": [], "valid": []}
    for k, blk in enumerate(dc.frame_blocks(lab)):
        fi = frame_info(blk, "{} frame {}".format(lab, k))
        tag = set_tag(fi["config_type"])
        if tag not in cfg["split"]:
            raise DatasetError("{} frame {}: set {} is not in split".format(lab, k, tag))
        dest = cfg["split"][tag]
        if dest == "draw":
            if fi["grupo"] not in ranked:
                raise DatasetError("{} frame {}: group {} is not in {}".format(
                    lab, k, fi["grupo"], cfg["set_a_manifest"]))
            dest = "valid" if fi["grupo"] in valid_groups else "train"
        dc1[dest].append("\n".join(blk) + "\n")
        split.append((fi["dc1_index"], tag, fi["config_type"], fi["grupo"], dest,
                      int(blk[0])))
    n_ok = {}
    for s in split:
        if s[1] == draw["set"]:
            n_ok[s[3]] = n_ok.get(s[3], 0) + 1
    counts = {}
    for s in split:
        c = counts.setdefault(s[2], {"train": 0, "valid": 0})
        c[s[4]] += 1
    base_n = {n: len(dc.frame_blocks(os.path.join(cfg["base_dir"], n)))
              for n in ("train.xyz", "valid.xyz")}
    lines = ["valid groups of {} ({} of {}): {}".format(
        draw["set"], len(valid_groups), len(ranked),
        ", ".join("{} ({} OK)".format(g, n_ok.get(g, 0)) for g in ranked[:draw["n_groups"]]))]
    for dest in ("train", "valid"):
        sel = [s for s in split if s[4] == dest]
        lines.append("{}: base {} frames + dc1 {} frames ({} atoms)".format(
            dest, base_n[dest + ".xyz"], len(sel), sum(s[5] for s in sel)))
    for ct in sorted(counts):
        lines.append("  {:22s} train {:4d}  valid {:4d}".format(
            ct, counts[ct]["train"], counts[ct]["valid"]))
    text = "\n".join(lines)
    if dry_run:
        return text
    os.makedirs(outdir)
    for dest in ("train", "valid"):
        with open(os.path.join(cfg["base_dir"], dest + ".xyz")) as f:
            base = f.read()
        if not base.endswith("\n"):
            raise DatasetError("{}/{}.xyz: no final newline".format(cfg["base_dir"], dest))
        with open(os.path.join(outdir, dest + ".xyz"), "w") as f:
            f.write(base)
            f.write("".join(dc1[dest]))
        n = len(dc.frame_blocks(os.path.join(outdir, dest + ".xyz")))
        if n != base_n[dest + ".xyz"] + len(dc1[dest]):
            raise DatasetError("{}/{}.xyz: {} frames written".format(outdir, dest, n))
    with open(os.path.join(outdir, "draw.tsv"), "w") as f:
        f.write("rank\tgroup\tsha256\tdest\tdc1_ok_frames\n")
        for k, g in enumerate(ranked):
            f.write("{}\t{}\t{}\t{}\t{}\n".format(
                k + 1, g, hashlib.sha256((draw["prefix"] + g).encode()).hexdigest(),
                "valid" if g in valid_groups else "train", n_ok.get(g, 0)))
    with open(os.path.join(outdir, "split.tsv"), "w") as f:
        f.write("dc1_index\tset\tconfig_type\tgrupo\tdest\tn_atoms\n")
        for s in split:
            f.write("\t".join(str(x) for x in s) + "\n")
    info = dict(commit=commit,
                config=dict(path=config_path, sha256=nps.sha256(config_path)
                            if config_path else None),
                base=dict(dir=cfg["base_dir"], sha256=cfg["base_sha256"], frames=base_n),
                labels=dict(dir=cfg["labels_dir"], sha256=cfg["labels_sha256"]),
                set_a_manifest=dict(path=cfg["set_a_manifest"],
                                    sha256=nps.sha256(cfg["set_a_manifest"])),
                valid_draw=draw, split=cfg["split"], valid_groups=sorted(valid_groups),
                dc1_counts=counts,
                dc1_frames={d: len(v) for d, v in dc1.items()})
    with open(os.path.join(outdir, "info.json"), "w") as f:
        json.dump(info, f, indent=1, sort_keys=True)
        f.write("\n")
    with open(os.path.join(outdir, "SHA256SUMS"), "w") as f:
        for name in ("draw.tsv", "info.json", "split.tsv", "train.xyz", "valid.xyz"):
            f.write("{}  {}\n".format(nps.sha256(os.path.join(outdir, name)), name))
    return text


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd")
    q = sub.add_parser("labels", help="gate OK frames of label run dirs -> extxyz")
    q.add_argument("outdir")
    q.add_argument("run_dirs", nargs="+")
    q.add_argument("--gate", nargs=2, type=float, required=True, metavar=("F3MIN", "F2MAX"))
    q.add_argument("--dry-run", action="store_true")
    q = sub.add_parser("assemble", help="consolidado + dc1 labels -> train/valid extxyz")
    q.add_argument("config")
    q.add_argument("outdir")
    q.add_argument("--dry-run", action="store_true")
    a = p.parse_args(argv)
    if a.cmd not in ("labels", "assemble"):
        p.print_help()
        return 2
    try:
        if a.cmd == "labels":
            print(labels(a.outdir, a.run_dirs, tuple(a.gate), dry_run=a.dry_run))
            done = "labels.xyz frames.tsv info.json SHA256SUMS"
        else:
            cfg = load_assemble_config(a.config)
            print(assemble(cfg, a.outdir, dry_run=a.dry_run,
                           config_path=os.path.abspath(a.config)))
            done = "train.xyz valid.xyz draw.tsv split.tsv info.json SHA256SUMS"
    except (DatasetError, dc.FramesError, nps.ScanError, OSError, ValueError, KeyError) as e:
        print("dc1_dataset: {}".format(e), file=sys.stderr)
        return 1
    if not a.dry_run:
        print("-> {}/ {}".format(a.outdir, done))
    return 0


if __name__ == "__main__":
    sys.exit(main())
