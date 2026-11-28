"""EXP-CAUSAL2HOP (v2) — regenerate the twin-vs-LDS RELAY-MOTIF discriminating set.

Reproduces the 59 connectome-relay / LDS's-own-connectome FEEDFORWARD motifs identified in
TWIN_VS_LDS_DIVERGENCE.md and tables each with A/B/C identities and the four model silencing
predictions on a common currency: f_twin (SNSR functional twin, first-hop-only beta=0),
f_LDS (real fitted Creamer LDS), f_SR (Sale & Richardson parameter-free path operator),
f_null (structural degree/path-count null), plus R (LDS A-evoked response at C) and n_animals.

SELECTION (the committed relay-motif rule, M-2/M-4 clean; from TWIN_VS_LDS_DIVERGENCE.md 3):
  motifs selected on the LDS's OWN connectome mask, ratio-robust, feedforward-only:
    (1) both motif edges A->B and B->C present in the LDS's own dynamics mask
    (2) |R_lds| >= 0.05                      (POWER.md MDE80~0.033 -> R>=~0.05)
    (3) |f_lds_real| <= 1.2                  (ratio-robust stability gate, M-2)
    (4) twin |f| < 0.1                        (twin predicts ~no routing -> discriminator)
    (5) |f_lds_real| > 0.5                    (real LDS predicts strong routing)
    (6) feedforward-only: NO reverse C->B edge in the LDS mask (M-4, excludes B<->C recurrence)
    (7) n_animals >= 6                         (power-clean)

INPUTS (committed predictions only; NO new fitting, NO new data, NO download):
  lds_predictions.json       -> per-motif f_lds_real, twin_frac, null_frac, R_lds, edges, n_anim
  frozen Cook connectome      -> Sale & Richardson resolvent R=(I-0.1*A/rho)^-1 - I for f_SR
  LDS own mask (read-only)    -> reverse C->B edge for the feedforward-only cut

OUTPUT: relay_motifs.json  (the pre-registration relay-motif table + selection counts).

HONESTY: PREDICTION, not reconstruction. twin f~0 is a structural near-tautology on these
motifs (REVIEW M-1), so this is a twin-FALSIFICATION existence test: large f falsifies the
twin; f~0 only fails to falsify it. f_SR ~ f_null (corr 0.991) and is a causal extrapolation
of a presence-validated predictor. PREPRINT models flagged. CPU, <=2 threads.
"""
import os
import sys
import json
import pickle
import numpy as np

for _v in ("OMP", "MKL", "OPENBLAS", "NUMEXPR"):
    os.environ[_v + "_NUM_THREADS"] = "2"

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.abspath(os.path.join(HERE, "..", ".."))
FROZEN = os.path.join(PROJ, "experiments", "EXP-CELEGANS01", "cache", "frozen_twin.pkl")
EXT = os.path.join(PROJ, "experiments", "EXP-SNSR", "external")
REPO = os.path.join(EXT, "Creamer_LDS_2024")
ALPHA = 0.1
RFLOOR = 0.05
STABLE_CAP = 1.2
TWIN0 = 0.1
LDS_STRONG = 0.5
MIN_ANIM = 6


def fin(v):
    return v is not None and np.isfinite(v)


# ---- Sale & Richardson parameter-free path operator on the frozen Cook connectome ----
def sr_operator():
    d = pickle.load(open(FROZEN, "rb"))
    names = list(d["names"])
    A = np.asarray(d["chem"], float) + np.asarray(d["gap"], float)  # chem+gap, unsigned
    rho = float(np.max(np.abs(np.linalg.eigvals(A))))
    n = A.shape[0]
    R_full = np.linalg.inv(np.eye(n) - ALPHA * A / rho) - np.eye(n)
    idx = {nm: i for i, nm in enumerate(names)}
    return names, idx, A, rho, R_full


def main():
    names, idx, A, rho, R_full = sr_operator()
    n = A.shape[0]

    # LDS own mask -> reverse C->B edge for feedforward-only determination
    sys.path.insert(0, os.path.join(EXT, "_stubs"))
    sys.path.insert(0, REPO)
    m = pickle.load(open(os.path.join(REPO, "models", "connectome_constrained.pkl"), "rb"))
    cell = list(m.cell_ids)
    lidx = {c: i for i, c in enumerate(cell)}
    mask = m.param_props["mask"]["dynamics_weights"]  # mask[post, pre]

    def lds_edge(pre, post):
        if pre not in lidx or post not in lidx:
            return None
        return bool(mask[lidx[post], lidx[pre]])

    mot = json.load(open(os.path.join(HERE, "lds_predictions.json")))["motifs"]

    # cache R_noB (silence B: zero B row+col, rho held at intact value)
    Rno_cache = {}

    def f_sr(ai, bi, ci):
        r0 = float(R_full[ai, ci])
        if abs(r0) <= 1e-9:
            return r0, np.nan
        if bi not in Rno_cache:
            Anob = A.copy()
            Anob[bi, :] = 0.0
            Anob[:, bi] = 0.0
            Rno_cache[bi] = np.linalg.inv(np.eye(n) - ALPHA * Anob / rho) - np.eye(n)
        r1 = float(Rno_cache[bi][ai, ci])
        return r0, (r0 - r1) / r0

    # ---- relay-motif selection (the committed rule) ----
    relay = []
    for x in mot:
        if not (x["edgeAB_lds"] and x["edgeBC_lds"]):
            continue
        if not (fin(x["R_lds"]) and abs(x["R_lds"]) >= RFLOOR):
            continue
        if not (fin(x["f_lds_real"]) and abs(x["f_lds_real"]) <= STABLE_CAP):
            continue
        if not (fin(x["twin_frac"]) and abs(x["twin_frac"]) < TWIN0):
            continue
        if not abs(x["f_lds_real"]) > LDS_STRONG:
            continue
        # feedforward-only: no reverse C->B edge in the LDS mask
        if lds_edge(x["C"], x["B"]) is not False:
            continue
        if not (fin(x["n_anim_AC"]) and x["n_anim_AC"] >= MIN_ANIM):
            continue
        A_, B_, C_ = x["A"], x["B"], x["C"]
        if A_ not in idx or B_ not in idx or C_ not in idx:
            continue  # need all three in the Cook substrate for f_SR
        r0_sr, fsr = f_sr(idx[A_], idx[B_], idx[C_])
        relay.append(dict(
            A=A_, B=B_, C=C_,
            n_inter=int(x["n_inter"]),
            R_lds=round(float(x["R_lds"]), 4),
            dC_lds=round(float(x["dC_lds"]), 4),
            f_twin=round(float(x["twin_frac"]), 4),
            f_LDS=round(float(x["f_lds_real"]), 4),
            f_SR=round(float(fsr), 4) if fin(fsr) else None,
            f_null=round(float(x["null_frac"]), 4),
            R_sr=float(r0_sr),
            n_animals=int(x["n_anim_AC"]),
            n_trials=int(x["n_trials_AC"]),
            meas_AC=round(float(x["meas_AC"]), 4),
            disinhibition=bool(x["f_lds_real"] < 0),  # negative f = silencing B raises C
        ))

    relay.sort(key=lambda r: (-r["n_animals"], -abs(r["f_LDS"])))

    # ---- summary statistics on the relay set ----
    fL = np.array([r["f_LDS"] for r in relay])
    fT = np.array([r["f_twin"] for r in relay])
    fS = np.array([r["f_SR"] for r in relay if r["f_SR"] is not None])
    fN = np.array([r["f_null"] for r in relay])
    n_disinh = int(np.sum(fL < 0))

    out = dict(
        description="Twin-vs-LDS relay-motif discriminating set (PROPOSAL_v2 FAMILY-1 primary). "
                    "Selected on the LDS's own connectome, feedforward-only, ratio-robust, >=6 animals. "
                    "twin f~0 (no routing) vs connectome-propagation class {real LDS, S&R, null} f large.",
        selection=dict(both_lds_edges=True, R_floor=RFLOOR, stability_cap=STABLE_CAP,
                       twin_abs_lt=TWIN0, lds_abs_gt=LDS_STRONG, feedforward_only=True,
                       min_animals=MIN_ANIM),
        honesty="PREDICTION not reconstruction; twin f~0 near-tautological on selectable motifs "
                "(twin-FALSIFICATION existence test); f_SR~f_null (corr 0.991) causal extrapolation "
                "of a presence-validated predictor; PREPRINT models (Creamer LDS, Sale&Richardson).",
        sr_alpha=ALPHA, sr_rho=round(rho, 3),
        n_relay=len(relay),
        n_feedforward_only=len(relay),
        n_disinhibition=n_disinh,
        medians=dict(f_twin=round(float(np.median(fT)), 4),
                     f_LDS=round(float(np.median(fL)), 4),
                     f_SR=round(float(np.median(fS)), 4),
                     f_null=round(float(np.median(fN)), 4)),
        corr_twin_LDS=round(float(np.corrcoef(fT, fL)[0, 1]), 4),
        min_animals_in_set=int(fin and np.min([r["n_animals"] for r in relay])),
        motifs=relay,
    )
    with open(os.path.join(HERE, "relay_motifs.json"), "w") as f:
        json.dump(out, f, indent=1)

    print(f"RELAY MOTIFS (feedforward-only, >=6 animals): n = {len(relay)}")
    print(f"  disinhibition (f_LDS<0, silencing B RAISES C): {n_disinh}")
    print(f"  medians: f_twin {np.median(fT):+.3f}  f_LDS {np.median(fL):+.3f}  "
          f"f_SR {np.median(fS):+.3f}  f_null {np.median(fN):+.3f}")
    print(f"  corr(f_twin,f_LDS) = {np.corrcoef(fT, fL)[0, 1]:+.3f}")
    print(f"  n_animals range: {min(r['n_animals'] for r in relay)}..{max(r['n_animals'] for r in relay)}")
    print(f"\nTop 15 rows:")
    print(f"{'A':>7}{'B':>7}{'C':>7}{'R_lds':>8}{'f_LDS':>7}{'f_twin':>7}{'f_SR':>7}{'f_null':>7}{'nAn':>4}")
    for r in relay[:15]:
        fsr = f"{r['f_SR']:+.3f}" if r['f_SR'] is not None else "  n/a"
        print(f"{r['A']:>7}{r['B']:>7}{r['C']:>7}{r['R_lds']:>8.3f}{r['f_LDS']:>7.3f}"
              f"{r['f_twin']:>7.3f}{fsr:>7}{r['f_null']:>7.3f}{r['n_animals']:>4}")
    print("\nwrote relay_motifs.json")


if __name__ == "__main__":
    main()
