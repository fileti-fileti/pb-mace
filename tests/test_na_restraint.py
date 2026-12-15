"""src/na_restraint.py: Na-Na pair list, lbound input, analytic restraint, dev check."""
import importlib.util
import os
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("na_restraint", str(ROOT / "src" / "na_restraint.py"))
nr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nr)

# box 10 A; Na 2 and 3 are 1.0 A apart across the x boundary; Na 4 is >= 4.5 A from both.
DATA = """# test

5 atoms
2 atom types

0.0 10.000000 xlo xhi
0.0 10.000000 ylo yhi
0.0 10.000000 zlo zhi

Masses

1 55.845  # Fe
2 22.98976928  # Na

Atoms # atomic

1 1 5.0 5.0 5.0
2 2 0.5 2.0 2.0
3 2 9.5 2.0 2.0
4 2 5.0 2.0 2.0
5 1 5.0 8.0 8.0
"""
FRAME = """5
 Atoms. Timestep: 0
Fe 5.000000 5.000000 5.000000
Na 0.500000 2.000000 2.000000
Na 9.500000 2.000000 2.000000
Na 5.000000 2.000000 2.000000
Fe 5.000000 8.000000 8.000000
5
 Atoms. Timestep: 100
Fe 5.000000 5.000000 5.000000
Na 0.500000 2.000000 2.000000
Na 2.500000 2.000000 2.000000
Na 5.000000 2.000000 2.000000
Fe 5.000000 8.000000 8.000000
"""


def dump(forces):
    out = ["ITEM: TIMESTEP", "0", "ITEM: NUMBER OF ATOMS", str(len(forces)),
           "ITEM: BOX BOUNDS pp pp pp", "0 10", "0 10", "0 10", "ITEM: ATOMS id element fx fy fz"]
    els = ["Fe", "Na", "Na", "Na", "Fe"]
    out += ["{} {} {:.10f} {:.10f} {:.10f}".format(i + 1, els[i], *f) for i, f in enumerate(forces)]
    return "\n".join(out) + "\n"


class RestraintTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        self.data = self.d / "start.data"
        self.data.write_text(DATA)

    def tearDown(self):
        self.tmp.cleanup()

    def test_read_data_and_inc(self):
        box, els, atoms = nr.read_data(str(self.data))
        self.assertEqual((box, els), ((10.0, 10.0, 10.0), ["Fe", "Na"]))
        self.assertEqual(nr.na_pairs(atoms), ([2, 3, 4], [(2, 3), (2, 4), (3, 4)]))
        lines = nr.inc_text(atoms, 10.0, 3.0, "t").splitlines()
        self.assertEqual(lines[2], "fix             rNa all restrain &")
        self.assertEqual(lines[3:6], ["    lbound 2 3 10.0 10.0 3.0 3.0 &",
                                      "    lbound 2 4 10.0 10.0 3.0 3.0 &",
                                      "    lbound 3 4 10.0 10.0 3.0 3.0"])
        self.assertEqual(lines[6], "fix_modify      rNa energy yes")
        with self.assertRaises(nr.RestraintError):
            nr.inc_text(atoms, 0.0, 3.0, "t")

    def test_analytic_minimum_image(self):
        box, _, atoms = nr.read_data(str(self.data))
        pos = {i: p for i, _, p in atoms}
        E, F, active, dmin = nr.analytic(pos, nr.na_pairs(atoms)[1], box, 10.0, 3.0)
        self.assertAlmostEqual(E, 10.0 * 2.0 ** 2)
        self.assertEqual((active, round(dmin, 12)), (1, 1.0))
        self.assertAlmostEqual(F[2][0], 40.0)      # pushed in +x, away from its image at -0.5
        self.assertAlmostEqual(F[3][0], -40.0)
        self.assertNotIn(4, F)

    def check_with(self, outdir, pe, forces):
        (outdir / "log.lammps").write_text("PE_START {:.10f}\n".format(pe))
        (outdir / "forces.dump").write_text(dump(forces))
        return nr.check(str(outdir))

    def test_dev_and_check(self):
        out = self.d / "dev"
        nr.dev(str(self.data), str(out), 10.0, 3.0, commit="abc")
        inp = (out / "in.lmp").read_text()
        for s in ("pair_style      zero 6.0", "include         restraint.inc", "run             0",
                  "dump_modify     frc element Fe Na sort id", "at commit abc"):
            self.assertIn(s, inp)
        self.assertNotIn("read_dump", inp)
        good = [[0, 0, 0], [40, 0, 0], [-40, 0, 0], [0, 0, 0], [0, 0, 0]]
        ok, row = self.check_with(out, 40.0, good)
        self.assertTrue(ok, row)
        self.assertEqual(row[:4], ["3", "3", "1", "1.0000"])
        bad = [list(f) for f in good]
        bad[3][1] = 1e-3
        self.assertFalse(self.check_with(out, 40.0, bad)[0])
        self.assertFalse(self.check_with(out, 40.1, good)[0])
        with self.assertRaises(nr.RestraintError):
            nr.dev(str(self.data), str(out), 10.0, 3.0, commit="abc")      # exists

    def test_dev_from_traj_frame(self):
        traj = self.d / "traj.xyz"
        traj.write_text(FRAME)
        out = self.d / "devt"
        with self.assertRaises(nr.RestraintError):
            nr.dev(str(self.data), str(out), 10.0, 3.0, traj=str(traj), commit="abc")
        with self.assertRaises(nr.RestraintError):
            nr.dev(str(self.data), str(out), 10.0, 3.0, traj=str(traj), step=7, commit="abc")
        self.assertFalse(out.exists())
        nr.dev(str(self.data), str(out), 10.0, 3.0, traj=str(traj), step=100, commit="abc")
        self.assertIn("labelmap        atom 1 Fe 2 Na\nread_dump       {} 1 x y z box no format "
                      "xyz".format(traj), (out / "in.lmp").read_text())   # frame index, not step
        # frame: Na 2-3 at 2.0 A (E = 10), Na 3-4 at 2.5 A (E = 2.5), Na 2-4 at 4.5 A
        f = [[0, 0, 0], [-20, 0, 0], [20 - 10, 0, 0], [10, 0, 0], [0, 0, 0]]
        ok, row = self.check_with(out, 12.5, f)
        self.assertTrue(ok, row)
        self.assertEqual(row[2:4], ["2", "2.0000"])

    def test_identity(self):
        d = self.d / "sys"
        d.mkdir()
        f0 = [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 2.0, 0.0], [0.0, 0.0, 3.0], [0.5, 0.5, 0.5]]

        def write(e_b, e_c, fb, fc):
            (d / "log.lammps").write_text('print           "PE_START $(pe:%.10f)"\n'
                                          "PE_START -100.0\nPE_B {}\nPE_C {}\n".format(e_b, e_c))
            for name, f in (("forces.dump", f0), ("forces_B.dump", fb), ("forces_C.dump", fc)):
                (d / name).write_text(dump(f))
            return nr.identity(str(d))

        fb = [list(r) for r in f0]
        fb[1][0] += 2e-5                                     # run-to-run spread 2e-5 eV/A
        ok, row = write(-100.00001, -100.000005, fb, [list(r) for r in f0])
        self.assertTrue(ok, row)
        self.assertEqual(row[:2], ["sys", "5"])
        fc = [list(r) for r in f0]
        fc[2][1] += 5e-5                                     # 2.5 x the spread: within 3 x
        self.assertTrue(write(-100.00001, -100.0, fb, fc)[0])
        fc[2][1] += 2e-5                                     # 3.5 x the spread
        self.assertFalse(write(-100.00001, -100.0, fb, fc)[0])
        self.assertFalse(write(-100.0, -100.001, f0, f0)[0])  # dE_CA 1e-3 > 3 x floor
        self.assertTrue(write(-100.0, -100.0000025, f0, f0)[0])   # within 3 x the floor
        (d / "log.lammps").write_text("PE_START -1\nPE_B -1\n")
        with self.assertRaises(nr.RestraintError):
            nr.identity(str(d))


if __name__ == "__main__":
    unittest.main()
