"""EXP-FLY08d -- PRE-COMMITTED looming-VPN drive set (fixed BEFORE the matched comparison).

The looming-sensitive visual projection neurons (VPNs) used as the simulated loom response are
the canonical loom/escape LC & LPLC types, selected by FlyWire `cell_type` (data/raw/flywire/
Supplemental_file1_neuron_annotations.tsv), restricted to neurons present in the Shiu 630 model:

  * LPLC2 -- primary loom detector driving the giant-fiber escape (Klapoetke 2017; Ache 2019)
  * LC4   -- angular-velocity / loom VPN, GF escape (von Reyn 2017)
  * LC6   -- loom-responsive VPN, escape circuit (Wu 2016; Morimoto 2020)

Bilateral (both sides). This choice is FIXED and documented here before any observed comparison
(no post-hoc selection). No free parameters.

`resolve_vpn_ids()` makes the pre-committed type list -> FlyWire-root-id mapping reproducible
(the drive_vpn.py run reads the resulting ids). The resolution is deterministic:
LPLC2(210)+LC4(104)+LC6(125)=439 annotated neurons; 377 of them are present in the Shiu 630 model.
"""
import os

import numpy as np
import pandas as pd

LOOM_VPN_TYPES = ["LPLC2", "LC4", "LC6"]

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
_TSV = os.path.join(_ROOT, "data", "raw", "flywire",
                    "Supplemental_file1_neuron_annotations.tsv")
_SHIU_COMP = os.path.join(_ROOT, "external", "shiu",
                          "2023_03_23_completeness_630_final.csv")


def resolve_vpn_ids(types=LOOM_VPN_TYPES):
    """FlyWire root ids for the pre-committed loom-VPN cell types, restricted to the Shiu 630
    model (the only neurons the connectome LIF can simulate). Deterministic; no selection on data.

    Returns (sorted_ids: np.ndarray[int64], breakdown: dict[type -> n_in_shiu]).
    """
    ann = pd.read_csv(_TSV, sep="\t", usecols=["root_id", "cell_type"],
                      dtype={"root_id": "Int64"}).dropna(subset=["root_id"])
    shiu = set(pd.read_csv(_SHIU_COMP).iloc[:, 0].astype("int64"))
    ids, breakdown = [], {}
    for t in types:
        tid = [int(r) for r in ann.loc[ann["cell_type"] == t, "root_id"] if int(r) in shiu]
        breakdown[t] = len(tid)
        ids.extend(tid)
    return np.array(sorted(set(ids)), dtype="int64"), breakdown


if __name__ == "__main__":
    ids, bd = resolve_vpn_ids()
    print("loom-VPN drive (pre-committed):", bd, "| total in Shiu630:", len(ids))
    np.save("/tmp/vpn_ids.npy", ids)
    print("wrote /tmp/vpn_ids.npy")
