"""src/dc1_frames.py set-a: anchors, deepest-first spacing, pair choice, groups, flag
re-check, outputs."""
import hashlib
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
spec = importlib.util.spec_from_file_location("dc1_frames", str(ROOT / "src" / "dc1_frames.py"))
df = importlib.util.module_from_spec(spec)
spec.loader.exec_module(df)
cs = df.cs
nps = df.nps

DATA = """# t

7 atoms
6 atom types

0.0 20.000000 xlo xhi
0.0 20.000000 ylo yhi
0.0 20.000000 zlo zhi

Masses

1 55.845  # Fe
2 12.011  # C
3 14.007  # N
4 22.98976928  # Na
5 15.999  # O
6 2.0141  # H

Atoms # atomic

1 1 2.0 2.0 2.0
2 2 2.0 2.0 3.9
3 3 2.0 2.0 5.1
4 4 10.0 10.0 10.0
5 4 14.0 10.0 10.0
6 5 16.0 16.0 16.0
7 6 16.0 16.0 17.0
"""
EL = ["Fe", "C", "N", "Na", "Na", "O", "H"]
QUIET = [[2, 2, 2], [2, 2, 3.9], [2, 2, 5.1], [10, 10, 10], [14, 10, 10], [16, 16, 16],
         [16, 16, 17]]


def frame(na1=None, na2=None, h=None):
    p = [list(x) for x in QUIET]
    if na1:
        p[3] = na1
    if na2:
        p[4] = na2
    if h:
        p[6] = h
    return p


NANA = dict(na2=[13, 10, 10])                       # Na-Na 3.0 A (train 3.5, rel 0.143)
FRAMES = {
    1: frame(**NANA), 2: frame(**NANA), 9: frame(**NANA),
    # Na-Na 2.7 (rel 0.229): deeper than frames 1-2, so it is kept and they are not
    3: frame(na2=[12.7, 10, 10]),
    # C-Na 1.9 (train 2.0, rel 0.05), 0.1 ps after frame 3: kept only as the C-Na anchor
    4: frame(na1=[2 + 1.9 / 2 ** 0.5, 2, 3.9 + 1.9 / 2 ** 0.5]),
    # Fe-Na 2.4 across the y boundary (train 3.0, rel 0.2) and Na-Na 3.3 (rel 0.057);
    # exactly 0.5 ps after frame 3 (kept)
    8: frame(na1=[2, 19.6, 2], na2=[2, 19.6, 5.3]),
    # Na-Na 3.0 and Na-H 3.0 (no Na-H pair in training: the deepest)
    15: frame(na2=[13, 10, 10], h=[13, 10, 13]),
}
N_FRAMES = 18
TRAIN_MIN = {"Na-Na": "3.5", "Fe-Na": "3.0", "C-Na": "2.0", "Na-H": "NA"}


def write_inputs(t, timestep="0.001000"):
    (t / "run").mkdir()
    (t / "run" / "start.data").write_text(DATA)
    (t / "run" / "in.lmp").write_text("units           metal\ntimestep        {}\n".format(
        timestep))
    txt = ""
    for k in range(N_FRAMES):
        pos = FRAMES.get(k, QUIET)
        txt += "7\n Atoms. Timestep: {}\n".format(100 * k) + "".join(
            "{} {:.6f} {:.6f} {:.6f}\n".format(e, *p) for e, p in zip(EL, pos))
    (t / "run" / "traj.xyz").write_text(txt)
    rows = ["pair\td_min_A\tframe\tconfig_type\ti\tj"]
    for p in cs.PAIRS:
        rows.append("{}\t{}\t0\tx\t0\t1".format(p, TRAIN_MIN.get(p, "0.5")))
    (t / "train.tsv").write_text("\n".join(rows) + "\n")
    cs.traj(str(t / "run" / "traj.xyz"), str(t / "run" / "start.data"), str(t / "train.tsv"),
            str(t / "screen"))
    src = {"flags": "screen/flags.tsv", "traj": "run/traj.xyz", "start": "run/start.data"}
    cfg = {"description": "test", "train_tsv": "train.tsv", "dt_fs": 1.0, "spacing_ps": 0.5,
           "block_ps": 1.0, "sources": [dict(src, name="s1"), dict(src, name="s2")]}
    (t / "cfg.json").write_text(json.dumps(cfg))
    return cfg


def run(t):
    return df.set_a(str(t / "cfg.json"), str(t / "out"), root=str(t), commit="abc")


class SetATest(unittest.TestCase):
    def test_selection_and_outputs(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            write_inputs(t)
            flagged = sorted(df.read_flags(str(t / "screen" / "flags.tsv")))
            self.assertEqual(flagged, [1, 2, 3, 4, 8, 9, 15])
            # time order would keep 1, 8, 15; deepest first 15, 3, 8; the anchors (deepest
            # flag of each pair kind) add frame 4, 0.1 ps from frame 3 and 0.4 from frame 8
            kept, anchors, close = df.select(df.read_flags(str(t / "screen" / "flags.tsv")),
                                             1.0, 0.5)
            self.assertEqual(kept, [3, 4, 8, 15])
            self.assertEqual(anchors, {3: ["Na-Na"], 4: ["C-Na"], 8: ["Fe-Na"], 15: ["Na-H"]})
            self.assertEqual(close, 2)
            info, rows = run(t)
            # selection restarts per source
            self.assertEqual([(r[1], r[2]) for r in rows],
                             [("s1", 3), ("s1", 4), ("s1", 8), ("s1", 15),
                              ("s2", 3), ("s2", 4), ("s2", 8), ("s2", 15)])
            self.assertEqual([r[7] for r in rows[:4]], ["Na-Na", "C-Na", "Fe-Na", "Na-H"])
            self.assertEqual([r[10] for r in rows[:4]], ["0.2286", "0.0500", "0.2000", "inf"])
            self.assertEqual([r[5] for r in rows[:4]], ["s1_b00", "s1_b00", "s1_b00", "s1_b01"])
            self.assertEqual(rows[2][11:14], [2, "Fe-Na,Na-Na", "Fe-Na"])
            self.assertEqual((info["n_frames"], info["commit"]), (8, "abc"))
            self.assertEqual([(s["n_flagged_frames"], s["n_kept"], s["n_anchor_frames"],
                               s["n_close_anchor_pairs"]) for s in info["sources"]],
                             [(7, 4, 4, 2), (7, 4, 4, 2)])
            out = t / "out"
            sums = (out / "SHA256SUMS").read_text().split("\n")
            for line, name in zip(sums, ("frames.xyz", "manifest.tsv")):
                self.assertEqual(line, "{}  {}".format(
                    hashlib.sha256((out / name).read_bytes()).hexdigest(), name))
            self.assertEqual(json.loads((out / "info.json").read_text())["n_frames"], 8)
            got = list(nps.iter_extxyz_pos(str(out / "frames.xyz")))
            self.assertEqual(len(got), 8)
            hdr, sym, pos = got[2]
            self.assertEqual((hdr["config_type"], hdr["dc1_set"], hdr["dc1_source"],
                              hdr["dc1_step"], hdr["dc1_group"]),
                             ("dc1_A_Fe-Na", "A", "s1", "800", "s1_b00"))
            self.assertEqual(nps.ortho_box(hdr, "test"), (20.0, 20.0, 20.0))
            self.assertEqual(sym, EL)
            for p, q in zip(pos, FRAMES[8]):
                for a, b in zip(p, q):
                    self.assertAlmostEqual(a, b, places=9)
            man = (out / "manifest.tsv").read_text().splitlines()
            self.assertEqual(man[0].split("\t"), df.MANIFEST_HEAD)
            self.assertEqual(len(man), 9)

    def test_refusals(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            write_inputs(t)
            fl = t / "screen" / "flags.tsv"
            good = fl.read_text()
            fl.write_text(good.replace("\t2.4000\t", "\t2.4100\t"))    # Fe-Na of frame 8
            with self.assertRaisesRegex(df.FramesError, "recomputed"):
                run(t)
            fl.write_text(good)
            tr = t / "train.tsv"
            tr.write_text(tr.read_text().replace("Fe-Na\t3.0", "Fe-Na\t2.9"))
            with self.assertRaisesRegex(df.FramesError, "d_train"):
                run(t)
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            write_inputs(t, timestep="0.002000")
            with self.assertRaisesRegex(df.FramesError, "timestep"):
                run(t)
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            cfg = write_inputs(t)
            (t / "out").mkdir()
            with self.assertRaisesRegex(df.FramesError, "exists"):
                run(t)
            (t / "out").rmdir()
            for bad in (dict(cfg, extra=1), dict(cfg, spacing_ps=0),
                        dict(cfg, sources=[cfg["sources"][0], cfg["sources"][0]])):
                (t / "cfg.json").write_text(json.dumps(bad))
                with self.assertRaises(df.FramesError):
                    run(t)


class PickTest(unittest.TestCase):
    def test_pick_and_refusals(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            write_inputs(t)
            run(t)
            sdir, out = t / "out", t / "pick"
            blocks = df.frame_blocks(str(sdir / "frames.xyz"))
            info, rows = df.pick(str(sdir), str(out), [6, 1], commit="abc")
            self.assertEqual([r[0] for r in rows], ["1", "6"])
            self.assertEqual((out / "frames.xyz").read_text(),
                             "\n".join(blocks[1] + blocks[6]) + "\n")
            man = (out / "manifest.tsv").read_text().splitlines()
            self.assertEqual(man[0].split("\t"), df.MANIFEST_HEAD)
            self.assertEqual([m.split("\t")[1:4] for m in man[1:]],
                             [["s1", "4", "400"], ["s2", "8", "800"]])
            for line, name in zip((out / "SHA256SUMS").read_text().splitlines(),
                                  ("frames.xyz", "manifest.tsv")):
                self.assertEqual(line, "{}  {}".format(
                    hashlib.sha256((out / name).read_bytes()).hexdigest(), name))
            self.assertEqual((info["indices"], info["n_atoms"], info["commit"]),
                             ([1, 6], [7, 7], "abc"))
            for bad in ([], [1, 1], [8]):
                with self.assertRaises(df.FramesError):
                    df.pick(str(sdir), str(t / "p2"), bad, commit="abc")
            with self.assertRaisesRegex(df.FramesError, "exists"):
                df.pick(str(sdir), str(out), [0], commit="abc")
            fx = sdir / "frames.xyz"
            fx.write_text(fx.read_text().replace("dc1_step=800", "dc1_step=801", 1))
            with self.assertRaisesRegex(df.FramesError, "sha256"):
                df.pick(str(sdir), str(t / "p3"), [0], commit="abc")


if __name__ == "__main__":
    unittest.main()
