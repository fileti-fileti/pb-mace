"""Tests for scripts/build_slab_thick.py (stdlib only)."""
import json
import unittest

from helpers import TempRepo, run  # noqa: F401  (helpers puts scripts/ on sys.path)

import build_slab_thick as b
import prep_mace_train as pm
import prep_mlmd as ml

H1, H2 = (0.96, 0.0, 0.0), (-0.24, 0.93, 0.0)


def water(o):
    return [("O", o), ("H", tuple(a + d for a, d in zip(o, H1))),
            ("H", tuple(a + d for a, d in zip(o, H2)))]


def slab_frame():
    """6 x 6 x 20 cell: Fe2 (C at 1.9 A) at z 8, Fe3 (N at 2.0 A) at z 12; two waters, one
    across the z boundary (O at 19.8, an H at 20.3 -> 0.3 after wrapping)."""
    atoms = [("Fe", (1.0, 1.0, 8.0)), ("C", (1.0, 1.0, 9.9)), ("Fe", (4.0, 4.0, 12.0)),
             ("N", (4.0, 4.0, 10.0))]
    atoms += water((1.0, 4.0, 2.0))
    o = (4.0, 1.0, 19.8)
    atoms += [("O", o), ("H", (4.96, 1.0, 20.3 - 20.0)), ("H", (3.76, 1.93, 19.8))]
    return [s for s, _ in atoms], [p for _, p in atoms], [6.0, 6.0, 20.0]


def bulk_frame():
    """8 x 8 x 8 cell, 8 waters on a 4 A grid."""
    atoms = []
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1):
                atoms += water((1.0 + 4 * i, 1.0 + 4 * j, 1.0 + 4 * k))
    return [s for s, _ in atoms], [p for _, p in atoms], [8.0, 8.0, 8.0]


def xyz(sym, pos, cell, ctype):
    lat = "{} 0.0 0.0 0.0 {} 0.0 0.0 0.0 {}".format(*cell)
    rows = ["{} {:.8f} {:.8f} {:.8f}".format(s, *p) for s, p in zip(sym, pos)]
    return '{}\nLattice="{}" Properties=species:S:1:pos:R:3 config_type={} pbc="T T T"\n{}\n'.format(
        len(sym), lat, ctype, "\n".join(rows))


class BuildTest(unittest.TestCase):
    def build(self, per_side=10.0):
        s, p, c = slab_frame()
        ws, wp, wc = bulk_frame()
        return b.build(s, ml.wrap(p, c), c, ws, wp, wc, per_side, seed=1)

    def test_centred_slab_and_whole_waters(self):
        sym, pos, cell, rep = self.build()
        self.assertAlmostEqual(cell[2], 4.0 + 2 * 10.0)            # Fe planes 4 A apart
        self.assertAlmostEqual(rep["slab_centre"], 12.0)
        self.assertAlmostEqual(pos[0][2], 10.0)                    # Fe2: 8 + shift 2
        self.assertAlmostEqual(pos[2][2], 14.0)
        self.assertAlmostEqual(pos[7][2], 21.8)                    # O across the old boundary
        self.assertAlmostEqual(pos[8][2], 22.3)                    # its H, kept with it
        self.assertEqual(sym[:10], slab_frame()[0])                # frame atoms first, in order
        self.assertAlmostEqual(rep["gap_filled"], 4.0)

    def test_added_waters_keep_the_minimum_distances(self):
        sym, pos, cell, rep = self.build()
        self.assertGreater(rep["waters_block"] + rep["waters_random"], 0)
        self.assertEqual(len(sym), 10 + 3 * (rep["waters_block"] + rep["waters_random"]))
        self.assertEqual(rep["waters_target"], round(8 / 512.0 * 6 * 6 * 4))
        c = b.min_contacts(sym, pos, cell)
        self.assertGreaterEqual(c["O-O"], b.MIN_OO - 1e-9)
        self.assertEqual(len(b.waters(sym, pos, cell)), 2 + rep["waters_block"] + rep["waters_random"])
        kinds = ml.fe_kinds(sym, pos, cell)
        self.assertEqual((kinds.count("Fe2"), kinds.count("Fe3")), (1, 1))

    def test_refuses_a_thinner_cell(self):
        with self.assertRaisesRegex(pm.PrepError, "shorter"):
            self.build(per_side=5.0)

    def test_planes_measured_across_the_boundary(self):
        z_gap, lo, hi = b.fe_planes(["Fe", "Fe"], [(0, 0, 19.0), (0, 0, 3.0)], 20.0)
        self.assertAlmostEqual(z_gap, 11.0)
        self.assertAlmostEqual(hi - lo, 4.0)


class PrepareTest(unittest.TestCase):
    def setUp(self):
        self.t = TempRepo().__enter__()
        run(["git", "add", "-A"], self.t.repo)
        run(["git", "commit", "-q", "-m", "init"], self.t.repo)
        d = self.t.ext / "set"
        d.mkdir()
        self.start = d / "train.xyz"
        self.start.write_text(xyz(*bulk_frame(), "agua_350K") + xyz(*slab_frame(), "interface_longa"))
        (d / "SHA256SUMS").write_text("{}  train.xyz\n".format(pm.sha256(self.start)))

    def tearDown(self):
        self.t.__exit__(None, None, None)

    def test_writes_a_start_file_for_prep_mlmd(self):
        out, meta = b.prepare(self.t.repo, self.start, self.t.ext / "out", "interface_longa",
                              "agua_350K", 10.0, 1)
        k, info, sym, pos = ml.first_frame_of(out / "slab.xyz", b.CONFIG_TYPE)
        self.assertEqual(ml.frame_cell(info, "x"), [6.0, 6.0, 24.0])
        self.assertEqual(len(sym), meta["build"]["n_atoms"])
        self.assertEqual(meta["build"]["fe2_fe3"], [1, 1])
        self.assertEqual(len(pm.verify_sums(out / "SHA256SUMS", out)), 2)
        self.assertEqual(json.loads((out / "info.json").read_text())["commit"], meta["commit"])

    def test_refusals(self):
        (self.start.parent / "SHA256SUMS").write_text("{}  train.xyz\n".format("0" * 64))
        with self.assertRaisesRegex(pm.PrepError, "sha256"):
            b.prepare(self.t.repo, self.start, self.t.ext / "out", "interface_longa",
                      "agua_350K", 10.0, 1)
        (self.t.repo / "x.txt").write_text("x")
        with self.assertRaisesRegex(pm.PrepError, "not clean"):
            b.prepare(self.t.repo, self.start, self.t.ext / "out2", "interface_longa",
                      "agua_350K", 10.0, 1)


if __name__ == "__main__":
    unittest.main()
