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


def labelled(ct, grupo, idx):
    return ('1\nLattice="5.0 0.0 0.0 0.0 5.0 0.0 0.0 0.0 5.0" '
            "Properties=species:S:1:pos:R:3:REF_forces:R:3 REF_energy=-1.00000000 "
            'config_type={} grupo={} dc1_index={} pbc="T T T"\n'
            "Na 0.0 0.0 0.0 0.1 0.0 0.0\n".format(ct, grupo, idx))


BASE = ('1\nLattice="5.0 0.0 0.0 0.0 5.0 0.0 0.0 0.0 5.0" '
        "Properties=species:S:1:pos:R:3:REF_forces:R:3 REF_energy=-2.0 config_type=c "
        'grupo=c:0 pbc="T T T"\nO 0.0 0.0 0.0 0.0 0.0 0.0\n')
GROUPS = ["g{}".format(k) for k in range(10)]


class AsmFixture(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        base = self.tmp / "base"
        base.mkdir()
        (base / "train.xyz").write_text(BASE * 2)
        (base / "valid.xyz").write_text(BASE)
        lab = self.tmp / "labels"
        lab.mkdir()
        frames = [labelled("dc1_A_Na-Na", g, k) for k, g in enumerate(GROUPS[:8])]
        frames += [labelled("dc1_B1_Na-Na", "B1_w", 0), labelled("dc1_B2_Na-Na", "B2_s", 0),
                   labelled("dc1_B3_Fe-Na", "B3_m", 0)]
        (lab / "labels.xyz").write_text("".join(frames))
        rows = [[str(k), "src", "0", "0", "0.0", g, "dc1_A_Na-Na", "Na-Na", "3.4", "3.5",
                 "0.03", "1", "Na-Na", "-", "1"] for k, g in enumerate(GROUPS)]
        man = self.tmp / "manifest.tsv"
        man.write_text("\t".join(HEAD) + "\n" + "".join("\t".join(r) + "\n" for r in rows))
        self.cfg = {"base_dir": "base",
                    "base_sha256": {n: sha(base / n) for n in ("train.xyz", "valid.xyz")},
                    "labels_dir": "labels",
                    "labels_sha256": {"labels.xyz": sha(lab / "labels.xyz")},
                    "set_a_manifest": "manifest.tsv",
                    "valid_draw": {"set": "dc1_A", "n_groups": 3, "prefix": "dc1-valid:"},
                    "split": {"dc1_A": "draw", "dc1_B1": "train", "dc1_B2": "valid",
                              "dc1_B3": "train"}}
        self.out = self.tmp / "out"

    def tearDown(self):
        shutil.rmtree(str(self.tmp))

    def load(self, cfg=None):
        p = self.tmp / "cfg.json"
        p.write_text(json.dumps(cfg or self.cfg))
        return dd.load_assemble_config(str(p), root=str(self.tmp))

    def expected_valid(self):
        return set(sorted(GROUPS, key=lambda g: hashlib.sha256(
            ("dc1-valid:" + g).encode()).hexdigest())[:3])

    def assertRefused(self, msg, cfg=None):
        with self.assertRaises(dd.DatasetError) as cm:
            dd.assemble(self.load(cfg), str(self.out), commit="c0ffee")
        self.assertIn(msg, str(cm.exception))
        self.assertFalse(self.out.exists())


class TestAssemble(AsmFixture):
    def test_draw_by_name_hash(self):
        ranked, valid = dd.draw_valid(GROUPS, 3, "dc1-valid:")
        self.assertEqual(valid, self.expected_valid())
        self.assertEqual(sorted(ranked), sorted(GROUPS))

    def test_split_and_verbatim_base(self):
        dd.assemble(self.load(), str(self.out), commit="c0ffee")
        train = (self.out / "train.xyz").read_text()
        valid = (self.out / "valid.xyz").read_text()
        self.assertTrue(train.startswith(BASE * 2))
        self.assertTrue(valid.startswith(BASE))
        want_v = self.expected_valid() & set(GROUPS[:8])
        got_v = {g for g in GROUPS if "grupo={} ".format(g) in valid}
        self.assertEqual(got_v, want_v)
        self.assertIn("grupo=B2_s ", valid)
        for g in ("B1_w", "B3_m"):
            self.assertIn("grupo={} ".format(g), train)
            self.assertNotIn("grupo={} ".format(g), valid)
        n_train = len(dd.dc.frame_blocks(str(self.out / "train.xyz")))
        self.assertEqual(n_train, 2 + 8 - len(want_v) + 2)
        draw = (self.out / "draw.tsv").read_text().splitlines()
        self.assertEqual(len(draw), 1 + 10)
        for line in (self.out / "SHA256SUMS").read_text().splitlines():
            h, name = line.split("  ")
            self.assertEqual(sha(self.out / name), h)
        info = json.loads((self.out / "info.json").read_text())
        self.assertEqual(info["commit"], "c0ffee")
        self.assertEqual(info["valid_groups"], sorted(self.expected_valid()))

    def test_draw_ignores_labels(self):
        # a drawn group with no labelled frame is still drawn
        lab = self.tmp / "labels" / "labels.xyz"
        keep = [labelled("dc1_A_Na-Na", g, k) for k, g in enumerate(GROUPS[:8])
                if g not in self.expected_valid()]
        lab.write_text("".join(keep))
        self.cfg["labels_sha256"]["labels.xyz"] = sha(lab)
        dd.assemble(self.load(), str(self.out), commit="c0ffee")
        info = json.loads((self.out / "info.json").read_text())
        self.assertEqual(info["valid_groups"], sorted(self.expected_valid()))
        self.assertEqual(info["dc1_frames"]["valid"], 0)

    def test_dry_run_writes_nothing(self):
        text = dd.assemble(self.load(), str(self.out), dry_run=True)
        self.assertIn("valid groups of dc1_A (3 of 10)", text)
        self.assertFalse(self.out.exists())


class TestAssembleRefusals(AsmFixture):
    def test_base_changed(self):
        (self.tmp / "base" / "valid.xyz").write_text(BASE * 2)
        self.assertRefused("sha256 differs from the config")

    def test_labels_changed(self):
        p = self.tmp / "labels" / "labels.xyz"
        p.write_text(p.read_text() + labelled("dc1_B1_Na-Na", "B1_x", 1))
        self.assertRefused("sha256 differs from the config")

    def test_unknown_set(self):
        p = self.tmp / "labels" / "labels.xyz"
        p.write_text(p.read_text() + labelled("dc1_B4_Na-Na", "B4", 0))
        self.cfg["labels_sha256"]["labels.xyz"] = sha(p)
        self.assertRefused("set dc1_B4 is not in split")

    def test_group_not_in_manifest(self):
        p = self.tmp / "labels" / "labels.xyz"
        p.write_text(p.read_text() + labelled("dc1_A_Na-Na", "zz", 9))
        self.cfg["labels_sha256"]["labels.xyz"] = sha(p)
        self.assertRefused("group zz is not in")

    def test_too_many_groups(self):
        self.cfg["valid_draw"]["n_groups"] = 11
        self.assertRefused("11 groups asked, 10 exist")

    def test_outdir_exists(self):
        self.out.mkdir()
        with self.assertRaises(dd.DatasetError):
            dd.assemble(self.load(), str(self.out), commit="c0ffee")

    def test_config_refusals(self):
        bad = [dict(self.cfg, extra=1),
               dict(self.cfg, split=dict(self.cfg["split"], dc1_B1="draw")),
               dict(self.cfg, split=dict(self.cfg["split"], dc1_A="test")),
               dict(self.cfg, valid_draw=dict(self.cfg["valid_draw"], n_groups=0)),
               dict(self.cfg, base_sha256={"train.xyz": "0" * 64})]
        for cfg in bad:
            with self.assertRaises(dd.DatasetError):
                self.load(cfg)


if __name__ == "__main__":
    unittest.main()
