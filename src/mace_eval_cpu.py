#!/usr/bin/env python3
"""mace_eval_configs on CPU for a model saved on a GPU (claim ID-11, docs/a3-na-na.md).

    python src/mace_eval_cpu.py <mace_eval_configs arguments, with --device cpu>

Runs with the MACE env's python (torch, e3nn, mace), not the system python3.
e3nn's CodeGenMixin.__setstate__ (e3nn/util/codegen/_mixin.py) loads its TorchScript
buffers with torch.jit.load(buffer), with no map_location, so a model saved on CUDA cannot
be unpickled on a node without a GPU, even with --device cpu ("Found no NVIDIA driver",
job 11785985). This wrapper makes torch.jit.load default to map_location="cpu", then calls
MACE's mace.cli.eval_configs.main() with the same arguments. The model file is only read.
Written by scripts/prep_mace_eval.py --device cpu into the job script.
"""
import sys


def cpu_default(load):
    """Wrap torch.jit.load: a call without map_location maps to the CPU."""
    def wrapped(f, map_location=None, *args, **kwargs):
        return load(f, "cpu" if map_location is None else map_location, *args, **kwargs)
    return wrapped


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    import torch  # MACE env only
    torch.jit.load = cpu_default(torch.jit.load)
    from mace.cli import eval_configs
    sys.argv = ["mace_eval_configs"] + argv
    return eval_configs.main()


if __name__ == "__main__":
    sys.exit(main())
