#!/usr/bin/env python3
"""G1 — Reproduce the Shiu et al. reference fly-brain simulation (V-001, FR-03).

Capability gate G1 exit criterion (PRD section 6):
    "Documented replication of selected Shiu or Eon tests."

Selected test: the **sugarR** experiment from the Shiu model's own
``example.ipynb`` — activate 21 sugar-sensing neurons as Poisson inputs and
measure the resulting whole-brain firing-rate pattern. The upstream repository
ships a 30-trial reference output (``results/example/sugarR.parquet``); this
harness re-runs the simulation here, computes per-neuron firing rates, and
quantitatively compares them to that reference.

What "reproduction" means here (PRD evidence ladder, 3.1 — Dynamics level):
the Poisson drive is stochastic, so individual spike *times* are not expected
to match. We assert agreement of the firing-rate *pattern* across neurons
(Pearson + Spearman correlation, top-neuron overlap, and the paper's MN9
motor-neuron readout). Deviations (Brian2 version, trial count) are recorded,
per FR-03, rather than hidden.

Usage:
    .venv/bin/python experiments/g1_shiu_reproduction.py [--n-run 6] [--rate 150]
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHIU_DIR = os.path.join(ROOT, "external", "Drosophila_brain_model")

if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from projectv.experiments import ExperimentRegistry, Scorecard  # noqa: E402
from projectv.provenance import Manifest, Artifact  # noqa: E402

# The 21 sugar-sensing neurons activated in the reference example (FlyWire IDs).
NEU_SUGAR = [
    720575940624963786, 720575940630233916, 720575940637568838,
    720575940638202345, 720575940617000768, 720575940630797113,
    720575940632889389, 720575940621754367, 720575940621502051,
    720575940640649691, 720575940639332736, 720575940616885538,
    720575940639198653, 720575940620900446, 720575940617937543,
    720575940632425919, 720575940633143833, 720575940612670570,
    720575940628853239, 720575940629176663, 720575940611875570,
]
MN9_ID = 720575940660219265  # motor neuron MN9 — the paper's downstream readout

# v630 release (what the paper used), shipped inside the Shiu repo.
PATH_COMP = os.path.join(SHIU_DIR, "2023_03_23_completeness_630_final.csv")
PATH_CON = os.path.join(SHIU_DIR, "2023_03_23_connectivity_630_final.parquet")
REF_PARQUET = os.path.join(SHIU_DIR, "results", "example", "sugarR.parquet")
REF_N_RUN = 30  # trials behind the shipped reference output


def _shiu_commit() -> str:
    try:
        out = subprocess.run(["git", "-C", SHIU_DIR, "rev-parse", "HEAD"],
                             capture_output=True, text=True, timeout=10)
        return out.stdout.strip()
    except Exception:
        return "unknown"


def _rates(df, n_run, t_run_s):
    """Per-neuron mean firing rate (Hz) from a spike dataframe."""
    import utils as utl
    df_rate, _ = utl.get_rate(df, t_run=t_run_s, n_run=n_run)
    # df_rate is a pivot indexed by flyid with one column (the exp name)
    col = df_rate.columns[0]
    return df_rate[col]


def reproduce(n_run: int, rate_hz: float, n_proc: int = -1) -> None:
    # --- imports that require the external repo + brian2 ---
    sys.path.insert(0, SHIU_DIR)
    from brian2 import Hz, ms
    from model import run_exp, default_params
    import utils as utl

    if not os.path.exists(REF_PARQUET):
        raise FileNotFoundError(
            f"reference output missing: {REF_PARQUET}. Clone the Shiu repo into "
            f"{SHIU_DIR} first (see data-manifests/acquisition_plan.yaml).")

    import brian2
    params = dict(default_params)
    params["n_run"] = n_run
    params["r_poi"] = rate_hz * Hz
    t_run_s = float(params["t_run"] / ms) / 1000.0

    reg = ExperimentRegistry(root=os.path.join(ROOT, "results"))
    card = Scorecard(title="V-001 Shiu sugarR reproduction (G1)")

    with reg.run(
        "V-001",
        title="Reproduce Shiu sugarR (sugar-neuron activation)",
        seed=0,
        params={
            "experiment": "sugarR",
            "n_run": n_run,
            "r_poi_hz": rate_hz,
            "t_run_s": t_run_s,
            "connectome_release": "flywire_v630",
            "n_excited": len(NEU_SUGAR),
            "shiu_commit": _shiu_commit(),
            "brian2_version": brian2.__version__,
            "brian2_version_paper": "2.5.1",
            "reference_n_run": REF_N_RUN,
        },
    ) as run:
        # --- run our reproduction ---
        with tempfile.TemporaryDirectory() as tmp:
            t0 = time.perf_counter()
            run_exp(exp_name="sugarR", neu_exc=NEU_SUGAR, path_res=tmp,
                    path_comp=PATH_COMP, path_con=PATH_CON, params=params,
                    n_proc=n_proc, force_overwrite=True)
            walltime = time.perf_counter() - t0
            ours = utl.load_exps([os.path.join(tmp, "sugarR.parquet")])

        our_rate = _rates(ours, n_run=n_run, t_run_s=t_run_s)
        ref_rate = _rates(utl.load_exps([REF_PARQUET]), n_run=REF_N_RUN,
                          t_run_s=t_run_s)

        # --- compare on the union of neurons that fired in either run ---
        idx = our_rate.index.union(ref_rate.index)
        a = our_rate.reindex(idx).fillna(0.0).to_numpy()
        b = ref_rate.reindex(idx).fillna(0.0).to_numpy()

        from scipy.stats import pearsonr, spearmanr
        # log1p compresses the heavy tail (a few neurons fire very fast)
        pearson = float(pearsonr(np.log1p(a), np.log1p(b))[0])
        spearman = float(spearmanr(a, b).statistic)

        # top-20 most active neuron overlap (Jaccard)
        k = 20
        top_ours = set(our_rate.sort_values(ascending=False).index[:k])
        top_ref = set(ref_rate.sort_values(ascending=False).index[:k])
        jaccard = len(top_ours & top_ref) / len(top_ours | top_ref)

        mn9_ours = float(our_rate.get(MN9_ID, 0.0))
        mn9_ref = float(ref_rate.get(MN9_ID, 0.0))
        sugar_active = sum(1 for s in NEU_SUGAR if our_rate.get(s, 0.0) > 0)

        metrics = {
            "pearson_lograte": round(pearson, 4),
            "spearman_rate": round(spearman, 4),
            "top20_jaccard": round(jaccard, 4),
            "mn9_rate_ours_hz": round(mn9_ours, 3),
            "mn9_rate_ref_hz": round(mn9_ref, 3),
            "neurons_spiking_ours": int((our_rate > 0).sum()),
            "neurons_spiking_ref": int((ref_rate > 0).sum()),
            "sugar_neurons_active": f"{sugar_active}/{len(NEU_SUGAR)}",
            "wall_seconds": round(walltime, 1),
        }
        reg.log_metrics(run, metrics)

        # --- scorecard (Scientific = replication; Engineering = cost) ---
        card.record("scientific", "replication_accuracy", round(pearson, 3),
                    note=f"Pearson of log firing rates vs {REF_N_RUN}-trial Shiu "
                         "reference OUTPUT — reproduction of a simulation, not a fly",
                    validated_against="reference_simulation")
        card.record("scientific", "neural_response_agreement", round(spearman, 3),
                    note="Spearman rank corr vs the Shiu reference simulation; "
                         "agreement with living-fly recordings is unmeasured (V-011)",
                    validated_against="reference_simulation")
        card.record("engineering", "wall_clock_per_bio_second_s",
                    round(walltime / (n_run * t_run_s), 1))

        # --- persist artifacts ---
        rates_path = reg.add_artifact(run, "rates_comparison.json")
        with open(rates_path, "w") as fh:
            json.dump({"metrics": metrics,
                       "our_top20": [int(i) for i in top_ours],
                       "ref_top20": [int(i) for i in top_ref]}, fh, indent=2)
        card_path = reg.add_artifact(run, "scorecard.md")
        card.save(card_path)

        # --- record Shiu provenance in a reproduction manifest ---
        man = Manifest(description="G1 reproduction provenance")
        man.add(Artifact(name="shiu_drosophila_model", kind="code",
                         source="https://github.com/philshiu/Drosophila_brain_model",
                         version=_shiu_commit(),
                         local_path="external/Drosophila_brain_model",
                         disposition="cloned (pinned by commit)",
                         notes=f"brian2 {brian2.__version__} (paper used 2.5.1)"))
        man.save(os.path.join(ROOT, "data-manifests", "g1_reproduction.yaml"))

        # --- G1 verdict ---
        replicated = pearson >= 0.6 and jaccard >= 0.3 and mn9_ours > 0
        reg.log_metric(run, "g1_replicated", bool(replicated))

    print(f"\nRun {run.run_id}  status={run.status}")
    for k_, v_ in metrics.items():
        print(f"  {k_:24s} {v_}")
    print(f"\n  G1 replicated: {replicated}")
    print(f"  scorecard -> {os.path.relpath(card_path, ROOT)}")
    print("\n" + card.to_markdown())


def main() -> int:
    ap = argparse.ArgumentParser(description="G1 Shiu sugarR reproduction")
    ap.add_argument("--n-run", type=int, default=6,
                    help="number of trials (reference used 30)")
    ap.add_argument("--rate", type=float, default=150.0,
                    help="Poisson activation rate in Hz (default 150)")
    ap.add_argument("--n-proc", type=int, default=-1,
                    help="parallel worker cap (-1 = all cores; lower bounds RAM)")
    args = ap.parse_args()
    reproduce(n_run=args.n_run, rate_hz=args.rate, n_proc=args.n_proc)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
