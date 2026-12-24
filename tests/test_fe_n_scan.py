"""Tests for src/fe_n_scan.py (stdlib only): ligand shell, control, breathing move, read, pick."""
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

    def test_pick(self):
        out = self.build()
        blocks = m.dc.frame_blocks(out + "/scan.xyz")
        dst = str(self.root / "set")
        with redirect_stdout(io.StringIO()):
            chosen = m.pick(out, dst, [(0, 0.1), (1, -0.1)], commit="c0")
        self.assertEqual([c["scan_frame"] for c in chosen], [2, 3])
        self.assertEqual(m.dc.check_sums(dst).keys(), {"frames.xyz", "manifest.tsv"})
        self.assertEqual(m.dc.frame_blocks(dst + "/frames.xyz"), [blocks[2], blocks[3]])
        with open(dst + "/manifest.tsv") as f:
            man = [line.rstrip("\n").split("\t") for line in f]
        self.assertEqual(man[0], m.dc.MANIFEST_HEAD)
        self.assertEqual([r[0] for r in man[1:]], ["0", "1"])
        self.assertEqual([r[2] for r in man[1:]], ["2", "3"])
        self.assertEqual([r[8] for r in man[1:]], ["2.3000", "2.1000"])
        self.assertEqual(man[1][-1], str(len(self.sym)))
        self.assertTrue(all(len(r) == len(m.dc.MANIFEST_HEAD) for r in man))
        info = json.loads(Path(dst + "/info.json").read_text())
        self.assertEqual((info["commit"], info["picks"][1]["kind"]), ("c0", "control"))

    def test_pick_refusals(self):
        out = self.build()
        for picks in ([], [(0, 0.1), (0, 0.1)], [(2, 0.0)], [(0, 0.05)]):
            self.assertRaises(m.ScanError, m.pick, out, str(self.root / "s"), picks)
        self.assertFalse((self.root / "s").exists())
        with open(out + "/scan.xyz", "a") as f:
            f.write("\n")
        self.assertRaises(m.ScanError, m.pick, out, str(self.root / "s"), [(0, 0.0)])

    def test_site_delta(self):
        self.assertEqual(m.site_delta("2:-0.10"), (2, -0.1))


if __name__ == "__main__":
    unittest.main()
