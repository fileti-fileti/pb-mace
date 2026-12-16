"""src/dc1_frames.py set-b3: site map, motifs, depth caps, host draw, in-place transplant,
the three drop reasons (waters, depth, coverage), outputs readable by pick."""
import contextlib
import hashlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
spec = importlib.util.spec_from_file_location("dc1_frames", str(ROOT / "src" / "dc1_frames.py"))
df = importlib.util.module_from_spec(spec)
spec.loader.exec_module(df)
cs = df.cs

# Host cell 10 x 10 x 20 (12 atoms); the lattice is its 2 x 2 x 1 repeat, block b of 12
# atoms shifted by (10 (b % 2), 10 (b // 2), 0): lattice id 12 b + i sits on host site i.
HOST = [("Fe", (2, 2, 5)), ("Fe", (9.5, 7, 15)), ("C", (2, 2, 6.9)), ("N", (2, 2, 8.05)),
        ("Na", (5, 5, 5)), ("Na", (5, 5, 12)),
        ("O", (5, 5, 16)), ("H", (5.8, 5.6, 16)), ("H", (4.2, 5.6, 16)),
        ("O", (9.5, 4.5, 15)), ("H", (9.5, 3.8, 15.7)), ("H", (9.5, 3.8, 14.3))]
EL = [e for e, _ in HOST]
TYPES = ["Fe", "C", "N", "Na", "O", "H"]
HBOX, LBOX = (10.0, 10.0, 20.0), (20.0, 20.0, 20.0)
TRAIN_MIN = {"Fe-Na": 3.0, "Na-Na": 3.5, "C-Na": 2.0, "N-Na": 2.0, "Na-O": 2.0, "Na-H": 1.5,
             "O-O": 2.2, "O-H": 0.9, "H-H": 1.2, "C-O": 1.5}      # other pairs: 0.5
SEED = "toy-1"


def lattice():
    return [[p[0] + 10 * (b % 2), p[1] + 10 * (b // 2), p[2]] for b in range(4) for _, p in HOST]


def lid(b, i):
    """0-based lattice index of host atom i (1-based) in block b."""
    return 12 * b + i - 1


def at(b, x, y, z):
    return [x + 10 * (b % 2), y + 10 * (b // 2), z]


def fe_plus(b, i, d):
    p = lattice()[lid(b, i)]
    return [p[0] + d[0], p[1] + d[1], p[2] + d[2]]


def source_frames():
    """frame -> lattice positions; quiet frames are the lattice start."""
    out = {}
    # S1, frame 1: Na 17 (block 1) at Fe 14 across the x boundary: Fe-Na 2.2825 (built)
    p = lattice()
    p[lid(1, 5)] = [0.6, 7, 13]
    out[1] = p
    # S2, frame 6: Na 29-30 (block 2) at 3.0 A, water O 31 2.5 A from Na 30 (built, the
    # motif water takes the slot of the nearest host water)
    p = lattice()
    p[lid(2, 6)] = at(2, 5, 5, 8)
    p[lid(2, 7)], p[lid(2, 8)], p[lid(2, 9)] = at(2, 5, 5, 10.5), at(2, 5.8, 5.6, 10.5), \
        at(2, 4.2, 5.6, 10.5)
    out[6] = p
    # S3, frame 11: Na 41 (block 3) 1.96 A from Fe 37, N-Na 1.84; C 39 moved below the Fe,
    # so the host's C lands 1.17 A from the Na (dropped: depth C-Na)
    p = lattice()
    p[lid(3, 5)] = fe_plus(3, 1, (0.8, 0.8, 1.6))
    p[lid(3, 3)] = at(3, 2, 2, 4.0)
    out[11] = p
    # S4, frame 16: Na 29 at Fe 26 (2.33 A); block 2's second water moved away, so the
    # host's sits 1.3 A from the Na (dropped: waters)
    p = lattice()
    p[lid(2, 5)] = fe_plus(2, 2, (0, -2.0, -1.2))
    p[lid(2, 10)], p[lid(2, 11)], p[lid(2, 12)] = at(2, 9.5, 2.0, 19.0), at(2, 9.5, 1.3, 19.7), \
        at(2, 9.5, 1.3, 18.3)
    out[16] = p
    # S5, frame 21: Na 17 at Fe 13 (2.345 A) with water O 19; C 15 and N 16 moved below
    # the Fe, so the host's C lands 0.82 A from the motif O (dropped: coverage C-O)
    p = lattice()
    p[lid(1, 5)] = fe_plus(1, 1, (1.5, 1.5, 1.0))
    p[lid(1, 3)], p[lid(1, 4)] = at(1, 2, 2, 3.1), at(1, 2, 2, 1.95)
    p[lid(1, 7)] = fe_plus(1, 1, (0.3, 0.3, 2.6))
    p[lid(1, 8)] = fe_plus(1, 1, (1.1, 0.9, 2.6))
    p[lid(1, 9)] = fe_plus(1, 1, (-0.5, 0.9, 2.6))
    out[21] = p
    # S6, frame 24, outside the range: Fe-Na 1.0 (not a source, not a cap)
    p = lattice()
    p[lid(0, 5)] = fe_plus(0, 1, (0, 0, 1.0))
    out[24] = p
    return out


def data_text(els, pos, box):
    lines = ["# toy", "", "{} atoms".format(len(els)), "6 atom types", ""]
    lines += ["0.0 {:.6f} {}lo {}hi".format(box[k], c, c) for k, c in enumerate("xyz")]
    lines += ["", "Masses", ""] + ["{} 1.0  # {}".format(k + 1, e) for k, e in enumerate(TYPES)]
    lines += ["", "Atoms # atomic", ""]
    lines += ["{} {} {:.6f} {:.6f} {:.6f}".format(k + 1, TYPES.index(e) + 1, *p)
              for k, (e, p) in enumerate(zip(els, pos))]
    return "\n".join(lines) + "\n"


def traj_text(els, frames):
    return "".join("{}\n Atoms. Timestep: {}\n".format(len(els), 100 * k) + "".join(
        "{} {:.6f} {:.6f} {:.6f}\n".format(e, *p) for e, p in zip(els, pos))
        for k, pos in enumerate(frames))


def host_frames(flag_at=None):
    out = []
    for k in range(8):
        p = [list(q) for _, q in HOST]
        p[10][0] += 0.001 * k                       # distinct frames, no flag
        if k == flag_at:
            p[5] = [5, 5, 8.0]                      # Na-Na 3.0: flagged
        out.append(p)
    return out


def quiet(fn):
    with contextlib.redirect_stdout(io.StringIO()):
        return fn()


def write_inputs(t, lattice_pos=None, frames=(0, 21), seed=SEED):
    for d in ("src", "host"):
        (t / d).mkdir(exist_ok=True)
        (t / d / "in.lmp").write_text("units           metal\ntimestep        0.001000\n")
    lels = EL * 4
    (t / "src" / "start.data").write_text(data_text(lels, lattice_pos or lattice(), LBOX))
    sf = source_frames()
    (t / "src" / "traj.xyz").write_text(traj_text(lels, [sf.get(k, lattice()) for k in range(26)]))
    (t / "host" / "start.data").write_text(data_text(EL, [q for _, q in HOST], HBOX))
    (t / "host" / "h1.xyz").write_text(traj_text(EL, host_frames(flag_at=5)))
    (t / "host" / "h2.xyz").write_text(traj_text(EL, host_frames()))
    rows = ["pair\td_min_A\tframe\tconfig_type\ti\tj"]
    rows += ["{}\t{}\t0\tx\t0\t1".format(p, TRAIN_MIN.get(p, 0.5)) for p in cs.PAIRS]
    (t / "train.tsv").write_text("\n".join(rows) + "\n")
    for traj, start, out in (("src/traj.xyz", "src/start.data", "src/screen"),
                             ("host/h1.xyz", "host/start.data", "host/s1"),
                             ("host/h2.xyz", "host/start.data", "host/s2")):
        if not (t / out).exists():
            quiet(lambda: cs.traj(str(t / traj), str(t / start), str(t / "train.tsv"),
                                  str(t / out)))
    cfg = {"description": "toy", "train_tsv": "train.tsv", "dt_fs": 1.0, "spacing_ps": 0.5,
           "na_pairs": ["Fe-Na", "C-Na", "N-Na", "Na-Na"], "water_radius_A": 3.0,
           "host_min_ps": 0.3, "seed": seed, "lattice": "src/start.data",
           "sources": [{"name": "s1", "flags": "src/screen/flags.tsv", "traj": "src/traj.xyz",
                        "start": "src/start.data", "frames": list(frames)}],
           "host_start": "host/start.data",
           "hosts": [{"name": "h1", "flags": "host/s1/flags.tsv", "traj": "host/h1.xyz"},
                     {"name": "h2", "flags": "host/s2/flags.tsv", "traj": "host/h2.xyz"}]}
    (t / "cfg.json").write_text(json.dumps(cfg))
    return cfg


def run(t, out="out"):
    return df.set_b3(str(t / "cfg.json"), str(t / out), root=str(t), commit="abc")


def read_frames(path):
    out = []
    for blk in df.frame_blocks(str(path)):
        out.append(([l.split()[0] for l in blk[2:]],
                    [[float(x) for x in l.split()[1:4]] for l in blk[2:]], blk[1]))
    return out


def d(p, q, box=HBOX):
    return df.dist(p, q, box)


class SetB3Test(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.t = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_build_drop_and_outputs(self):
        t = self.t
        write_inputs(t)
        info, rows = run(t)
        self.assertEqual((info["n_motifs"], info["n_frames"], info["n_dropped"]), (5, 2, 3))
        self.assertEqual(info["sources"][0]["n_kept"], 5)
        self.assertEqual([(r[2], r[6], r[-1]) for r in rows],
                         [(1, "dc1_B3_Fe-Na", 12), (6, "dc1_B3_Na-Na", 12)])
        reasons = [(x["frame"], x["reason"].split(" ")[0] + " " + x["reason"].split(" ")[1])
                   for x in info["dropped"]]
        self.assertEqual(reasons, [(11, "depth: C-Na"), (16, "waters: 1"), (21, "coverage: C-O")])
        self.assertEqual(info["dropped_by_reason"], {"depth": 1, "waters": 1, "coverage": 1})
        # caps: the smallest flag per kind in range (frame 24's Fe-Na 1.0 is outside);
        # no C-Na flag in range, so its cap is the training minimum
        self.assertEqual(info["caps_A"], {"Fe-Na": 1.9596, "C-Na": 2.0, "N-Na": 1.8392,
                                          "Na-Na": 3.0})
        fr = read_frames(t / "out" / "frames.xyz")
        hostpos = [list(q) for _, q in HOST]
        for sym, _, _ in fr:
            self.assertEqual(sym, EL)                     # D1: host count and order
        # S1: Na 17 into the slot of host Na 6, its Fe vector kept across the boundary
        sym, pos, head = fr[0]
        b = info["built"][0]
        self.assertEqual((b["motif_na"], b["ref_fe"], b["host_fe"], b["na_slots"]),
                         ([17], 14, 2, [6]))
        for k, v in enumerate([0.6, 7, 13]):
            self.assertAlmostEqual(pos[5][k], v, places=6)
        self.assertAlmostEqual(d(pos[5], pos[1]), 2.282542442, places=6)
        for k in range(12):
            if k != 5:
                self.assertLess(d(pos[k], hostpos[k]), 0.01)
        self.assertIn("dc1_motif_na=17", head)
        self.assertIn("dc1_group=s1_f001_na17", head)
        # S2: Na 29-30 into host Na 5-6, the motif water into the nearest host water's slots
        sym, pos, head = fr[1]
        b = info["built"][1]
        self.assertEqual((b["motif_na"], b["motif_water_o"], b["ref_fe"], b["na_slots"],
                          b["water_slots_o"], b["host_waters_clash"], b["host_waters_extra"]),
                         ([29, 30], [31], 25, [5, 6], [7], 0, 1))
        want = {4: (5, 5, 5), 5: (5, 5, 8), 6: (5, 5, 10.5), 7: (5.8, 5.6, 10.5),
                8: (4.2, 5.6, 10.5)}
        for k, p in want.items():
            self.assertLess(d(pos[k], p), 1e-6)
        self.assertAlmostEqual(d(pos[4], pos[5]), 3.0, places=6)
        # hosts: the first five candidates in sha256 order; never flagged or early ones
        cands = [("h1", k) for k in (3, 4, 6, 7)] + [("h2", k) for k in (3, 4, 5, 6, 7)]
        key = lambda c: hashlib.sha256("{}:{}:{}".format(SEED, *c).encode()).hexdigest()
        got = sorted(info["built"] + info["dropped"], key=lambda x: x["frame"])
        self.assertEqual([(x["host"], x["host_frame"]) for x in got], sorted(cands, key=key)[:5])
        self.assertEqual(info["n_host_candidates"], 9)
        # outputs: checksums, and pick reads the set
        sums = (t / "out" / "SHA256SUMS").read_text().split("\n")
        for line, name in zip(sums, ("frames.xyz", "manifest.tsv")):
            self.assertEqual(line, "{}  {}".format(
                hashlib.sha256((t / "out" / name).read_bytes()).hexdigest(), name))
        pinfo, prow = df.pick(str(t / "out"), str(t / "picked"), [1], commit="abc")
        self.assertEqual((pinfo["n_atoms"], prow[0][1:3]), ([12], ["s1", "6"]))

    def test_seed_orders_hosts(self):
        write_inputs(self.t, seed="other")
        info, _ = run(self.t)
        cands = [("h1", k) for k in (3, 4, 6, 7)] + [("h2", k) for k in (3, 4, 5, 6, 7)]
        key = lambda c: hashlib.sha256("other:{}:{}".format(*c).encode()).hexdigest()
        got = sorted(info["built"] + info["dropped"], key=lambda x: x["frame"])
        self.assertEqual([(x["host"], x["host_frame"]) for x in got], sorted(cands, key=key)[:5])

    def test_range_limits_sources(self):
        write_inputs(self.t, frames=(0, 10))
        info, rows = run(self.t)
        self.assertEqual(info["n_motifs"], 2)
        self.assertEqual(info["caps_A"]["Fe-Na"], 2.2825)

    def test_refusals(self):
        t = self.t
        lat = lattice()
        lat[3][2] += 0.01                                   # one site off
        write_inputs(t, lattice_pos=lat)
        with self.assertRaisesRegex(df.FramesError, "site mismatch"):
            run(t)
        write_inputs(t, frames=(5, 2))
        with self.assertRaisesRegex(df.FramesError, "frames must be"):
            run(t)
        cfg = write_inputs(t)
        cfg["extra"] = 1
        (t / "cfg.json").write_text(json.dumps(cfg))
        with self.assertRaisesRegex(df.FramesError, "unknown keys"):
            run(t)
        cfg = write_inputs(t)
        cfg["na_pairs"] = ["Na-O"]
        (t / "cfg.json").write_text(json.dumps(cfg))
        with self.assertRaisesRegex(df.FramesError, "na_pairs"):
            run(t)
        write_inputs(t)
        run(t)
        with self.assertRaisesRegex(df.FramesError, "exists"):
            run(t)


if __name__ == "__main__":
    unittest.main()
