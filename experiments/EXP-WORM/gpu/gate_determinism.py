"""PORTABILITY / DETERMINISM GATE for distributed EXP-WORM add-measured-property fits.

Re-runs ONE already-completed fit (default flip_matched_000) at the FULL FROZEN ABC budget
in an ISOLATED scratch outdir, reusing the frozen engine UNCHANGED (worm_addprop_run.run_unit,
worm_infer, measured_constraint, snsr01/02). Prints the held amp.mean so it can be compared,
bit-for-bit / within tolerance, to the committed fit's amp.mean produced on the reference host
(.22). This is the HARD cross-host scientific-validity check: a node is allowed to join the
distributed claim queue ONLY if |delta amp.mean| < 1e-4 vs the committed reference.

It does NOT modify the frozen design: it re-derives nothing, changes no seed/budget, and writes
only into its own --outdir (never the shared claim store).

Usage:
  python gate_determinism.py --id flip_matched_000 --device cuda --outdir <scratch>
Compare the printed GATE_AMP_MEAN against the committed fits/<id>.json "amp"."mean".
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import torch
import worm_infer as WI
from measured_constraint import MeasuredConstraint
import snsr02_hopstrat as H2
import worm_addprop_run as R


def parse_unit(fit_id, K=50):
    """Reconstruct the (mode, seed) for a fit id exactly as build_worklist does."""
    if fit_id == "B":
        return dict(id="B", mode="baseline", seed=0)
    if fit_id == "M":
        return dict(id="M", mode="receptor", seed=0)
    for nt in R.NULL_TYPES:
        if fit_id.startswith(nt + "_"):
            k = int(fit_id[len(nt) + 1:])
            return dict(id=fit_id, mode=nt, seed=k)
    raise SystemExit(f"unknown fit id: {fit_id}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", default="flip_matched_000")
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--chunk", type=int, default=1024)
    ap.add_argument("--outdir", default=os.path.join(HERE, "outputs", "addprop_gate"))
    args = ap.parse_args()

    if args.device == "cuda" and not torch.cuda.is_available():
        raise SystemExit("cuda requested but not available")

    unit = parse_unit(args.id)
    outdir = args.outdir
    fitdir = os.path.join(outdir, "fits")
    ckdir = os.path.join(outdir, "ckpt")
    for p in (outdir, fitdir, ckdir):
        os.makedirs(p, exist_ok=True)

    def log(*a):
        print("[gate]", *a, flush=True)

    # ---- frozen shared setup (identical to worm_addprop_run.main) ----
    d = WI.load_data()
    chem, gap = d["chem"], d["gap"]
    mc = MeasuredConstraint()
    assert list(mc.names) == list(d["names"]), "receptor table / connectome name order mismatch"
    targets = WI._prep_targets(WI.build_targets(d, d["train"]))
    dist_mat = H2.hop_distances(d["names"], chem, gap)
    held = d["held"]

    ctx = dict(d=d, chem=chem, gap=gap, mc=mc, targets=targets, dist_mat=dist_mat, held=held,
               bud=dict(R.FROZEN), device=args.device, chunk=args.chunk, ckdir=ckdir,
               fitpath=lambda i: os.path.join(fitdir, i + ".json"), log=log)

    log(f"host={os.uname().nodename} gpu={torch.cuda.get_device_name(0) if args.device=='cuda' else 'cpu'} "
        f"torch={torch.__version__} unit={unit} budget={R.FROZEN} abc_seed={R.ABC_SEED}")
    rec = R.run_unit(unit, ctx)
    print(f"GATE_ID {rec['id']}")
    print(f"GATE_HOST {rec['host']}")
    print(f"GATE_DEVICE {rec['device_name']}")
    print(f"GATE_TORCH {torch.__version__}")
    print(f"GATE_AMP_MEAN {rec['amp']['mean']!r}")
    print(f"GATE_BEST_TRAIN {rec['best_train_score']!r}")
    print(f"GATE_SIGNED_MEAN {rec['signed']['mean']!r}")
    print(f"GATE_WALL_S {rec['wall_s']!r}")
    # machine-readable sidecar
    with open(os.path.join(outdir, "gate_result.json"), "w") as f:
        json.dump(dict(id=rec["id"], host=rec["host"], device=rec["device_name"],
                       torch=torch.__version__, amp_mean=rec["amp"]["mean"],
                       best_train=rec["best_train_score"], signed_mean=rec["signed"]["mean"],
                       wall_s=rec["wall_s"]), f, indent=2)


if __name__ == "__main__":
    main()
