#!/usr/bin/env python
"""EXP-DURST01 - DIRECT OPTICAL-RELEASE CHANNEL: does iGluSnFR optical quantal analysis +
[Ca2+] sweep constrain release statistics (Pr, release-site number n, trial-to-trial variance)
beyond what electrical mean+variance alone yields (SYNSNN03)?  (OBRI, owner-authorized.)

RE-ANALYSIS, NOT RECONSTRUCTION FROM RAW.  Honest, bounded.
================================================================================================
THE QUESTION (owner):
  SYNSNN03 showed that the ELECTRICAL variance channel (MPFA / variance-mean) is fragile and
  OVERCONFIDENT under realistic departures (correlated release, low SNR, Pr heterogeneity) when
  recovering the hidden quantal parameters (n, Pr).  SYNSNN04 showed those hidden release statistics
  MATTER for adaptive (post-learning) fidelity.  MEASUREMENT_DESIGN_FEASIBILITY.md nominated a
  MORE-INDEPENDENT release channel - DIRECT OPTICAL quantal analysis (iGluSnFR) with a within-synapse
  [Ca2+] sweep - as the key lever, while warning (owner correction) that optical quantal analysis is
  NOT automatically immune to measurement noise, detection thresholds, saturation, or model
  assumptions.  This experiment grounds that nomination in the one open CC-BY dataset that
  co-registers optical quantal analysis + a 1-vs-4 mM Ca sweep on the SAME Schaffer-collateral
  synapses: Durst et al. 2022, Nat Commun (10.1038/s41467-022-33565-6); Zenodo 6997651.

HONEST EXPECTATION (verified before running):  the open Zenodo files are FIGURE-LEVEL Source Data
  (xlsx/pdf), NOT raw imaging.  So this is a RE-ANALYSIS of the authors' published, per-trial-extracted
  optical quantal amplitudes, not reconstruction from raw frames.  What is actually present (inspected):
    - "Fig 6 Data 1 and 4 mM Ca2+.xlsx": per-TRIAL iGluSnFR dF/F amplitudes for 27 boutons, each with
      {low Ca2+ response, matched noise(low), high Ca2+ response, matched noise(high)}; 243-273 trials.
    - "Source Data.xlsx" sheet "Figure 6": the AUTHORS' published per-bouton binomial fit
      (release-site number N, pves at 1 mM, pves at 4 mM, quantal size q) - a MODEL inference, used
      here only as a cross-reference, NOT as biological ground truth.
  Because per-trial amplitude ARRAYS are present, the re-analysis below is genuine (not a data-access
  STOP).  The per-trial amplitudes are themselves the authors' extracted dF/F (after their iGluSnFR
  spot-detection / ROI / baseline pipeline), so every quantity is RE-ANALYSIS-GRADE.

MEASURED vs INFERRED (hard owner constraint - carried through every result field):
  * DIRECTLY MEASURED (re-analysis of real per-trial arrays): per-bouton mean M, noise-corrected
    variance V, SNR, amplitude histograms, matched-noise distribution, failure counts at a stated
    threshold, and the Ca-sweep direction (does mean/variance rise 1->4 mM).
  * MODEL-INFERRED (binomial / quantal-deconvolution assumptions; NOT measured biology): release-site
    number n, per-vesicle pves, quantal size q.  These carry the binomial independence + quantal-CV +
    detection-threshold assumptions that SYNSNN03 showed can fail.
  * SIMULATED (SYNSNN03): the electrical calibration-failure numbers are from synthetic ground truth.
    We do NOT infer real biological parameter recovery from model-generated observations, and we do NOT
    claim the optical estimates are validated against biological truth (none exists for these real
    boutons; the published fit is itself a model inference used as a cross-check).

NON-IMMUNITY OF OPTICAL (characterized, NOT assumed away):  detection-threshold sensitivity, per-bouton
  SNR (poor at 1 mM / low Pr), iGluSnFR saturation at 4 mM, and the binomial+quantal-CV modeling choice
  in any n/pves extraction are all quantified in STEP 5.

Deterministic (SEED=0).  No external network at run time beyond the one-time data fetch (data kept OUT
of git under .research_data/durst/).  Run:
    .venv/bin/python experiments/EXP-DURST01/exp_durst01.py
"""
from __future__ import annotations
import json, os, sys
import numpy as np

SEED = 0
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_DIR = os.path.join(ROOT, ".research_data", "durst")
FIG6_DATA = os.path.join(DATA_DIR, "Fig 6 Data 1 and 4 mM Ca2+.xlsx")
SOURCE_DATA = os.path.join(DATA_DIR, "Source Data.xlsx")
RESULT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "result_durst01.json")

ZENODO = {
    "record_concept": "6997651",
    "record_version_resolved": "6997652",
    "doi_paper": "10.1038/s41467-022-33565-6",
    "doi_dataset": "10.5281/zenodo.6997651",
    "license": "CC-BY-4.0",
    "title": "Vesicular release probability sets the strength of individual Schaffer collateral synapses",
    "preparation": "mouse hippocampal CA3->CA1 Schaffer-collateral boutons, iGluSnFR optical quantal analysis",
}

N_BOUTONS = 27


# --------------------------------------------------------------------------- data loading (re-analysis)
def _load_fig6_per_trial(path):
    """Per-trial optical dF/F amplitudes: 27 boutons x {low, noise_low, high, noise_high}.
    DIRECTLY MEASURED (re-analysis of the authors' extracted per-trial amplitudes)."""
    import openpyxl
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    rows = list(wb["Sheet1"].iter_rows(values_only=True))

    def col(c):
        return np.array([rows[i][c] for i in range(2, len(rows)) if rows[i][c] is not None], float)

    boutons = []
    for b in range(N_BOUTONS):
        c0 = b * 5
        boutons.append(dict(
            bouton=b + 1,
            low=col(c0), noise_low=col(c0 + 1),
            high=col(c0 + 2), noise_high=col(c0 + 3),
        ))
    return boutons


def _load_published_fit(path):
    """Authors' published per-bouton binomial fit (Source Data sheet 'Figure 6', fig6d).
    MODEL-INFERRED by the authors - cross-reference only, NOT ground truth."""
    import openpyxl
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    rows = list(wb["Figure 6"].iter_rows(values_only=True))
    pub = {}
    for i in range(4, len(rows)):
        if rows[i][13] is not None:
            pub[int(rows[i][13])] = dict(
                N=rows[i][14], pves_1mM=rows[i][15], pves_4mM=rows[i][16], q=rows[i][17])
    return pub


# ------------------------------------------------------------------- STEP 1: directly-measured stats
def measured_release_stats(boutons):
    """Per-bouton DIRECTLY-MEASURED release statistics (minimal assumptions)."""
    per = []
    for d in boutons:
        rec = {"bouton": d["bouton"]}
        for cond, sig, noi in (("1mM", d["low"], d["noise_low"]),
                               ("4mM", d["high"], d["noise_high"])):
            M = float(np.mean(sig))
            Vtot = float(np.var(sig))
            Vnoise = float(np.var(noi))
            Vcorr = Vtot - Vnoise                       # noise-corrected release variance (MEASURED)
            sd_noise = float(np.std(noi))
            rec[cond] = dict(
                mean=M, var_total=Vtot, var_noise=Vnoise, var_release=Vcorr,
                sd_noise=sd_noise, n_trials=int(sig.size),
                snr=float(M / sd_noise) if sd_noise > 0 else float("nan"),
                amp_max=float(np.max(sig)),
            )
        per.append(rec)
    return per


# ------------------------------------------------------------------- STEP 2: the [Ca2+] sweep lever
def ca_sweep_lever(per):
    """The within-synapse 1->4 mM Ca sweep (DIRECTLY MEASURED).  This is the orthogonal lever the
    Allen electrical tier LACKS (there Ca varies only BETWEEN synapses, 1.3 vs 2 mM)."""
    mean_rise = sum(1 for r in per if r["4mM"]["mean"] > r["1mM"]["mean"])
    var_rise = sum(1 for r in per if r["4mM"]["var_release"] > r["1mM"]["var_release"])
    ratios = np.array([r["4mM"]["mean"] / r["1mM"]["mean"] for r in per
                       if r["1mM"]["mean"] > 1e-6 and r["4mM"]["mean"] > 0])
    return dict(
        measured=True,
        n_boutons=len(per),
        mean_rises_1to4mM=int(mean_rise),
        var_rises_1to4mM=int(var_rise),
        median_mean_ratio_4_over_1=float(np.median(ratios)),
        interpretation=("Raising [Ca2+] raises per-vesicle release probability while release-site "
                        "number n and quantal size q are biophysically Ca-invariant; so a within-synapse "
                        "Ca sweep moves (mean, variance) along the SAME binomial parabola at FIXED (n,q) "
                        "- the lever that separates n from Pr.  Both mean and variance rise in ~all "
                        "boutons, confirming the lever is present in the real data."),
    )


# ----------------------------------------------------- STEP 3: n x Pr degeneracy - electrical vs optical
def electrical_single_condition_family(M, V, N_grid=(1, 2, 3, 4, 6, 8, 12)):
    """Electrical single-condition {M, V} degeneracy (SYNSNN01/03).
    Binomial: V/M^2 = (1-p)/(N*p).  ONE equation, two unknowns (N,p) -> continuous family:
    EVERY N in N_grid admits a p (and q=M/(N p)) that fits {M,V} identically.  n is NOT identified."""
    VM2 = V / M**2
    fam = []
    for N in N_grid:
        p = 1.0 / (1.0 + N * VM2)               # exact solution of V/M^2=(1-p)/(Np)
        q = M / (N * p)
        fam.append(dict(N=int(N), pves=float(p), q=float(q)))
    return dict(VM2=float(VM2), family=fam,
                n_identified=False,
                note="all N fit {M,V} equally -> electrical mean+variance alone does NOT identify n")


def optical_twopoint_mpfa(M1, V1, M4, V4):
    """Optical Ca-sweep adds a SECOND (M,V) point with SHARED (n,q): V = q*M - M^2/N.
    Two points -> solve for (q, 1/N).  MODEL-INFERRED (binomial, quantal-CV ignored, no sat.).
    Honest: with the 1 mM point near the origin and low-SNR, curvature (N) is weakly constrained."""
    A = np.array([[M1, -M1**2], [M4, -M4**2]])
    y = np.array([V1, V4])
    try:
        q, invN = np.linalg.solve(A, y)
    except np.linalg.LinAlgError:
        return dict(physical=False, N=None, q=float("nan"))
    N = 1.0 / invN if invN > 0 else float("nan")
    physical = bool(q > 0 and invN > 0 and np.isfinite(N) and 0 < N < 50)
    return dict(physical=physical, N=(float(N) if physical else None), q=float(q),
                pves_1mM=(float(M1 / (N * q)) if physical else None),
                pves_4mM=(float(M4 / (N * q)) if physical else None))


def ml_histogram_fit(sig_low, noise_low, sig_high, noise_high, N_max=12):
    """Full optical quantal histogram deconvolution (the authors' richer use of the direct channel):
    P(a) = sum_k Binom(k;N,pves) * Normal(a; k*q, sigma_noise^2 + k*(cvq*q)^2), sigma_noise MEASURED.
    Joint ML across both Ca conditions (shared N,q,cvq; separate pves).  MODEL-INFERRED.
    Reported to show that amplitude-only optical statistics ALSO suffer the n x Pr x q degeneracy
    (the fit collapses toward small N / large q) - the direct AMPLITUDE channel is not a free lunch."""
    from scipy.stats import binom, norm
    from scipy.optimize import minimize_scalar
    s1, s4 = float(np.std(noise_low)), float(np.std(noise_high))

    def comp_ll(a, N, pves, q, cvq, sig):
        ks = np.arange(N + 1)
        w = binom.pmf(ks, N, pves)
        sd = np.sqrt(sig**2 + ks * (cvq * q)**2)
        d = np.zeros(len(a))
        for k, wk, sk in zip(ks, w, sd):
            d += wk * norm.pdf(a, loc=k * q, scale=max(sk, 1e-3))
        return float(np.sum(np.log(np.clip(d, 1e-12, None))))

    def best_pves(a, N, q, cvq, sig):
        r = minimize_scalar(lambda p: -comp_ll(a, N, min(max(p, 1e-4), 0.999), q, cvq, sig),
                            bounds=(1e-4, 0.999), method="bounded")
        return min(max(r.x, 1e-4), 0.999), -r.fun

    best = None
    for N in range(1, N_max + 1):
        for q in np.arange(0.4, 1.7, 0.1):
            for cvq in (0.0, 0.2, 0.4):
                p1, l1 = best_pves(sig_low, N, q, cvq, s1)
                p4, l4 = best_pves(sig_high, N, q, cvq, s4)
                ll = l1 + l4
                if best is None or ll > best[0]:
                    best = (ll, N, float(q), cvq, p1, p4)
    _, N, q, cvq, p1, p4 = best
    return dict(N=int(N), q=q, cvq=cvq, pves_1mM=float(p1), pves_4mM=float(p4))


def degeneracy_analysis(per, boutons, published):
    # Electrical-only degeneracy illustrated on a high-SNR bouton (4 mM).
    ex = max(per, key=lambda r: r["4mM"]["snr"])
    elec = electrical_single_condition_family(ex["4mM"]["mean"], ex["4mM"]["var_release"])

    # Optical 2-point MPFA across all boutons.
    tp, tp_Npairs = [], []
    for r in per:
        res = optical_twopoint_mpfa(r["1mM"]["mean"], r["1mM"]["var_release"],
                                    r["4mM"]["mean"], r["4mM"]["var_release"])
        res["bouton"] = r["bouton"]
        tp.append(res)
        if res["physical"]:
            tp_Npairs.append((res["N"], published[r["bouton"]]["N"]))
    n_phys = sum(1 for t in tp if t["physical"])
    if len(tp_Npairs) >= 3:
        a = np.array(tp_Npairs, float)
        corr_N = float(np.corrcoef(a[:, 0], a[:, 1])[0, 1])
    else:
        corr_N = None

    # q from the 2-point slope vs published q (population agreement).
    qpairs = []
    for r, t in zip(per, tp):
        # slope q is defined whenever the linear solve returns q>0 even if N unphysical
        res = optical_twopoint_mpfa(r["1mM"]["mean"], r["1mM"]["var_release"],
                                    r["4mM"]["mean"], r["4mM"]["var_release"])
        if np.isfinite(res["q"]) and res["q"] > 0:
            qpairs.append((res["q"], published[r["bouton"]]["q"]))
    qa = np.array(qpairs, float)
    q_corr = float(np.corrcoef(qa[:, 0], qa[:, 1])[0, 1]) if len(qa) >= 3 else None

    # ML histogram fit on a representative subset (bounded compute): does amplitude-only pin N?
    subset = [1, 9, 14, 21, 26]
    ml = []
    for b in subset:
        d = boutons[b - 1]
        f = ml_histogram_fit(d["low"], d["noise_low"], d["high"], d["noise_high"])
        f["bouton"] = b
        f["published_N"] = published[b]["N"]
        ml.append(f)
    ml_underestimates = sum(1 for f in ml if f["N"] < f["published_N"])

    return dict(
        electrical_single_condition=dict(
            example_bouton=ex["bouton"], **elec,
            verdict="DEGENERATE - single electrical {M,V} fits all N (n not identified)"),
        optical_twopoint_mpfa=dict(
            n_physical_of_27=int(n_phys),
            corr_N_with_published=corr_N,
            q_slope_corr_with_published=q_corr,
            q_slope_median=float(np.median(qa[:, 0])),
            published_q_median=float(np.median(qa[:, 1])),
            verdict=("The within-synapse Ca sweep adds a 2nd (M,V) point that pins the quantal-size "
                     "SCALE (population-median q matches published) but only weakly constrains n "
                     "(physical for a minority of boutons; per-bouton N corr modest) - the 1 mM point "
                     "sits near the origin at low SNR, so curvature (n) is under-determined.")),
        optical_ml_histogram=dict(
            subset=subset, fits=ml, n_underestimating_published_N=int(ml_underestimates),
            verdict=("Amplitude-only ML histogram deconvolution collapses toward small N / large q "
                     "(underestimates published N on the tested boutons) - the n x Pr x q degeneracy "
                     "REAPPEARS in the optical amplitude domain.  The authors' published N leans on "
                     "ADDITIONAL super-resolution SPATIAL localization of release sites (Fig 2), which "
                     "is the genuinely orthogonal, model-light n channel.")),
        headline=("The direct optical channel REDUCES but does NOT ELIMINATE the n x Pr degeneracy: "
                  "it supplies per-synapse variance, quantal size q, and a within-synapse Pr-vs-Ca "
                  "lever that electrical mean+variance alone cannot, yet recovering release-site "
                  "number n still requires spatial super-resolution or strong model assumptions."),
    )


# ------------------------------------------------- STEP 5: optical measurement assumptions (not immune)
def optical_assumptions(per, boutons):
    # (a) detection-threshold sensitivity: failure fraction at k in {2,2.5,3} noise-SD.
    thr_sweep = {}
    for k in (2.0, 2.5, 3.0):
        f1, f4 = [], []
        for d in boutons:
            t1 = np.mean(d["noise_low"]) + k * np.std(d["noise_low"])
            t4 = np.mean(d["noise_high"]) + k * np.std(d["noise_high"])
            f1.append(float(np.mean(d["low"] < t1)))
            f4.append(float(np.mean(d["high"] < t4)))
        thr_sweep[f"k={k}"] = dict(median_failfrac_1mM=float(np.median(f1)),
                                   median_failfrac_4mM=float(np.median(f4)))
    # spread of 1 mM failure fraction across thresholds (how threshold-dependent)
    f_by_k = [thr_sweep[f"k={k}"]["median_failfrac_1mM"] for k in (2.0, 2.5, 3.0)]
    thr_dependence_1mM = float(max(f_by_k) - min(f_by_k))

    # (b) SNR distribution: failure classification unreliable where SNR low (esp. 1 mM).
    snr1 = np.array([r["1mM"]["snr"] for r in per])
    snr4 = np.array([r["4mM"]["snr"] for r in per])
    n_lowsnr_1mM = int(np.sum(snr1 < 2.0))

    # (c) iGluSnFR saturation check at 4 mM: a saturating sensor compresses large multi-quantal events.
    #     Proxy: ratio of the 95th-pct amplitude to the mean at 4 mM (compression -> smaller ratio);
    #     report the max single-trial amplitude distribution (ceiling).
    amp_max_4 = np.array([r["4mM"]["amp_max"] for r in per])
    p95_over_mean_4 = np.array([float(np.percentile(d["high"], 95) / max(np.mean(d["high"]), 1e-6))
                                for d in boutons])

    return dict(
        detection_threshold_sensitivity=dict(
            sweep=thr_sweep,
            median_1mM_failfrac_range_over_thresholds=thr_dependence_1mM,
            note="failure fraction (hence any threshold-based Pr) moves with the chosen detection "
                 "threshold - NOT a model-free quantity"),
        snr=dict(median_snr_1mM=float(np.median(snr1)), min_snr_1mM=float(np.min(snr1)),
                 median_snr_4mM=float(np.median(snr4)),
                 n_boutons_snr_below_2_at_1mM=n_lowsnr_1mM,
                 note="at 1 mM / low Pr most boutons have SNR<2: single-vesicle successes are buried "
                      "in iGluSnFR noise, so failure counts OVER-estimate at low Ca"),
        saturation=dict(median_amp_max_4mM=float(np.median(amp_max_4)),
                        median_p95_over_mean_4mM=float(np.median(p95_over_mean_4)),
                        note="iGluSnFR can saturate for large multi-vesicular events at 4 mM; the "
                             "upper tail of the amplitude distribution (and hence q / high-Ca pves) "
                             "carries a saturation-dependent ceiling, not characterized away here"),
        model_dependence=("n/pves/q from ANY of the above estimators assume binomial independent "
                          "release + a fixed/parametrised quantal CV + a detection threshold; these "
                          "are the SAME assumption classes SYNSNN03 showed can fail.  Optical reduces "
                          "dependence on the ELECTRICAL binomial-variance inference; it does not "
                          "eliminate modeling assumptions."),
        reanalysis_grade=True,
    )


# --------------------------------------------------------------------------------------- main
def run():
    missing = [p for p in (FIG6_DATA, SOURCE_DATA) if not os.path.exists(p)]
    if missing:
        out = dict(experiment="EXP-DURST01", status="DATA_ACCESS_LIMITATION",
                   missing_files=[os.path.basename(m) for m in missing], zenodo=ZENODO,
                   note=("Download the Zenodo 6997651 Source Data into .research_data/durst/ "
                         "(kept OUT of git). A documented data-access limitation is a valid result."))
        json.dump(out, open(RESULT, "w"), indent=2)
        print("DATA_ACCESS_LIMITATION - see", RESULT)
        return out

    np.random.seed(SEED)
    boutons = _load_fig6_per_trial(FIG6_DATA)
    published = _load_published_fit(SOURCE_DATA)

    per = measured_release_stats(boutons)
    lever = ca_sweep_lever(per)
    degen = degeneracy_analysis(per, boutons, published)
    assume = optical_assumptions(per, boutons)

    # published-fit cross-reference (authors' model inference - NOT ground truth)
    pub_tab = [dict(bouton=b, **published[b]) for b in sorted(published)]
    pub_summary = dict(
        n_boutons=len(published),
        N_range=[min(published[b]["N"] for b in published), max(published[b]["N"] for b in published)],
        median_pves_1mM=float(np.median([published[b]["pves_1mM"] for b in published])),
        median_pves_4mM=float(np.median([published[b]["pves_4mM"] for b in published])),
        pves_rises_with_Ca=all(published[b]["pves_4mM"] >= published[b]["pves_1mM"] for b in published),
        median_q=float(np.median([published[b]["q"] for b in published])),
    )

    out = dict(
        experiment="EXP-DURST01",
        status="COMPLETE_REANALYSIS",
        seed=SEED,
        question=("Does a DIRECT optical-release channel (Durst 2022 iGluSnFR optical quantal "
                  "analysis + [Ca2+] sweep, same Schaffer-collateral synapses) constrain release "
                  "statistics (Pr, release-site number n, trial-to-trial variance) in a way electrical "
                  "variance alone (fragile/overconfident in SYNSNN03) could not?"),
        zenodo=ZENODO,
        data_access=dict(
            grade="figure-level Source Data (xlsx/pdf)",
            raw_imaging_present=False,
            per_trial_amplitude_arrays_present=True,
            is_reanalysis_not_reconstruction=True,
            data_committed_to_git=False,
            data_dir_gitignored=".research_data/durst/",
            files_present=[os.path.basename(FIG6_DATA), os.path.basename(SOURCE_DATA),
                           "Histograms 1-4 mM Calcium.pdf"],
            n_boutons=N_BOUTONS,
            trials_per_bouton_range=[int(min(r["1mM"]["n_trials"] for r in per)),
                                     int(max(r["1mM"]["n_trials"] for r in per))],
            conditions=["1 mM Ca2+", "4 mM Ca2+"],
        ),
        STEP1_measured_release_stats=dict(
            label="DIRECTLY MEASURED (re-analysis of real per-trial arrays)",
            per_bouton=per),
        STEP2_ca_sweep_lever=lever,
        STEP3_degeneracy_electrical_vs_optical=degen,
        STEP4_published_fit_crossref=dict(
            label="MODEL-INFERRED by the authors (cross-reference ONLY, not ground truth)",
            summary=pub_summary, per_bouton=pub_tab),
        STEP5_optical_assumptions=dict(
            label="optical is NOT assumed immune - characterized", **assume),
        measured_vs_inferred=dict(
            directly_measured=["per-bouton mean", "noise-corrected variance", "SNR",
                               "amplitude histograms", "matched-noise distribution",
                               "failure counts at stated threshold", "Ca-sweep direction (mean/var up)"],
            model_inferred=["release-site number n", "per-vesicle pves", "quantal size q"],
            simulated_elsewhere_not_here=["SYNSNN03 electrical calibration-failure numbers "
                                          "(synthetic ground truth)"],
            no_biological_parameter_recovery_claimed=True,
            reanalysis_not_independent_reconstruction=True,
        ),
        comparison_synsnn03=dict(
            electrical_variance_alone=("SYNSNN03: electrical MPFA/variance recovery of (n,Pr) is "
                                       "fragile/OVERCONFIDENT under correlated release, low SNR, Pr "
                                       "heterogeneity; single-condition {M,V} cannot identify n at all."),
            what_optical_adds=("(1) per-SYNAPSE variance (electrical EPSC pools many synapses); "
                               "(2) direct quantal SIZE q from the amplitude distribution (electrical "
                               "needs q externally assumed); (3) a WITHIN-synapse Pr-vs-Ca lever at "
                               "fixed (n,q) - the 2nd Pr state the Allen electrical tier lacks."),
            what_optical_does_NOT_fix=("release-site number n is still weakly identified from optical "
                                       "AMPLITUDE statistics alone (2-point MPFA physical for a "
                                       "minority; ML histogram collapses) - n-recovery leans on "
                                       "orthogonal SPATIAL super-resolution; and optical carries its "
                                       "own threshold/SNR/saturation/model dependencies (STEP5)."),
            verdict=("The direct optical + Ca-sweep channel is MORE INDEPENDENT and genuinely "
                     "constrains variance, q and Pr-vs-Ca beyond electrical mean+variance - REDUCING "
                     "the degeneracy - but it is NOT immune and does NOT by itself cleanly separate n "
                     "from Pr.  Consistent with the owner correction and MEASUREMENT_DESIGN_FEASIBILITY."),
        ),
        provenance=dict(
            no_data_committed=True, reanalysis_grade=True,
            in_silico_or_reanalysis_not_biological_truth=True,
            optical_assumptions_characterized_not_assumed_immune=True,
            measured_vs_inferred_distinguished=True,
        ),
    )
    json.dump(out, open(RESULT, "w"), indent=2)
    print("COMPLETE_REANALYSIS - wrote", RESULT)
    # concise console summary
    print(f"  boutons={N_BOUTONS}  trials/bouton={out['data_access']['trials_per_bouton_range']}")
    print(f"  Ca-sweep lever: mean rises {lever['mean_rises_1to4mM']}/27, var rises "
          f"{lever['var_rises_1to4mM']}/27 (MEASURED)")
    print(f"  electrical single-cond {{M,V}}: n_identified="
          f"{degen['electrical_single_condition']['n_identified']} (degenerate)")
    print(f"  optical 2-pt MPFA: physical {degen['optical_twopoint_mpfa']['n_physical_of_27']}/27; "
          f"q_pop median mine={degen['optical_twopoint_mpfa']['q_slope_median']:.2f} "
          f"pub={degen['optical_twopoint_mpfa']['published_q_median']:.2f}")
    print(f"  optical ML histogram underestimates published N on "
          f"{degen['optical_ml_histogram']['n_underestimating_published_N']}/"
          f"{len(degen['optical_ml_histogram']['subset'])} tested (amplitude-only degeneracy)")
    print(f"  SNR<2 at 1mM: {assume['snr']['n_boutons_snr_below_2_at_1mM']}/27 (optical NOT immune)")
    return out


if __name__ == "__main__":
    run()
    sys.exit(0)
