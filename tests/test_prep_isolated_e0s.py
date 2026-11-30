"""Tests for scripts/prep_isolated_e0s.py (stdlib only)."""
import json
import unittest

from helpers import TempRepo, run  # noqa: F401  (helpers puts scripts/ on sys.path)

import prep_mace_train as pm
import prep_isolated_e0s as p

TPL = """&GLOBAL
  PROJECT rqz
  RUN_TYPE MD
&END GLOBAL
&FORCE_EVAL
  &DFT
    WFN_RESTART_FILE_NAME /x/chute.wfn
    BASIS_SET_FILE_NAME BASIS_MOLOPT
    UKS TRUE
    CHARGE 0
    MULTIPLICITY 41
    &SCF
      SCF_GUESS RESTART
      EPS_SCF 1.0E-6
    &END SCF
    &PRINT
      &MULLIKEN ON
      &END MULLIKEN
    &END PRINT
  &END DFT
  &SUBSYS
    &CELL
      ABC 10.087 10.087 36.002
    &END CELL
    &COORD
      @INCLUDE COORD.inc
    &END COORD
    &KIND Fe2
      ELEMENT Fe
      POTENTIAL GTH-PBE-q16
    &END KIND
    &KIND Fe3
      ELEMENT Fe
      POTENTIAL GTH-PBE-q16
      &DFT_PLUS_U on
        U_MINUS_J [eV] 6.0
      &END DFT_PLUS_U
    &END KIND
    &KIND Na
      POTENTIAL GTH-PBE-q9
    &END KIND
  &END SUBSYS
&END FORCE_EVAL
&MOTION
  &MD
    STEPS 13
    &REFTRAJ
      TRAJ_FILE_NAME pool_lote.xyz
      LAST_SNAPSHOT 13
    &END REFTRAJ
  &END MD
&END MOTION
"""


class InputTest(unittest.TestCase):
    def test_only_planned_lines_change(self):
        t = p.atom_input(TPL, "Fe3", 5, 15.0, (7.5, 7.5, 7.5), "x")
        rem, add = p.check_changes(TPL, t, "Fe3", "x")
        self.assertIn("    MULTIPLICITY 5", t)
        self.assertIn("      SCF_GUESS ATOMIC", t)
        self.assertIn("        PRINT_GOP T", t)
        self.assertIn("      ABC 15.0 15.0 15.0", t)
        self.assertIn("      Fe3 7.5000000000 7.5000000000 7.5000000000", t)
        self.assertIn("U_MINUS_J [eV] 6.0", t)                  # the Fe3 block, verbatim
        self.assertNotIn("&KIND Fe2", t)
        self.assertNotIn("&KIND Na", t)
        self.assertNotIn("WFN_RESTART", t)
        self.assertIn("    CHARGE 0", t)
        self.assertEqual(len(rem), 8)
        self.assertEqual(len(add), 8)

    def test_unplanned_change_is_refused(self):
        t = p.atom_input(TPL, "Na", 2, 15.0, (7.5, 7.5, 7.5), "x")
        with self.assertRaisesRegex(pm.PrepError, "unplanned"):
            p.check_changes(TPL, t.replace("EPS_SCF 1.0E-6", "EPS_SCF 1.0E-5"), "Na", "x")

    def test_scf_replacements(self):
        tpl = TPL.replace("      EPS_SCF 1.0E-6\n", "      EPS_SCF 1.0E-6\n      &OT\n        MINIMIZER DIIS\n      &END OT\n")
        scf = [("        MINIMIZER DIIS", "        MINIMIZER CG\n        LINESEARCH 3PNT")]
        t = p.atom_input(tpl, "Na", 2, 15.0, (7.5, 7.5, 7.5), "x", scf)
        self.assertIn("        MINIMIZER CG\n        LINESEARCH 3PNT\n", t)
        rem, add = p.check_changes(tpl, t, "Na", "x", scf)
        self.assertIn("        LINESEARCH 3PNT", add)
        with self.assertRaisesRegex(pm.PrepError, "unplanned"):
            p.check_changes(tpl, t, "Na", "x")                  # without the pairs: refused
        with self.assertRaisesRegex(pm.PrepError, "0 matches"):
            p.atom_input(tpl, "Na", 2, 15.0, (7.5, 7.5, 7.5), "x", [("  NOPE", "  X")])

    def test_missing_kind_or_line(self):
        with self.assertRaisesRegex(pm.PrepError, "no &KIND"):
            p.atom_input(TPL, "O", 3, 15.0, (7.5, 7.5, 7.5), "x")
        with self.assertRaisesRegex(pm.PrepError, "CHARGE 0"):
            p.atom_input(TPL.replace("CHARGE 0", "CHARGE 1"), "Na", 2, 15.0, (1, 1, 1), "x")


class PrepareTest(unittest.TestCase):
    def setUp(self):
        self.t = TempRepo().__enter__()
        tdir = self.t.ext / "tpl"
        tdir.mkdir()
        (tdir / "relabel.inp").write_text(TPL)
        for f in p.DATA_FILES:
            (tdir / f).write_text(f + " data\n")
        cfg = {"description": "t", "template": str(tdir / "relabel.inp"),
               "template_sha256": pm.sha256(tdir / "relabel.inp"), "boxes_A": [15.0, 18.0],
               "atoms": {"Na": {"element": "Na", "kind": "Na", "multiplicities": [2],
                                "report_only": False},
                         "Fe": {"element": "Fe", "kind": "Fe2", "multiplicities": [5, 3],
                                "report_only": False}},
               "time": "01:00:00",
               "slurm": {"partition": "EPYC_9734", "nodelist": "n12", "ntasks": 96,
                         "cpus_per_task": 1, "layout_source": "t"}}
        (self.t.repo / "configs").mkdir()
        (self.t.repo / "configs" / "e0.json").write_text(json.dumps(cfg))
        (self.t.repo / "runs").mkdir()
        run(["git", "add", "-A"], self.t.repo)
        run(["git", "commit", "-q", "-m", "init"], self.t.repo)
        self.mcfg = {"partitions": ["EPYC_9734"], "modules": {"cp2k": "cp2k/x"}}

    def tearDown(self):
        self.t.__exit__(None, None, None)

    def prep(self, name, shift=None):
        return p.prepare(self.t.repo, "configs/e0.json", name, na_shift_from=shift,
                         machine="neumann", mcfg=self.mcfg)

    def test_writes_points_and_job(self):
        out, info = self.prep("e0")
        self.assertEqual([x["dir"] for x in info["points"]],
                         ["Na-m2-L15", "Fe-m5-L15", "Fe-m3-L15", "Na-m2-L18", "Fe-m5-L18", "Fe-m3-L18"])
        self.assertIn("Fe 9.0000000000 9.0000000000 9.0000000000",
                      (out / "Fe-m5-L18" / "pool.xyz").read_text())
        self.assertTrue((out / "Na-m2-L15" / "BASIS_MOLOPT").is_symlink())
        job = (out / "job.sh").read_text()
        self.assertIn("for d in Na-m2-L15 Fe-m5-L15", job)
        self.assertIn("module load cp2k/x", job)
        self.assertIn("prep_isolated_e0s.py", job)
        with self.assertRaisesRegex(pm.PrepError, "exists"):
            self.prep("e0")

    def test_na_shift_reads_the_grid(self):
        out, info = self.prep("e0")
        (out / "Na-m2-L15" / "relabel.out").write_text(
            " PW_GRID| Information for grid number                                     1\n"
            " PW_GRID|   Bounds   1           -120       119                Points:   240\n")
        out2, info2 = self.prep("e0-shift", shift=str(out / "Na-m2-L15"))
        pt = info2["points"][0]
        self.assertEqual(pt["dir"], "Na-m2-L15-xshift")
        self.assertEqual(pt["grid_points"], 240)
        self.assertAlmostEqual(pt["shift_x_A"], 15.0 / 240 / 2)
        self.assertIn("Na {:.10f} 7.5000000000".format(7.5 + 15.0 / 480),
                      (out2 / pt["dir"] / "pool.xyz").read_text())

    def test_restart_from_a_previous_stage(self):
        cfg = json.loads((self.t.repo / "configs" / "e0.json").read_text())
        for name, box in (("a", 15.0), ("b", 18.0)):
            c = dict(cfg, boxes_A=[box])
            (self.t.repo / "configs" / (name + ".json")).write_text(json.dumps(c))
        run(["git", "add", "-A"], self.t.repo)
        run(["git", "commit", "-q", "-m", "stages"], self.t.repo)
        src, _ = p.prepare(self.t.repo, "configs/a.json", "A", machine="neumann", mcfg=self.mcfg)
        for d in ("Na-m2-L15", "Fe-m5-L15", "Fe-m3-L15"):
            (src / d / "relabel.out").write_text("x\n **** PROGRAM ENDED ****\n")
            (src / d / "rqz-RESTART.wfn").write_bytes(d.encode())
        out, info = p.prepare(self.t.repo, "configs/b.json", "B", machine="neumann",
                              mcfg=self.mcfg, restart_from=str(src))
        inp = (out / "Fe-m3-L18" / "relabel.inp").read_text()
        self.assertIn("    WFN_RESTART_FILE_NAME seed.wfn", inp)
        self.assertIn("      SCF_GUESS RESTART", inp)
        self.assertEqual((out / "Fe-m3-L18" / "seed.wfn").read_bytes(), b"Fe-m3-L15")
        self.assertIn("restart_from", info["points"][0])
        (src / "Na-m2-L15" / "rqz-RESTART.wfn").unlink()
        with self.assertRaisesRegex(pm.PrepError, "missing or empty"):
            p.prepare(self.t.repo, "configs/b.json", "B2", machine="neumann", mcfg=self.mcfg,
                      restart_from=str(src))

    def test_na_shift_grid_from_a_probe(self):
        out, info = self.prep("e0")
        (out / "Na-m2-L15" / "relabel.out").write_text("no grid at PRINT_LEVEL LOW\n")
        with self.assertRaisesRegex(pm.PrepError, "no grid points"):
            self.prep("e0-s1", shift=str(out / "Na-m2-L15"))
        probe = self.t.ext / "probe.out"
        probe.write_text(
            " PW_GRID| Information for grid number                                     1\n"
            " PW_GRID|   Bounds   1           -120       119                Points:   240\n")
        out2, info2 = p.prepare(self.t.repo, "configs/e0.json", "e0-s2",
                                na_shift_from=str(out / "Na-m2-L15"), grid_from=str(probe),
                                machine="neumann", mcfg=self.mcfg)
        self.assertEqual(info2["points"][0]["grid_points"], 240)
        self.assertTrue((out2 / "grid_probe.out").is_file())

    def test_template_checksum(self):
        cfg = json.loads((self.t.repo / "configs" / "e0.json").read_text())
        cfg["template_sha256"] = "0" * 64
        (self.t.repo / "configs" / "e0.json").write_text(json.dumps(cfg))
        run(["git", "commit", "-q", "-am", "bad"], self.t.repo)
        with self.assertRaisesRegex(pm.PrepError, "sha256"):
            self.prep("e0")


if __name__ == "__main__":
    unittest.main()
