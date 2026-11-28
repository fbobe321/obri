"""EXP-CAUSAL2HOP (v4) — regenerate the twin-vs-propagation RELAY-MOTIF discriminating set,
REPAIRED per REVIEW_v3.md (1 MAJOR + 2 MINOR). Supersedes relay_motifs_gen_v3.py (v3).

WHAT CHANGED FROM v3 (see PROPOSAL_v4.md):
  MAJOR (REVIEW_v3 §2) — DE-COUPLE PRIMARY FROM THE LDS. v3 built the common "measured-powered
     relay set" with selection rule #5 |f_lds_real|>0.5 applied to EVERY motif, so every PRIMARY
     motif was also LDS-endorsed: PRIMARY was the LDS-endorsed subset of the model-independent
     motifs, not the model-independent set itself. v4 REMOVES rule #5 from the PRIMARY selection
     path. PRIMARY is now defined DIRECTLY and model-INDEPENDENTLY as:
         null-carried (|f_null|>0.5, the parameter-free structural null predicts a large effect)
         AND measured-powered (|meas_AC|>=0.05)
         AND feedforward in BOTH masks (LDS feedforward AND no reverse C->B chem/gap in Cook)
         AND twin-pinned (|f_twin|<0.1)
         AND ratio-robust stability (|f_lds_real|<=1.2)
         AND n_animals>=6
     -> PRIMARY N = 27 (was 8). The 8 v3-PRIMARY motifs are a subset of these 27; nothing in the
     committed analysis is wrong, only under-inclusive. The headline falsifier is the parameter-free
     structural null; the LDS and S&R are corroborating-SECONDARY annotations only.
     The |f_lds_real|>0.5 gate is MOVED into the SECONDARY-LDS-SPECIFIC definition ONLY (where it
     belongs: an LDS-specific motif is one where the null is small and only the LDS predicts a large
     effect). A motif that is null-small AND |f_LDS|<=0.5 has no propagation member predicting a
     large routing effect, so it is not a discriminating candidate and is not in the reported set.
  MINOR-a (REVIEW_v3 §4 m-a) — of the 10 LDS-specific SECONDARY motifs, exactly 5 are disinhibition
     (f_LDS<0), NOT 7. (The 7 was disinhibition in SECONDARY overall in the v3 21-motif set.) v4
     reports the sub-counts directly from the regenerated set so the attribution cannot drift.
  MINOR-b (REVIEW_v3 §4 m-b) — the R_sr per-motif column rendered 0.0000 for all motifs: the S&R
     resolvent is scaled by alpha/rho (rho~764) so the raw A->C response is ~1e-4 and rounds to 0 at
     4 dp. The f_SR *ratios* are computed from the unrounded value and are valid (corr(f_SR,f_null)
     ~0.97), but a 0.0000 column invites a "your S&R response is zero" misread. v4 DROPS the R_sr
     column from the per-motif output and records the S&R scale (alpha, rho) in the header instead.

KEPT FROM v3/v2 (do not re-open): measured-|dF/F| power floor (RB-1); disinhibition framing as the
  MOST model-dependent stratum, LDS-specific disinhibition -> SECONDARY (M-2); Cook/gap recurrence
  disclosed, Cook-reciprocal excluded from PRIMARY, gain/recurrence probe scoped (M-3); sign-aware
  mean|f| primary endpoint with excitatory-drop / disinhibition strata (m-1); asymmetric
  twin-FALSIFICATION framing; opsin efficacy/sign pilot HARD pre-condition; real fitted Creamer LDS
  with the proxy sign-flip retired (B-1).

SELECTION (v4 committed rule):
  COMMON structural filters (every reported motif):
    (1) both motif edges A->B and B->C present in the LDS's own dynamics mask  (B a wired relay)
    (2) |meas_AC| >= 0.05     (MEASURED dF/F floor, POWER.md MDE; RB-1)
    (3) |f_lds_real| <= 1.2   (ratio-robust stability gate; excludes the small-R f=dC/R blow-up)
    (4) twin |f| < 0.1        (twin predicts ~no routing -> discriminator)
    (5) feedforward-only on the LDS mask: no reverse C->B edge
    (6) n_animals >= 6        (power-clean)
    [v3 rule |f_lds_real|>0.5 REMOVED from the common filter — MAJOR fix]
  Candidate-membership gate (some propagation member predicts a large effect):
    null-carried (|f_null|>0.5)  OR  LDS-strong (|f_lds_real|>0.5)
  Then per motif:
    PRIMARY   = null-carried AND feedforward in Cook too (no reverse C->B chem or gap).
                -> the MODEL-INDEPENDENT existence set; falsifier carried by the structural null.
    SECONDARY = (a) LDS-specific: null-small (|f_null|<=0.5) AND LDS-strong (|f_lds_real|>0.5)
                    -> only the LDS predicts a large effect (secondary_kind="LDS_specific");
                (b) null-carried but Cook-reciprocal (secondary_kind="Cook_reciprocal")
                    -> excluded from PRIMARY for the reverse C->B channel.

INPUTS (committed predictions only; NO new fitting, NO new data, NO download):
  lds_predictions.json  -> per-motif meas_AC (MEASURED |dF/F|), twin_frac, null_frac, f_lds_real,
                           R_lds, LDS mask edges, n_anim/n_trials
  frozen Cook connectome -> Sale & Richardson resolvent f_SR, and the reverse C->B chem/gap channel
  LDS own mask (read-only) -> reverse C->B edge for the LDS feedforward-only cut

OUTPUT: relay_motifs_v4.json  (per-motif measured |dF/F|, tier=PRIMARY/SECONDARY, secondary_kind,
        null_carried, measured_powered, cook_rev_chem, cook_rev_gap, disinhibition flags; selection
        counts; the pre-committed sign-aware primary endpoint). No R_sr column (MINOR-b).

HONESTY: PREDICTION, not reconstruction. twin f~0 is a structural near-tautology on these motifs
(REVIEW M-1) -> twin-FALSIFICATION existence test: large |f| falsifies the twin; f~0 only fails to
falsify it. PRIMARY's falsifier is the parameter-free structural null -> model-INDEPENDENT selection.
f_SR ~ f_null (causal extrapolation of a presence-validated predictor). PREPRINT models (Creamer LDS,
Sale & Richardson) flagged. CPU, <=2 threads.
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
MEAS_FLOOR = 0.05      # floor on the MEASURED |dF/F(A->C)| (POWER.md MDE), not R_lds (RB-1)
STABLE_CAP = 1.2
TWIN0 = 0.1
LDS_STRONG = 0.5       # moved to the SECONDARY-LDS-specific definition ONLY (MAJOR fix)
NULL_CARRIED = 0.5     # |f_null|>0.5 -> model-independent falsifier (PRIMARY gate)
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
        """Reverse C->B channel in the Cook connectome (M-3): directed chemical C->B and/or B<->C gap."""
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

    def passes_common(x):
        """v4 COMMON structural filters — rule |f_lds_real|>0.5 REMOVED (MAJOR fix)."""
        if not (x["edgeAB_lds"] and x["edgeBC_lds"]):
            return False
        if not (fin(x["meas_AC"]) and abs(x["meas_AC"]) >= MEAS_FLOOR):          # RB-1 measured floor
            return False
        if not (fin(x["f_lds_real"]) and abs(x["f_lds_real"]) <= STABLE_CAP):     # stability cap
            return False
        if not (fin(x["twin_frac"]) and abs(x["twin_frac"]) < TWIN0):            # twin predicts no routing
            return False
        if lds_edge(x["C"], x["B"]) is not False:                                # feedforward-only on LDS mask
            return False
        if not (fin(x["n_anim_AC"]) and x["n_anim_AC"] >= MIN_ANIM):             # power-clean
            return False
        if x["A"] not in idx or x["B"] not in idx or x["C"] not in idx:
            return False
        return True

    # ---- v4 relay-motif selection ----
    relay = []
    for x in mot:
        if not passes_common(x):
            continue
        A_, B_, C_ = x["A"], x["B"], x["C"]
        null_carried = bool(fin(x["null_frac"]) and abs(x["null_frac"]) > NULL_CARRIED)
        lds_strong = bool(fin(x["f_lds_real"]) and abs(x["f_lds_real"]) > LDS_STRONG)
        cook_ch, cook_gj = cook_reverse(B_, C_)
        cook_recip = bool(cook_ch or cook_gj)
        # candidate-membership: some propagation member predicts a large routing effect
        if not (null_carried or lds_strong):
            continue
        # tier assignment (MAJOR fix: PRIMARY no longer passes through the LDS gate)
        if null_carried and not cook_recip:
            tier, secondary_kind = "PRIMARY", None
        elif null_carried and cook_recip:
            tier, secondary_kind = "SECONDARY", "Cook_reciprocal"
        else:   # null-small AND lds_strong
            tier, secondary_kind = "SECONDARY", "LDS_specific"
        r0_sr, fsr = f_sr(idx[A_], idx[B_], idx[C_])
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
            # R_sr column DROPPED (MINOR-b): degenerate 0.0000 display at the alpha/rho scale; f_SR valid
            n_animals=int(x["n_anim_AC"]),
            n_trials=int(x["n_trials_AC"]),
            tier=tier,
            secondary_kind=secondary_kind,
            null_carried=null_carried,
            lds_strong=lds_strong,
            measured_powered=True,
            cook_rev_chem=cook_ch,
            cook_rev_gap=cook_gj,
            disinhibition=bool(x["f_lds_real"] < 0),
        ))

    # sort: PRIMARY first, then by animal count, then response (stable; deterministic input order)
    relay.sort(key=lambda r: (0 if r["tier"] == "PRIMARY" else 1, -r["n_animals"], -abs(r["meas_AC"])))

    prim = [r for r in relay if r["tier"] == "PRIMARY"]
    sec = [r for r in relay if r["tier"] == "SECONDARY"]
    sec_lds = [r for r in sec if r["secondary_kind"] == "LDS_specific"]
    sec_cook = [r for r in sec if r["secondary_kind"] == "Cook_reciprocal"]
    disinh = [r for r in relay if r["disinhibition"]]
    cook_rev = [r for r in relay if r["cook_rev_chem"] or r["cook_rev_gap"]]

    fL = np.array([r["f_LDS"] for r in relay])
    fT = np.array([r["f_twin"] for r in relay])
    fS = np.array([r["f_SR"] for r in relay if r["f_SR"] is not None])
    fN = np.array([r["f_null"] for r in relay])

    prim_excit = [r for r in prim if r["f_LDS"] > 0]
    prim_disinh = [r for r in prim if r["f_LDS"] < 0]

    # relaxed-floor context (v1's 0.04 floor) — same v4 rule, lower floor — for honest reporting
    def count_relaxed():
        total = 0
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
            if lds_edge(x["C"], x["B"]) is not False:
                continue
            if not (fin(x["n_anim_AC"]) and x["n_anim_AC"] >= MIN_ANIM):
                continue
            if x["A"] not in idx or x["B"] not in idx or x["C"] not in idx:
                continue
            null_carried = abs(x["null_frac"]) > NULL_CARRIED
            lds_strong = abs(x["f_lds_real"]) > LDS_STRONG
            if not (null_carried or lds_strong):
                continue
            total += 1
            cch, cgj = cook_reverse(x["B"], x["C"])
            if null_carried and not (cch or cgj):
                p += 1
        return total, p
    relaxed_total, relaxed_primary = count_relaxed()

    out = dict(
        description="v4 twin-vs-propagation relay set (repaired per REVIEW_v3.md). COMMON structural "
                    "filters: MEASURED |dF/F(A->C)|>=0.05 (RB-1), feedforward on the LDS mask, "
                    "ratio-robust |f_LDS|<=1.2, twin |f|<0.1, >=6 animals. Candidate membership: a "
                    "propagation member predicts a large effect (null-carried OR |f_LDS|>0.5). "
                    "PRIMARY = MODEL-INDEPENDENT: null-carried (|f_null|>0.5, the parameter-free "
                    "structural null predicts a large effect) AND feedforward in BOTH masks (LDS + "
                    "Cook, no reverse C->B chem/gap). The |f_LDS|>0.5 gate is in the SECONDARY-"
                    "LDS-specific definition ONLY (MAJOR fix vs v3). SECONDARY = LDS-specific "
                    "(null-small, only the LDS predicts a large effect) or null-carried-but-Cook-"
                    "reciprocal. twin f~0 (no routing) vs propagation-class f large; asymmetric "
                    "twin-FALSIFICATION existence test.",
        supersedes="relay_motifs_v3.json (v3); fixes MAJOR(de-couple PRIMARY from LDS)+MINOR-a+MINOR-b.",
        selection=dict(both_lds_edges=True, measured_floor=MEAS_FLOOR,
                       floor_quantity="measured |dF/F(A->C)| (meas_AC) — NOT model R_lds",
                       stability_cap=STABLE_CAP, twin_abs_lt=TWIN0,
                       feedforward_only_lds=True, min_animals=MIN_ANIM,
                       candidate_membership="null_carried (|f_null|>%.1f) OR lds_strong "
                                            "(|f_LDS|>%.1f)" % (NULL_CARRIED, LDS_STRONG),
                       primary_gate="MODEL-INDEPENDENT: null_carried (|f_null|>%.1f) AND feedforward "
                                    "in BOTH masks (LDS + Cook, no reverse C->B chem or gap) — "
                                    "NO |f_LDS| gate" % NULL_CARRIED,
                       secondary_lds_specific_gate="null-small (|f_null|<=%.1f) AND lds_strong "
                                                   "(|f_LDS|>%.1f)" % (NULL_CARRIED, LDS_STRONG),
                       secondary_cook_reciprocal_gate="null_carried AND reverse C->B chem or gap in Cook"),
        major_fix="REVIEW_v3 §2: removed selection rule |f_LDS|>0.5 from the PRIMARY path; PRIMARY is "
                  "now the model-independent null-carried + measured-powered + feedforward-in-both set "
                  "(N=%d, was 8). The |f_LDS|>0.5 gate lives in the SECONDARY-LDS-specific definition "
                  "only. The headline falsifier is the parameter-free structural null; the LDS and S&R "
                  "are corroborating-SECONDARY. The 8 v3-PRIMARY motifs are a subset of these." % len(prim),
        honesty="PREDICTION not reconstruction; twin f~0 near-tautological on selectable motifs "
                "(twin-FALSIFICATION existence test, asymmetric); PRIMARY falsifier carried by the "
                "parameter-free structural null (model-INDEPENDENT selection, no LDS gate); "
                "disinhibition (f_LDS<0) is the MOST model-dependent stratum on SIGN (null & S&R "
                "predict the opposite non-negative sign) — LDS-specific disinhibition -> SECONDARY; "
                "null-carried disinhibition motifs are PRIMARY via a large POSITIVE f_null, handled by "
                "the sign-agnostic mean|f| endpoint (the release sign stays a non-adjudicated "
                "within-class LDS annotation); f_SR~f_null causal extrapolation of a presence-validated "
                "predictor (corr~0.97); S&R raw response ~alpha/rho scale (rho=%.1f) so R_sr display is "
                "degenerate — f_SR ratios are the valid quantity (R_sr column dropped, MINOR-b); "
                "PREPRINT models (Creamer LDS, Sale & Richardson)." % rho,
        sr_alpha=ALPHA, sr_rho=round(rho, 3),
        sr_scale_note="S&R raw A->C response R_sr ~ 1e-4 (resolvent scaled by alpha/rho, rho~%.0f); it "
                      "rounds to 0.0000 at 4dp. f_SR ratios use the unrounded value and are valid "
                      "(MINOR-b: R_sr per-motif column dropped)." % rho,
        n_candidate_set=len(relay),
        n_primary=len(prim),
        n_secondary=len(sec),
        n_secondary_lds_specific=len(sec_lds),
        n_secondary_lds_specific_disinhibition=sum(1 for r in sec_lds if r["disinhibition"]),
        n_secondary_cook_reciprocal=len(sec_cook),
        n_secondary_cook_reciprocal_disinhibition=sum(1 for r in sec_cook if r["disinhibition"]),
        n_disinhibition_total=len(disinh),
        n_disinhibition_primary=len(prim_disinh),
        n_disinhibition_secondary=sum(1 for r in sec if r["disinhibition"]),
        n_cook_reverse=len(cook_rev),
        n_cook_reverse_chem=sum(1 for r in cook_rev if r["cook_rev_chem"]),
        n_cook_reverse_gap=sum(1 for r in cook_rev if r["cook_rev_gap"]),
        n_primary_animals_ge8=sum(1 for r in prim if r["n_animals"] >= 8),
        n_primary_meas_ge07=sum(1 for r in prim if abs(r["meas_AC"]) >= 0.07),
        primary_min_f_null=round(float(np.min([abs(r["f_null"]) for r in prim])), 4),
        primary_mean_f_null=round(float(np.mean([abs(r["f_null"]) for r in prim])), 4),
        primary_max_f_twin=round(float(np.max([abs(r["f_twin"]) for r in prim])), 4),
        primary_n_excit_drop=len(prim_excit),
        primary_n_disinhibition=len(prim_disinh),
        relaxed_floor_context=dict(
            floor=MEAS_FLOOR_RELAXED,
            n_candidate_set=relaxed_total,
            n_primary=relaxed_primary,
            note="v1's 0.04 floor (still above MDE80~0.033); reported for context, NOT the committed set."),
        primary_endpoint=dict(
            estimator="sign-aware (MINOR m-1): pool per-motif |f| (mean|f|) across the PRIMARY set; "
                      "do NOT average opposite-sign predictions into one signed mean.",
            stratify="also report excitatory-drop (f_LDS>0, n=%d) and disinhibition (f_LDS<0, n=%d) "
                     "strata separately; a large mean|f| in EITHER stratum falsifies the twin."
                     % (len(prim_excit), len(prim_disinh)),
            decision="twin FALSIFIED if the primary mean|f| CI excludes the non-intermediate control "
                     "f_D and is large; f~0 only FAILS TO FALSIFY (asymmetric). This verdict rests on "
                     "the structural null, NOT the LDS or S&R."),
        medians=dict(f_twin=round(float(np.median(fT)), 4),
                     f_LDS=round(float(np.median(fL)), 4),
                     f_SR=round(float(np.median(fS)), 4),
                     f_null=round(float(np.median(fN)), 4),
                     meas_AC=round(float(np.median([abs(r["meas_AC"]) for r in relay])), 4)),
        corr_twin_LDS=round(float(np.corrcoef(fT, fL)[0, 1]), 4),
        min_animals_in_set=int(np.min([r["n_animals"] for r in relay])),
        motifs=relay,
    )
    with open(os.path.join(HERE, "relay_motifs_v4.json"), "w") as f:
        json.dump(out, f, indent=1)

    print(f"v4 CANDIDATE RELAY SET (measured |dF/F|>=%.2f, feedforward LDS, >=6 animals, "
          f"null-carried OR |f_LDS|>0.5): n = {len(relay)}" % MEAS_FLOOR)
    print(f"  PRIMARY  (MODEL-INDEPENDENT: null-carried + measured-powered + feedforward BOTH): {len(prim)}")
    print(f"           at |dF/F|>=0.07: {out['n_primary_meas_ge07']}   n_animals>=8: {out['n_primary_animals_ge8']}")
    print(f"           min|f_null|={out['primary_min_f_null']}  mean|f_null|={out['primary_mean_f_null']}  "
          f"max|f_twin|={out['primary_max_f_twin']}")
    print(f"           strata: excit-drop(f_LDS>0)={len(prim_excit)}  disinhib(f_LDS<0)={len(prim_disinh)}")
    print(f"  SECONDARY: {len(sec)}  = LDS-specific {len(sec_lds)} (disinhib {out['n_secondary_lds_specific_disinhibition']}) "
          f"+ Cook-reciprocal {len(sec_cook)} (disinhib {out['n_secondary_cook_reciprocal_disinhibition']})")
    print(f"  disinhibition total: {len(disinh)}  (PRIMARY {len(prim_disinh)}, SECONDARY {out['n_disinhibition_secondary']})")
    print(f"  Cook-reverse C->B: {len(cook_rev)} ({out['n_cook_reverse_chem']} chem, {out['n_cook_reverse_gap']} gap)")
    print(f"  relaxed 0.04 floor (context): candidate {relaxed_total}, primary {relaxed_primary}")
    print(f"  medians: meas {out['medians']['meas_AC']:+.3f}  f_twin {np.median(fT):+.3f}  "
          f"f_LDS {np.median(fL):+.3f}  f_SR {np.median(fS):+.3f}  f_null {np.median(fN):+.3f}")
    print(f"  corr(f_twin,f_LDS) = {np.corrcoef(fT, fL)[0, 1]:+.3f}")
    print(f"\nPRIMARY motifs (model-independent):")
    print(f"{'A':>7}{'B':>7}{'C':>7}{'meas':>8}{'f_null':>8}{'f_LDS':>8}{'f_SR':>8}{'nAn':>4}")
    for r in prim:
        fsr = f"{r['f_SR']:+.3f}" if r['f_SR'] is not None else "  n/a"
        print(f"{r['A']:>7}{r['B']:>7}{r['C']:>7}{abs(r['meas_AC']):>8.4f}{r['f_null']:>8.3f}"
              f"{r['f_LDS']:>8.3f}{fsr:>8}{r['n_animals']:>4}")
    print("\nwrote relay_motifs_v4.json")


if __name__ == "__main__":
    main()
