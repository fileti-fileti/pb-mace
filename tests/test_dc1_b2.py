"""src/dc1_frames.py set-b2: symmetric Na-Na scan across a periodic boundary, the rest of
the frame fixed, set-a outputs readable by pick, refusals."""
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

BOX = (10.0, 10.0, 20.0)
ATOMS = [("Fe", (2, 2, 5)), ("C", (2, 2, 6.9)), ("N", (2, 2, 8.05)),
         ("Na", (9.0, 5, 10)), ("Na", (2.0, 5.5, 10.3)),    # 3.0561 A across x = 10
         ("O", (5, 5, 16)), ("H", (5.8, 5.6, 16)), ("H", (4.2, 5.6, 16))]
EL = [e for e, _ in ATOMS]
TYPES = ["Fe", "C", "N", "Na", "O", "H"]
D0 = 9.34 ** 0.5


def data_text():
    lines = ["# toy", "", "{} atoms".format(len(ATOMS)), "6 atom types", ""]
    lines += ["0.0 {:.6f} {}lo {}hi".format(BOX[k], c, c) for k, c in enumerate("xyz")]
    lines += ["", "Masses", ""] + ["{} 1.0  # {}".format(k + 1, e) for k, e in enumerate(TYPES)]
    lines += ["", "Atoms # atomic", ""]
    lines += ["{} {} {:.6f} {:.6f} {:.6f}".format(k + 1, TYPES.index(e) + 1, *p)
              for k, (e, p) in enumerate(ATOMS)]
    return "\n".join(lines) + "\n"


def frames():
    out = []
    for k in range(3):
        p = [list(q) for _, q in ATOMS]
        if k != 1:
            p[5][2] += 0.1 * k + 0.05                    # frames 0 and 2 differ from 1
        out.append(p)
    return out


def write_inputs(t, **over):
    (t / "run").mkdir(exist_ok=True)
    (t / "run" / "in.lmp").write_text("units           metal\ntimestep        0.001000\n")
    (t / "run" / "start.data").write_text(data_text())
    (t / "run" / "traj.xyz").write_text("".join(
        "{}\n Atoms. Timestep: {}\n".format(len(EL), 100 * k) + "".join(
            "{} {:.6f} {:.6f} {:.6f}\n".format(e, *q) for e, q in zip(EL, p))
        for k, p in enumerate(frames())))
    rows = ["pair\td_min_A\tframe\tconfig_type\ti\tj"]
    rows += ["{}\t{}\t0\tx\t0\t1".format(p, "3.5342" if p == "Na-Na" else "0.5")
             for p in cs.PAIRS]
    (t / "train.tsv").write_text("\n".join(rows) + "\n")
    cfg = {"description": "toy", "train_tsv": "train.tsv", "dt_fs": 1.0, "name": "toy-rep1",
           "traj": "run/traj.xyz", "start": "run/start.data", "frame": 1, "step": 100,
           "pair": [4, 5], "d_expected": 3.056, "d_tol": 0.01,
           "grid": {"start": 2.0, "stop": 3.6, "step": 0.2}}
    cfg.update(over)
    (t / "cfg.json").write_text(json.dumps(cfg))
    return cfg


def run(t, out="out"):
    return df.set_b2(str(t / "cfg.json"), str(t / out), root=str(t), commit="abc")


class SetB2Test(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.t = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_scan(self):
        t = self.t
        write_inputs(t)
        info, rows = run(t)
        ds = [2.0, 2.2, 2.4, 2.6, 2.8, 3.0, 3.2, 3.4, 3.6]
        self.assertEqual(info["grid_A"], ds)
        self.assertAlmostEqual(info["d_orig_A"], D0, places=9)
        orig = frames()[1]
        mid0 = [orig[3][i] + 0.5 * nps.vec(orig[3], orig[4], BOX)[i] for i in range(3)]
        blocks = df.frame_blocks(str(t / "out" / "frames.xyz"))
        self.assertEqual(len(blocks), 9)
        for d, blk in zip(ds, blocks):
            sym = [l.split()[0] for l in blk[2:]]
            pos = [[float(x) for x in l.split()[1:4]] for l in blk[2:]]
            self.assertEqual(sym, EL)
            self.assertAlmostEqual(df.dist(pos[3], pos[4], BOX), d, places=6)
            mid = [pos[3][i] + 0.5 * nps.vec(pos[3], pos[4], BOX)[i] for i in range(3)]
            self.assertLess(df.dist(mid, mid0, BOX), 1e-6)
            for k in (0, 1, 2, 5, 6, 7):
                self.assertLess(df.dist(pos[k], orig[k], BOX), 1e-8)
            self.assertIn("config_type=dc1_B2_Na-Na", blk[1])
            self.assertIn("dc1_scan_d={:.6f}".format(d), blk[1])
            self.assertIn("dc1_group=B2_toy-rep1_f001", blk[1])
        self.assertEqual([r[8] for r in rows], ["{:.4f}".format(d) for d in ds])
        self.assertEqual((rows[0][9], rows[0][10], rows[-1][10]), ("3.5342", "0.4341", "-0.0186"))
        self.assertEqual({(r[1], r[2], r[3], r[11], r[12], r[-1]) for r in rows},
                         {("toy-rep1", 1, 100, 0, "-", 8)})
        self.assertEqual(len(info["nearest"]), 9)
        sums = (t / "out" / "SHA256SUMS").read_text().split("\n")
        for line, name in zip(sums, ("frames.xyz", "manifest.tsv")):
            self.assertEqual(line, "{}  {}".format(
                hashlib.sha256((t / "out" / name).read_bytes()).hexdigest(), name))
        pinfo, prow = df.pick(str(t / "out"), str(t / "picked"), [0, 8], commit="abc")
        self.assertEqual((pinfo["n_atoms"], [r[8] for r in prow]), ([8, 8], ["2.0000", "3.6000"]))

    def test_refusals(self):
        t = self.t
        cases = [("expected", {"d_expected": 3.2}),
                 ("two Na", {"pair": [3, 4]}),
                 ("multiple", {"grid": {"start": 2.0, "stop": 3.5, "step": 0.2}}),
                 ("half the shortest", {"grid": {"start": 2.0, "stop": 5.2, "step": 0.2}}),
                 ("step 100", {"step": 200}),
                 ("unknown keys", {"extra": 1}),
                 ("pair must be", {"pair": [4, 4]})]
        for msg, over in cases:
            write_inputs(t, **over)
            with self.assertRaisesRegex(df.FramesError, msg):
                run(t)
        write_inputs(t)
        run(t)
        with self.assertRaisesRegex(df.FramesError, "exists"):
            run(t)


if __name__ == "__main__":
    unittest.main()
