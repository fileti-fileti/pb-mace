"""Tests for src/na_pair_scan.py (stdlib only): scan geometry, the ID-11 reading rule
(docs/a3-na-na.md), and the Na distance reports."""
import importlib.util
import io
import json
import math
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("na_pair_scan", str(ROOT / "src" / "na_pair_scan.py"))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

BOX = (10.0, 10.0, 12.0)
# frame 1: Na0 and Na1 1.5 A apart across the x boundary; C, N, O elsewhere
SYM = ["Na", "Na", "C", "N", "O"]
POS = [[[1.0, 2.0, 3.0], [9.0, 2.0, 3.0], [5.0, 5.0, 5.0], [5.0, 5.0, 7.5], [2.0, 8.0, 8.0]],
       [[0.5, 2.0, 3.0], [9.0, 2.0, 3.0], [5.0, 5.0, 5.0], [5.0, 5.0, 7.5], [2.0, 8.0, 8.0]]]


def write_traj(path, frames, truncate=False):
    with open(path, "w") as f:
        for k, pos in enumerate(frames):
            f.write("{}\n Atoms. Timestep: {}\n".format(len(SYM), 100 * k))
            for s, p in zip(SYM, pos):
                f.write("{} {:.6f} {:.6f} {:.6f}\n".format(s, *p))
        if truncate:
            f.write("{}\n Atoms. Timestep: {}\nNa 1.0\n".format(len(SYM), 100 * len(frames)))


def write_data(path, tilt=False):
    with open(path, "w") as f:
        f.write("# test\n\n5 atoms\n4 atom types\n\n0.0 {} xlo xhi\n0.0 {} ylo yhi\n"
                "0.0 {} zlo zhi\n".format(*BOX))
        if tilt:
            f.write("0.0 0.0 0.0 xy xz yz\n")
        f.write("\nAtoms # atomic\n\n")


def dist(p, q):
    return math.sqrt(sum((m.mic(q[i] - p[i], BOX[i])) ** 2 for i in range(3)))


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "runs").mkdir()
        write_traj(str(self.root / "runs" / "traj.xyz"), POS)
        write_data(str(self.root / "runs" / "start.data"))
        self.cfg = {"traj": "runs/traj.xyz", "start_data": "runs/start.data", "frame": 1,
                    "step": 100, "pair": [0, 1], "d_expected": 1.5, "d_tol": 0.01,
                    "grid": {"start": 1.0, "stop": 3.0, "step": 0.5}, "out": "data/scan"}

    def tearDown(self):
        self._tmp.cleanup()

    def config(self, **kw):
        c = dict(self.cfg, **kw)
        p = self.root / "cfg.json"
        p.write_text(json.dumps(c))
        return str(p)

    def build(self, **kw):
        with redirect_stdout(io.StringIO()):
            return m.build(self.config(**kw), str(self.root), "abc123")


class TestBuild(Base):
    def test_geometry(self):
        out = Path(self.build())
        frames = m.me.read_extxyz(str(out / "scan.xyz"))
        self.assertEqual(len(frames), 6)                     # orig + 1.0 .. 3.0 step 0.5
        self.assertEqual(frames[0]["info"]["scan_kind"], "orig")
        for p, q in zip(frames[0]["arrays"]["pos"], POS[1]):
            self.assertAlmostEqual(dist(p, q), 0.0, places=6)
        mid0 = [9.75 - 10.0, 2.0, 3.0]                       # midpoint across the boundary
        for fr, d in zip(frames[1:], [1.0, 1.5, 2.0, 2.5, 3.0]):
            self.assertEqual(fr["info"]["scan_kind"], "scan")
            self.assertAlmostEqual(float(fr["info"]["scan_d"]), d, places=6)
            pos = fr["arrays"]["pos"]
            self.assertAlmostEqual(dist(pos[0], pos[1]), d, places=6)
            mid = [pos[0][i] + 0.5 * m.mic(pos[1][i] - pos[0][i], BOX[i]) for i in range(3)]
            self.assertAlmostEqual(dist(mid, mid0), 0.0, places=6)
            for j in (2, 3, 4):
                self.assertEqual(list(pos[j]), POS[1][j])
        info = json.loads((out / "info.json").read_text())
        self.assertAlmostEqual(info["d_orig"], 1.5, places=6)
        self.assertEqual(info["commit"], "abc123")
        self.assertEqual(info["step"], 100)
        sums = (out / "SHA256SUMS").read_text().split()
        self.assertEqual(sums, [m.sha256(str(out / "scan.xyz")), "scan.xyz"])

    def test_refusals(self):
        bad = [dict(step=200), dict(pair=[0, 2]), dict(pair=[0, 0]), dict(d_expected=1.6),
               dict(frame=5), dict(grid={"start": 1.0, "stop": 2.0, "step": 0.5}),
               dict(grid={"start": 1.5, "stop": 3.0, "step": 0.5}),
               dict(grid={"start": 1.0, "stop": 3.0, "step": 0.4})]
        for kw in bad:
            with self.subTest(kw=kw):
                with self.assertRaises(m.ScanError):
                    self.build(**kw)
        self.build()
        with self.assertRaises(m.ScanError):                 # out exists
            self.build()

    def test_triclinic_refused(self):
        write_data(str(self.root / "runs" / "start.data"), tilt=True)
        with self.assertRaises(m.ScanError):
            self.build()


def write_eval(scan, path, energy, force=lambda d: 0.0, shift=0.0):
    """eval.xyz from scan.xyz: MACE_energy = energy(d); the pair gets -f u and +f u."""
    frames = m.me.read_extxyz(scan)
    info = json.loads((Path(scan).parent / "info.json").read_text())
    u = info["u"]
    with open(path, "w") as f:
        for fr in frames:
            d = float(fr["info"]["scan_d"])
            f.write("{}\n".format(len(fr["species"])))
            f.write('Lattice="10 0 0 0 10 0 0 0 12" Properties=species:S:1:pos:R:3:MACE_forces:R:3 '
                    'MACE_energy={:.10f} pbc="T T T"\n'.format(energy(d)))
            for j, (s, p) in enumerate(zip(fr["species"], fr["arrays"]["pos"])):
                F = [0.0, 0.0, 0.0]
                if j in (0, 1):
                    sgn = -1.0 if j == 0 else 1.0
                    F = [sgn * force(d) * x for x in u]
                f.write("{} {:.8f} {:.8f} {:.8f} {:.8f} {:.8f} {:.8f}\n".format(
                    s, p[0] + shift, p[1], p[2], *F))


class TestRead(Base):
    def run_case(self, energy, force=lambda d: 0.0, shift=0.0, name="o"):
        out = Path(self.build()) if not (self.root / "data" / "scan").exists() else self.root / "data" / "scan"
        ev = str(self.root / "eval_{}.xyz".format(name))
        write_eval(str(out / "scan.xyz"), ev, energy, force, shift)
        with redirect_stdout(io.StringIO()):
            return m.read(str(out), ev, str(self.root / "read_{}".format(name)), "abc123")

    def test_verdicts(self):
        cases = [("yes", lambda d: -1000.0 - (2.5 - d)),             # attractive: dE(2.0) = -0.5
                 ("no", lambda d: -1000.0 + 10 * (2.5 - d) ** 2),      # dE(2.0) = 2.5
                 ("inconclusive", lambda d: -1000.0 + 4 * (2.5 - d) ** 2),  # dE(2.0) = 1.0
                 ("yes", lambda d: -1000.0 + 2 * (2.5 - d) ** 2),      # dE(2.0) = 0.5: boundary
                 ("no", lambda d: -1000.0 + 8 * (2.5 - d) ** 2)]       # dE(2.0) = 2.0: boundary
        for k, (want, en) in enumerate(cases):
            with self.subTest(case=k):
                v = self.run_case(en, name=str(k))
                self.assertEqual(v["verdict"], want)
        v = self.run_case(lambda d: -1000.0 + 10 * (2.5 - d) ** 2, name="x")
        self.assertAlmostEqual(v["dE_min_eV"], 2.5, places=6)
        self.assertAlmostEqual(v["d_at_min_A"], 2.0, places=6)
        self.assertEqual(v["n_window"], 3)

    def test_fsep_sign_and_table(self):
        self.run_case(lambda d: 0.0, force=lambda d: 3.0, name="f")
        rows = (self.root / "read_f" / "scan.tsv").read_text().splitlines()
        self.assertEqual(rows[0].split("\t")[:5], ["kind", "d_A", "E_eV", "dE_eV", "F_sep_eV_per_A"])
        self.assertEqual(len(rows), 7)
        for r in rows[1:]:
            t = r.split("\t")
            self.assertAlmostEqual(float(t[4]), 3.0, places=5)   # pushes apart -> positive
        # nearest other atom at d = 1.0: pair at x 9.25, 0.25 -> O (2,8,8) far, C (5,5,5) ...
        t = rows[2].split("\t")
        self.assertEqual(t[0], "scan")
        self.assertIn(t[5], ("C", "N", "O"))

    def test_position_mismatch(self):
        with self.assertRaises(m.ScanError):
            self.run_case(lambda d: 0.0, shift=0.01, name="s")


class TestReports(Base):
    def test_track(self):
        write_traj(str(self.root / "t.xyz"), POS, truncate=True)
        import contextlib
        with redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as err:
            rows = m.track(str(self.root / "t.xyz"), str(self.root / "runs" / "start.data"),
                           str(self.root / "t.tsv"))
        self.assertIn("truncated", err.getvalue())
        self.assertEqual(len(rows), 2)
        self.assertAlmostEqual(rows[0][2]["NaNa"], 2.0, places=6)   # 1.0 and 9.0 across x
        self.assertAlmostEqual(rows[1][2]["NaNa"], 1.5, places=6)
        self.assertAlmostEqual(rows[0][2]["NaC"], math.sqrt(16 + 9 + 4), places=6)
        lines = (self.root / "t.tsv").read_text().splitlines()
        self.assertEqual(lines[0], "frame\tstep\td_NaNa\td_NaC\td_NaN")
        self.assertEqual(lines[2].split("\t")[:3], ["1", "100", "1.5000"])

    def test_coverage(self):
        p = self.root / "c.xyz"
        lat = 'Lattice="10.0 0.0 0.0 0.0 10.0 0.0 0.0 0.0 12.0"'
        p.write_text(
            '2\n{} Properties=species:S:1:pos:R:3:REF_forces:R:3 config_type=w pbc="T T T"\n'
            'O 1 1 1 0 0 0\nH 1 1 2 0 0 0\n'
            '3\n{} Properties=species:S:1:pos:R:3:REF_forces:R:3 config_type=a pbc="T T T"\n'
            'Na 0.5 0 0 0 0 0\nNa 9.5 0 0 0 0 0\nC 0.5 0 3 0 0 0\n'.format(lat, lat))
        with redirect_stdout(io.StringIO()) as out:
            rows = m.coverage(str(p), str(self.root / "c.tsv"))
        self.assertEqual(len(rows), 1)                                # the water frame is skipped
        self.assertAlmostEqual(rows[0][3]["NaNa"], 1.0, places=6)
        self.assertAlmostEqual(rows[0][3]["NaC"], 3.0, places=6)
        self.assertIsNone(rows[0][3]["NaN"])
        self.assertIn("NaN NA", out.getvalue())
        lines = (self.root / "c.tsv").read_text().splitlines()
        self.assertEqual(lines[1].split("\t"), ["1", "a", "2", "1.0000", "3.0000", "NA"])

    def test_coverage_refuses_tilted_cell(self):
        p = self.root / "c.xyz"
        p.write_text('1\nLattice="10 0 0 1 10 0 0 0 10" Properties=species:S:1:pos:R:3 pbc="T T T"\n'
                     'Na 0 0 0\n')
        with self.assertRaises(m.ScanError):
            m.coverage(str(p), str(self.root / "c.tsv"))


if __name__ == "__main__":
    unittest.main()
