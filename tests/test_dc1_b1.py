"""src/dc1_frames.py set-b1: frames of driven windows from first_ps every spacing_ps, cut at
the window's first framework breakup, restrained pair checked; set-a outputs readable by
pick; refusals."""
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

BOX = (10.0, 10.0, 20.0)
ATOMS = [("Fe", (2, 2, 5)), ("C", (2, 2, 6.9)), ("N", (2, 2, 8.05)),
         ("Na", (9.0, 5, 10)), ("Na", (2.0, 5.5, 10.3)),
         ("O", (5, 5, 16)), ("H", (5.8, 5.6, 16)), ("H", (4.2, 5.6, 16))]
EL = [e for e, _ in ATOMS]
TYPES = ["Fe", "C", "N", "Na", "O", "H"]
TRAIN = {"Na-Na": "3.5342", "C-N": "1.1142", "C-Na": "2.3229"}
BREAK = 22   # W2 frame with C-N 0.9 A (< 0.9 x 1.1142)


def data_text():
    lines = ["# toy", "", "{} atoms".format(len(ATOMS)), "6 atom types", ""]
    lines += ["0.0 {:.6f} {}lo {}hi".format(BOX[k], c, c) for k, c in enumerate("xyz")]
    lines += ["", "Masses", ""] + ["{} 1.0  # {}".format(k + 1, e) for k, e in enumerate(TYPES)]
    lines += ["", "Atoms # atomic", ""]
    lines += ["{} {} {:.6f} {:.6f} {:.6f}".format(k + 1, TYPES.index(e) + 1, *p)
              for k, (e, p) in enumerate(ATOMS)]
    return "\n".join(lines) + "\n"


def w1(k):
    """Na-Na window: Na 5 at 3.0 + 0.004 (k % 3) A from Na 4, across x = 10."""
    p = [list(q) for _, q in ATOMS]
    p[4] = [2.0 + 0.004 * (k % 3), 5.0, 10.0]
    return p


def w2(k):
    """C-Na window: Na 4 at 2.0 + 0.01 (k % 2) A from C 2; N 3 at 0.9 A from C at BREAK."""
    p = [list(q) for _, q in ATOMS]
    p[3] = [2.0, 4.0 + 0.01 * (k % 2), 6.9]
    if k == BREAK:
        p[2] = [2.0, 2.0, 7.8]
    return p


def traj_text(fn, n=31, offset=0):
    return "".join("{}\n Atoms. Timestep: {}\n".format(len(EL), 100 * k + offset) + "".join(
        "{} {:.6f} {:.6f} {:.6f}\n".format(e, *q) for e, q in zip(EL, fn(k))) for k in range(n))


def write_inputs(t, cfg_over=None, ri_over=None, w2_kind="C-Na", offset=0):
    run = t / "run"
    for d in (run / "NaNa-3.00", run / "CNa-2.00"):
        d.mkdir(parents=True)
        (d / "in.lmp").write_text("units           metal\ntimestep        0.001000\n")
        (d / "DONE").write_text("")
    (run / "DONE").write_text("")
    (run / "start.data").write_text(data_text())
    (run / "NaNa-3.00" / "traj.xyz").write_text(traj_text(w1, offset=offset))
    (run / "CNa-2.00" / "traj.xyz").write_text(traj_text(w2))
    ri = {"commit": "toy", "mode": "production", "model": {"path": "m", "sha256": "x"},
          "system": {"dt_fs": 1.0, "dump_every": 100}, "ramp_steps": 500, "hold_steps": 2500,
          "windows": [{"dir": "NaNa-3.00", "kind": "Na-Na", "i": 4, "j": 5, "d0": 3.0},
                      {"dir": "CNa-2.00", "kind": w2_kind, "i": 2, "j": 4, "d0": 2.0}]}
    ri.update(ri_over or {})
    (run / "run_info.json").write_text(json.dumps(ri))
    rows = ["pair\td_min_A\tframe\tconfig_type\ti\tj"]
    rows += ["{}\t{}\t0\tx\t0\t1".format(p, TRAIN.get(p, "0.5")) for p in cs.PAIRS]
    (t / "train.tsv").write_text("\n".join(rows) + "\n")
    cfg = {"description": "toy", "train_tsv": "train.tsv", "run_dir": "run", "first_ps": 1.0,
           "spacing_ps": 0.5, "breakup_ratio": 0.9, "d0_tol_A": 0.1}
    cfg.update(cfg_over or {})
    (t / "cfg.json").write_text(json.dumps(cfg))


def run(t, out="out"):
    return df.set_b1(str(t / "cfg.json"), str(t / out), root=str(t), commit="abc")


class SetB1Test(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.t = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_windows(self):
        t = self.t
        write_inputs(t)
        info, rows = run(t)
        w = {x["dir"]: x for x in info["windows"]}
        self.assertEqual(w["NaNa-3.00"]["kept_steps"], [1000, 1500, 2000, 2500, 3000])
        self.assertIsNone(w["NaNa-3.00"]["breakup"])
        self.assertEqual(w["NaNa-3.00"]["framework_min"]["pair"], "C-N")
        self.assertAlmostEqual(w["NaNa-3.00"]["framework_min"]["ratio"], 1.15 / 1.1142, 6)
        self.assertEqual(w["CNa-2.00"]["kept_steps"], [1000, 1500, 2000])
        bk = w["CNa-2.00"]["breakup"]
        self.assertEqual((bk["frame"], bk["step"], bk["pair"], bk["ids"]),
                         (BREAK, 2200, "C-N", [2, 3]))
        self.assertEqual(w["CNa-2.00"]["framework_min"]["frame"], BREAK)
        self.assertEqual((info["n_frames"], info["n_atoms"]), (8, 8))
        self.assertEqual([(r[1], r[2], r[3], r[8]) for r in rows], [
            ("NaNa-3.00", 10, 1000, "3.0040"), ("NaNa-3.00", 15, 1500, "3.0000"),
            ("NaNa-3.00", 20, 2000, "3.0080"), ("NaNa-3.00", 25, 2500, "3.0040"),
            ("NaNa-3.00", 30, 3000, "3.0000"),
            ("CNa-2.00", 10, 1000, "2.0000"), ("CNa-2.00", 15, 1500, "2.0100"),
            ("CNa-2.00", 20, 2000, "2.0000")])
        self.assertEqual({(r[5], r[6], r[7], r[9], r[11], r[12], r[13], r[14]) for r in rows},
                         {("B1_NaNa-3.00", "dc1_B1_Na-Na", "Na-Na", "3.5342", 1, "Na-Na", "-", 8),
                          ("B1_CNa-2.00", "dc1_B1_C-Na", "C-Na", "2.3229", 1, "C-Na", "-", 8)})
        self.assertEqual(rows[0][10], "{:.4f}".format(1 - 3.004 / 3.5342))
        blocks = df.frame_blocks(str(t / "out" / "frames.xyz"))
        self.assertEqual(len(blocks), 8)
        for r, blk in zip(rows, blocks):
            fn = w1 if r[1] == "NaNa-3.00" else w2
            self.assertEqual([l.split()[0] for l in blk[2:]], EL)
            for l, q in zip(blk[2:], fn(r[2])):
                self.assertLess(max(abs(float(x) - y) for x, y in zip(l.split()[1:4], q)), 1e-8)
            for s in ("config_type=" + r[6], "dc1_set=B1", "dc1_source=" + r[1],
                      "dc1_step={}".format(r[3]), "dc1_group=" + r[5]):
                self.assertIn(s, blk[1].split())
        self.assertIn("dc1_d0=2.0", blocks[-1][1].split())
        sums = (t / "out" / "SHA256SUMS").read_text().split("\n")
        for line, name in zip(sums, ("frames.xyz", "manifest.tsv")):
            self.assertEqual(line, "{}  {}".format(
                hashlib.sha256((t / "out" / name).read_bytes()).hexdigest(), name))
        pinfo, prow = df.pick(str(t / "out"), str(t / "picked"), [0, 7], commit="abc")
        self.assertEqual([r[8] for r in prow], ["3.0040", "2.0000"])

    def test_refusals(self):
        cases = [("window not DONE", {}, {}, {"rm": "CNa-2.00"}),
                 ("not a production run", {}, {"mode": "dev"}, {}),
                 ("not after the ramp", {"first_ps": 0.5}, {}, {}),
                 ("whole number of dumps", {"spacing_ps": 0.25}, {}, {}),
                 ("NaNa-3.00 frame 20: Na-Na 4-5 at 3.0080", {"d0_tol_A": 0.005}, {}, {}),
                 ("31 frames, want 32", {}, {"hold_steps": 2600}, {}),
                 ("ids 2 4 are not a Fe-Na pair", {}, {}, {"w2_kind": "Fe-Na"}),
                 ("step 1 \\(want 0\\)", {}, {}, {"offset": 1}),
                 ("breakup_ratio must be below 1", {"breakup_ratio": 1.0}, {}, {}),
                 ("unknown keys", {"extra": 1}, {}, {})]
        for n, (msg, cfg_over, ri_over, other) in enumerate(cases):
            t = self.t / "c{}".format(n)
            t.mkdir()
            write_inputs(t, cfg_over, ri_over, other.get("w2_kind", "C-Na"),
                         other.get("offset", 0))
            if "rm" in other:
                (t / "run" / other["rm"] / "DONE").unlink()
            with self.assertRaisesRegex(df.FramesError, msg):
                run(t)
        t = self.t / "ok"
        t.mkdir()
        write_inputs(t)
        run(t)
        with self.assertRaisesRegex(df.FramesError, "exists"):
            run(t)


if __name__ == "__main__":
    unittest.main()
