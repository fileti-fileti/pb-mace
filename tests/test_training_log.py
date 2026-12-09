"""Tests for src/training_log.py (standard library only)."""
import contextlib
import importlib.util
import io
import os
import tempfile
import unittest

SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src",
                   "training_log.py")


def load():
    spec = importlib.util.spec_from_file_location("training_log", SRC)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


TL = load()
T = "2026-12-04 05:20:48.476 INFO: "


def line(what, head, loss, e, f, stress=True):
    s = "{}{}: head: {}, loss={}, RMSE_E_per_atom= {:7.2f} meV, RMSE_F= {:7.2f} meV / A".format(
        T, what, head, loss, e, f)
    return s + (", RMSE_stress=None meV / A^3\n" if stress else "\n")


class TestTrainingLog(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)

    def write(self, lines, name="run.log"):
        path = os.path.join(self._tmp.name, name)
        with open(path, "w") as f:
            f.write(T + "MACE version: 0.3.x\n")
            f.writelines(lines)
            f.write(T + "Error-table on TRAIN and VALID:\n")
        return path

    def multihead(self):
        # Default losses by epoch: 0.30, 0.20, 0.25, 0.10; pt_head lowest at epoch 0.
        lines = [line("Initial", "pt_head", "0.5", 90.0, 96.0),
                 line("Initial", "Default", "0.9", 10.55, 357.69, stress=False)]
        for ep, (lp, ld, f) in enumerate([("0.01", "0.30", 140.0), ("0.02", "0.20", 130.0),
                                          ("0.03", "0.25", 135.0), ("0.04", "0.10", 120.0)]):
            lines.append(line("Epoch {}".format(ep), "pt_head", lp, 100.0, 300.0))
            lines.append(line("Epoch {}".format(ep), "Default", ld, 5.0 + ep, f, stress=False))
        return self.write(lines)

    def test_multihead_best_per_head_and_n(self):
        path = self.multihead()
        rows = TL.report(path, "Default", [None, 3, 1])
        self.assertEqual([r["N"] for r in rows], ["initial", "all", 3, 1])
        self.assertEqual((rows[0]["loss"], rows[0]["rmse_e"], rows[0]["rmse_f"]),
                         (0.9, 10.55, 357.69))
        self.assertEqual((rows[1]["best_epoch"], rows[1]["rmse_f"], rows[1]["rmse_e"]),
                         (3, 120.0, 8.0))
        self.assertEqual((rows[2]["best_epoch"], rows[2]["rmse_f"], rows[2]["epochs_read"],
                          rows[2]["last_epoch"]), (1, 130.0, 3, 2))
        self.assertEqual((rows[3]["best_epoch"], rows[3]["epochs_read"]), (0, 1))
        pt = TL.report(path, "pt_head", [None])
        self.assertEqual(pt[1]["best_epoch"], 0)

    def test_single_head_without_stress_and_continued_run(self):
        # A run continued from a checkpoint starts at a later epoch index; N cuts by index.
        path = self.write([line("Epoch {}".format(ep), "Default", l, 3.0, f, stress=False)
                           for ep, l, f in [(196, "0.0132", 116.0), (197, "0.0131", 115.0),
                                            (198, "0.0133", 117.0)]])
        r = TL.report(path, "Default", [None, 198])
        self.assertEqual((r[0]["N"], r[0]["first_epoch"], r[0]["best_epoch"]), ("all", 196, 197))
        self.assertEqual((r[1]["epochs_read"], r[1]["best_epoch"]), (2, 197))
        with self.assertRaises(TL.LogError):   # no epoch below 196
            TL.report(path, "Default", [150])

    def test_tie_takes_earliest_and_nan_is_skipped(self):
        path = self.write([line("Epoch 0", "Default", "nan", 1.0, 1.0),
                           line("Epoch 1", "Default", "0.2", 1.0, 50.0),
                           line("Epoch 2", "Default", "0.2", 1.0, 40.0)])
        r = TL.report(path, "Default", [None])[0]
        self.assertEqual((r["best_epoch"], r["rmse_f"], r["epochs_read"]), (1, 50.0, 3))

    def test_refusals(self):
        dup = self.write([line("Epoch 0", "Default", "0.2", 1.0, 1.0),
                          line("Epoch 0", "Default", "0.3", 1.0, 1.0)], "dup.log")
        dup_initial = self.write([line("Initial", "Default", "0.2", 1.0, 1.0),
                                  line("Initial", "Default", "0.2", 1.0, 1.0)], "dupi.log")
        bad = self.write([T + "Epoch 0: head: Default, loss=0.2, MAE_E_per_atom= 1.0 meV\n"],
                         "bad.log")
        for path in (dup, dup_initial, bad):
            with self.assertRaises(TL.LogError):
                TL.read_log(path)
        with self.assertRaises(TL.LogError):
            TL.report(self.multihead(), "nohead", [None])
        empty = self.write([], "empty.log")
        with self.assertRaises(TL.LogError):
            TL.report(empty, "Default", [None])

    def test_cli(self):
        path = self.multihead()
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = TL.main(["--epochs", "3", path])
        self.assertEqual(rc, 0, err.getvalue())
        lines = out.getvalue().splitlines()
        self.assertEqual(lines[0].split("\t"), list(TL.COLUMNS))
        self.assertEqual(lines[2].split("\t")[2:],
                         ["3", "3", "0", "2", "1", "0.20000000", "6.00", "130.00"])
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            self.assertEqual(TL.main([os.path.join(self._tmp.name, "missing.log")]), 1)
            with self.assertRaises(SystemExit):
                TL.main(["--epochs", "0", path])


if __name__ == "__main__":
    unittest.main()
