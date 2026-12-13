"""Tests for src/slab_water.py (ID-7 reading rule). Need numpy: skipped under the
stdlib-only system python; run with the analysis env:
<env>/bin/python -m unittest tests.test_slab_water"""
import importlib.util
import json
import os
import sys
import tempfile
import unittest

try:
    import numpy as np
except ImportError:
    np = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src", "slab_water.py")
OH, HOH_HALF = 0.9572, np.deg2rad(104.52 / 2.0) if np is not None else None


def load():
    spec = importlib.util.spec_from_file_location("slab_water", SRC)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def water(o, axis, perp):
    """O, H, H with the H-O-H bisector (the dipole) along axis."""
    axis = np.asarray(axis, float) / np.linalg.norm(axis)
    perp = np.asarray(perp, float) - np.dot(perp, axis) * axis
    perp /= np.linalg.norm(perp)
    c, s = np.cos(HOH_HALF), np.sin(HOH_HALF)
    o = np.asarray(o, float)
    return [("O", o), ("H", o + OH * (c * axis + s * perp)), ("H", o + OH * (c * axis - s * perp))]


def random_water(o, rng):
    axis = rng.normal(size=3)
    return water(o, axis, np.cross(axis, rng.normal(size=3)))


def lammps_xyz(frames):
    """frames: [(step, [(el, xyz)])] -> LAMMPS dump xyz text."""
    out = []
    for step, atoms in frames:
        out.append("{}\n Atoms. Timestep: {}\n".format(len(atoms), step))
        out += ["{} {:.6f} {:.6f} {:.6f}\n".format(e, *p) for e, p in atoms]
    return "".join(out)


def write_run(base, name, cell, reps, done=True):
    """reps: per replica, [(step, atoms)]. A prep_mlmd-like production run dir."""
    d = os.path.join(base, name)
    os.makedirs(d)
    with open(os.path.join(d, "run_info.json"), "w") as f:
        json.dump({"mode": "production", "commit": "test", "replicas": len(reps),
                   "config": {"path": "test"}, "model": {"path": "test"},
                   "systems": {name: {"cell": list(cell), "dt_fs": 1.0}}}, f)
    for k, frames in enumerate(reps, 1):
        r = os.path.join(d, "rep{}".format(k))
        os.makedirs(r)
        with open(os.path.join(r, "traj.xyz"), "w") as f:
            f.write(lammps_xyz(frames))
        if done:
            open(os.path.join(r, "DONE"), "w").close()
    return d


A = 3.1                      # water lattice spacing (A)
M = 4                        # lateral lattice points per edge
LXY = M * A                  # 12.4 A
Z_LO, Z_HI = 17.5, 32.8      # outermost Fe planes: 15.3 A apart
LZ = (Z_HI - Z_LO) + 35.0    # midplane 17.5 A from each face


def fe_atoms():
    zs = [Z_LO, Z_LO + 5.1, Z_LO + 10.2, Z_HI]
    return [("Fe", np.array([x, y, z])) for z in zs for x in (1.0, 7.2) for y in (1.0, 7.2)]


def slab_frame_atoms(rng, jitter):
    """Fe slab, a water lattice through the 35 A water layer, one water and one Na inside
    the slab, one Na at d = 5 A above the upper face."""
    atoms = [(e, p + rng.normal(scale=jitter, size=3)) for e, p in fe_atoms()]
    for k in range(11):
        z = (Z_HI + 1.5 + k * A) % LZ
        for i in range(M):
            for j in range(M):
                o = np.array([(i + 0.5) * A, (j + 0.5) * A, z]) + rng.normal(scale=jitter, size=3)
                atoms += random_water(o, rng)
    atoms += random_water(np.array([4.0, 4.0, 25.0]), rng)        # inside the slab
    atoms += [("Na", np.array([4.0, 4.0, 22.0])), ("Na", np.array([3.0, 3.0, Z_HI + 5.0]))]
    return [(e, np.mod(p, [LXY, LXY, LZ])) for e, p in atoms]


def bulk_frame_atoms(rng, jitter):
    atoms = []
    for i in range(M):
        for j in range(M):
            for k in range(M):
                o = np.array([i + 0.5, j + 0.5, k + 0.5]) * A + rng.normal(scale=jitter, size=3)
                atoms += random_water(o, rng)
    return [(e, np.mod(p, LXY)) for e, p in atoms]


def trajectory(make, rng, nkept=10, jitter=0.12):
    """step 0 (discarded, start for the Fe planes), then nkept frames from 20 ps on."""
    steps = [0] + [20000 + 1000 * k for k in range(nkept)]
    return [(s, make(rng, 0.0 if s == 0 else jitter)) for s in steps]


@unittest.skipIf(np is None, "numpy not available (run with the analysis env)")
class TestGeometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sw = load()

    def test_window_edges(self):
        e = self.sw.window_edges(17.5)
        self.assertEqual(e[0], 0.0)
        self.assertEqual(e[1], 0.5)
        self.assertEqual(e[-1], 16.5)
        self.assertTrue(np.allclose(np.diff(e[1:]), 1.0))
        self.assertIn(12.5, list(e))
        self.assertEqual(self.sw.window_edges(17.49)[-1], 16.5)
        self.assertEqual(self.sw.window_edges(17.0)[-1], 16.5)
        self.assertEqual(self.sw.window_edges(16.99)[-1], 15.5)
        self.assertEqual(self.sw.window_edges(10.35)[-1], 9.5)

    def test_planes_match_build_script(self):
        sys.path.insert(0, os.path.join(ROOT, "scripts"))
        import build_slab_thick as b
        rng = np.random.RandomState(3)
        for shift in (0.0, 30.0):        # 30: the slab crosses the cell boundary
            fe = [(e, np.mod(p + [0, 0, shift] + rng.normal(scale=0.1, size=3), LZ))
                  for e, p in fe_atoms()]
            z = np.array([p[2] for _, p in fe])
            lo, hi = self.sw.plane_members(z, LZ)
            self.assertEqual((len(lo), len(hi)), (4, 4))
            _, u_lo, u_hi = self.sw.plane_heights(z, LZ, lo, hi)
            _, blo, bhi = b.fe_planes([e for e, _ in fe], [tuple(p) for _, p in fe], LZ)
            self.assertAlmostEqual(u_lo, blo, places=9)
            self.assertAlmostEqual(u_hi, bhi, places=9)

    def test_slab_coords(self):
        z_fe = np.array([p[2] for _, p in fe_atoms()])
        lo, hi = self.sw.plane_members(z_fe, LZ)
        zg, u_lo, u_hi = self.sw.plane_heights(z_fe, LZ, lo, hi)
        z = np.array([Z_HI + 1.0, Z_LO - 1.0, Z_HI + 17.5, 25.0, 0.5])
        d, up, inside, d_mid = self.sw.slab_coords(z, LZ, zg, u_lo, u_hi)
        self.assertAlmostEqual(d_mid, 17.5, places=9)
        self.assertTrue(np.allclose(d[[0, 1, 2]], [1.0, 1.0, 17.5]))
        self.assertTrue(up[0])
        self.assertFalse(up[1])
        self.assertEqual(list(inside), [False, False, False, True, False])
        self.assertAlmostEqual(d[4], Z_LO - 0.5)          # below the lower face
        self.assertFalse(up[4])

    def test_orientation_and_counts(self):
        """Dipoles pointing away from their face give cos +1 on both faces; an O with 3 H
        and one with 1 H are left out of cos but counted in rho_O."""
        sw = self.sw
        atoms = list(fe_atoms())
        atoms += water([1.0, 1.0, Z_HI + 13.0], [0, 0, 1], [1, 0, 0])    # upper face, out
        atoms += water([5.0, 5.0, Z_LO - 13.0], [0, 0, -1], [0, 1, 0])   # lower face, out
        atoms += water([LXY - 0.1, 3.0, Z_HI + 3.0], [1, 0, 0], [0, 1, 0])  # H across x edge
        o3 = np.array([8.0, 8.0, Z_HI + 13.0])
        atoms += [("O", o3), ("H", o3 + [0.95, 0, 0]), ("H", o3 + [-0.95, 0, 0]),
                  ("H", o3 + [0, 0.95, 0])]
        o1 = np.array([8.0, 3.0, Z_LO - 13.2])
        atoms += [("O", o1), ("H", o1 + [0, 0, 0.95])]
        atoms = [(e, np.mod(p, [LXY, LXY, LZ])) for e, p in atoms]
        sym = [e for e, _ in atoms]
        pos = np.array([p for _, p in atoms])
        el = sw.elements(sym)
        lo, hi = sw.plane_members(pos[el["Fe"], 2], LZ)
        planes = {"fe": el["Fe"], "lo": lo, "hi": hi}
        edges = sw.window_edges(17.5)
        out = sw.slab_frame(pos, el, [LXY, LXY, LZ], planes, edges, None)
        k13 = int(np.where(edges == 12.5)[0][0])        # d = 13.0 and 13.2: [12.5, 13.5)
        self.assertEqual(out["nO"][k13], 4.0)
        self.assertEqual(out["cos_n"][k13], 2.0)
        self.assertAlmostEqual(out["cos_sum"][k13], 2.0, places=9)
        k3 = int(np.where(edges == 2.5)[0][0])
        self.assertEqual(out["cos_n"][k3], 1.0)
        self.assertAlmostEqual(out["cos_sum"][k3], 0.0, places=9)   # dipole along x
        self.assertEqual(out["o_not_2h"], 2)
        self.assertEqual(out["o_inside"], 0)
        self.assertAlmostEqual(out["vol"][k13], 2 * LXY * LXY * 1.0)
        self.assertAlmostEqual(out["vol"][0], 2 * LXY * LXY * 0.5)
        self.assertAlmostEqual(out["vol"][-1], 2 * LXY * LXY * 1.0)  # [16.5, 17.5]
        self.assertEqual(out["band_nO"], 4.0)
        self.assertAlmostEqual(out["band_vol"], 2 * LXY * LXY * 5.0)

    def test_pair_hist_simple_cubic(self):
        m = 6
        g = np.array([[i, j, k] for i in range(m) for j in range(m) for k in range(m)], float)
        edges = np.arange(0, 2.0 + 1e-9, 0.05)
        centres = np.array([0, 7, 50])
        h = self.sw.pair_hist(g, centres, np.arange(len(g)), [m, m, m], edges)
        n = np.cumsum(h) / len(centres)
        up = edges[1:]
        self.assertTrue(np.all(n[(up > 1.01) & (up < 1.40)] == 6))
        self.assertTrue(np.all(n[(up > 1.42) & (up < 1.70)] == 18))


@unittest.skipIf(np is None, "numpy not available (run with the analysis env)")
class TestStatisticsAndRule(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sw = load()

    def test_blocks_pooled_se(self):
        sw = self.sw
        rng = np.random.RandomState(5)
        reps = [[{"n": float(x), "v": 2.0} for x in rng.uniform(0, 10, size=23)]
                for _ in range(2)]
        val, se = sw.pooled_and_se(reps, lambda b: sw.ratio(b, "n", "v"))
        allx = np.array([r["n"] for rr in reps for r in rr])
        self.assertAlmostEqual(float(val), allx.sum() / (2.0 * len(allx)))
        bm = [np.mean([r["n"] for r in rr[ix[0]:ix[-1] + 1]]) / 2.0
              for rr in reps for ix in np.array_split(np.arange(23), 5)]
        self.assertEqual(len(bm), 10)
        self.assertAlmostEqual(float(se), np.std(bm, ddof=1) / np.sqrt(10))

    def test_distance_D(self):
        lo = np.array([0.0, 0.5, 1.5, 2.5, 3.5])
        D = self.sw.distance_D
        self.assertEqual(D(lo, [False, True, False, True, True]), 2.5)
        self.assertIsNone(D(lo, [True, True, True, True, False]))
        self.assertEqual(D(lo, [True] * 5), 0.0)

    def test_read_rule(self):
        sw, R = self.sw, self.sw.RHO_REF
        ok = dict(band_rho=R, band_se=0.001 * R, band_cos=[0.01] * 5,
                  band_cos_se=[0.01] * 5, r1=2.80, r1_ref=2.78, n1=4.5, n1_ref=4.4)
        self.assertEqual(sw.read_rule(**ok)[0], "yes")
        for key, val, want in [("band_se", 0.011 * R, "inconclusive"),
                               ("band_rho", 1.021 * R, "no"),
                               ("band_cos", [0.01, 0.01, 0.03, 0.01, 0.01], "no"),
                               ("r1", 2.84, "no"),
                               ("n1", 4.65, "no")]:
            args = dict(ok, **{key: val})
            self.assertEqual(sw.read_rule(**args)[0], want, key)
        self.assertEqual(sw.read_rule(**dict(ok, band_rho=1.019 * R))[0], "yes")
        self.assertEqual(sw.read_rule(**dict(ok, band_se=0.0099 * R, band_rho=0.5 * R))[0],
                         "no")

    def test_restart_last_branch_wins(self):
        frames = [(s, [("O", np.zeros(3))]) for s in (0, 20000, 22000, 20000, 22000, 24000)]
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, "traj.xyz")
            with open(p, "w") as f:
                f.write(lammps_xyz(frames))
            steps, times, recs = self.sw.replica_frames(p, 1.0, lambda sym, pos, s: s)
        self.assertEqual(list(steps), [0, 20000, 22000, 24000])
        self.assertEqual(recs, [0, 20000, 22000, 24000])


@unittest.skipIf(np is None, "numpy not available (run with the analysis env)")
class TestEndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sw = load()
        cls.tmp = tempfile.TemporaryDirectory()
        rng = np.random.RandomState(11)
        cls.slab_reps = [trajectory(slab_frame_atoms, rng) for _ in range(2)]
        cls.ref = write_run(cls.tmp.name, "water-bulk", [LXY] * 3,
                            [trajectory(bulk_frame_atoms, rng) for _ in range(2)])
        cls.slab = write_run(cls.tmp.name, "slab-3x3", [LXY, LXY, LZ], cls.slab_reps)
        cls.res = cls.sw.analyse(cls.ref, cls.slab)
        cls.out = os.path.join(cls.tmp.name, "out")
        cls.sw.write_outputs(cls.out, cls.res, "abc123")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_band_density_by_hand(self):
        """Band rho_O against a direct count: O with d >= 12.5 over 2 Lx Ly (d_mid - 12.5),
        from the positions as written to traj.xyz (6 decimals)."""
        n, v = 0.0, 0.0
        for frames in self.slab_reps:
            for step, atoms in frames[1:]:
                z_fe = np.array([round(p[2], 6) for e, p in atoms if e == "Fe"])
                zl, zh = np.mean(z_fe[:4]), np.mean(z_fe[-4:])   # lowest, highest plane
                for e, p in atoms:
                    if e != "O":
                        continue
                    z = round(p[2], 6)
                    if zl <= z <= zh:
                        continue
                    d = min((z - zh) % LZ, (zl - z) % LZ)
                    n += d >= 12.5
                v += 2 * LXY * LXY * ((LZ - (zh - zl)) / 2.0 - 12.5)
        s = self.res["slabs"][0]
        self.assertAlmostEqual(float(s["band_rho"]), n / v, places=12)

    def test_counts_and_profiles(self):
        s = self.res["slabs"][0]
        self.assertEqual(s["plane_sizes"], [4, 4])
        self.assertAlmostEqual(s["d_mid0"], 17.5, places=9)
        self.assertEqual(s["counts"]["o_inside_mean"], 1.0)
        self.assertEqual(s["counts"]["na_inside_mean"], 1.0)
        self.assertEqual(s["counts"]["o_not_2h_max"], 0)
        p = s["profile"]
        k = int(np.searchsorted(p["lo"], 5.0, side="right") - 1)      # Na at d ~ 5
        self.assertGreater(p["rho_Na"][k], 0.0)
        self.assertEqual(float(np.nansum(p["rho_Na"])), float(p["rho_Na"][k]))
        self.assertEqual(sum(len(r) for r in s["reps"]), 20)

    def test_rdf_peaks(self):
        ref, s = self.res["ref"], self.res["slabs"][0]
        self.assertAlmostEqual(ref["peak"]["r1"], A, delta=0.1)
        self.assertAlmostEqual(ref["peak"]["n1"], 6.0, delta=0.5)
        self.assertAlmostEqual(s["peak"]["r1"], ref["peak"]["r1"], delta=0.1)
        self.assertAlmostEqual(s["peak"]["n1"], ref["peak"]["n1"], delta=0.6)

    def test_outputs(self):
        names = sorted(os.listdir(self.out))
        self.assertEqual(names, sorted([
            "reading.tsv", "slab_water_info.json", "profile_slab-3x3.tsv",
            "rdf_OO_water-bulk.dat", "rdf_OO_water-bulk_blocks.dat",
            "rdf_OO_slab-3x3.dat", "rdf_OO_slab-3x3_blocks.dat"]))
        with open(os.path.join(self.out, "slab_water_info.json")) as f:
            info = json.load(f)
        self.assertEqual(info["commit"], "abc123")
        self.assertIn(info["verdict"], ("yes", "no", "inconclusive"))
        self.assertEqual(info["slabs"][0]["window_edges"][-1], 16.5)
        with open(os.path.join(self.out, "reading.tsv")) as f:
            rows = f.read()
        self.assertIn("verdict\t" + self.res["verdict"], rows)
        prof = np.genfromtxt(os.path.join(self.out, "profile_slab-3x3.tsv"), names=True,
                             delimiter="\t", dtype=None, encoding="utf-8")
        self.assertEqual(len(prof), 18)
        blocks = np.loadtxt(os.path.join(self.out, "rdf_OO_slab-3x3_blocks.dat"))
        self.assertEqual(blocks.shape[1], 1 + 2 * 10)

    def test_parse_args(self):
        a = self.sw.parse_args(["--ref", "r", "--slab", "s", "--reported", "a",
                                "--reported", "b", "out"])
        self.assertEqual((a.ref, a.slab, a.reported, a.outdir), ("r", "s", ["a", "b"], "out"))
        self.assertEqual(self.sw.parse_args(["--ref", "r", "--slab", "s", "out"]).reported, [])

    def test_refusals(self):
        sw = self.sw
        with tempfile.TemporaryDirectory() as t:
            rng = np.random.RandomState(2)
            bad = write_run(t, "slab-undone", [LXY, LXY, LZ],
                            [trajectory(slab_frame_atoms, rng, nkept=5)], done=False)
            with self.assertRaises(sw.SlabError):
                sw.load_run(bad)
            tall = write_run(t, "slab-tall", [LXY, LXY, LZ + 1.0],
                             [trajectory(slab_frame_atoms, rng, nkept=5)] * 2)
            with self.assertRaises(sw.SlabError):
                sw.analyse(self.ref, tall)
            short = write_run(t, "slab-short", [LXY, LXY, LZ],
                              [trajectory(slab_frame_atoms, rng, nkept=4)] * 2)
            with self.assertRaises(sw.SlabError):
                sw.analyse(self.ref, short)
        with self.assertRaises(SystemExit):
            sw.main(["--ref", self.ref, "--slab", self.slab, self.out])


if __name__ == "__main__":
    unittest.main()
