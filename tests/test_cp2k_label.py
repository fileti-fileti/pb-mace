"""src/cp2k_label.py: CP2K qz label inputs from a frame set and the legacy templates."""
import copy
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("cp2k_label", str(ROOT / "src" / "cp2k_label.py"))
cl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cl)

LABEL = """&GLOBAL
  PROJECT rqz
  RUN_TYPE MD
&END GLOBAL
&FORCE_EVAL
  &DFT
    WFN_RESTART_FILE_NAME /legacy/base/chute.wfn
    BASIS_SET_FILE_NAME BASIS_MOLOPT
    MULTIPLICITY 6
    &SCF
      SCF_GUESS RESTART
      MAX_SCF 100
      &OUTER_SCF
        MAX_SCF 10
      &END OUTER_SCF
    &END SCF
    &XC
      &PAIR_POTENTIAL
        PARAMETER_FILE_NAME dftd3.dat
      &END PAIR_POTENTIAL
    &END XC
  &END DFT
  &SUBSYS
    &CELL
      ABC 10.087 10.087 36.002
    &END CELL

    &COORD
      @INCLUDE COORD.inc
    &END COORD
    &KIND Fe2
    &END KIND
    &KIND Fe3
    &END KIND
    &KIND C
    &END KIND
    &KIND N
    &END KIND
    &KIND O
    &END KIND
    &KIND H
    &END KIND
  &END SUBSYS
&END FORCE_EVAL
&MOTION
  &MD
    ENSEMBLE REFTRAJ
    STEPS 13

    &REFTRAJ
      TRAJ_FILE_NAME pool_lote.xyz
      FIRST_SNAPSHOT 1
      LAST_SNAPSHOT 13
    &END REFTRAJ
  &END MD
&END MOTION
"""
PREP = (LABEL.split("&MOTION")[0]
        .replace("PROJECT rqz", "PROJECT prep").replace("RUN_TYPE MD", "RUN_TYPE ENERGY_FORCE")
        .replace("    WFN_RESTART_FILE_NAME /legacy/base/chute.wfn\n", "")
        .replace("SCF_GUESS RESTART", "SCF_GUESS ATOMIC"))
KINDS = "  Fe3     0.000000     0.000000     0.000000\n  Fe2     5.0 0.0 0.0\n" \
        "  C 1.9 0.0 0.0\n  N 3.1 0.0 0.0\n"
HEAD = "\t".join(cl.dc.MANIFEST_HEAD)


def frame(n_extra, cz, dx):
    atoms = ["Fe {:.6f} 0.000000 0.000000".format(dx), "Fe 5.000000 0.000000 0.000000",
             "C 1.900000 0.000000 0.000000", "N 3.100000 0.000000 0.000000"]
    atoms += ["O 2.000000 2.000000 2.000000", "H 2.900000 2.000000 2.000000",
              "H 2.000000 2.900000 2.000000"][:n_extra]
    head = ('Lattice="10.087000 0.0 0.0 0.0 10.087000 0.0 0.0 0.0 {:.6f}" '
            'Properties=species:S:1:pos:R:3 config_type=dc1_A_Fe-Na pbc="T T T"'.format(cz))
    return [str(len(atoms)), head] + atoms


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def fixture(t):
    leg = t / "legacy"
    (leg / "base").mkdir(parents=True)
    (leg / "label.inp").write_text(LABEL)
    (leg / "prep.inp").write_text(PREP)
    (leg / "base" / "COORD.inc").write_text(KINDS)
    (leg / "base" / "BASIS_MOLOPT").write_text("basis\n")
    (leg / "base" / "POTENTIAL").write_text("potential\n")
    big = t / "big"
    big.mkdir()
    (big / "dftd3.dat").write_text("d3\n")
    (big / "chute.wfn").write_bytes(b"\0wfn")
    s = t / "set"
    s.mkdir()
    frames = [frame(0, 36.002, 0.0), frame(0, 36.002, 0.1), frame(3, 50.294652, 0.2)]
    (s / "frames.xyz").write_text("\n".join(x for f in frames for x in f) + "\n")
    rows = [[str(i)] + ["x"] * 13 + [f[0]] for i, f in zip((10, 11, 20), frames)]
    (s / "manifest.tsv").write_text("\n".join([HEAD] + ["\t".join(r) for r in rows]) + "\n")
    (s / "SHA256SUMS").write_text("{}  frames.xyz\n{}  manifest.tsv\n".format(
        sha(s / "frames.xyz"), sha(s / "manifest.tsv")))
    cfg = {"description": "test", "set_dir": "set", "legacy_dir": "legacy",
           "label_template": "label.inp", "prep_template": "prep.inp",
           "kinds": "base/COORD.inc", "copy": ["base/BASIS_MOLOPT", "base/POTENTIAL"],
           "d3_parameters": {"path": "big/dftd3.dat", "sha256": sha(big / "dftd3.dat")},
           "chute_wfn": {"path": "big/chute.wfn", "sha256": sha(big / "chute.wfn")},
           "gate": {"f3min": 3.9, "f2max": 0.7},
           "blocks": [{"name": "f267", "indices": [10, 11], "guess": "chute"},
                      {"name": "f411", "indices": [20], "guess": "prep"}],
           "job": {"name": "pilot", "partition": "batch", "node": "n11", "ntasks": 96,
                   "time": "24:00:00"}}
    return cfg


def load(t, cfg):
    p = t / "cfg.json"
    p.write_text(json.dumps(cfg))
    return cl.load_config(str(p), str(t))


def build(t, cfg, out="out"):
    return cl.build(load(t, cfg), str(t / out), "cp2k/test", ["batch"], commit="c0ffee")


class BuildTest(unittest.TestCase):
    def test_build(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            info = build(t, fixture(t))
            out = t / "out"
            d3 = os.path.abspath(str(t / "big" / "dftd3.dat"))
            chute = os.path.abspath(str(t / "big" / "chute.wfn"))
            a = (out / "f267" / "relabel.inp").read_text().splitlines()
            changed = [(x, y) for x, y in zip(LABEL.splitlines(), a) if x != y]
            self.assertEqual(len(a), len(LABEL.splitlines()))
            self.assertEqual([y.strip() for _, y in changed], [
                "WFN_RESTART_FILE_NAME " + chute,
                "PARAMETER_FILE_NAME " + d3,
                "ABC 10.087000 10.087000 36.002000",
                "STEPS 2", "LAST_SNAPSHOT 2"])
            self.assertEqual((out / "f267" / "COORD.inc").read_text(),
                             "  Fe3  0.000000 0.000000 0.000000\n"
                             "  Fe2  5.000000 0.000000 0.000000\n"
                             "  C    1.900000 0.000000 0.000000\n"
                             "  N    3.100000 0.000000 0.000000\n")
            pool = (out / "f267" / "pool_lote.xyz").read_text().splitlines()
            self.assertEqual(pool[:3], ["4", " i = 1", "Fe 0.000000 0.000000 0.000000"])
            self.assertEqual(pool[6:9], ["4", " i = 2", "Fe 0.100000 0.000000 0.000000"])
            self.assertEqual((out / "f267" / "indices.txt").read_text(), "10\n11\n")
            self.assertEqual((out / "f267" / "BASIS_MOLOPT").read_text(), "basis\n")
            self.assertFalse((out / "f267" / "prep.inp").exists())

            b = (out / "f411" / "relabel.inp").read_text()
            self.assertIn("    WFN_RESTART_FILE_NAME prep-RESTART.wfn\n", b)
            self.assertIn("      ABC 10.087000 10.087000 50.294652\n", b)
            p = (out / "f411" / "prep.inp").read_text()
            self.assertIn("SCF_GUESS ATOMIC", p)
            self.assertIn("      ABC 10.087000 10.087000 50.294652\n", p)
            self.assertIn("PARAMETER_FILE_NAME " + d3 + "\n", p)
            kinds = [x.split()[0] for x in (out / "f411" / "COORD.inc").read_text().splitlines()]
            self.assertEqual(kinds, ["Fe3", "Fe2", "C", "N", "O", "H", "H"])

            job = (out / "job.sbatch").read_text()
            for s in ("#SBATCH -p batch", "#SBATCH -w n11", "#SBATCH -n 96",
                      "#SBATCH --mem=0\n",
                      "#SBATCH --time=24:00:00", "module load cp2k/test",
                      "cd $RUN/f267 && run_cp2k relabel.inp relabel.out\n",
                      "cd $RUN/f411 && run_cp2k prep.inp prep.out && ended prep.out && "
                      "run_cp2k relabel.inp relabel.out\n"):
                self.assertIn(s, job)
            subprocess.run(["bash", "-n", str(out / "job.sbatch")], check=True)

            self.assertEqual([(x["name"], x["n_fe3"], x["n_fe2"], x["multiplicity"], x["n_atoms"])
                              for x in info["blocks"]],
                             [("f267", 1, 1, 6, 4), ("f411", 1, 1, 6, 7)])
            saved = json.loads((out / "run_info.json").read_text())
            self.assertEqual(saved["commit"], "c0ffee")
            self.assertEqual(saved["gate"], {"f3min": 3.9, "f2max": 0.7})
            self.assertEqual(saved["outer_max_scf"], {})
            self.assertEqual(saved["blocks"][1]["sha256"]["prep.inp"], sha(out / "f411" / "prep.inp"))


class RefuseTest(unittest.TestCase):
    def refuses(self, change, text):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            cfg = fixture(t)
            cfg = change(t, cfg) or cfg
            with self.assertRaises((cl.LabelError, cl.dc.FramesError)) as e:
                build(t, cfg)
            self.assertIn(text, str(e.exception))

    def test_kind_order(self):
        def f(t, cfg):
            (t / "legacy" / "base" / "COORD.inc").write_text(
                "  Fe3 0 0 0\n  Fe2 5 0 0\n  N 1 0 0\n  C 3 0 0\n")
        self.refuses(f, "do not start with")

    def test_multiplicity(self):
        def f(t, cfg):
            p = t / "legacy" / "label.inp"
            p.write_text(p.read_text().replace("MULTIPLICITY 6", "MULTIPLICITY 11"))
        self.refuses(f, "MULTIPLICITY 11 != 5 x 1 Fe3 + 1")

    def test_kind_without_kind_section(self):
        def f(t, cfg):
            p = t / "legacy" / "prep.inp"
            p.write_text(p.read_text().replace("    &KIND H\n    &END KIND\n", ""))
        self.refuses(f, "['H'] have no &KIND")

    def test_key_twice(self):
        def f(t, cfg):
            p = t / "legacy" / "label.inp"
            p.write_text(p.read_text().replace("STEPS 13", "STEPS 13\n    STEPS 13"))
        self.refuses(f, "2 lines match")

    def test_bad_sha256(self):
        def f(t, cfg):
            (t / "big" / "dftd3.dat").write_text("other\n")
        self.refuses(f, "sha256 differs from the config")

    def test_set_tampered(self):
        def f(t, cfg):
            with open(str(t / "set" / "frames.xyz"), "a") as fh:
                fh.write("\n")
        self.refuses(f, "sha256 differs from SHA256SUMS")

    def test_partition(self):
        def f(t, cfg):
            cfg["job"]["partition"] = "EPYC_9734"
        self.refuses(f, "not in this machine's partitions")

    def test_prep_names_restart(self):
        def f(t, cfg):
            p = t / "legacy" / "prep.inp"
            p.write_text(p.read_text().replace("  &DFT\n", "  &DFT\n    WFN_RESTART_FILE_NAME x\n"))
        self.refuses(f, "must not name a restart file")

    def test_share_node(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            cfg = fixture(t)
            cfg["job"]["share_node"] = True
            build(t, cfg)
            job = (t / "out" / "job.sbatch").read_text()
            self.assertNotIn("--mem", job)
            self.assertIn("#SBATCH --cpus-per-task=1\n#SBATCH --time=24:00:00\n", job)
            subprocess.run(["bash", "-n", str(t / "out" / "job.sbatch")], check=True)

    def test_outer_max_scf(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            cfg = fixture(t)
            cfg["outer_max_scf"] = {"label": 4, "prep": 6}
            build(t, cfg)
            out = t / "out"
            for name, tmpl, n in (("f267/relabel.inp", LABEL, 4), ("f411/relabel.inp", LABEL, 4),
                                  ("f411/prep.inp", PREP, 6)):
                a = (out / name).read_text()
                self.assertIn("      MAX_SCF 100\n      &OUTER_SCF\n        MAX_SCF {}\n"
                              "      &END OUTER_SCF\n".format(n), a)
                self.assertEqual(len(a.splitlines()), len(tmpl.splitlines()))
            saved = json.loads((out / "run_info.json").read_text())
            self.assertEqual(saved["outer_max_scf"], {"label": 4, "prep": 6})

    def test_outer_max_scf_needs_one_section(self):
        def f(t, cfg):
            cfg["outer_max_scf"] = {"label": 4}
            p = t / "legacy" / "label.inp"
            p.write_text(p.read_text().replace("      &OUTER_SCF\n        MAX_SCF 10\n"
                                               "      &END OUTER_SCF\n", ""))
        self.refuses(f, "0 &OUTER_SCF sections, need 1")

    def test_outdir_exists(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            cfg = fixture(t)
            (t / "out").mkdir()
            with self.assertRaises(cl.LabelError):
                build(t, cfg)


class ConfigTest(unittest.TestCase):
    def test_config_refusals(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            base = fixture(t)
            for change in (lambda c: c.update(extra=1),
                           lambda c: c["blocks"][0].update(guess="atomic"),
                           lambda c: c["blocks"][1].update(indices=[11]),
                           lambda c: c["job"].update(ntasks=0),
                           lambda c: c["job"].update(share_node="yes"),
                           lambda c: c["gate"].pop("f2max"),
                           lambda c: c.update(outer_max_scf={}),
                           lambda c: c.update(outer_max_scf={"inner": 4}),
                           lambda c: c.update(outer_max_scf={"label": 0}),
                           lambda c: c.update(outer_max_scf={"label": True}),
                           lambda c: c.update(outer_max_scf=4)):
                cfg = copy.deepcopy(base)
                change(cfg)
                with self.assertRaises(cl.LabelError):
                    load(t, cfg)


if __name__ == "__main__":
    unittest.main()
