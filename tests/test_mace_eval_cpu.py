"""src/mace_eval_cpu.py: torch.jit.load defaults to the CPU; MACE's eval gets the arguments.

Fake torch and mace modules: no MACE env needed (stdlib only)."""
import importlib.util
import sys
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("mace_eval_cpu", str(ROOT / "src" / "mace_eval_cpu.py"))
mec = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mec)


def fake_load(f, map_location=None, *args, **kwargs):
    return (f, map_location, args, kwargs)


class CpuDefaultTest(unittest.TestCase):
    def test_default_is_cpu_explicit_kept(self):
        load = mec.cpu_default(fake_load)
        self.assertEqual(load("buf"), ("buf", "cpu", (), {}))
        self.assertEqual(load("buf", map_location="cuda"), ("buf", "cuda", (), {}))
        self.assertEqual(load("buf", None, _extra_files={}), ("buf", "cpu", (), {"_extra_files": {}}))


class MainTest(unittest.TestCase):
    def setUp(self):
        self.saved = {k: sys.modules.get(k) for k in ("torch", "mace", "mace.cli",
                                                       "mace.cli.eval_configs")}
        self.argv = sys.argv
        self.seen = {}
        torch = types.ModuleType("torch")
        torch.jit = types.SimpleNamespace(load=fake_load)
        ev = types.ModuleType("mace.cli.eval_configs")

        def ev_main():   # what e3nn's __setstate__ does inside torch.load
            self.seen["argv"] = list(sys.argv)
            self.seen["load"] = torch.jit.load("buf")
        ev.main = ev_main
        cli = types.ModuleType("mace.cli")
        cli.eval_configs = ev
        mace = types.ModuleType("mace")
        mace.cli = cli
        sys.modules.update({"torch": torch, "mace": mace, "mace.cli": cli,
                            "mace.cli.eval_configs": ev})

    def tearDown(self):
        sys.argv = self.argv
        for k, v in self.saved.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v

    def test_main_patches_then_calls_eval(self):
        args = ["--configs", "c.xyz", "--model", "m.model", "--device", "cpu"]
        self.assertIsNone(mec.main(args))
        self.assertEqual(self.seen["argv"], ["mace_eval_configs"] + args)
        self.assertEqual(self.seen["load"][:2], ("buf", "cpu"))


if __name__ == "__main__":
    unittest.main()
