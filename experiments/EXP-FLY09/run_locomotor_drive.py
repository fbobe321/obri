"""EXP-FLY09 -- Run the Shiu LIF connectome with the PRE-COMMITTED locomotor drive.

Drives locomotion-associated neurons (descending neurons and/or central complex, identified
purely by FlyWire cell type -- see drive_spec.json) as the "walk" state and lets spikes
propagate through the 127,400-neuron Shiu LIF model (reuse of the EXP-FLY02 driving pattern).
The undriven network is the "rest" baseline (near-silent). Spike parquets are written to
results/fly/ (gitignored) for the comparison harness.

STRICT: the drive set is fixed by cell type (never tuned to the recording). The only free
quantity is the global Poisson rate r_poi, swept as a documented sensitivity (not fit).

Run: .venv/bin/python experiments/EXP-FLY09/run_locomotor_drive.py <variant> <r_poi_hz> [n_run]
  variant in {DN_union_CX, DN_only, CX_only}
"""
from __future__ import annotations

import json
import os
import resource
import sys
import time

import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SHIU = os.path.join(ROOT, "external", "shiu")
RES = os.path.join(ROOT, "results", "fly")
os.makedirs(RES, exist_ok=True)


def drive_ids(variant: str) -> list[int]:
    """Deterministic locomotor drive id list (cell-type selected, intersected with model)."""
    sys.path.insert(0, ROOT)
    from projectv.living import fly_atlas as fa
    ann = fa.load_annotations()
    comp = pd.read_csv(os.path.join(SHIU, "2023_03_23_completeness_630_final.csv"))
    in_model = set(comp.iloc[:, 0].astype("int64").tolist())
    dn = set(ann[ann["super_class"] == "descending"]["root_id"].astype("int64").tolist())
    cx = set(ann[ann["cell_class"] == "CX"]["root_id"].astype("int64").tolist())
    if variant == "DN_only":
        sel = dn
    elif variant == "CX_only":
        sel = cx
    elif variant == "DN_union_CX":
        sel = dn | cx
    else:
        raise ValueError(f"unknown variant {variant!r}")
    return sorted(i for i in sel if i in in_model)


def main():
    variant = sys.argv[1] if len(sys.argv) > 1 else "DN_union_CX"
    r_poi_hz = float(sys.argv[2]) if len(sys.argv) > 2 else 150.0
    n_run = int(sys.argv[3]) if len(sys.argv) > 3 else 2

    t_run_ms = float(sys.argv[4]) if len(sys.argv) > 4 else 1000.0
    ids = drive_ids(variant)
    exp = f"locomotor_{variant}_r{int(r_poi_hz)}_n{n_run}"
    out = os.path.join(RES, f"{exp}.parquet")
    print(f"EXP-FLY09 locomotor drive: variant={variant} r_poi={r_poi_hz}Hz n_run={n_run} "
          f"t_run={t_run_ms}ms n_drive={len(ids)}", flush=True)

    comp_path = os.path.join(SHIU, "2023_03_23_completeness_630_final.csv")
    con_path = os.path.join(SHIU, "2023_03_23_connectivity_630_final.parquet")
    sys.path.insert(0, SHIU)
    os.chdir(SHIU)
    from brian2 import Hz, ms, PoissonGroup, Synapses, Network, prefs
    from model import default_params, create_model, get_spk_trn, construct_dataframe

    params = dict(default_params)
    params["r_poi"] = r_poi_hz * Hz
    params["t_run"] = t_run_ms * ms

    # flywire id -> brian index
    df_comp = pd.read_csv(comp_path, index_col=0)
    flyid2i = {j: i for i, j in enumerate(df_comp.index)}
    i2flyid = {i: j for j, i in flyid2i.items()}
    drive_idx = np.array([flyid2i[n] for n in ids], dtype=np.int64)

    t0 = time.time()
    res = []
    for tr in range(n_run):
        neu, syn, spk_mon = create_model(comp_path, con_path, params)
        # VECTORISED equivalent of the EXP-FLY02 per-neuron PoissonInput drive: one PoissonGroup
        # neuron per drive target, each at rate r_poi, one-to-one synapse adding w_syn*f_poi to v
        # (identical semantics to model.poi(); PoissonInput==independent Poisson onto target_var='v').
        neu.rfc[drive_idx] = 0 * ms
        pg = PoissonGroup(len(drive_idx), rates=params["r_poi"], name="drive_poisson")
        wdrive = params["w_syn"] * params["f_poi"]
        drv = Synapses(pg, neu, on_pre="v_post += wdrive", namespace={"wdrive": wdrive},
                       name="drive_syn")
        drv.connect(i=np.arange(len(drive_idx)), j=drive_idx)
        net = Network(neu, syn, spk_mon, pg, drv)
        net.run(params["t_run"])
        res.append(get_spk_trn(spk_mon))
        print(f"  trial {tr}: spikes={sum(len(v) for v in res[-1].values())} "
              f"neurons_fired={len(res[-1])} ({time.time()-t0:.0f}s)", flush=True)
        del neu, syn, spk_mon, pg, drv, net
    df = construct_dataframe(res, exp, i2flyid)
    df.to_parquet(out, compression="brotli")
    elapsed = time.time() - t0
    maxrss_gb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6
    n_fired = df["flywire_id"].nunique()
    meta = {"variant": variant, "r_poi_hz": r_poi_hz, "n_run": n_run, "n_drive": len(ids),
            "out": out, "total_spikes": int(len(df)), "n_neurons_fired": int(n_fired),
            "wall_s": round(elapsed, 1), "peak_rss_gb": round(maxrss_gb, 2)}
    print(json.dumps(meta, indent=2))
    with open(os.path.join(RES, f"{exp}_meta.json"), "w") as fp:
        json.dump(meta, fp, indent=2)
    print("status=completed")


if __name__ == "__main__":
    main()
