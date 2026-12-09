#!/usr/bin/env python3
"""Best validation epoch of one head in MACE logs (R(run, N) of docs/v3-ablations.md).

    python3 src/training_log.py [--head Default] [--epochs N[,N...]] LOG [LOG ...]

LOG is MACE's text log (`MACE_models/<name>_run-<seed>.log`), single- or multihead. Its
validation lines read
    ... INFO: Epoch 145: head: Default, loss=0.01335, RMSE_E_per_atom=  5.02 meV,
              RMSE_F=  116.45 meV / A[, RMSE_stress=...]
and "Initial: head: ..." for the starting model. For each LOG and each N, among the epochs
of the head with index < N (all epochs if --epochs is not given), the epoch with the lowest
validation loss (the earliest one on a tie; MACE keeps a new checkpoint only on a strictly
lower loss) is printed with its RMSE_E per atom (meV) and RMSE_F (meV/A), as logged. One more
row, N = "initial", gives the head's Initial line, if any. Output: TSV on stdout.
epochs_read, first_epoch and last_epoch show which epochs were there (early stopping, a run
continued from a checkpoint). A line that starts like a validation line but does not parse,
or a second line for the same (epoch, head), is an error: a log appended by a resubmitted job
is refused, not merged. Standard library only, Python >= 3.6.
"""
import argparse
import math
import os
import re
import sys

COLUMNS = ("log", "head", "N", "epochs_read", "first_epoch", "last_epoch", "best_epoch",
           "loss", "RMSE_E_meV_per_atom", "RMSE_F_meV_per_A")
CANDIDATE = re.compile(r"INFO: (?:Initial|Epoch \d+):")
LINE = re.compile(r"INFO: (?:Initial|Epoch (?P<epoch>\d+)): head: (?P<head>\S+), "
                  r"loss=\s*(?P<loss>\S+), RMSE_E_per_atom=\s*(?P<e>\S+) meV, "
                  r"RMSE_F=\s*(?P<f>\S+) meV / A(?:, |$)")


class LogError(Exception):
    pass


def read_log(path):
    """-> (initial {head: row}, epochs {(epoch, head): row}); row = dict(epoch, head, loss,
    rmse_e, rmse_f), epoch None for the Initial line."""
    initial, epochs = {}, {}
    with open(path) as f:
        for k, line in enumerate(f, 1):
            if not CANDIDATE.search(line):
                continue
            m = LINE.search(line.rstrip("\n"))
            if m is None:
                raise LogError("{} line {}: not a validation line: {}".format(
                    path, k, line.strip()))
            try:
                row = {"epoch": None if m.group("epoch") is None else int(m.group("epoch")),
                       "head": m.group("head"), "loss": float(m.group("loss")),
                       "rmse_e": float(m.group("e")), "rmse_f": float(m.group("f"))}
            except ValueError:
                raise LogError("{} line {}: a value does not parse: {}".format(
                    path, k, line.strip()))
            if row["epoch"] is None:
                key, store, what = row["head"], initial, "Initial"
            else:
                key, store, what = (row["epoch"], row["head"]), epochs, "epoch {}".format(
                    row["epoch"])
            if key in store:
                raise LogError("{} line {}: second line for {}, head {} (log appended by a "
                               "resubmitted job?)".format(path, k, what, row["head"]))
            store[key] = row
    return initial, epochs


def best(epochs, head, n=None):
    """Row with the lowest finite loss among the head's epochs with index < n (all if n is
    None); the earliest epoch on a tie. -> (row, epochs read)."""
    rows = sorted((r for (ep, h), r in epochs.items() if h == head and (n is None or ep < n)),
                  key=lambda r: r["epoch"])
    finite = [r for r in rows if math.isfinite(r["loss"])]
    if not finite:
        raise LogError("head {}: no epoch with a finite loss{}".format(
            head, "" if n is None else " below epoch {}".format(n)))
    return min(finite, key=lambda r: (r["loss"], r["epoch"])), rows


def report(path, head, ns):
    """-> list of output rows (dicts, COLUMNS keys) for one log."""
    initial, epochs = read_log(path)
    heads = sorted({h for _, h in epochs} | set(initial))
    if head not in heads:
        raise LogError("{}: no head {} (heads: {})".format(path, head, ", ".join(heads) or
                                                            "none"))
    out = []
    if head in initial:
        r = initial[head]
        out.append({"log": path, "head": head, "N": "initial", "epochs_read": 0,
                    "first_epoch": "", "last_epoch": "", "best_epoch": "initial",
                    "loss": r["loss"], "rmse_e": r["rmse_e"], "rmse_f": r["rmse_f"]})
    for n in ns:
        b, rows = best(epochs, head, n)
        out.append({"log": path, "head": head, "N": "all" if n is None else n,
                    "epochs_read": len(rows), "first_epoch": rows[0]["epoch"],
                    "last_epoch": rows[-1]["epoch"], "best_epoch": b["epoch"],
                    "loss": b["loss"], "rmse_e": b["rmse_e"], "rmse_f": b["rmse_f"]})
    return out


def parse_epochs(text):
    try:
        ns = [int(x) for x in text.split(",")]
    except ValueError:
        raise argparse.ArgumentTypeError("--epochs: integers separated by commas")
    if any(n < 1 for n in ns):
        raise argparse.ArgumentTypeError("--epochs: each N must be >= 1")
    return ns


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--head", default="Default")
    p.add_argument("--epochs", type=parse_epochs, default=[None],
                   help="N[,N...]: epochs with index < N (default: all)")
    p.add_argument("logs", nargs="+")
    a = p.parse_args(argv)
    try:
        rows = []
        for path in a.logs:
            if not os.path.isfile(path):
                raise LogError("{}: not a file".format(path))
            rows.extend(report(path, a.head, a.epochs))
    except (LogError, OSError) as e:
        print("ERROR: {}".format(e), file=sys.stderr)
        return 1
    print("\t".join(COLUMNS))
    for r in rows:
        print("\t".join(str(v) for v in (
            r["log"], r["head"], r["N"], r["epochs_read"], r["first_epoch"], r["last_epoch"],
            r["best_epoch"], "{:.8f}".format(r["loss"]), "{:.2f}".format(r["rmse_e"]),
            "{:.2f}".format(r["rmse_f"]))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
