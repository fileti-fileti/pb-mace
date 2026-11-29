"""Tests for src/isolated_e0s.py (stdlib only)."""
import importlib.util
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("isolated_e0s", str(ROOT / "src" / "isolated_e0s.py"))
e = importlib.util.module_from_spec(spec)
spec.loader.exec_module(e)


def out_text(el, e_ha, total, converged=True):
    return """ CP2K| version string:                                          CP2K version 2024.1
                     Mulliken Population Analysis
 #  Atom  Element  Kind  Atomic population (alpha,beta) Net charge  Spin moment
      1     {el}       1         5.0     1.0     0.0     {s:.6f}
 # Total charge and spin      5.0   1.0    0.0   {s:.6f}
     1 OT DIIS     0.50E-01    1.5     0.00000060     -1.0 -1.0
  {status}
 ENERGY| Total FORCE_EVAL ( QS ) energy [a.u.]:            {e:.12f}
 CP2K                                 1  1.0    0.012    0.031  10.0  10.0
 **** PROGRAM ENDED ****
""".format(el=el, s=total, e=e_ha, status="outer SCF loop converged in   1 iterations"
           if converged else "SCF run NOT converged")


class Run(object):
    """Synthetic run: energies {(atom, mult, box): Ha}; spins/conv overrides."""

    def __init__(self, root, energies, spins=None, unconv=(), shift=None):
        self.root, self.energies = Path(root), energies
        self.spins, self.unconv, self.shift = spins or {}, set(unconv), shift

    def write(self):
        el = {"H": "H", "Fe": "Fe", "FeU": "Fe", "Na": "Na"}
        pts = []
        for (atom, m, box), en in sorted(self.energies.items()):
            d = "{}-m{}-L{:g}".format(atom, m, box)
            pts.append({"dir": d, "atom": atom, "element": el[atom], "kind": atom,
                        "multiplicity": m, "box_A": box, "report_only": atom == "FeU",
                        "shift_x_A": 0.0})
        if self.shift is not None:
            pts.append({"dir": "Na-m2-L15-xshift", "atom": "Na", "element": "Na", "kind": "Na",
                        "multiplicity": 2, "box_A": 15.0, "report_only": False,
                        "shift_x_A": 0.03, "grid_points": 240})
        self.root.mkdir(parents=True, exist_ok=True)
        (self.root / "run_info.json").write_text(json.dumps(
            {"commit": "abc", "template": "t", "template_sha256": "s", "module": "m",
             "forces_file": "rqz-frc-1.xyz", "points": pts}))
        for pt in pts:
            d = self.root / pt["dir"]
            d.mkdir(exist_ok=True)
            m = pt["multiplicity"]
            key = (pt["atom"], m, pt["box_A"])
            en = self.shift if pt["shift_x_A"] else self.energies[key]
            (d / "relabel.inp").write_text("    MULTIPLICITY {}\n".format(m))
            (d / "relabel.out").write_text(out_text(
                pt["element"], en, self.spins.get(key, m - 1.0), key not in self.unconv))
            (d / "rqz-frc-1.xyz").write_text("1\n i = 1\n {} 0.0 0.0 0.0\n".format(pt["element"]))
        return self.root


def base():
    return {("H", 2, 15.0): -0.5, ("H", 2, 18.0): -0.5,
            ("Fe", 5, 15.0): -120.0, ("Fe", 5, 18.0): -120.00001, ("Fe", 3, 15.0): -119.9,
            ("Fe", 3, 18.0): -119.9, ("FeU", 5, 15.0): -119.5, ("FeU", 5, 18.0): -119.5,
            ("Na", 2, 15.0): -47.0, ("Na", 2, 18.0): -47.0}


class E0Test(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def run_main(self, runs):
        with redirect_stdout(io.StringIO()):
            rc = e.main([str(r) for r in runs] + ["--out", str(self.d / "out")])
        return rc, json.loads((self.d / "out" / "E0s.json").read_text()), \
            json.loads((self.d / "out" / "info.json").read_text())

    def test_lowest_multiplicity_at_the_largest_box(self):
        r = Run(self.d / "run", base(), shift=-47.0 + 0.0001).write()
        rc, e0, info = self.run_main([r])
        self.assertEqual(sorted(e0), ["1", "11", "26"])            # FeU is report-only
        self.assertAlmostEqual(e0["26"], -120.00001 * e.HA_TO_EV, places=9)
        c = info["choice"]["Fe"]
        self.assertEqual((c["ok"], c["multiplicity"]), (True, 5))
        self.assertAlmostEqual(c["box_check_meV"], -0.00001 * e.HA_TO_EV * 1000, places=6)
        self.assertTrue(info["choice"]["FeU"]["report_only"])
        self.assertAlmostEqual(info["na_shift"][0]["dE_meV"], 0.0001 * e.HA_TO_EV * 1000, places=6)
        self.assertIn("Mulliken", [p for p in info["points"] if p["dir"] == "Fe-m5-L18"][0]["mulliken"])
        self.assertEqual(len((self.d / "out" / "SHA256SUMS").read_text().splitlines()), 2)

    def test_box_dependence_fails_the_element(self):
        en = base()
        en[("Na", 2, 18.0)] = -47.0 - 2.0 / (e.HA_TO_EV * 1000)    # 2 meV lower
        rc, e0, info = self.run_main([Run(self.d / "run", en).write()])
        self.assertNotIn("11", e0)
        self.assertIn("box dependence", info["choice"]["Na"]["why"])

    def test_spin_and_convergence_make_a_point_unusable(self):
        en = base()
        en[("Fe", 3, 18.0)] = -121.0                                  # lower, but bad spin
        r = Run(self.d / "run", en, spins={("Fe", 3, 18.0): 2.5}).write()
        rc, e0, info = self.run_main([r])
        self.assertEqual(info["choice"]["Fe"]["multiplicity"], 5)
        self.assertIn("Fe-m3-L18", info["choice"]["Fe"]["not_usable"])
        r2 = Run(self.d / "run2", base(), unconv={("H", 2, 18.0)}).write()
        with redirect_stdout(io.StringIO()):
            e.main([str(r2), "--out", str(self.d / "out2")])
        e02 = json.loads((self.d / "out2" / "E0s.json").read_text())
        self.assertNotIn("1", e02)

    def test_reference_check(self):
        r = Run(self.d / "run", base()).write()
        refs = self.d / "refs.json"
        tol_ha = 0.1 / (e.HA_TO_EV * 1000)
        refs.write_text(json.dumps({"tolerance_meV": 0.1, "points": {
            "Fe-m5-L15": {"energy_Ha": -120.0 - 0.5 * tol_ha, "source": "t"},   # 0.05 meV above: ok
            "Na-m2-L15": {"energy_Ha": -47.0 - 2 * tol_ha, "source": "t"}}}))     # 0.2 meV above: fail
        with redirect_stdout(io.StringIO()):
            e.main([str(r), "--out", str(self.d / "out"), "--references", str(refs)])
        e0 = json.loads((self.d / "out" / "E0s.json").read_text())
        info = json.loads((self.d / "out" / "info.json").read_text())
        self.assertIn("26", e0)
        self.assertNotIn("11", e0)
        self.assertIn("reference check failed", info["choice"]["Na"]["why"])
        self.assertAlmostEqual(info["reference_checks"]["Fe-m5-L15"]["dE_meV"], 0.05, places=6)

    def test_refuses_an_existing_out_dir(self):
        r = Run(self.d / "run", base()).write()
        (self.d / "out").mkdir()
        with redirect_stdout(io.StringIO()):
            self.assertEqual(e.main([str(r), "--out", str(self.d / "out")]), 1)


if __name__ == "__main__":
    unittest.main()
