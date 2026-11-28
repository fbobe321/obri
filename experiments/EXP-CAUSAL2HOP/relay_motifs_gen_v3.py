"""EXP-CAUSAL2HOP (v3) — regenerate the twin-vs-propagation RELAY-MOTIF discriminating set,
REPAIRED per REVIEW_v2.md (1 BLOCKER + 3 MAJOR + 1 MINOR). Supersedes relay_motifs_gen.py (v2).

WHAT CHANGED FROM v2 (the five fixes; see PROPOSAL_v3.md):
  BLOCKER (RB-1) — power/selection floor on the MEASURED response, not the model response.
     v2 applied the 0.05 floor to R_lds (the LDS *model's* integrated A-evoked response), which is
     essentially uncorrelated with the measured response (corr(|meas_AC|,|R_lds|)=0.14). POWER.md's MDE
     is defined on the MEASURED |dF/F(A->C)| (= meas_AC), the same quantity v1 selected on. v3 RE-SELECTS
     the set on measured |meas_AC| >= 0.05 and keeps R_lds only as a routing-strength annotation.
  MAJOR-1 (selection circularity / M-2) — the PRIMARY existence set is the MODEL-INDEPENDENT subset:
     null-carried (|f_null|>0.5: the exact structural null predicts a large effect, a parameter-free
     falsifier of the twin) AND measured-powered. f_LDS is demoted to a SECONDARY annotation; the primary
     no longer rests on one preprint model's predictions.
  MAJOR-2 (disinhibition) — disinhibition motifs (f_LDS<0: silence B -> C rises) are the MOST
     model-dependent part of the set (the structural null and S&R predict the opposite, non-negative sign
     on all of them), so they are flagged LDS-SPECIFIC SECONDARY, not "the cleanest discriminators".
  MAJOR-3 (Cook/gap recurrence, M-4) — "feedforward-only" held only on the LDS mask. In the Cook
     connectome a subset retain a reverse C->B channel (directed-chemical C->B and/or a B<->C gap
     junction). v3 flags cook_rev_chem / cook_rev_gap per motif and EXCLUDES Cook-reciprocal motifs from
     the PRIMARY set (a gap junction is an electrical recurrence path directly relevant to a
     hyperpolarising silencer). The registered gain/recurrence probe must cover all flagged motifs.
  MINOR (m-1) — sign-aware estimator pre-committed in the output ("primary_endpoint" block):
     pool per-motif |f| (mean|f|) and/or stratify excitatory-drop (f_LDS>0) vs disinhibition (f_LDS<0);
     do NOT average opposite-sign PREDICTIONS into one signed mean.

KEPT FROM v2 (do not re-open): asymmetric twin-FALSIFICATION framing (M-1), opsin efficacy/sign pilot
  pre-condition (M-3), real fitted Creamer LDS with the proxy sign-flip retired (B-1).

SELECTION (v3 committed rule):
  (1) both motif edges A->B and B->C present in the LDS's own dynamics mask  (B a wired relay)
  (2) |meas_AC| >= 0.05     [BLOCKER FIX: MEASURED dF/F floor, POWER.md MDE; was |R_lds|>=0.05]
  (3) |f_lds_real| <= 1.2    (ratio-robust stability gate, M-2)
  (4) twin |f| < 0.1         (twin predicts ~no routing -> discriminator)
  (5) |f_lds_real| > 0.5     (a propagation member predicts strong routing -> a discriminating candidate)
  (6) feedforward-only on the LDS mask: no reverse C->B edge  (M-4 at selection time)
  (7) n_animals >= 6         (power-clean)
  -> the MEASURED-POWERED RELAY SET. Then per motif:
  PRIMARY  = null-carried (|f_null|>0.5) AND NOT Cook-reciprocal (no reverse C->B chem or gap in Cook).
  SECONDARY = the rest of the measured-powered set (LDS-specific null-small; and null-carried but
             Cook-reciprocal, excluded from primary for recurrence).

INPUTS (committed predictions only; NO new fitting, NO new data, NO download):
  lds_predictions.json  -> per-motif meas_AC (MEASURED |dF/F|), twin_frac, null_frac, f_lds_real, R_lds,
                           LDS mask edges, n_anim/n_trials
  frozen Cook connectome -> Sale & Richardson resolvent f_SR, and the reverse C->B chem/gap channel (M-4)
  LDS own mask (read-only) -> reverse C->B edge for the LDS feedforward-only cut

OUTPUT: relay_motifs_v3.json  (per-motif measured |dF/F|, tier=PRIMARY/SECONDARY, null_carried,
        measured_powered, cook_rev_chem, cook_rev_gap, disinhibition flags; selection counts; the
        pre-committed sign-aware primary endpoint).

HONESTY: PREDICTION, not reconstruction. twin f~0 is a structural near-tautology on these motifs
(REVIEW M-1) -> twin-FALSIFICATION existence test: large |f| falsifies the twin; f~0 only fails to
falsify it. f_SR ~ f_null (causal extrapolation of a presence-validated predictor). PREPRINT models
(Creamer LDS, Sale & Richardson) flagged. CPU, <=2 threads.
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
MEAS_FLOOR = 0.05      # BLOCKER FIX: floor on the MEASURED |dF/F(A->C)| (POWER.md MDE), not R_lds
STABLE_CAP = 1.2
TWIN0 = 0.1
LDS_STRONG = 0.5
NULL_CARRIED = 0.5     # |f_null|>0.5 -> model-independent falsifier (PRIMARY gate, MAJOR-1)
MIN_ANIM = 6
MEAS_FLOOR_RELAXED = 0.04   # v1's floor, still above MDE80~0.033 -> reported for context only


def fin(v):
    return v is not None and np.isfinite(v)


def sr_operator():
    d = pickle.load(open(FROZEN, "rb"))
    names = list(d["names"])
    chem = np.asarray(d["chem"], float)      # directed: chem[src, tgt]
    gap = np.asarray(d["gap"], float)         # symmetric
    A = chem + gap
    rho = float(np.max(np.abs(np.linalg.eigvals(A))))
    n = A.shape[0]
    R_full = np.linalg.inv(np.eye(n) - ALPHA * A / rho) - np.eye(n)
    idx = {nm: i for i, nm in enumerate(names)}
    return names, idx, chem, gap, A, rho, R_full


def main():
    names, idx, chem, gap, A, rho, R_full = sr_operator()
    n = A.shape[0]

    # LDS own mask -> reverse C->B edge for the LDS feedforward-only cut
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

    def cook_reverse(B, C):
        """Reverse C->B channel in the Cook connectome (M-4): directed chemical C->B and/or B<->C gap."""
        if B not in idx or C not in idx:
            return False, False
        ch = bool(chem[idx[C], idx[B]] > 0)   # directed chemical C->B
        gj = bool(gap[idx[C], idx[B]] > 0)    # gap junction (symmetric electrical recurrence)
        return ch, gj

    mot = json.load(open(os.path.join(HERE, "lds_predictions.json")))["motifs"]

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

    # ---- v3 relay-motif selection: the MEASURED-POWERED relay set ----
    relay = []
    for x in mot:
        if not (x["edgeAB_lds"] and x["edgeBC_lds"]):
            continue
        if not (fin(x["meas_AC"]) and abs(x["meas_AC"]) >= MEAS_FLOOR):   # BLOCKER FIX
            continue
        if not (fin(x["f_lds_real"]) and abs(x["f_lds_real"]) <= STABLE_CAP):
            continue
        if not (fin(x["twin_frac"]) and abs(x["twin_frac"]) < TWIN0):
            continue
        if not abs(x["f_lds_real"]) > LDS_STRONG:
            continue
        if lds_edge(x["C"], x["B"]) is not False:   # feedforward-only on the LDS mask
            continue
        if not (fin(x["n_anim_AC"]) and x["n_anim_AC"] >= MIN_ANIM):
            continue
        A_, B_, C_ = x["A"], x["B"], x["C"]
        if A_ not in idx or B_ not in idx or C_ not in idx:
            continue
        r0_sr, fsr = f_sr(idx[A_], idx[B_], idx[C_])
        cook_ch, cook_gj = cook_reverse(B_, C_)
        null_carried = bool(fin(x["null_frac"]) and abs(x["null_frac"]) > NULL_CARRIED)
        cook_recip = bool(cook_ch or cook_gj)
        # PRIMARY = model-independent (null-carried) AND feedforward in Cook too (no recurrence)
        tier = "PRIMARY" if (null_carried and not cook_recip) else "SECONDARY"
        relay.append(dict(
            A=A_, B=B_, C=C_,
            n_inter=int(x["n_inter"]),
            meas_AC=round(float(x["meas_AC"]), 4),           # MEASURED |dF/F(A->C)| (power currency)
            R_lds=round(float(x["R_lds"]), 4),                # annotation only (NOT the power floor)
            dC_lds=round(float(x["dC_lds"]), 4),
            f_twin=round(float(x["twin_frac"]), 4),
            f_LDS=round(float(x["f_lds_real"]), 4),
            f_SR=round(float(fsr), 4) if fin(fsr) else None,
            f_null=round(float(x["null_frac"]), 4),
            R_sr=round(float(r0_sr), 4),
            n_animals=int(x["n_anim_AC"]),
            n_trials=int(x["n_trials_AC"]),
            tier=tier,
            null_carried=null_carried,
            measured_powered=True,
            cook_rev_chem=cook_ch,
            cook_rev_gap=cook_gj,
            disinhibition=bool(x["f_lds_real"] < 0),
        ))

    # sort: PRIMARY first, then by animal count, then response
    relay.sort(key=lambda r: (0 if r["tier"] == "PRIMARY" else 1, -r["n_animals"], -abs(r["meas_AC"])))

    prim = [r for r in relay if r["tier"] == "PRIMARY"]
    sec = [r for r in relay if r["tier"] == "SECONDARY"]
    disinh = [r for r in relay if r["disinhibition"]]
    cook_rev = [r for r in relay if r["cook_rev_chem"] or r["cook_rev_gap"]]

    fL = np.array([r["f_LDS"] for r in relay])
    fT = np.array([r["f_twin"] for r in relay])
    fS = np.array([r["f_SR"] for r in relay if r["f_SR"] is not None])
    fN = np.array([r["f_null"] for r in relay])

    # relaxed-floor context (v1's 0.04 floor) — same rule, lower floor — for honest reporting
    def count_relaxed():
        c = 0
        p = 0
        for x in mot:
            if not (x["edgeAB_lds"] and x["edgeBC_lds"]):
                continue
            if not (fin(x["meas_AC"]) and abs(x["meas_AC"]) >= MEAS_FLOOR_RELAXED):
                continue
            if not (fin(x["f_lds_real"]) and abs(x["f_lds_real"]) <= STABLE_CAP):
                continue
            if not (fin(x["twin_frac"]) and abs(x["twin_frac"]) < TWIN0):
                continue
            if not abs(x["f_lds_real"]) > LDS_STRONG:
                continue
            if lds_edge(x["C"], x["B"]) is not False:
                continue
            if not (fin(x["n_anim_AC"]) and x["n_anim_AC"] >= MIN_ANIM):
                continue
            if x["A"] not in idx or x["B"] not in idx or x["C"] not in idx:
                continue
            c += 1
            cch, cgj = cook_reverse(x["B"], x["C"])
            if abs(x["null_frac"]) > NULL_CARRIED and not (cch or cgj):
                p += 1
        return c, p
    relaxed_total, relaxed_primary = count_relaxed()

    out = dict(
        description="v3 twin-vs-propagation MEASURED-POWERED relay set (repaired per REVIEW_v2.md). "
                    "Selected on the MEASURED |dF/F(A->C)|>=0.05 (BLOCKER fix), feedforward on the LDS "
                    "mask, ratio-robust, >=6 animals. PRIMARY = model-independent: null-carried "
                    "(|f_null|>0.5, the exact structural null predicts a large effect) AND feedforward in "
                    "Cook too (no reverse C->B chem/gap). SECONDARY = LDS-specific (null small; incl. "
                    "disinhibition) or null-carried-but-Cook-reciprocal. twin f~0 (no routing) vs "
                    "propagation-class f large; asymmetric twin-FALSIFICATION existence test.",
        supersedes="relay_motifs.json (v2); fixes BLOCKER(RB-1)+MAJOR(M-1,M-2,M-3)+MINOR(m-1).",
        selection=dict(both_lds_edges=True, measured_floor=MEAS_FLOOR,
                       floor_quantity="measured |dF/F(A->C)| (meas_AC) — NOT model R_lds",
                       stability_cap=STABLE_CAP, twin_abs_lt=TWIN0, lds_abs_gt=LDS_STRONG,
                       primary_gate="null_carried (|f_null|>%.1f) AND feedforward in Cook "
                                    "(no reverse C->B chem or gap)" % NULL_CARRIED,
                       feedforward_only_lds=True, min_animals=MIN_ANIM),
        honesty="PREDICTION not reconstruction; twin f~0 near-tautological on selectable motifs "
                "(twin-FALSIFICATION existence test, asymmetric); PRIMARY falsifier carried by the "
                "parameter-free structural null, not the LDS; disinhibition (f_LDS<0) is the MOST "
                "model-dependent stratum (null & S&R predict opposite non-negative sign) -> SECONDARY; "
                "f_SR~f_null causal extrapolation of a presence-validated predictor; PREPRINT models "
                "(Creamer LDS, Sale & Richardson).",
        sr_alpha=ALPHA, sr_rho=round(rho, 3),
        n_measured_powered=len(relay),
        n_primary=len(prim),
        n_secondary=len(sec),
        n_disinhibition=len(disinh),
        n_cook_reverse=len(cook_rev),
        n_cook_reverse_chem=sum(1 for r in cook_rev if r["cook_rev_chem"]),
        n_cook_reverse_gap=sum(1 for r in cook_rev if r["cook_rev_gap"]),
        n_primary_animals_ge8=sum(1 for r in prim if r["n_animals"] >= 8),
        n_primary_meas_ge07=sum(1 for r in prim if abs(r["meas_AC"]) >= 0.07),
        relaxed_floor_context=dict(
            floor=MEAS_FLOOR_RELAXED,
            n_measured_powered=relaxed_total,
            n_primary=relaxed_primary,
            note="v1's 0.04 floor (still above MDE80~0.033); reported for context, NOT the committed set."),
        primary_endpoint=dict(
            estimator="sign-aware (MINOR m-1): pool per-motif |f| (mean|f|) across the PRIMARY set; "
                      "do NOT average opposite-sign predictions into one signed mean.",
            stratify="also report excitatory-drop (f_LDS>0) and disinhibition (f_LDS<0) strata separately; "
                     "a large mean|f| in EITHER stratum falsifies the twin.",
            decision="twin FALSIFIED if the primary mean|f| CI excludes the non-intermediate control f_D "
                     "and is large; f~0 only FAILS TO FALSIFY (asymmetric)."),
        medians=dict(f_twin=round(float(np.median(fT)), 4),
                     f_LDS=round(float(np.median(fL)), 4),
                     f_SR=round(float(np.median(fS)), 4),
                     f_null=round(float(np.median(fN)), 4),
                     meas_AC=round(float(np.median([abs(r["meas_AC"]) for r in relay])), 4)),
        corr_twin_LDS=round(float(np.corrcoef(fT, fL)[0, 1]), 4),
        min_animals_in_set=int(np.min([r["n_animals"] for r in relay])),
        motifs=relay,
    )
    with open(os.path.join(HERE, "relay_motifs_v3.json"), "w") as f:
        json.dump(out, f, indent=1)

    print(f"MEASURED-POWERED RELAY SET (|meas dF/F|>=%.2f, feedforward LDS, >=6 animals): n = {len(relay)}"
          % MEAS_FLOOR)
    print(f"  PRIMARY  (null-carried + measured-powered + feedforward Cook): {len(prim)}")
    print(f"  SECONDARY (LDS-specific / null-carried-but-Cook-reciprocal):   {len(sec)}")
    print(f"  disinhibition (f_LDS<0): {len(disinh)}   Cook-reverse C->B: {len(cook_rev)} "
          f"({out['n_cook_reverse_chem']} chem, {out['n_cook_reverse_gap']} gap)")
    print(f"  PRIMARY with n_animals>=8: {out['n_primary_animals_ge8']}   "
          f"with measured |dF/F|>=0.07: {out['n_primary_meas_ge07']}")
    print(f"  relaxed 0.04 floor (context): measured-powered {relaxed_total}, primary {relaxed_primary}")
    print(f"  medians: meas {out['medians']['meas_AC']:+.3f}  f_twin {np.median(fT):+.3f}  "
          f"f_LDS {np.median(fL):+.3f}  f_SR {np.median(fS):+.3f}  f_null {np.median(fN):+.3f}")
    print(f"  corr(f_twin,f_LDS) = {np.corrcoef(fT, fL)[0, 1]:+.3f}")
    print(f"\nPRIMARY motifs:")
    print(f"{'A':>7}{'B':>7}{'C':>7}{'meas':>8}{'f_LDS':>8}{'f_null':>8}{'f_SR':>8}{'nAn':>4}")
    for r in prim:
        fsr = f"{r['f_SR']:+.3f}" if r['f_SR'] is not None else "  n/a"
        print(f"{r['A']:>7}{r['B']:>7}{r['C']:>7}{abs(r['meas_AC']):>8.4f}{r['f_LDS']:>8.3f}"
              f"{r['f_null']:>8.3f}{fsr:>8}{r['n_animals']:>4}")
    print("\nwrote relay_motifs_v3.json")


if __name__ == "__main__":
    main()
