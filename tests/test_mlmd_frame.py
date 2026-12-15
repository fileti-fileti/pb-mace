"""src/mlmd_frame.py: a dump frame as a prep_mlmd start set (extxyz + SHA256SUMS)."""
import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

import helpers  # noqa: F401  (puts scripts/ on sys.path)
import prep_mlmd as pl

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("mlmd_frame", str(ROOT / "src" / "mlmd_frame.py"))
mf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mf)

DATA = """# t

3 atoms
3 atom types

0.0 10.000000 xlo xhi
0.0 12.500000 ylo yhi
0.0 20.000000 zlo zhi

Masses

1 55.845  # Fe
2 12.011  # C
3 22.98976928  # Na

Atoms # atomic

1 1 1.0 1.0 1.0
2 2 2.9 1.0 1.0
3 3 5.0 5.0 5.0
"""
TRAJ = ("3\n Atoms. Timestep: 0\nFe 1.0 1.0 1.0\nC 2.9 1.0 1.0\nNa 5.0 5.0 5.0\n"
        "3\n Atoms. Timestep: 100\nFe 1.100000 1.000000 1.000000\nC 3.000000 1.000000 1.000000\n"
        "Na 5.500000 5.000000 5.000000\n")


class FrameTest(unittest.TestCase):
    def test_build_and_prep_reads_it(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            (t / "start.data").write_text(DATA)
            (t / "traj.xyz").write_text(TRAJ)
            out = t / "set"
            info = mf.build(str(t / "traj.xyz"), str(t / "start.data"), 100, str(out), "f1",
                            commit="abc")
            self.assertEqual((info["frame_index"], info["n_atoms"], info["cell"]),
                             (1, 3, [10.0, 12.5, 20.0]))
            xyz = (out / "start.xyz").read_text()
            sums = (out / "SHA256SUMS").read_text()
            self.assertEqual(sums, "{}  start.xyz\n".format(hashlib.sha256(xyz.encode()).hexdigest()))
            self.assertEqual(json.loads((out / "info.json").read_text())["commit"], "abc")
            idx, hdr, sym, pos = pl.first_frame_of(out / "start.xyz", "f1")
            self.assertEqual((idx, sym, hdr["source_step"]), (0, ["Fe", "C", "Na"], "100"))
            self.assertEqual(pos[2], (5.5, 5.0, 5.0))
            self.assertEqual(pl.frame_cell(hdr, "x"), [10.0, 12.5, 20.0])
            with self.assertRaises(mf.FrameError):
                mf.build(str(t / "traj.xyz"), str(t / "start.data"), 100, str(out), "f1", commit="abc")
            for ct in ("", "a b", 'a"b'):
                with self.assertRaises(mf.FrameError):
                    mf.build(str(t / "traj.xyz"), str(t / "start.data"), 100, str(t / "x"), ct,
                             commit="abc")
            (t / "traj2.xyz").write_text(TRAJ.replace("Na 5.5", "Fe 5.5"))
            with self.assertRaises(mf.FrameError):
                mf.build(str(t / "traj2.xyz"), str(t / "start.data"), 100, str(t / "y"), "f1",
                         commit="abc")
            self.assertFalse((t / "y").exists())


if __name__ == "__main__":
    unittest.main()
