"""Turn a MACE training checkpoint into a .model file.

Hand-made for the v3 best-checkpoint interface-1 test (owner, 2026-12-05: "copia e
converte"). MACE saves its checkpoints with the EMA weights, the ones it validates
(mace/tools/train.py, the checkpoint_handler.save calls inside ema.average_parameters()).
The checkpoint holds a state_dict only, so the architecture comes from a skeleton: the C3
smoke-run model B, trained from the same config (configs/mace/pb_mace_v3b.yaml; it differs
from the stage-1 run only in max_num_epochs). load_state_dict(strict=True) refuses any
missing or unexpected key and any shape mismatch.

Checks printed as JSON: strict load, every tensor equal to the checkpoint's after a
save/reload round trip, how many tensors differ from the skeleton, heads, and one CPU
evaluation (head Default) on the smallest frame of the validation file, finite or not.

Run with the env's python and -I:  python -I convert.py --skeleton S --checkpoint C
--out M [--frames valid.xyz]
"""
import argparse
import hashlib
import json
import math

import torch


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def one_frame_eval(model_path, frames_path):
    import numpy as np
    from ase.io import read
    from mace.calculators import MACECalculator

    frames = read(frames_path, index=":")
    i = min(range(len(frames)), key=lambda k: len(frames[k]))
    at = frames[i]
    ref_e = at.info["REF_energy"]
    ref_f = at.arrays["REF_forces"]
    calc = MACECalculator(model_paths=model_path, device="cpu",
                          default_dtype="float64", head="Default")
    at = at.copy()
    at.calc = calc
    e = at.get_potential_energy()
    f = at.get_forces()
    n = len(at)
    return {
        "frame_index": i,
        "config_type": at.info.get("config_type"),
        "natoms": n,
        "finite": bool(math.isfinite(e) and np.isfinite(f).all()),
        "dE_per_atom_eV": (e - ref_e) / n,
        "force_rmse_eV_per_A": float(np.sqrt(((f - ref_f) ** 2).mean())),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skeleton", required=True)
    ap.add_argument("--checkpoint", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--frames")
    a = ap.parse_args()

    torch.set_default_dtype(torch.float64)
    model = torch.load(a.skeleton, map_location="cpu", weights_only=False)
    ck = torch.load(a.checkpoint, map_location="cpu", weights_only=False)
    sd = ck["model"]
    skel = {k: v.clone() for k, v in model.state_dict().items()}

    model.load_state_dict(sd, strict=True)
    torch.save(model, a.out)

    back = torch.load(a.out, map_location="cpu", weights_only=False).state_dict()
    # e3nn's code-generated submodules come back through torch.jit.load, which ignores
    # map_location: some buffers can sit on cuda:0 when a GPU is visible. Compare on CPU.
    devices = sorted({str(v.device) for v in back.values()})
    back = {k: v.cpu() for k, v in back.items()}
    sd = {k: v.cpu() for k, v in sd.items()}
    skel = {k: v.cpu() for k, v in skel.items()}
    info = {
        "devices_after_reload": devices,
        "skeleton": {"path": a.skeleton, "sha256": sha256(a.skeleton)},
        "checkpoint": {"path": a.checkpoint, "sha256": sha256(a.checkpoint),
                       "lr_scheduler_last_epoch": ck["lr_scheduler"].get("last_epoch")},
        "out": {"path": a.out, "sha256": sha256(a.out)},
        "strict_load": "passed",
        "n_tensors": len(sd),
        "roundtrip_equal_to_checkpoint": all(torch.equal(back[k], sd[k]) for k in sd),
        "n_tensors_changed_vs_skeleton": sum(not torch.equal(sd[k], skel[k]) for k in sd),
        "dtypes": sorted({str(v.dtype) for v in back.values() if v.is_floating_point()}),
        "heads": list(getattr(model, "heads", [])),
    }
    if a.frames:
        info["one_frame_eval_cpu"] = one_frame_eval(a.out, a.frames)
    print(json.dumps(info, indent=1))


if __name__ == "__main__":
    main()
