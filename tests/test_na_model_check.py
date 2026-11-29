"""Tests for src/na_model_check.py (stdlib only): the reading rule of docs/na-model-check.md."""
import importlib.util
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("na_model_check", str(ROOT / "src" / "na_model_check.py"))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

SPECIES = ["Fe", "Na", "Na", "O"]
STRATA = ["EQ", "EQ", "TS", "TS"]
NOISE = 0.4                    # eV/A on each Na component: L_Na = 400 meV/A


def pattern(k, n):
    """Deterministic +-1 per (frame k, atom n, component)."""
    return [1.0 if (k + n + c) % 2 else -1.0 for c in range(3)]


def frame_text(k, extra, energy_keys):
    props = "species:S:1:pos:R:3" + "".join(":{}:R:3".format(name) for name in extra)
    head = 'Lattice="10 0 0 0 10 0 0 0 10" Properties={} {} config_type=t check_id=f{:02d} stratum={} pbc="T T T"'.format(
        props, " ".join("{}={:.8f}".format(key, v) for key, v in energy_keys.items()), k + 1, STRATA[k])
    rows = []
    for n, el in enumerate(SPECIES):
        cols = [el] + ["{:.8f}".format(1.0 + n + 0.1 * k + c) for c in range(3)]
        for name in extra:
            cols += ["{:.8f}".format(v) for v in extra[name][n]]
        rows.append(" ".join(cols))
    return "{}\n{}\n{}\n".format(len(SPECIES), head, "\n".join(rows))


class Case(object):
    """Synthetic frames.xyz and eval.xyz. C2K forces are a fixed field; REF adds NOISE on Na;
    MACE = C2K + follow * (REF - C2K)."""

    def __init__(self, root, follow, noise=NOISE, mace_dE=None):
        self.root, self.follow, self.noise = Path(root), follow, noise
        self.mace_dE = mace_dE or [0.0] * len(STRATA)

    def forces(self, k):
        c2k = [[0.1 * (n + 1), -0.2, 0.05 * k] for n in range(len(SPECIES))]
        ref = [[v + (self.noise * s if el == "Na" else 0.0) for v, s in zip(f, pattern(k, n))]
               for n, (f, el) in enumerate(zip(c2k, SPECIES))]
        mace = [[v + self.follow * (r - v) for v, r in zip(fc, fr)] for fc, fr in zip(c2k, ref)]
        return c2k, ref, mace

    def write(self):
        self.root.mkdir(parents=True, exist_ok=True)
        fr, ev = [], []
        for k in range(len(STRATA)):
            c2k, ref, mace = self.forces(k)
            e = -1000.0 + 0.5 * k
            fr.append(frame_text(k, {"REF_forces": ref, "C2K_forces": c2k},
                                 {"REF_energy": e + 0.01 * k, "C2K_energy": e - 7.0}))
            ev.append(frame_text(k, {"REF_forces": ref, "C2K_forces": c2k, "MACE_forces": mace},
                                 {"MACE_energy": e + 3.0 + self.mace_dE[k]}))
        (self.root / "frames.xyz").write_text("".join(fr))
        (self.root / "eval.xyz").write_text("".join(ev))
        return self.root

    def run(self):
        root = self.write()
        with redirect_stdout(io.StringIO()):
            rc = m.main([str(root / "eval.xyz"), str(root / "frames.xyz"), str(root / "out")])
        v = json.loads((root / "out" / "verdict.json").read_text()) if rc == 0 else None
        return rc, v


class ReadingTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_yes_when_the_model_ignores_the_label_error(self):
        rc, v = Case(self.dir, follow=0.1).run()
        na = v["forces_meV_A"]["Na"]
        self.assertEqual((rc, v["verdict"]), (0, "yes"))
        self.assertAlmostEqual(na["L"], 400.0, places=4)
        self.assertAlmostEqual(na["A"], 40.0, places=4)
        self.assertAlmostEqual(na["B"], 360.0, places=4)
        self.assertAlmostEqual(na["beta"], 0.1, places=6)
        self.assertIsNone(v["forces_meV_A"]["Fe"]["r"])         # no label error on Fe

    def test_no_when_the_model_follows_the_labels(self):
        rc, v = Case(self.dir, follow=1.0).run()
        na = v["forces_meV_A"]["Na"]
        self.assertEqual(v["verdict"], "no")
        self.assertAlmostEqual(na["r"], 1.0, places=6)
        self.assertAlmostEqual(na["B"], 0.0, places=6)
        self.assertAlmostEqual(na["beta"], 1.0, places=6)

    def test_thresholds(self):
        self.assertEqual(Case(self.dir / "a", follow=0.49).run()[1]["verdict"], "yes")
        self.assertEqual(Case(self.dir / "e", follow=0.5).run()[1]["verdict"], "inconclusive")  # A = B
        self.assertEqual(Case(self.dir / "b", follow=0.65).run()[1]["verdict"], "inconclusive")
        self.assertEqual(Case(self.dir / "c", follow=0.8).run()[1]["verdict"], "no")

    def test_no_power_without_label_error(self):
        rc, v = Case(self.dir, follow=0.0, noise=0.05).run()       # L_Na = 50 meV/A
        self.assertEqual(v["verdict"], "inconclusive")
        self.assertIn("L_Na", v["why"])

    def test_strata_and_energies(self):
        rc, v = Case(self.dir, follow=0.1, mace_dE=[0.0, 0.0, 0.002, -0.002]).run()
        self.assertAlmostEqual(v["na_by_stratum"]["TS"]["A"], 40.0, places=4)
        D = v["energy_D_meV"]
        self.assertAlmostEqual(D["MACE_vs_C2K"], 2.0, places=4)   # +-2 meV on the TS frames
        self.assertAlmostEqual(D["REF_vs_C2K"], 15.0, places=4)   # 10 meV per frame, centred
        rows = (self.dir / "out" / "forces.tsv").read_text().splitlines()
        self.assertTrue(any(r.startswith("all\tNa\t") for r in rows))
        self.assertTrue(any(r.startswith("TS\tNa\t") for r in rows))
        self.assertEqual(len((self.dir / "out" / "energies.tsv").read_text().splitlines()), 5)

    def test_mismatched_files_are_refused(self):
        c = Case(self.dir, follow=0.1)
        root = c.write()
        text = (root / "eval.xyz").read_text().replace("1.00000000 2.00000000 3.00000000",
                                                     "1.00000000 2.00000000 3.10000000", 1)
        (root / "eval.xyz").write_text(text)
        with redirect_stdout(io.StringIO()) as out:
            rc = m.main([str(root / "eval.xyz"), str(root / "frames.xyz"), str(root / "out")])
        self.assertEqual(rc, 1)
        self.assertIn("positions differ", out.getvalue())
        self.assertFalse((root / "out" / "verdict.json").exists())


if __name__ == "__main__":
    unittest.main()
