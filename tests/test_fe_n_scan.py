"""Tests for src/fe_n_scan.py (stdlib only): ligand shell, control, breathing move, read."""
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import fe_n_scan as m  # noqa: E402

BOX = (20.0, 12.0, 12.0)
AXES = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]


def frame():
    """Two FeN6 sites, 10 A apart; the first sits at the cell corner (periodic images)."""
    sym, pos = [], []
    for x in (0.0, 10.0):
        sym.append("Fe")
        pos.append([x, 0.0, 0.0])
        for el, d in (("N", 2.2), ("C", 3.37)):
            for a in AXES:
                sym.append(el)
                pos.append([(x + d * a[0]) % 20.0, (d * a[1]) % 12.0, (d * a[2]) % 12.0])
    return sym, pos


class TestScan(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.sym, self.pos = frame()
        with open(str(self.root / "src.xyz"), "w") as f:
            f.write('{}\nLattice="20 0 0 0 12 0 0 0 12" Properties=species:S:1:pos:R:3:'
                    'REF_forces:R:3 REF_energy=-5.0 config_type=t pbc="T T T"\n'.format(
                        len(self.sym)))
            for s, p in zip(self.sym, self.pos):
                f.write("{} {} {} {} 0 0 1.5\n".format(s, *p))
        self.cfg = {"source": "src.xyz", "sites": [{"frame": 0, "config_type": "t", "fe": 0}],
                    "delta": {"start": -0.1, "stop": 0.1, "step": 0.1}, "out": "scan"}

    def tearDown(self):
        self._tmp.cleanup()

    def build(self):
        c = self.root / "c.json"
        c.write_text(json.dumps(self.cfg))
        with redirect_stdout(io.StringIO()):
            return m.build(str(c), root=str(self.root))

    def test_move(self):
        frames = m.me.read_extxyz(self.build() + "/scan.xyz")
        self.assertEqual(len(frames), 6)  # (site + control) x 3 deltas
        for fr, fe, d in zip(frames, (0, 0, 0, 13, 13, 13), (-0.1, 0, 0.1) * 2):
            p = fr["arrays"]["pos"]
            for k in range(6):
                n, c = fe + 1 + k, fe + 7 + k
                self.assertAlmostEqual(m.dist(p[fe], p[n], BOX), 2.2 + d, places=6)
                self.assertAlmostEqual(m.dist(p[n], p[c], BOX), 1.17, places=6)
            other = 13 - fe
            for j in range(other, other + 13):
                self.assertLess(m.dist(p[j], self.pos[j], BOX), 1e-7)

    def test_refusals(self):
        self.cfg["sites"][0]["config_type"] = "u"
        self.assertRaises(m.ScanError, self.build)
        self.cfg["sites"][0].update(config_type="t", fe=1)
        self.assertRaises(m.ScanError, self.build)
        self.cfg["sites"][0]["fe"] = 0
        self.cfg["delta"] = {"start": 0.05, "stop": 0.1, "step": 0.05}
        self.assertRaises(m.ScanError, self.build)

    def test_read(self):
        out = self.build()
        frames = m.me.read_extxyz(out + "/scan.xyz")
        ev = str(self.root / "eval.xyz")
        with open(ev, "w") as f:
            for k, fr in enumerate(frames):
                f.write("{}\nProperties=species:S:1:pos:R:3:MACE_forces:R:3 "
                        "MACE_energy=-4.0\n".format(len(self.sym)))
                for j, (s, p) in enumerate(zip(fr["species"], fr["arrays"]["pos"])):
                    # 30 eV/A outwards on N 1 (+x of Fe 0) in the last frame of the site
                    fx = 30.0 if (k, j) == (2, 1) else 0.0
                    f.write("{} {} {} {} {} 0 0\n".format(s, p[0], p[1], p[2], fx))
        buf = io.StringIO()
        with redirect_stdout(buf):
            rows = m.read(out, str(self.root / "o.tsv"), [("A", ev)])
        self.assertEqual(rows[2][-3:], ["1.0000", "30.00", "5.000"])
        self.assertEqual(rows[1][6], "1.50")
        self.assertIn("A frame 0 site Fe 0: |F| > 20 eV/A at +0.10", buf.getvalue())
        self.assertIn("control Fe 13: |F| > 20 eV/A at no delta", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
