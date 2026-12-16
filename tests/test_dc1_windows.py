"""src/dc1_windows.py: window inputs (ramp then hold), job, run_info, refusals, analytic bond
restraint across the boundary, dev inputs and the pair-zero/syntax check."""
import argparse
import hashlib
import importlib.util
import json
import sys
import unittest
from pathlib import Path

from helpers import TempRepo, run

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
spec = importlib.util.spec_from_file_location("dc1_windows", str(ROOT / "src" / "dc1_windows.py"))
dw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dw)

LAT = 'Lattice="10.0 0.0 0.0 0.0 10.0 0.0 0.0 0.0 10.0" Properties=species:S:1:pos:R:3'
# Fe 1 is Fe2 (C 2 within 1.5 A across x), Fe 3 is Fe3 (N 4 only); Na 5 and Na 6 are 1.0 A
# apart across the x boundary; Na 7 is far from both.
TRAIN = ("7\n{} config_type=box grupo=box:0 pbc=\"T T T\"\n"
         "Fe 0.5 0.5 0.5\nC 9.0 0.5 0.5\nFe 5.0 5.0 5.0\nN 7.0 5.0 5.0\n"
         "Na 9.5 2.0 2.0\nNa 0.5 2.0 2.0\nNa 5.0 2.0 8.0\n").format(LAT)
ELEMENTS = ["Fe", "C", "Fe", "N", "Na", "Na", "Na"]


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def args(**kw):
    d = dict(config="configs/dc1/t.json", name="b1", partition="gpu", time="04:00:00",
             exclude="", cpus=6)
    d.update(kw)
    return argparse.Namespace(**d)


def dump(forces):
    out = ["ITEM: TIMESTEP", "0", "ITEM: NUMBER OF ATOMS", str(len(forces)),
           "ITEM: BOX BOUNDS pp pp pp", "0 10", "0 10", "0 10", "ITEM: ATOMS id element fx fy fz"]
    out += ["{} {} {:.10f} {:.10f} {:.10f}".format(i + 1, ELEMENTS[i], *f)
            for i, f in enumerate(forces)]
    return "\n".join(out) + "\n"


def traj(steps):
    out = []
    for st in steps:
        out += ["7", " Atoms. Timestep: {}".format(st)]
        out += ["{} 1.000000 1.000000 1.000000".format(e) for e in ELEMENTS]
    return "\n".join(out) + "\n"


def syntax_log(f0, done=True):
    return ("   Step          Time           Temp          PotEng         KinEng         TotEng"
            "         Press          f_wnd    \n"
            "         0   0              350            {0}   0.27           0.27           12.5"
            "           {0}\n       100   0.1            340            1.0            0.2"
            "            1.2            11.0           1.0\n".format(f0)
            + ("Total wall time: 0:00:00\n" if done else ""))


class Dc1WindowsTest(unittest.TestCase):
    def setUp(self):
        self.t = TempRepo().__enter__()
        r, ext = self.t.repo, self.t.ext
        self.store = ext / "store"
        (self.store / "data" / "ds").mkdir(parents=True)
        (self.store / "runs" / "a3").mkdir(parents=True)
        (r / "data").symlink_to(self.store / "data")
        (r / "runs").symlink_to(self.store / "runs")
        (self.store / "data" / "ds" / "train.xyz").write_text(TRAIN)
        (self.store / "data" / "ds.sha256").write_text("{}  train.xyz\n".format(sha(TRAIN)))
        (self.store / "runs" / "a3" / "m-lammps.pt").write_text("lammps model")
        (ext / "lib1").mkdir()
        self.lmp = ext / "lmp"
        self.lmp.write_text("")
        self.cfg = {
            "description": "test", "model": "runs/a3/m-lammps.pt",
            "lammps_ld_library_path": [str(ext / "lib1")],
            "temperature_K": 350.0, "tdamp_fs": 100.0, "seed_base": 6000,
            "masses": {"Fe": 55.845, "C": 12.011, "N": 14.007, "Na": 22.98976928},
            "k": 25.0, "ramp_steps": 500, "hold_steps": 2500,
            "system": {"name": "box", "start": "data/ds/train.xyz", "config_type": "box",
                       "fe2_fe3": [1, 1], "cell": [10.0, 10.0, 10.0], "dt_fs": 1.0,
                       "dump_every": 100},
            "windows": [{"kind": "Na-Na", "pair": [5, 6], "d0": 2.4},
                        {"kind": "Fe-Na", "pair": [1, 6], "d0": 2.5},
                        {"kind": "C-Na", "pair": [2, 5], "d0": 2.0}]}
        self.write_cfg()
        self.mcfg = {"partitions": ["gpu"], "modules": {"lammps": str(self.lmp)}}

    def write_cfg(self):
        r = self.t.repo
        (r / "configs" / "dc1").mkdir(parents=True, exist_ok=True)
        (r / "configs" / "dc1" / "t.json").write_text(json.dumps(self.cfg))
        run(["git", "add", "-A"], r)
        run(["git", "commit", "-qm", "cfg", "--allow-empty"], r)

    def tearDown(self):
        self.t.__exit__(None, None, None)

    def build(self, **kw):
        return dw.build(self.t.repo, "testm", self.mcfg, args(**kw), ldd=False)

    def test_build(self):
        rd = self.build(exclude="node1")
        self.assertEqual(sorted(p.name for p in rd.iterdir() if p.is_dir()),
                         ["CNa-2.00", "FeNa-2.50", "NaNa-2.40"])
        data = (rd / "start.data").read_text().splitlines()
        self.assertIn("7 atoms", data)
        inp = (rd / "NaNa-2.40" / "in.lmp").read_text()
        model = (self.store / "runs/a3/m-lammps.pt").resolve()
        lines = inp.splitlines()
        seq = ["read_data       ../start.data",
               "pair_coeff      * * {} Fe C N Na".format(model),
               "velocity        all create 350.0 6001 mom yes rot no dist gaussian",
               "fix             nvt all nvt temp 350.0 350.0 0.1",
               "fix             wnd all restrain bond 5 6 25.0 25.0 1.000000 2.4",   # ramp
               "fix_modify      wnd energy yes",
               "thermo_style    custom step time temp pe ke etotal press f_wnd",
               "dump            trj all xyz 100 traj.xyz",
               "run             500",
               "unfix           wnd",
               "fix             wnd all restrain bond 5 6 25.0 25.0 2.4 2.4",        # hold
               "fix_modify      wnd energy yes",
               "run             2500"]
        self.assertEqual([l for l in lines if l in seq], seq)       # all present, in order
        self.assertIn("timestep        0.001000", inp)
        self.assertIn("at commit {}".format(run(["git", "rev-parse", "HEAD"], self.t.repo)
                                            .stdout.strip()), inp)
        self.assertIn("fix             wnd all restrain bond 1 6 25.0 25.0 2.121320 2.5",
                      (rd / "FeNa-2.50" / "in.lmp").read_text())
        self.assertIn("velocity        all create 350.0 6003 ",
                      (rd / "CNa-2.00" / "in.lmp").read_text())
        job = (rd / "job.sbatch").read_text()
        for s in ("#SBATCH -p gpu\n", "#SBATCH --exclude=node1\n", "#SBATCH -t 04:00:00\n",
                  "for d in NaNa-2.40 FeNa-2.50 CNa-2.00; do",
                  '(cd "$d" && "$LMP" -in in.lmp -log log.lammps -screen none)',
                  'if [ "$n" -eq 3 ]; then touch DONE', "LMP={}".format(self.lmp)):
            self.assertIn(s, job)
        info = json.loads((rd / "run_info.json").read_text())
        self.assertEqual([(w["dir"], w["r_start"], w["seed"]) for w in info["windows"]],
                         [("NaNa-2.40", 1.0, 6001), ("FeNa-2.50", 2.12132, 6002),
                          ("CNa-2.00", 2.179449, 6003)])
        self.assertEqual(info["system"]["start"]["sha256"], sha(TRAIN))
        self.assertEqual(info["model"]["sha256"], sha("lammps model"))
        self.assertEqual((info["ramp_steps"], info["hold_steps"]), (500, 2500))

    def refused(self, why, change=None, **kw):
        if change:
            change(self.cfg)
            self.write_cfg()
        with self.assertRaisesRegex(dw.pm.PrepError, why, msg=repr(kw)):
            self.build(**kw)

    def test_refusals(self):
        self.refused("not in the testm YAML", partition="other")
        self.refused("run name", name="bad name")
        self.build()
        self.refused("run dir exists")
        (self.t.repo / "untracked.txt").write_text("x")
        self.refused("not clean", name="b2")
        (self.t.repo / "untracked.txt").unlink()
        good = json.loads(json.dumps(self.cfg))
        for why, change in (
                ("are Na-Na, not Fe-Na", lambda c: c["windows"][0].update(kind="Fe-Na")),
                ("id 8 > 7 atoms", lambda c: c["windows"][0].update(pair=[5, 8])),
                ("two different ids", lambda c: c["windows"][0].update(pair=[5, 5])),
                ("half the shortest cell edge", lambda c: c["windows"][0].update(d0=5.0)),
                ("NaNa-2.40 twice", lambda c: c["windows"].append(dict(c["windows"][0]))),
                ("ramp_steps must be a multiple", lambda c: c.update(ramp_steps=550)),
                ("non-empty list", lambda c: c.update(windows=[])),
                ("seed_base integers", lambda c: c.update(seed_base=0)),
                (r"unknown keys \['extra'\]", lambda c: c.update(extra=1)),
                ("system keys must be", lambda c: c["system"].update(replicate=[1, 1, 1])),
                ("Fe2/Fe3 from geometry", lambda c: c["system"].update(fe2_fe3=[2, 0])),
                ("list of paths", lambda c: c.update(lammps_ld_library_path="/lib"))):
            self.cfg = json.loads(json.dumps(good))
            self.refused(why, change, name="b3")

    def test_analytic(self):
        pos = {5: [9.5, 2.0, 2.0], 6: [0.5, 2.0, 2.0]}
        E, F, r = dw.analytic(pos, (10.0, 10.0, 10.0), 5, 6, 25.0, 2.4)
        self.assertAlmostEqual(r, 1.0)
        self.assertAlmostEqual(E, 25.0 * 1.4 ** 2)
        self.assertAlmostEqual(F[5][0], -70.0)       # pushed away from Na 6's image at x 10.5
        self.assertAlmostEqual(F[6][0], 70.0)
        E, F, _ = dw.analytic(pos, (10.0, 10.0, 10.0), 5, 6, 25.0, 0.5)
        self.assertAlmostEqual((E, F[5][0]), (6.25, 25.0))     # r > d0: pulled together

    def test_dev_and_check(self):
        out = dw.dev(self.t.repo, self.mcfg, "configs/dc1/t.json", str(self.t.ext / "dev"))
        zero = (out / "NaNa-2.40" / "in_zero.lmp").read_text()
        for s in ("pair_style      zero 6.0", "read_data       ../start.data",
                  "fix             wnd all restrain bond 5 6 25.0 25.0 2.4 2.4", "run             0",
                  "dump_modify     frc element Fe C N Na sort id format float %.10f"):
            self.assertIn(s, zero)
        syn = (out / "NaNa-2.40" / "in_syntax.lmp").read_text()
        self.assertIn("pair_style      zero 6.0", syn)
        self.assertNotIn("mace", syn)
        self.assertIn("run             100\nunfix", syn)
        self.assertTrue(syn.rstrip().endswith("run             200"))
        self.assertIn("for d in NaNa-2.40 FeNa-2.50 CNa-2.00; do", (out / "run_dev.sh").read_text())
        with self.assertRaises(dw.pm.PrepError):
            dw.dev(self.t.repo, self.mcfg, "configs/dc1/t.json", str(out))      # exists
        box, _, atoms = dw.nr.read_data(str(out / "start.data"))
        pos = {i: p for i, _, p in atoms}

        def fake(name, de=0.0, df=0.0, f0=0.0, steps=(0, 100, 200, 300), done=True):
            w = next(w for w in json.loads((out / "dev.json").read_text())["windows"]
                     if w["dir"] == name)
            E, F, _ = dw.analytic(pos, box, w["i"], w["j"], 25.0, w["d0"])
            forces = [list(F.get(n, [0.0, 0.0, 0.0])) for n in range(1, 8)]
            forces[2][1] += df
            d = out / name
            (d / "log_zero.lammps").write_text("PE_START {:.10f}\n".format(E + de))
            (d / "forces.dump").write_text(dump(forces))
            (d / "log_syntax.lammps").write_text(syntax_log(f0, done))
            (d / "traj.xyz").write_text(traj(steps))

        for name in ("NaNa-2.40", "FeNa-2.50", "CNa-2.00"):
            fake(name)
        ok, rows = dw.check(str(out))
        self.assertTrue(ok, rows)
        self.assertEqual(rows[0][:8], ["NaNa-2.40", "Na-Na", "5", "6", "1.000000", "2.4",
                                       "49.00000000", "49.00000000"])
        self.assertEqual(rows[0][10:], ["0,100,200,300", "PASS"])
        for bad in (dict(de=1e-5), dict(df=1e-5), dict(f0=1e-3), dict(done=False),
                    dict(steps=(0, 100, 100, 200, 300)), dict(steps=(0, 100))):
            fake("FeNa-2.50", **bad)
            ok, rows = dw.check(str(out))
            self.assertFalse(ok, bad)
            self.assertEqual([r[-1] for r in rows], ["PASS", "FAIL", "PASS"], bad)


if __name__ == "__main__":
    unittest.main()
