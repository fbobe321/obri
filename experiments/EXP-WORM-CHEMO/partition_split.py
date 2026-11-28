#!/usr/bin/env python3
"""EXP-WORM-CHEMO: FROZEN first-hop/downstream partition + across-animal sex-balanced split.

Deterministic design artifacts consumed by the (later, post-review) prediction run. No model
is fit here and nothing is predicted — this only FREEZES the experimental design so it cannot
be tuned on the test set. CPU, LLM-free.

- First-hop (sensory) = canonical amphid chemosensory classes present in the connectome.
  The experiment scores DOWNSTREAM neurons only (sensory responding to their cognate chemical
  is the trivial first-hop; SNSR-01 already established that).
- Downstream = recorded ∩ Cook2019-herm-connectome, minus first-hop.
- Split = across-animal, sex-balanced, SEEDED held-out test (~30%). Held out by ANIMAL
  (an animal is wholly train or wholly test) so no within-animal leakage.
"""
import numpy as np, json, glob, h5py, os

HERE = os.path.dirname(os.path.abspath(__file__))
CONN = "experiments/EXP-WORM/gpu/outputs/cook_herm.npz"
MANIFEST = os.path.join(HERE, "harmonized_manifest.json")
SEED = 20261126
TEST_FRAC = 0.30

# First-hop DIRECT sensors of THIS chemical battery (input-only, excluded from scoring):
#  amphid chemosensory (NaCl→ASE/ASH, CuSO4/osmotic→ASH, IAA→AWC, ascr#3→ASK/ADL/ASI),
#  AFD (amphid), + NSM (pharyngeal serotonergic DIRECT bacterial/OP50 sensor — review #3).
FIRST_HOP = set()
for base in ["ASE", "ASH", "ASI", "ASJ", "ASK", "ASG", "ADF", "ADL", "AWA", "AWB", "AWC", "AFD", "NSM"]:
    FIRST_HOP |= {base + "L", base + "R"}
# Non-chemo sensory neurons (gas/mechano/thermo) NOT direct sensors of this soluble/volatile
# chemical battery -> kept as downstream, but dropped in a pre-registered SENSITIVITY check
# (review #3) to confirm a positive is not driven by residual direct-sensory responses.
SECONDARY_SENSORY = set()
for base in ["BAG", "URX", "AQR", "PQR", "IL2D", "IL2V", "IL2", "OLQD", "OLQV", "CEPD", "CEPV",
             "ADE", "FLP", "ASG"]:
    SECONDARY_SENSORY |= {base + "L", base + "R"}


def main():
    z = np.load(CONN, allow_pickle=True)
    conn_names = set(str(x) for x in z["names"])
    man = json.load(open(MANIFEST))
    passing = [m for m in man if m["qc_pass"]]

    def neurons_of(sub):
        f = glob.glob(f"${OBRI_DATA_DIR}/dandi/000981/{sub}/*.nwb")[0]
        h = h5py.File(f, "r")
        ns = [x.decode() if isinstance(x, bytes) else str(x)
              for x in h["processing"]["CalciumActivity"]["ActivityTraces"]["neuron"][()]]
        h.close()
        return set(ns)

    # frozen sex-balanced held-out split (by animal) — done FIRST so the panel uses train only
    rng = np.random.default_rng(SEED)
    herm = sorted(m["sub"] for m in passing if m["sex"] == "hermaphrodite")
    male = sorted(m["sub"] for m in passing if m["sex"] == "male")
    def split(group):
        g = list(group); rng.shuffle(g)
        k = max(1, round(len(g) * TEST_FRAC))
        return sorted(g[k:]), sorted(g[:k])   # train, test
    h_tr, h_te = split(herm); m_tr, m_te = split(male)

    # scored-neuron panel defined on TRAIN union ONLY (review #4 — no test identity leakage)
    rec_train = set()
    for sub in h_tr + m_tr:
        rec_train |= neurons_of(sub)
    scored = rec_train & conn_names
    first_hop = sorted(scored & FIRST_HOP)
    downstream = sorted(scored - FIRST_HOP)
    downstream_core = sorted(set(downstream) - SECONDARY_SENSORY)   # sensitivity: drop non-chemo sensory
    sens_dropped = sorted(set(downstream) & SECONDARY_SENSORY)
    excluded_no_conn = sorted(rec_train - conn_names)

    out = {
        "seed": SEED, "test_frac": TEST_FRAC,
        "primary": "HERMAPHRODITE-only (review #2); male arm secondary/exploratory, reported separately",
        "partition": {
            "panel_defined_on": "TRAIN union only",
            "n_train_recorded_union": len(rec_train), "n_in_connectome": len(scored),
            "first_hop_sensory": first_hop, "n_first_hop": len(first_hop),
            "downstream_scored": downstream, "n_downstream": len(downstream),
            "downstream_core_sensitivity": downstream_core, "n_downstream_core": len(downstream_core),
            "secondary_sensory_dropped_in_sensitivity": sens_dropped,
            "excluded_not_in_herm_connectome": excluded_no_conn,
        },
        "split": {
            "train": {"herm": h_tr, "male": m_tr, "n_herm": len(h_tr), "n_male": len(m_tr)},
            "test":  {"herm": h_te, "male": m_te, "n_herm": len(h_te), "n_male": len(m_te)},
        },
    }
    json.dump(out, open(os.path.join(HERE, "frozen_design.json"), "w"), indent=2)
    print(f"PANEL (train-union): first-hop {len(first_hop)} | downstream {len(downstream)} "
          f"(core {len(downstream_core)}, sensitivity-drops {len(sens_dropped)}) | excluded {len(excluded_no_conn)}")
    print(f"PRIMARY herm: train {len(h_tr)} / test {len(h_te)}  |  secondary male: train {len(m_tr)} / test {len(m_te)}")
    print("herm test:", h_te)


if __name__ == "__main__":
    main()
