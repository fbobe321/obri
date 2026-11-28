#!/usr/bin/env python
"""EXP-NSE02 mechanism probe: WHY proportional expansion goes silent.

Single-volley convergent-recruitment diagnostic (real vs proportional_1x). The LIF
threshold is 7 mV above rest; crossing it in one volley needs ~45 coincident
excitatory contacts (FLY04b-calibrated ~0.57 mV peak-v per mV of summed synaptic g,
w_syn = 0.275 mV/contact). We measure, for the 21 driven neurons, how their excitatory
fan-out CONVERGES onto downstream targets in each graph. Replication preserves the real
convergence (it IS the real circuit); Chung-Lu preserves degree + E/I ratio but
RANDOMISES edge placement, scattering the fan-out so targets rarely reach threshold.

Run locally (needs projectv + the 630 parquet); writes results/mechanism.json.
"""
from __future__ import annotations
import json
import os
import numpy as np
from projectv.scaling import graph_expand as gx

PARQUET = "external/shiu/2023_03_23_connectivity_630_final.parquet"
SEED = 20260101
THR_CONTACTS = 45  # ~ one-volley ignition threshold in excitatory contacts
NEU_SUGAR_FLYID = [
    720575940624963786, 720575940630233916, 720575940637568838, 720575940638202345,
    720575940617000768, 720575940630797113, 720575940632889389, 720575940621754367,
    720575940621502051, 720575940640649691, 720575940639332736, 720575940616885538,
    720575940639198653, 720575940620900446, 720575940617937543, 720575940632425919,
    720575940633143833, 720575940612670570, 720575940628853239, 720575940629176663,
    720575940611875570,
]


def convergence(g, driven):
    exc = g.sign > 0
    sel = np.isin(g.pre, driven) & exc
    summed = np.bincount(g.post[sel], weights=g.contacts[sel], minlength=g.n_nodes)
    return {
        "exc_out_edges_from_driven": int(sel.sum()),
        "downstream_targets_reached": int((summed > 0).sum()),
        "max_exc_contacts_on_one_target": float(summed.max()),
        "targets_ge_threshold": int((summed >= THR_CONTACTS).sum()),
        "threshold_contacts": THR_CONTACTS,
    }


def main():
    base = gx.load_real_connectome(PARQUET, release="630")
    import pandas as pd
    df = pd.read_parquet(PARQUET, columns=["Presynaptic_ID", "Postsynaptic_ID"])
    uniq = np.unique(np.concatenate([df["Presynaptic_ID"].to_numpy(),
                                     df["Postsynaptic_ID"].to_numpy()]))
    sugar = np.searchsorted(uniq, np.array(NEU_SUGAR_FLYID))
    prop = gx.proportional(base, 1.0, seed=SEED)
    rng = np.random.default_rng(SEED + 777)
    drv_prop = np.sort(rng.choice(prop.n_nodes, size=21, replace=False))

    out = {
        "experiment": "EXP-NSE02-mechanism",
        "note": ("single-volley convergent-recruitment probe; explains proportional "
                 "silence = randomised edge placement scatters fan-out below the "
                 "ignition threshold. degree+E/I preserved, placement not."),
        "real_1x": convergence(base, sugar),
        "proportional_1x": convergence(prop, drv_prop),
    }
    os.makedirs(os.path.join(os.path.dirname(__file__), "results"), exist_ok=True)
    p = os.path.join(os.path.dirname(__file__), "results", "mechanism.json")
    with open(p, "w") as f:
        json.dump(out, f, indent=2)
    print(json.dumps(out, indent=2))
    print("wrote", p)


if __name__ == "__main__":
    main()
