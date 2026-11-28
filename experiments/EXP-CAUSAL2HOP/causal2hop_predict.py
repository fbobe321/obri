"""EXP-CAUSAL2HOP — prospective per-motif model predictions + inter-model divergence.

Generates, for a set of connectome-defined 2-hop motifs (A -> B -> C with A->B and
B->C WIRED but A->C NOT monosynaptic), the predicted readout at C under
  (i)  stim A only
  (ii) stim A WITH intermediate node B SILENCED,
for THREE competing reconstruction models, and tabulates where they DIVERGE.

MODELS (owner-specified):
  * TWIN  = the FROZEN EXP-SNSR-01 FunctionalConnectivityTwin (fitted structure->function
            g propagation; DENSE g-imputed graph + measured overwrite). Run directly.
  * LDS   = connectome-MASKED signed linear propagation PROXY (the EXP-SNSR-01
            LinearAnatomyIncumbent: W = sign(pre)*chem + w_gj*gap, STRICT connectome mask,
            no off-connectome edge, no measured overwrite). Used as the PROSPECTIVE PROXY
            for the reproduced Creamer connectome-LDS, which cannot be fit on the
            trial-reduced trials.npz (CREAMER_LDS_REPRO.md: needs continuous per-animal
            time-series). Flagged [PROXY] everywhere.
  * NULL  = anatomy/degree structure-only. No fitted function. Predicts C's A-evoked drive
            and the silencing drop purely from structural 2-hop path counts.

DISCRIMINATING ENDPOINT = the predicted silencing effect on C,
  dC = response(stim A) - response(stim A + silence B),
reported as a dimensionless FRACTIONAL silencing effect
  f = dC / response(stim A),
i.e. the fraction of C's A-evoked response abolished by silencing B -- the quantity the
real experiment yields (DF/F of C with B intact vs B silenced). Divergence per motif =
spread of f across the three models.

Silencing B is modelled as complete node removal: zero B's row AND column in the
propagation weight matrix, recompute P = (I - alpha A)^-1 - I; dC = P_full[A,C]-P_noB[A,C].

HONESTY: PREDICTION, not reconstruction. [MEASURED]=connectome/identity/DF-F/stim/hop.
[INFERRED]=functional weights, polysynaptic contribution. calcium != spikes; across-animal
pooling by identity != same individual. LDS row is a [PROXY]. No new data; no outreach.
"""
import json
import sys
from collections import defaultdict

import numpy as np

sys.path.insert(0, "../EXP-CELEGANS01")
sys.path.insert(0, "../EXP-SNSR")
sys.path.insert(0, "experiments/EXP-CELEGANS01")
sys.path.insert(0, "experiments/EXP-SNSR")

import snsr01_twin as T  # noqa: E402

TRIALS = "experiments/EXP-CELEGANS01/cache/trials.npz"
FROZEN = "experiments/EXP-CELEGANS01/cache/frozen_twin.pkl"


def load_connectome():
    import pickle
    d = pickle.load(open(FROZEN, "rb"))
    return list(d["names"]), np.asarray(d["chem"], float), np.asarray(d["gap"], float)


def load_measured():
    d = np.load(TRIALS, allow_pickle=True)
    stim, resp, animals, dff = d["stim"], d["resp"], d["animals"], d["dff"]
    keep = np.array([r.strip() != "" for r in resp])
    stim, resp, animals, dff = stim[keep], resp[keep], animals[keep], dff[keep]
    vals = defaultdict(list)
    per_anim = defaultdict(lambda: defaultdict(list))
    for s, r, a, v in zip(stim, resp, animals, dff):
        vals[(s, r)].append(float(v))
        per_anim[(s, r)][a].append(float(v))
    pooled = {k: float(np.mean(v)) for k, v in vals.items()}
    pa = {k: {a: float(np.mean(x)) for a, x in d2.items()} for k, d2 in per_anim.items()}
    n_trials = {k: len(v) for k, v in vals.items()}
    n_anim = {k: len(per_anim[k]) for k in vals}
    stim_ids = sorted(set(stim.tolist()))
    return pooled, pa, n_trials, n_anim, stim_ids


def propagate_from_W(W, alpha, sr):
    n = W.shape[0]
    A = W / (sr if sr > 0 else 1.0)
    return np.linalg.inv(np.eye(n) - alpha * A) - np.eye(n)


def silence_node(W, b):
    Wc = W.copy()
    Wc[b, :] = 0.0
    Wc[:, b] = 0.0
    return Wc


def main():
    names, chem, gap = load_connectome()
    idx = {n: i for i, n in enumerate(names)}
    n = len(names)
    pooled, pa, n_trials, n_anim, stim_ids = load_measured()

    # ---- hop distances (anatomy only) ----
    import collections
    succ = [set() for _ in range(n)]
    for i in range(n):
        for j in np.nonzero(chem[i] > 0)[0]:
            succ[i].add(int(j))
        for j in np.nonzero(gap[i] > 0)[0]:
            succ[i].add(int(j))
    dist = np.full((n, n), np.inf)
    for s in range(n):
        dist[s, s] = 0.0
        dq = collections.deque([s])
        while dq:
            u = dq.popleft()
            for v in succ[u]:
                if np.isinf(dist[s, v]):
                    dist[s, v] = dist[s, u] + 1.0
                    dq.append(v)

    wired = (chem > 0) | (gap > 0)        # directed adjacency (gap symmetric already)
    struct = chem + gap                   # structural weight (synapse counts) for the null

    # ---- fit the TWIN on all stim identities (prospective, in-sample best model) ----
    measured = T.MeasuredFunctional(pooled, pa)
    twin = T.FunctionalConnectivityTwin(names, chem, gap, T_GABA).fit(measured, stim_ids)
    W_twin = twin.W_func
    sr_twin = twin.sr
    a_twin = twin.alpha
    P_twin_full = propagate_from_W(W_twin, a_twin, sr_twin)

    # ---- fit the LDS PROXY (connectome-masked linear incumbent) ----
    measured2 = T.MeasuredFunctional(pooled, pa)
    inc = T.LinearAnatomyIncumbent(names, chem, gap, T_GABA).fit(measured2, stim_ids)
    sign = np.array([-1.0 if nm in T_GABA else 1.0 for nm in names])
    W_lds = sign[:, None] * chem + inc.w_gj * gap
    sr_lds = float(np.max(np.abs(np.linalg.eigvals(W_lds))));  sr_lds = sr_lds if sr_lds > 1e-12 else 1.0
    a_lds = inc.alpha
    P_lds_full = propagate_from_W(W_lds, a_lds, sr_lds)

    # ---- enumerate 2-hop motifs A->B->C (A->C NOT monosynaptic) with feasibility ----
    # feasibility: A is a stimulated identity in the data; C has a measured response to A;
    # B is a stimulated identity (independently characterizable / a plausible silencing target).
    stim_set = set(stim_ids)
    motifs = []
    for A in stim_ids:
        ai = idx.get(A)
        if ai is None:
            continue
        Bs = [b for b in np.nonzero(wired[ai])[0] if b != ai]
        for bi in Bs:
            B = names[bi]
            if B not in stim_set:          # require B independently targetable/characterizable
                continue
            Cs = np.nonzero(wired[bi])[0]
            for ci in Cs:
                if ci == ai or ci == bi:
                    continue
                C = names[ci]
                if wired[ai, ci]:          # A->C must NOT be monosynaptic
                    continue
                if (A, C) not in pooled:    # require a measured A->C readout
                    continue
                # common intermediates I(A,C): m with A->m and m->C wired
                inter = [m for m in np.nonzero(wired[ai])[0]
                         if wired[m, ci] and m != ai and m != ci]
                struct_paths = {int(m): float(struct[ai, m] * struct[m, ci]) for m in inter}
                tot = sum(struct_paths.values())
                share_B = (struct_paths.get(int(bi), 0.0) / tot) if tot > 0 else 0.0
                motifs.append(dict(A=A, B=B, C=C, ai=ai, bi=bi, ci=ci,
                                   n_inter=len(inter),
                                   share_B=share_B,
                                   chem_AB=float(chem[ai, bi]), gap_AB=float(gap[ai, bi]),
                                   chem_BC=float(chem[bi, ci]), gap_BC=float(gap[bi, ci]),
                                   n_trials_AC=n_trials.get((A, C), 0),
                                   n_anim_AC=n_anim.get((A, C), 0),
                                   meas_AC=float(pooled.get((A, C), np.nan)),
                                   dist_AC=float(dist[ai, ci])))
    # dedup by (A,B,C)
    seen = {}
    for m in motifs:
        seen[(m["A"], m["B"], m["C"])] = m
    motifs = list(seen.values())

    # ---- per-model predictions; cache P_noB per unique B ----
    Ptwin_noB, Plds_noB = {}, {}
    for m in motifs:
        bi = m["bi"]
        if bi not in Ptwin_noB:
            Ptwin_noB[bi] = propagate_from_W(silence_node(W_twin, bi), a_twin, sr_twin)
            Plds_noB[bi] = propagate_from_W(silence_node(W_lds, bi), a_lds, sr_lds)

    FLOOR = 1e-6
    # absolute-response scales per model (median |P| over WIRED first-hop targets) to judge
    # whether a motif's predicted baseline response is "real" vs numerical dust.
    twscale = float(np.median(np.abs(P_twin_full[wired])))
    ldscale = float(np.median(np.abs(P_lds_full[wired])))

    def clipf(x, lo=-1.0, hi=2.0):
        return float(np.clip(x, lo, hi)) if np.isfinite(x) else np.nan

    for m in motifs:
        ai, bi, ci = m["ai"], m["bi"], m["ci"]
        # TWIN
        r0 = float(P_twin_full[ai, ci]); r1 = float(Ptwin_noB[bi][ai, ci])
        m["twin_r0"] = r0; m["twin_dC"] = r0 - r1
        m["twin_frac"] = (r0 - r1) / r0 if abs(r0) > FLOOR else np.nan
        m["twin_resp_real"] = abs(r0) >= 0.25 * twscale     # is baseline a real response?
        # LDS proxy
        l0 = float(P_lds_full[ai, ci]); l1 = float(Plds_noB[bi][ai, ci])
        m["lds_r0"] = l0; m["lds_dC"] = l0 - l1
        m["lds_frac"] = (l0 - l1) / l0 if abs(l0) > FLOOR else np.nan
        m["lds_resp_real"] = abs(l0) >= 0.25 * ldscale
        # NULL: structural share of B among parallel intermediates = fractional silencing
        m["null_frac"] = m["share_B"]
        # BOUNDED divergence on the fractional endpoint (common currency, clipped to [-1,2])
        fs = [clipf(m["twin_frac"]), clipf(m["lds_frac"]), clipf(m["null_frac"])]
        fsf = [x for x in fs if np.isfinite(x)]
        m["divergence"] = (max(fsf) - min(fsf)) if len(fsf) >= 2 else np.nan
        # the headline TWIN-vs-structural gap: |LDS,NULL predict big drop| while |twin predicts ~0|
        tw_f = clipf(m["twin_frac"]) if np.isfinite(m["twin_frac"]) else 0.0
        m["twin_vs_struct_gap"] = float(min(abs(clipf(m["lds_frac"]) - tw_f) if np.isfinite(m["lds_frac"]) else 0.0,
                                            abs(m["null_frac"] - tw_f)))
        m["lds_vs_null_gap"] = (abs(clipf(m["lds_frac"]) - m["null_frac"])
                                if np.isfinite(m["lds_frac"]) else np.nan)
        signs = set(int(np.sign(x)) for x in [m["twin_dC"], m["lds_dC"], m["null_frac"]]
                    if np.isfinite(x) and abs(x) > 1e-9)
        m["sign_disagree"] = len(signs) > 1

    # feasible = finite divergence, measured readout in >=2 animals, AND at least one of the
    # fitted models predicts a REAL baseline response at C (so there is a response to silence).
    feas = [m for m in motifs if np.isfinite(m["divergence"]) and m["n_anim_AC"] >= 2
            and (m["twin_resp_real"] or m["lds_resp_real"])]
    feas.sort(key=lambda x: -x["divergence"])

    print(f"n_motifs_total={len(motifs)}  n_feasible={len(feas)}")
    print(f"twin alpha={a_twin} ; lds proxy alpha={a_lds} w_gj={inc.w_gj}")

    def show(rows, title):
        print(f"\n{title}")
        print(f"{'A':>6} {'B':>6} {'C':>6} {'nInt':>4} {'twinF':>7} {'ldsF':>7} {'nullF':>7} "
              f"{'div':>6} {'T-vsS':>6} {'L-vsN':>6} {'sgnD':>4} {'trAC':>4} {'anAC':>4}")
        for m in rows:
            tf = m['twin_frac'] if np.isfinite(m['twin_frac']) else 0.0
            print(f"{m['A']:>6} {m['B']:>6} {m['C']:>6} {m['n_inter']:>4} "
                  f"{tf:>7.3f} {m['lds_frac']:>7.3f} {m['null_frac']:>7.3f} "
                  f"{m['divergence']:>6.3f} {m['twin_vs_struct_gap']:>6.3f} {m['lds_vs_null_gap']:>6.3f} "
                  f"{str(m['sign_disagree'])[0]:>4} {m['n_trials_AC']:>4} {m['n_anim_AC']:>4}")

    # TIER 1: twin vs {LDS,null} -- strong, well-sampled readout; twin~0 but LDS/null big drop
    t1 = [m for m in feas if m["twin_vs_struct_gap"] >= 0.5 and m["lds_frac"] >= 0.5
          and m["null_frac"] >= 0.5 and m["n_anim_AC"] >= 4]
    t1.sort(key=lambda x: -(x["twin_vs_struct_gap"] + 0.01 * x["n_anim_AC"]))
    show(t1[:12], "TIER 1 -- TWIN(~0) vs LDS/NULL(large drop), >=4 animals  [headline discriminators]")

    # TIER 2: LDS vs null disagree (dynamics vs structure), well sampled
    t2 = [m for m in feas if np.isfinite(m["lds_vs_null_gap"]) and m["lds_vs_null_gap"] >= 0.3
          and m["n_anim_AC"] >= 4 and (m["lds_frac"] >= 0.3 or m["null_frac"] >= 0.3)]
    t2.sort(key=lambda x: -(x["lds_vs_null_gap"] + 0.01 * x["n_anim_AC"]))
    show(t2[:10], "TIER 2 -- LDS vs NULL disagree (dynamical vs structural share), >=4 animals")

    show(feas[:15], "TOP 15 by raw bounded divergence (all tiers)")

    # distribution summary
    import numpy as _np
    tw = _np.array([m["twin_frac"] for m in feas if _np.isfinite(m["twin_frac"])])
    ld = _np.array([m["lds_frac"] for m in feas if _np.isfinite(m["lds_frac"])])
    nu = _np.array([m["null_frac"] for m in feas])
    dv = _np.array([m["divergence"] for m in feas])
    print("\nFRACTIONAL SILENCING-EFFECT distributions over feasible motifs:")
    print(f"  twin_frac : median {_np.median(tw):+.3f}  IQR [{_np.percentile(tw,25):+.3f},{_np.percentile(tw,75):+.3f}]")
    print(f"  lds_frac  : median {_np.median(ld):+.3f}  IQR [{_np.percentile(ld,25):+.3f},{_np.percentile(ld,75):+.3f}]")
    print(f"  null_frac : median {_np.median(nu):+.3f}  IQR [{_np.percentile(nu,25):+.3f},{_np.percentile(nu,75):+.3f}]")
    print(f"  divergence: median {_np.median(dv):+.3f}  p90 {_np.percentile(dv,90):+.3f}  max {dv.max():+.3f}")
    print(f"  n unique-B silencing targets among top-15: "
          f"{len(set(m['B'] for m in feas[:15]))}")

    # dump json for the deliverable tables
    out = []
    for m in feas:
        out.append({k: (float(v) if isinstance(v, (int, float, np.floating)) and not isinstance(v, bool)
                        else v) for k, v in m.items() if k not in ("ai", "bi", "ci")})
    json.dump({"n_motifs_total": len(motifs), "n_feasible": len(feas),
               "twin_alpha": a_twin, "lds_alpha": a_lds, "lds_wgj": inc.w_gj,
               "motifs": out},
              open("experiments/EXP-CAUSAL2HOP/predictions.json", "w"), indent=1)
    print("\nwrote experiments/EXP-CAUSAL2HOP/predictions.json")


T_GABA = None
if __name__ == "__main__":
    # GABA set from the connectome loader
    sys.path.insert(0, "experiments/EXP-CELEGANS01")
    from celegans_connectome import GABA as _G
    T_GABA = _G
    main()
