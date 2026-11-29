"""Tests for scripts/prep_na_model_check.py (stdlib only)."""
import json
import unittest

from helpers import TempRepo, run  # noqa: F401  (helpers puts scripts/ on sys.path)

import prep_mace_train as pm
import prep_na_translation as pt
import prep_na_model_check as p

ATOMS = [("Fe", 1.0, 2.0, 3.0), ("Na", 4.0, 5.0, 6.0)]
F_HA = [(0.01, -0.02, 0.003), (-0.01, 0.02, -0.003)]          # legacy, Ha/bohr
C_HA = [(0.011, -0.021, 0.004), (-0.011, 0.021, -0.004)]      # q9-c2000, Ha/bohr
SPIN = 4.5


def out_text(e_ha, total=1.0, converged=True):
    return """ Mulliken Population Analysis
 #  Atom  Element  Kind  Atomic population (alpha,beta) Net charge  Spin moment
      1     Fe       1         9.9     5.4     0.6     {spin:.6f}
      2     Na       2         4.5     4.5     1.0     0.000000
 # Total charge and spin      1.0   1.0    0.0   {total:.6f}
     1 OT DIIS     0.50E-01    1.5     0.00000060     -1.0 -1.0
  {status}
 ENERGY| Total FORCE_EVAL ( QS ) energy [a.u.]:            {e:.12f}
 **** PROGRAM ENDED ****
""".format(spin=SPIN, total=total, e=e_ha, status="outer SCF loop converged in   1 iterations"
           if converged else "SCF run NOT converged")


def xyz(rows, fmt="{:.10f}"):
    return "{}\n c\n{}\n".format(len(rows), "\n".join(
        " ".join([r[0]] + [fmt.format(v) for v in r[1:]]) for r in rows))


class PrepTest(unittest.TestCase):
    def setUp(self):
        self.t = TempRepo().__enter__()
        run(["git", "add", "-A"], self.t.repo)
        run(["git", "commit", "-q", "-m", "init"], self.t.repo)
        ext = self.t.ext
        self.run_dir = ext / "run"
        ids = ["f01", "f02"]
        info = {"commit": "abc", "forces_file": "rqz-frc-1.xyz",
                "settings": {"q9-c2000": {"frames": ids}},
                "frames": [{"id": i, "i": 2 * k + 1, "stratum": ["EQ", "TS"][k],
                            "config_type": "interface_longa", "grupo": "g:{}".format(k),
                            "legacy_E_eV": -100.0 - k, "legacy_fe_spins": {"1": SPIN}}
                           for k, i in enumerate(ids)]}
        self.run_dir.mkdir()
        (self.run_dir / "run_info.json").write_text(json.dumps(info))
        for k, i in enumerate(ids):
            d = self.run_dir / "q9-c2000" / i
            d.mkdir(parents=True)
            (d / "pool.xyz").write_text(xyz(ATOMS))
            (d / "ref_frc.xyz").write_text(xyz([(a[0],) + f for a, f in zip(ATOMS, F_HA)]))
            (d / "rqz-frc-1.xyz").write_text(xyz([(a[0],) + f for a, f in zip(ATOMS, C_HA)]))
            (d / "relabel.inp").write_text("&DFT\n  MULTIPLICITY 2\n&END DFT\n")
            (d / "relabel.out").write_text(out_text(-3.0 - k))
        self.legacy = ext / "todos.xyz"
        frames = []
        for n in range(1, 5):                     # frames 1 and 3 are f01 and f02
            e = -100.0 - (n - 1) // 2 if n % 2 else -999.0
            head = ('Lattice="10 0 0 0 10 0 0 0 10" Properties=species:S:1:pos:R:3:REF_forces:R:3 '
                    'REF_energy={:.8f} config_type=interface_longa grupo=g pbc="T T T"').format(e)
            rows = [" ".join([a[0]] + ["{:.8f}".format(v) for v in a[1:]] +
                             ["{:.8f}".format(v * pt.HA_BOHR_TO_EV_A) for v in f])
                    for a, f in zip(ATOMS, F_HA)]
            frames.append("2\n{}\n{}\n".format(head, "\n".join(rows)))
        self.legacy.write_text("".join(frames))
        self.sums = ext / "consolidado.sha256"
        self.sums.write_text("{}  todos.xyz\n".format(pm.sha256(self.legacy)))
        self.out = ext / "out"

    def tearDown(self):
        self.t.__exit__(None, None, None)

    def prep(self):
        return p.prepare(self.t.repo, self.run_dir, self.legacy, self.sums, self.out)

    def test_writes_frames_with_both_labels(self):
        out, meta = self.prep()
        text = (out / "frames.xyz").read_text().splitlines()
        self.assertEqual(len(text), 2 * 4)
        self.assertIn("Properties=species:S:1:pos:R:3:REF_forces:R:3:C2K_forces:R:3", text[1])
        self.assertIn("check_id=f01 stratum=EQ", text[1])
        self.assertIn("C2K_energy={:.8f}".format(-3.0 * 27.211386245988), text[1])
        na = text[3].split()
        self.assertEqual(na[0], "Na")
        self.assertAlmostEqual(float(na[7]), -0.011 * pt.HA_BOHR_TO_EV_A, places=6)
        self.assertEqual([f["id"] for f in meta["frames"]], ["f01", "f02"])
        self.assertEqual(len(meta["commit"]), 40)
        sums = pm.verify_sums(out / "SHA256SUMS", out)
        self.assertEqual(len(sums), 2)

    def test_refusals(self):
        self.sums.write_text("{}  todos.xyz\n".format("0" * 64))
        with self.assertRaisesRegex(pm.PrepError, "sha256"):
            self.prep()
        self.sums.write_text("{}  todos.xyz\n".format(pm.sha256(self.legacy)))
        d = self.run_dir / "q9-c2000" / "f02"
        (d / "pool.xyz").write_text(xyz([ATOMS[0], ("Na", 4.0, 5.0, 6.1)]))
        with self.assertRaisesRegex(pm.PrepError, "positions differ"):
            self.prep()
        (d / "pool.xyz").write_text(xyz(ATOMS))
        (d / "ref_frc.xyz").write_text(xyz([(a[0],) + f for a, f in zip(ATOMS, C_HA)]))
        with self.assertRaisesRegex(pm.PrepError, "legacy forces differ"):
            self.prep()
        (d / "ref_frc.xyz").write_text(xyz([(a[0],) + f for a, f in zip(ATOMS, F_HA)]))
        (self.t.repo / "untracked.txt").write_text("x")
        with self.assertRaisesRegex(pm.PrepError, "not clean"):
            self.prep()

    def test_frames_failing_the_state_test_are_dropped(self):
        d = self.run_dir / "q9-c2000" / "f02"
        (d / "relabel.out").write_text(out_text(-4.0, total=1.5))
        out, meta = self.prep()
        self.assertEqual(meta["dropped"], ["f02"])
        self.assertEqual(len((out / "frames.xyz").read_text().splitlines()), 4)

    def test_legacy_energy_must_match(self):
        info = json.loads((self.run_dir / "run_info.json").read_text())
        info["frames"][0]["legacy_E_eV"] = -100.5
        (self.run_dir / "run_info.json").write_text(json.dumps(info))
        with self.assertRaisesRegex(pm.PrepError, "REF_energy"):
            self.prep()


if __name__ == "__main__":
    unittest.main()
