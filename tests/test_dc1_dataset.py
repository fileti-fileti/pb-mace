"""src/dc1_dataset.py: gate OK frames of dc1 label run dirs -> consolidado-format extxyz."""
import hashlib
import importlib.util
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("dc1_dataset", str(ROOT / "src" / "dc1_dataset.py"))
dd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dd)

HEAD = dd.dc.MANIFEST_HEAD
CELL = (10.0, 10.0, 20.0)
SPECIES = ["Fe", "Fe", "Na"]
KINDS = ["Fe3", "Fe2", "Na"]
GATE = (3.90, 0.70)


def pos(i):
    return [[0.1 * i, 0.2, 0.3], [5.0, 5.0 + 0.1 * i, 5.0], [2.0, 3.0, 4.0 + 0.1 * i]]


def frc(i):
    return [[0.01 * (i + 1), 0.0, -0.01], [0.0, 0.02, 0.0], [-0.01 * (i + 1), -0.02, 0.01]]


def energy(i):
    return -100.0 - 0.123456789 * (i + 1)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def frame_text(i):
    lat = 'Lattice="{:.6f} 0.0 0.0 0.0 {:.6f} 0.0 0.0 0.0 {:.6f}"'.format(*CELL)
    lines = ["3", lat + ' Properties=species:S:1:pos:R:3 pbc="T T T"']
    lines += ["{} {:.8f} {:.8f} {:.8f}".format(s, *p) for s, p in zip(SPECIES, pos(i))]
    return "\n".join(lines) + "\n"


def out_frame(i, spins, conv=True):
    t = ["  *** SCF run converged in     5 steps ***" if conv
         else "  *** SCF run NOT converged ***",
         " Mulliken Population Analysis",
         " #  Atom  Element  Kind  Atom population (alpha,beta) Net charge  Spin moment"]
    t += ["      {}     {}       {}     8.0   4.0   0.0   {:.2f}".format(k + 1, SPECIES[k], k + 1, s)
          for k, s in enumerate(spins)]
    t += [" # Total charge and spin        0.0   4.0",
          " ENERGY| Total FORCE_EVAL ( QS ) energy [a.u.]:          {:.15f}".format(energy(i))]
    return "\n".join(t) + "\n"


def xmol(indices, what):
    t = []
    for i in indices:
        t += ["     3", " i =        1, time =        0.000, E =     {:.10f}".format(energy(i))]
        vals = pos(i) if what == "pos" else frc(i)
        t += [" {} {:.10f} {:.10f} {:.10f}".format(s, *v) for s, v in zip(SPECIES, vals)]
    return "\n".join(t) + "\n"


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.set = self.tmp / "set"
        self.set.mkdir()
        rows = []
        with open(str(self.set / "frames.xyz"), "w") as f:
            for i in range(6):
                f.write(frame_text(i))
                rows.append([str(i), "src", str(i), str(i), "0.0", "g{}".format(i // 2),
                             "dc1_A_Na-Na", "Na-Na", "3.4", "3.5", "0.03", "1", "Na-Na", "-", "3"])
        with open(str(self.set / "manifest.tsv"), "w") as f:
            f.write("\t".join(HEAD) + "\n")
            f.write("".join("\t".join(r) + "\n" for r in rows))
        sums = {n: sha(self.set / n) for n in ("frames.xyz", "manifest.tsv")}
        (self.set / "SHA256SUMS").write_text(
            "".join("{}  {}\n".format(sums[n], n) for n in sorted(sums)))
        self.run = self.tmp / "run-a"
        self.run.mkdir()
        (self.run / "run_info.json").write_text(json.dumps(
            {"set_dir": str(self.set), "set_sha256": sums}))
        # b1: OK, ESTADO, NAO_CONV
        self.block("b1", [0, 1, 2], [out_frame(0, [4.0, 0.5, 0.0]),
                                     out_frame(1, [4.0, 0.9, 0.0]),
                                     out_frame(2, [4.0, 0.5, 0.0], conv=False)], ok=[0])
        # b2: prep stopped, no relabel.out
        self.block("b2", [3], None, ok=None)
        # b3: node failure after the first frame
        self.block("b3", [4, 5], [out_frame(4, [4.1, 0.6, 0.0])], ok=[4])
        self.out = self.tmp / "out"

    def block(self, name, idx, frames, ok):
        d = self.run / name
        d.mkdir()
        (d / "indices.txt").write_text("\n".join(map(str, idx)) + "\n")
        (d / "relabel.inp").write_text(
            "&CELL\n  ABC {:.6f} {:.6f} {:.6f}\n&END CELL\n&COORD\n  @INCLUDE COORD.inc\n"
            "&END COORD\n".format(*CELL))
        (d / "COORD.inc").write_text("".join("  {} {:.8f} {:.8f} {:.8f}\n".format(k, *p)
                                             for k, p in zip(KINDS, pos(idx[0]))))
        if frames is None:
            return
        (d / "relabel.out").write_text("".join(frames))
        done = idx[:len(frames)]
        (d / "rqz-pos-1.xyz").write_text(xmol(done, "pos"))
        (d / "rqz-frc-1.xyz").write_text(xmol(done, "frc"))
        if ok is not None:
            (d / "aceitos.txt").write_text("\n".join(map(str, ok)) + "\n")

    def tearDown(self):
        shutil.rmtree(str(self.tmp))

    def assertRefused(self, msg, runs=None):
        with self.assertRaises(dd.DatasetError) as cm:
            dd.labels(str(self.out), runs or [str(self.run)], GATE, commit="c0ffee")
        self.assertIn(msg, str(cm.exception))
        self.assertFalse(self.out.exists())


class TestStatuses(Fixture):
    def test_statuses(self):
        recs, _ = dd.collect([str(self.run)], GATE)
        got = sorted((r["index"], r["status"]) for r in recs)
        self.assertEqual(got, [(0, "OK"), (1, "ESTADO"), (2, "NAO_CONV"), (3, "NO_LABEL"),
                               (4, "OK"), (5, "NOT_DONE")])

    def test_dry_run_writes_nothing(self):
        text = dd.labels(str(self.out), [str(self.run)], GATE, dry_run=True)
        self.assertIn("OK frames 2, atoms 6", text)
        self.assertFalse(self.out.exists())

    def test_units_as_consolidado(self):
        self.assertEqual(dd.HA_EV, 27.211386245988)
        self.assertEqual(dd.HAB_EVA, 27.211386245988 / 0.529177210903)


class TestWrite(Fixture):
    def test_labels_xyz(self):
        dd.labels(str(self.out), [str(self.run)], GATE, commit="c0ffee")
        lines = (self.out / "labels.xyz").read_text().splitlines()
        self.assertEqual(len(lines), 2 * 5)
        head = lines[1]
        self.assertIn('Lattice="10.000000 0.0 0.0 0.0 10.000000 0.0 0.0 0.0 20.000000"', head)
        self.assertIn("Properties=species:S:1:pos:R:3:REF_forces:R:3", head)
        self.assertIn("REF_energy={:.8f}".format(energy(0) * dd.HA_EV), head)
        self.assertIn("config_type=dc1_A_Na-Na grupo=g0 dc1_index=0", head)
        self.assertTrue(head.endswith('pbc="T T T"'))
        t = lines[2].split()
        self.assertEqual(t[0], "Fe")
        self.assertAlmostEqual(float(t[4]), frc(0)[0][0] * dd.HAB_EVA, places=7)
        self.assertIn("dc1_index=4", lines[6])

    def test_side_files(self):
        dd.labels(str(self.out), [str(self.run)], GATE, commit="c0ffee")
        tsv = (self.out / "frames.tsv").read_text().splitlines()
        self.assertEqual(tsv[0].split("\t"), dd.TSV_HEAD)
        self.assertEqual(len(tsv), 1 + 6)
        no_label = [r for r in tsv if "\tNO_LABEL\t" in r][0].split("\t")
        self.assertEqual(no_label[6:9], ["NA", "NA", "NA"])
        info = json.loads((self.out / "info.json").read_text())
        self.assertEqual(info["commit"], "c0ffee")
        self.assertEqual(info["n_ok"], 2)
        self.assertEqual(info["counts"]["dc1_A_Na-Na"]["NOT_DONE"], 1)
        for line in (self.out / "SHA256SUMS").read_text().splitlines():
            h, name = line.split("  ")
            self.assertEqual(sha(self.out / name), h)


class TestRefusals(Fixture):
    def test_outdir_exists(self):
        self.out.mkdir()
        with self.assertRaises(dd.DatasetError):
            dd.labels(str(self.out), [str(self.run)], GATE, commit="c0ffee")

    def test_aceitos_differs(self):
        (self.run / "b1" / "aceitos.txt").write_text("0\n1\n")
        self.assertRefused("differ from aceitos.txt")

    def test_energy_differs(self):
        p = self.run / "b1" / "rqz-frc-1.xyz"
        p.write_text(p.read_text().replace("{:.10f}".format(energy(1)),
                                           "{:.10f}".format(energy(1) + 1e-6)))
        self.assertRefused("energy differs from relabel.out")

    def test_positions_differ(self):
        p = self.run / "b1" / "rqz-pos-1.xyz"
        lines = p.read_text().splitlines()
        lines[2] = " Fe 0.0001000000 0.2000000000 0.3000000000"
        p.write_text("\n".join(lines) + "\n")
        self.assertRefused("positions differ from the set")

    def test_species_differ(self):
        p = self.run / "b1" / "rqz-pos-1.xyz"
        p.write_text(p.read_text().replace(" Na ", " K ", 1))
        self.assertRefused("species differ from the set")

    def test_set_changed(self):
        info = json.loads((self.run / "run_info.json").read_text())
        info["set_sha256"]["frames.xyz"] = "0" * 64
        (self.run / "run_info.json").write_text(json.dumps(info))
        self.assertRefused("changed since the labels were built")

    def test_ok_twice(self):
        twin = self.tmp / "run-b"
        shutil.copytree(str(self.run), str(twin))
        self.assertRefused("is OK in", runs=[str(self.run), str(twin)])

    def test_more_energies_than_indices(self):
        (self.run / "b3" / "indices.txt").write_text("4\n")
        p = self.run / "b3" / "relabel.out"
        p.write_text(p.read_text() + out_frame(5, [4.0, 0.5, 0.0]))
        self.assertRefused("2 energies for 1 indices")


if __name__ == "__main__":
    unittest.main()
