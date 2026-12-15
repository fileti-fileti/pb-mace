"""src/coverage_screen.py: cell-list minima equal brute force; train table; traj flags."""
import importlib.util
import math
import os
import random
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("coverage_screen", str(ROOT / "src" / "coverage_screen.py"))
cs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cs)


def brute(sym, pos, box, rc):
    best = {}
    for i in range(len(pos)):
        for j in range(i + 1, len(pos)):
            d = [pos[j][k] - pos[i][k] for k in range(3)]
            d = [x - L * round(x / L) for x, L in zip(d, box)]
            r = math.sqrt(sum(x * x for x in d))
            if r < rc:
                key = cs.PAIR_OF[(cs.EL[sym[i]], cs.EL[sym[j]])]
                if key not in best or r < best[key][0]:
                    best[key] = (r, i, j)
    return best


def extxyz(frames):
    out = []
    for sym, pos, box, ct in frames:
        out.append(str(len(sym)))
        out.append('Lattice="{} 0.0 0.0 0.0 {} 0.0 0.0 0.0 {}" Properties=species:S:1:pos:R:3 '
                   'config_type={} pbc="T T T"'.format(*box, ct))
        out += ["{} {:.6f} {:.6f} {:.6f}".format(s, *p) for s, p in zip(sym, pos)]
    return "\n".join(out) + "\n"


class ScreenTest(unittest.TestCase):
    def test_cell_list_equals_brute_force(self):
        rng = random.Random(7)
        for box in ((9.0, 9.5, 10.0), (20.0, 13.0, 31.0), (25.0, 25.0, 40.0)):
            n = 150
            sym = [rng.choice(cs.ELEMENT_ORDER) for _ in range(n)]
            pos = [[rng.uniform(-2, L + 2) for L in box] for _ in range(n)]   # some unwrapped
            got = cs.pair_minima(sym, pos, box)
            want = brute(sym, pos, box, cs.RC)
            self.assertEqual(sorted(got), sorted(want), box)
            for k in want:
                self.assertAlmostEqual(got[k][0], want[k][0], places=9)
                self.assertEqual(got[k][1:], want[k][1:])

    def test_unknown_element_refused(self):
        with self.assertRaises(cs.ScreenError):
            cs.pair_minima(["Fe", "Xx"], [[0, 0, 0], [1, 0, 0]], (10, 10, 10))

    def test_train_and_traj(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            box = (20.0, 20.0, 20.0)
            # training: Na-Na at 3.5 (across the boundary), O-H at 1.0; no Fe-Na within RC
            # traj: Fe at 5.0 A from Na 1 in frame 1 only (and > RC from all in frame 0)
            tr = [(["Na", "Na", "O", "H"], [[0.5, 1, 1], [17.0, 1, 1], [5, 5, 5], [6, 5, 5]],
                   box, "a"),
                  (["Na", "Na"], [[1, 1, 1], [5, 1, 1]], box, "b")]
            (t / "train.xyz").write_text(extxyz(tr))
            cs.train(str(t / "train.xyz"), str(t / "train.tsv"))
            d = cs.read_train(str(t / "train.tsv"))
            self.assertAlmostEqual(d[cs.PAIRS.index("Na-Na")], 3.5)
            self.assertAlmostEqual(d[cs.PAIRS.index("O-H")], 1.0)
            self.assertIsNone(d[cs.PAIRS.index("Fe-Na")])
            # traj: frame 0 inside coverage; frame 1 Na-Na at 2.2 and Fe-Na at 5.0 (new kind)
            (t / "start.data").write_text("x\n\n0.0 20.0 xlo xhi\n0.0 20.0 ylo yhi\n"
                                          "0.0 20.0 zlo zhi\n\nAtoms # atomic\n")
            frames = [(0, [[1, 1, 1], [5, 1, 1], [5, 5, 5], [6, 5, 5], [15, 15, 15]]),
                      (100, [[1, 1, 1], [3.2, 1, 1], [5, 5, 5], [6, 5, 5], [1, 1, 6]])]
            txt = ""
            for step, P in frames:
                txt += "5\n Atoms. Timestep: {}\n".format(step) + "".join(
                    "{} {:.6f} {:.6f} {:.6f}\n".format(s, *p)
                    for s, p in zip(["Na", "Na", "O", "H", "Fe"], P))
            (t / "traj.xyz").write_text(txt)
            rows, flags = cs.traj(str(t / "traj.xyz"), str(t / "start.data"),
                                  str(t / "train.tsv"), str(t / "out"))
            got = [(k, step, cs.PAIRS[key], round(dd, 4), i, j) for k, step, key, dd, i, j in flags]
            self.assertIn((1, 100, "Na-Na", 2.2, 1, 2), got)
            self.assertIn((1, 100, "Fe-Na", 5.0, 1, 5), got)
            self.assertFalse([f for f in got if f[0] == 0 and f[2] == "Na-Na"])
            summ = (t / "out" / "summary.tsv").read_text().splitlines()
            nana = [l.split("\t") for l in summ if l.startswith("Na-Na\t")][0]
            self.assertEqual(nana[1:], ["3.5000", "2.2000", "1", "1", "1", "100"])
            for name in ("frames.tsv", "flags.tsv"):
                self.assertTrue((t / "out" / name).is_file())
            with self.assertRaises(cs.ScreenError):
                cs.traj(str(t / "traj.xyz"), str(t / "start.data"), str(t / "train.tsv"),
                        str(t / "out"))


if __name__ == "__main__":
    unittest.main()
