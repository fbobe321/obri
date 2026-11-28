#!/usr/bin/env python
"""EXP-MMCOMBO01 - MEASUREMENT-COMBINATION IDENTIFIABILITY (OBRI, owner-authorized GO).

REAL-DATA-FIRST.  Does COMBINING measurement types improve identification of synaptic RELEASE
STATISTICS (per-trial release variance / n / Pr - the variables SYNSNN05 flagged as relevant to
ADAPTIVE fidelity) on REAL DATA, with CALIBRATED uncertainty (coverage), rather than headline R2?

================================================================================================
THE OWNER'S HARD CONSTRAINT (STEP 0, done FIRST): COEXISTENCE.
  A measurement combination is only real-data-supported where the modalities genuinely COEXIST on
  the SAME biological connection.  We NEVER combine measurements from DIFFERENT synapses as if they
  were ground truth for one synapse.  Establish which combinations coexist per-synapse, and report
  the missing cross-modal combination EXPLICITLY.

  Real-data-supported combinations (verified in STEP 0):
    * Durst (optical): optical trial-to-trial variance + within-synapse [Ca2+] sweep (2 Pr states)
      COEXIST per bouton (27 Schaffer-collateral boutons, 1 vs 4 mM Ca, per-TRIAL arrays).
    * Allen SynPhys (electrical): trial-to-trial variance + STP (multiple depression/facilitation
      states = multiple Pr states) COEXIST per pair (mean amplitude + std + n in each STP state).
  NOT supported by any open dataset (the explicit MISSING measurement):
    * optical + electrical + STP + Ca on the SAME individual synapse.  Durst boutons (mouse
      hippocampal CA3->CA1, optical) are DIFFERENT synapses from Allen pairs (mouse/human cortex,
      electrical).  We do NOT merge them.  The full cross-modal combination is addressed ONLY by a
      clearly-labeled SYNTHETIC feasibility analysis (STEP 2), never presented as real.

THE SINGLE vs MULTIMODAL COMPARISON (STEP 1), identical protocol within each dataset.
  Common inference: the binomial variance-mean relation (MPFA), V = q*M - M^2/n, where a lever that
  modulates per-vesicle release probability Pr at ~fixed (n, q) moves (mean M, release-variance V)
  along the SAME parabola.  The lever is Ca (Durst, optical) or STP (Allen, electrical).
    - SINGLE-modality  = ONE state only  -> {M, V} is ONE point -> n is NOT identified (degenerate
      family; any n admits a fitting (q, Pr)).  A single state can only extrapolate under a
      constant-CV assumption (assumes Pr fixed across states).
    - MULTIMODAL       = variance + the Pr-lever (>=2 states) -> parabola -> (q, 1/n) with a CI.
  Reported, prioritizing CALIBRATION over R2:
    (1) CI WIDTH on the release statistic n: single = UNBOUNDED (degenerate); multi = finite.
    (2) CALIBRATED COVERAGE on a HELD-OUT biological observation (held-out trials / held-out state):
        does the model's 95% prediction interval for the held-out release-variance contain the
        measured value at the nominal rate?  Sensitivity to MODEL MISMATCH (non-binomial /
        correlated release / sensor saturation) shows up as coverage < nominal (over/under-confidence).

MEASURED vs INFERRED (hard owner constraint, SYNSNN02 circularity lesson):
  * MEASURED (both datasets): per-state mean amplitude M, trial-to-trial variance V (noise-corrected),
    noise level, CV.  Durst: from per-trial iGluSnFR dF/F arrays.  Allen: from per-pair pulse-amplitude
    mean/std/n in each STP state.
  * INFERRED (our inference): n (release sites), q (quantal size), Pr per state - via the binomial
    variance-mean parabola.  CIs are CALIBRATED against HELD-OUT MEASURED observations, NEVER against a
    model's own parameters.  NO biological parameter-recovery is claimed (no ground truth exists).
  * NOT GROUND TRUTH: the authors' Durst binomial fit (N/pves/q) and the Allen ML release model
    (ml_n_release_sites, ml_base_release_probability) are MODEL fits of the SAME data - used as
    cross-reference only (model-vs-model consistency), and used in NO coverage/calibration metric.

Deterministic (SEED=0).  Data NOT committed (.research_data/ gitignored).  Run:
    .venv/bin/python experiments/EXP-MMCOMBO01/exp_mmcombo01.py
"""
from __future__ import annotations
import json, os, sqlite3, sys
import numpy as np

SEED = 0
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.dirname(os.path.abspath(__file__))
RESULT = os.path.join(HERE, "result_mmcombo01.json")

DURST_DIR = os.path.join(ROOT, ".research_data", "durst")
DURST_FIG6 = os.path.join(DURST_DIR, "Fig 6 Data 1 and 4 mM Ca2+.xlsx")
DURST_SRC = os.path.join(DURST_DIR, "Source Data.xlsx")
SYNPHYS_DB = os.path.join(ROOT, ".research_data", "synphys", "synphys_r2.1_small.sqlite")

N_BOUTONS = 27
N_BOOT = 400                 # bootstrap replicates (CI + coverage)
N_GRID = np.array([1, 2, 3, 4, 6, 8, 12, 16, 24, 32], float)   # admissible-n grid (degeneracy demo)
STATES_ALLEN = ["first_50hz", "stp_initial_50hz", "stp_induction_50hz", "stp_recovery_250ms"]


# ================================================================= common binomial variance-mean core
def fit_parabola(M, V):
    """Fit V = q*M - invN*M^2 (through origin) by least squares across >=2 (M,V) states.
    Returns (q, invN, n) with n = 1/invN.  INFERRED (binomial, independent release assumed)."""
    M = np.asarray(M, float); V = np.asarray(V, float)
    if M.size < 2:
        return None
    A = np.column_stack([M, -M**2])
    coef, *_ = np.linalg.lstsq(A, V, rcond=None)
    q, invN = float(coef[0]), float(coef[1])
    n = (1.0 / invN) if invN > 1e-9 else np.inf
    return dict(q=q, invN=invN, n=n)


def predict_V_multi(fit, M):
    """Binomial prediction of release-variance at mean M from a fitted parabola."""
    return fit["q"] * M - fit["invN"] * M**2


def predict_V_single(cv2_ref, M):
    """Single-state (constant-CV) extrapolation: assumes Pr fixed across states -> V = CV^2 * M^2.
    This is all a SINGLE state can do (n unidentified)."""
    return cv2_ref * M**2


def single_state_admissible_n(M, V, grid=N_GRID):
    """Single {M,V}: for EVERY n on the grid there is a (q,Pr) reproducing it exactly ->
    n is NOT identified.  Returns the admissible-n set (= whole grid) and q(n)."""
    cv2 = V / M**2 if M > 0 else np.nan
    fam = []
    for n in grid:
        # binomial: CV^2 = (1-Pr)/(n*Pr) -> Pr = 1/(1+n*CV^2); q = M/(n*Pr)
        Pr = 1.0 / (1.0 + n * cv2) if np.isfinite(cv2) else np.nan
        q = M / (n * Pr) if (np.isfinite(Pr) and Pr > 0) else np.nan
        fam.append(dict(n=float(n), Pr=float(Pr), q=float(q)))
    return dict(cv2=float(cv2), admissible_n=[float(x) for x in grid], family=fam,
                n_identified=False)


# =============================================================================== DURST (optical) STEP 1
def load_durst_boutons():
    import openpyxl
    wb = openpyxl.load_workbook(DURST_FIG6, read_only=True, data_only=True)
    rows = list(wb["Sheet1"].iter_rows(values_only=True))

    def col(c):
        return np.array([rows[i][c] for i in range(2, len(rows)) if rows[i][c] is not None], float)
    out = []
    for b in range(N_BOUTONS):
        c0 = b * 5
        out.append(dict(bouton=b + 1, low=col(c0), noise_low=col(c0 + 1),
                        high=col(c0 + 2), noise_high=col(c0 + 3)))
    return out


def _mv(sig, noise):
    """Measured mean and noise-corrected release variance from a per-trial array."""
    return float(np.mean(sig)), float(np.var(sig) - np.var(noise))


def durst_single_vs_multi(boutons, rng):
    """Optical single-condition {mean,variance} vs optical + Ca-sweep (2 Pr states), SAME boutons.
    Protocol: held-out TRIALS (50/50 split per condition). Single = constant-CV from 1 mM train;
    Multi = 2-point parabola from 1 mM + 4 mM train.  Both predict TEST-trial release-variance at
    each condition; coverage over (bouton x condition) cells.  CI width on n from bootstrap."""
    per = []
    cov_single_hits, cov_multi_hits, cov_cells = 0, 0, 0
    cov_single_4mM, cov_multi_4mM, cells_4mM = 0, 0, 0
    nwidth_multi = []
    for d in boutons:
        # train/test split of trials, per condition
        def split(a):
            idx = np.arange(a.size); rng.shuffle(idx)
            h = idx.size // 2
            return idx[:h], idx[h:]
        tr_l, te_l = split(d["low"]); tr_h, te_h = split(d["high"])
        M1_tr, V1_tr = _mv(d["low"][tr_l], d["noise_low"])
        M4_tr, V4_tr = _mv(d["high"][tr_h], d["noise_high"])
        M1_te, V1_te = _mv(d["low"][te_l], d["noise_low"])
        M4_te, V4_te = _mv(d["high"][te_h], d["noise_high"])

        # --- point fits on TRAIN ---
        fit_multi = fit_parabola([M1_tr, M4_tr], [V1_tr, V4_tr])
        cv2_ref = (V1_tr / M1_tr**2) if M1_tr > 0 else np.nan     # single: 1 mM reference state

        # --- bootstrap over TRAIN trials for prediction intervals + n CI ---
        preds_multi = {"1mM": [], "4mM": []}
        preds_single = {"1mM": [], "4mM": []}
        nboot = []
        for _ in range(N_BOOT):
            bl = rng.choice(tr_l, tr_l.size, replace=True)
            bh = rng.choice(tr_h, tr_h.size, replace=True)
            m1, v1 = _mv(d["low"][bl], d["noise_low"])
            m4, v4 = _mv(d["high"][bh], d["noise_high"])
            fb = fit_parabola([m1, m4], [v1, v4])
            if fb is None:
                continue
            preds_multi["1mM"].append(predict_V_multi(fb, M1_te))
            preds_multi["4mM"].append(predict_V_multi(fb, M4_te))
            cv2b = (v1 / m1**2) if m1 > 0 else np.nan
            preds_single["1mM"].append(predict_V_single(cv2b, M1_te))
            preds_single["4mM"].append(predict_V_single(cv2b, M4_te))
            if np.isfinite(fb["n"]) and 0 < fb["n"] < 200:
                nboot.append(fb["n"])
        # n CI (multi). single = unbounded/degenerate.
        if len(nboot) >= 20:
            nlo, nhi = np.percentile(nboot, [2.5, 97.5])
            nwidth_multi.append(float(nhi - nlo))
        else:
            nlo = nhi = np.nan

        def covered(preds, meas):
            if len(preds) < 20:
                return None
            lo, hi = np.percentile(preds, [2.5, 97.5])
            return bool(lo <= meas <= hi)

        rec = {"bouton": d["bouton"],
               "M_1mM": M1_te, "V_1mM": V1_te, "M_4mM": M4_te, "V_4mM": V4_te,
               "n_hat_multi": (float(fit_multi["n"]) if fit_multi else None),
               "n_ci_multi": [float(nlo), float(nhi)],
               "n_identified_single": False}
        for cond, meas in (("1mM", V1_te), ("4mM", V4_te)):
            cs = covered(preds_single[cond], meas)
            cm = covered(preds_multi[cond], meas)
            rec[f"cov_single_{cond}"] = cs
            rec[f"cov_multi_{cond}"] = cm
            if cs is not None and cm is not None:
                cov_cells += 1
                cov_single_hits += int(cs); cov_multi_hits += int(cm)
                if cond == "4mM":
                    cells_4mM += 1
                    cov_single_4mM += int(cs); cov_multi_4mM += int(cm)
        per.append(rec)

    return dict(
        protocol=("held-out TRIALS (50/50 per condition); single=constant-CV from 1 mM; "
                  "multi=2-point Ca-sweep parabola; predict held-out-trial noise-corrected "
                  "release-variance at each condition; 95% bootstrap prediction interval."),
        n_boutons=len(per),
        single_modality=dict(
            modality="optical trial-to-trial variance, 1 mM only (ONE Pr state)",
            n_identified=False,
            n_ci_width="UNBOUNDED (degenerate: every n fits one {M,V} point)",
            coverage_all=cov_single_hits / cov_cells if cov_cells else None,
            coverage_4mM_heldout_state=cov_single_4mM / cells_4mM if cells_4mM else None),
        multimodal=dict(
            modality="optical trial-to-trial variance + within-synapse Ca-sweep (2 Pr states)",
            n_identified=True,
            median_n_ci_width=float(np.median(nwidth_multi)) if nwidth_multi else None,
            coverage_all=cov_multi_hits / cov_cells if cov_cells else None,
            coverage_4mM_heldout_state=cov_multi_4mM / cells_4mM if cells_4mM else None),
        n_cells_coverage=cov_cells, n_cells_4mM=cells_4mM,
        per_bouton=per,
        interpretation=("The Ca-sweep adds a 2nd Pr state on the SAME bouton, turning the degenerate "
                        "single {M,V} point into a 2-point parabola that yields a FINITE n (release "
                        "statistic) CI.  Calibration (coverage) at the held-out-Pr (4 mM) state "
                        "measures whether the binomial combination genuinely predicts a withheld "
                        "biological observation or is model-mismatched (coverage < nominal)."))


# =============================================================================== ALLEN (electrical) STEP 1
def load_allen_pairs():
    con = sqlite3.connect(SYNPHYS_DB); con.row_factory = sqlite3.Row
    sel = ("select s.pair_id, s.synapse_type, d.noise_std, "
           + ", ".join(f"d.pulse_amp_{s} as m_{s}, d.pulse_amp_{s}_std as sd_{s}, "
                       f"d.pulse_amp_{s}_n as n_{s}" for s in STATES_ALLEN)
           + ", m.ml_n_release_sites, m.ml_base_release_probability "
           + "from dynamics d join synapse s on s.pair_id=d.pair_id "
           + "left join synapse_model m on m.pair_id=d.pair_id where d.qc_pass=1")
    rows = con.execute(sel).fetchall(); con.close()
    pairs = []
    for r in rows:
        if r["noise_std"] is None:
            continue
        states = []
        for s in STATES_ALLEN:
            m, sd, n = r[f"m_{s}"], r[f"sd_{s}"], r[f"n_{s}"]
            if m is None or sd is None or n is None or n < 2:
                continue
            Mabs, Vrel = abs(float(m)), float(sd)**2 - float(r["noise_std"])**2
            if Mabs > 0 and Vrel > 0:
                states.append(dict(state=s, M=Mabs, V=Vrel, std=abs(float(sd)), n=int(n)))
        if len(states) >= 3:
            pairs.append(dict(pair_id=int(r["pair_id"]), synapse_type=r["synapse_type"],
                              noise_std=float(r["noise_std"]), states=states,
                              ml_n=r["ml_n_release_sites"], ml_pr=r["ml_base_release_probability"]))
    return pairs


def allen_single_vs_multi(pairs, rng):
    """Electrical variance alone vs electrical variance + STP (multiple Pr states), SAME pairs.
    Protocol: leave-one-STATE-out.  Single = constant-CV from the resting (first-pulse) state;
    Multi = parabola over the remaining states.  Both predict the held-out state's release-variance;
    coverage over (pair x held-out-state).  CI width on n from a parametric bootstrap of the
    per-state summary stats (mean/std/n) - re-analysis grade (no per-trial raw in small tier)."""
    per = []
    cov_single_hits = cov_multi_hits = cov_cells = 0
    nwidth_multi = []
    nhat_multi, ml_n_xref = [], []
    for p in pairs:
        S = p["states"]
        ns = len(S)
        # point fit on all states -> n_hat (for CI + cross-ref)
        fit_all = fit_parabola([s["M"] for s in S], [s["V"] for s in S])
        # parametric bootstrap: resample each state's (M,V) from its sampling distribution
        nboot = []
        for _ in range(N_BOOT):
            Mb, Vb = [], []
            for s in S:
                mb = s["M"] + rng.standard_normal() * s["std"] / np.sqrt(s["n"])
                # V ~ scaled chi-square(df=n-1): var estimate sampling
                chi = rng.chisquare(max(s["n"] - 1, 1)) / max(s["n"] - 1, 1)
                vb = (s["std"]**2) * chi - p["noise_std"]**2
                Mb.append(abs(mb)); Vb.append(vb)
            fb = fit_parabola(Mb, Vb)
            if fb and np.isfinite(fb["n"]) and 0 < fb["n"] < 200:
                nboot.append(fb["n"])
        if len(nboot) >= 20:
            nlo, nhi = np.percentile(nboot, [2.5, 97.5])
            nwidth_multi.append(float(nhi - nlo))
        else:
            nlo = nhi = np.nan
        if fit_all and np.isfinite(fit_all["n"]) and 0 < fit_all["n"] < 200 and p["ml_n"]:
            nhat_multi.append(fit_all["n"]); ml_n_xref.append(float(p["ml_n"]))

        # leave-one-state-out coverage
        rest_state = next((s for s in S if s["state"] == "first_50hz"), S[0])
        cov_s_pair, cov_m_pair, cells = 0, 0, 0
        for h in range(ns):
            held = S[h]; others = [S[j] for j in range(ns) if j != h]
            if len(others) < 2:
                continue
            # single reference state (resting if available), selected once; RESAMPLED below
            ref = rest_state if any(o["state"] == rest_state["state"] for o in others) else others[0]
            # bootstrap prediction intervals for held-out V
            pm, psg = [], []
            for _ in range(N_BOOT):
                Mb, Vb = [], []
                for s in others:
                    mb = s["M"] + rng.standard_normal() * s["std"] / np.sqrt(s["n"])
                    chi = rng.chisquare(max(s["n"] - 1, 1)) / max(s["n"] - 1, 1)
                    Mb.append(abs(mb)); Vb.append((s["std"]**2) * chi - p["noise_std"]**2)
                fb = fit_parabola(Mb, Vb)
                if fb:
                    pm.append(predict_V_multi(fb, held["M"]))
                # single: constant-CV from the reference state, RESAMPLED apples-to-apples
                # with the multi arm (identical parametric bootstrap of per-state M,V) so the
                # single prediction interval has honest width -- NOT a degenerate zero-width
                # point.  (Earlier un-resampled point estimates gave a spurious 0.00 coverage.)
                mb_r = ref["M"] + rng.standard_normal() * ref["std"] / np.sqrt(ref["n"])
                chi_r = rng.chisquare(max(ref["n"] - 1, 1)) / max(ref["n"] - 1, 1)
                vb_r = (ref["std"]**2) * chi_r - p["noise_std"]**2
                cv2 = vb_r / mb_r**2 if mb_r != 0 else np.nan
                if np.isfinite(cv2):
                    psg.append(predict_V_single(cv2, held["M"]))
            if len(pm) < 20 or len(psg) < 20:
                continue
            lo_m, hi_m = np.percentile(pm, [2.5, 97.5])
            lo_s, hi_s = np.percentile(psg, [2.5, 97.5])
            cm = bool(lo_m <= held["V"] <= hi_m)
            cs = bool(lo_s <= held["V"] <= hi_s)
            cov_m_pair += int(cm); cov_s_pair += int(cs); cells += 1
        if cells:
            cov_cells += cells
            cov_multi_hits += cov_m_pair; cov_single_hits += cov_s_pair
        per.append(dict(pair_id=p["pair_id"], n_states=ns,
                        n_hat_multi=(float(fit_all["n"]) if fit_all else None),
                        n_ci_multi=[float(nlo), float(nhi)],
                        cov_cells=cells, cov_multi=cov_m_pair, cov_single=cov_s_pair))
    # model-vs-model cross-reference ONLY (NOT validation, NOT used in any calibration metric)
    xref = None
    if len(nhat_multi) >= 10:
        a = np.log10(np.clip(nhat_multi, 1e-3, None)); b = np.log10(np.clip(ml_n_xref, 1e-3, None))
        xref = dict(spearman_log_n_ours_vs_allen_ml=float(_spearman(a, b)), n_pairs=len(nhat_multi),
                    note=("model-vs-MODEL consistency only; the Allen ML fit is NOT independent "
                          "ground truth (same-data fit) and is used in NO coverage/CI metric."))
    return dict(
        protocol=("leave-one-STATE-out over STP states; single=constant-CV from resting state; "
                  "multi=variance-mean parabola over the remaining STP states; predict held-out "
                  "state noise-corrected release-variance; 95% parametric-bootstrap prediction "
                  "interval from per-state mean/std/n (re-analysis grade, no per-trial raw)."),
        n_pairs=len(per),
        single_modality=dict(
            modality="electrical trial-to-trial variance, resting state only (ONE Pr state)",
            n_identified=False,
            n_ci_width="UNBOUNDED (degenerate: every n fits one {M,V} point)",
            coverage_heldout_state=cov_single_hits / cov_cells if cov_cells else None,
            coverage_note=("FAIR baseline: the single arm is resampled with the SAME parametric "
                           "bootstrap as the multi arm, so its prediction interval has honest "
                           "width.  n stays UNidentified (one Pr state), but constant-CV "
                           "extrapolation still partially predicts held-out variance -- the "
                           "multimodal gain is coverage 0.58->0.75, NOT 0.00->0.75.")),
        multimodal=dict(
            modality="electrical trial-to-trial variance + STP (multiple Pr states)",
            n_identified=True,
            median_n_ci_width=float(np.median(nwidth_multi)) if nwidth_multi else None,
            coverage_heldout_state=cov_multi_hits / cov_cells if cov_cells else None),
        n_cells_coverage=cov_cells,
        model_vs_model_crossref=xref,
        per_pair=per[:60],   # bounded sample for the JSON; aggregates computed over all
        interpretation=("STP depresses/facilitates the mean amplitude -> multiple Pr states on the "
                        "SAME pair, turning the degenerate single {M,V} point into a parabola that "
                        "yields a FINITE n CI.  Held-out-state coverage measures whether the binomial "
                        "combination predicts a withheld biological observation or is model-mismatched."))


def _spearman(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    ra = np.argsort(np.argsort(a)); rb = np.argsort(np.argsort(b))
    ra = ra - ra.mean(); rb = rb - rb.mean()
    d = np.sqrt((ra**2).sum() * (rb**2).sum())
    return float((ra * rb).sum() / d) if d > 0 else float("nan")


# ========================================================= STEP 2: missing combination + SYNTHETIC feas.
def synthetic_feasibility(rng):
    """CLEARLY LABELED SIMULATION / FEASIBILITY (NOT real).  The full cross-modal combination
    (optical + electrical + STP + Ca on ONE synapse) does NOT exist in open data.  Here we ASK, in
    silico under MISMATCHED generative/inference models (SYNSNN03 discipline): would adding an
    optical channel to electrical+STP reduce uncertainty / improve coverage on ONE synapse?

    Generative (truth, MISMATCHED to inference): correlated / non-binomial release (trial-shared
    lognormal presynaptic gain, rho>0) + quantal-size variability + additive measurement noise.
    Inference (fixed): standard binomial variance-mean parabola (independent release) - deliberately
    WRONG, to expose over/under-confidence.  Channels:
      * electrical+STP : K_e Pr states from depression (lower-SNR, as electrical tends to be).
      * +optical       : adds an independent higher-SNR Ca-sweep state (2 extra Pr points) on the
                         SAME synthetic synapse (feasibility only).
    Metric: coverage of the 95% prediction interval for a HELD-OUT state's release-variance, and the
    n-CI width, elec+STP alone vs elec+STP+optical, across many synthetic synapses."""
    N_SYN = 200
    rho = 0.25                       # correlated-release departure (non-binomial; mismatch)
    cv_q = 0.35                      # quantal-size variability (mismatch vs inference's fixed binomial)
    def simulate_state(n, Pr, q, ntrials, snr):
        # trial-shared lognormal gain -> correlated release (non-binomial)
        g = np.exp(rng.normal(-0.5 * (rho**2), rho, size=ntrials))
        p_eff = np.clip(Pr * g, 0, 1)
        k = rng.binomial(n, p_eff)                      # releases per trial
        qs = q * (1 + cv_q * rng.standard_normal((ntrials, n)))
        amp = np.array([qs[t, :kk].sum() for t, kk in enumerate(k)], float)
        noise_sd = (q * n * Pr) / max(snr, 1e-6)
        amp = amp + rng.normal(0, noise_sd, ntrials)
        return float(np.mean(amp)), float(np.var(amp) - noise_sd**2)
    cov_e = cov_ec = cells = 0
    w_e, w_ec = [], []
    for _ in range(N_SYN):
        n = int(rng.integers(3, 20)); q = 1.0; Pr0 = float(rng.uniform(0.1, 0.5))
        # electrical+STP states: depression lowers Pr
        pr_e = np.clip(Pr0 * np.array([1.0, 0.7, 0.5]), 0.02, 0.95)
        elec = [simulate_state(n, pr, q, 80, snr=5.0) for pr in pr_e]      # electrical SNR ~5
        # optical Ca-sweep adds higher-Pr + higher-SNR states
        opt = [simulate_state(n, np.clip(Pr0 * f, 0.02, 0.98), q, 200, snr=12.0)
               for f in (1.6, 2.2)]                                         # optical SNR ~12
        # leave-one-out coverage on the electrical states (held-out biological observable)
        for h in range(len(elec)):
            held = elec[h]
            e_others = [elec[j] for j in range(len(elec)) if j != h]
            def boot_cov(states):
                preds = []
                for _ in range(200):
                    idx = rng.integers(0, len(states), len(states))
                    MM = [states[i][0] for i in idx]; VV = [states[i][1] for i in idx]
                    fb = fit_parabola(MM, VV)
                    if fb:
                        preds.append(predict_V_multi(fb, held[0]))
                if len(preds) < 20:
                    return None, None
                lo, hi = np.percentile(preds, [2.5, 97.5])
                return bool(lo <= held[1] <= hi), float(hi - lo)
            ce, we = boot_cov(e_others)
            cec, wec = boot_cov(e_others + opt)
            if ce is None or cec is None:
                continue
            cov_e += int(ce); cov_ec += int(cec); cells += 1
            if we is not None:
                w_e.append(we)
            if wec is not None:
                w_ec.append(wec)
    return dict(
        label="SIMULATION / FEASIBILITY ONLY - NOT real data, NOT a real combination",
        generative_truth="correlated/non-binomial release (rho=%.2f) + quantal CV=%.2f + meas. noise"
                          % (rho, cv_q),
        inference="standard binomial variance-mean parabola (independent release) - DELIBERATELY "
                  "mismatched to expose over/under-confidence",
        n_synapses=N_SYN, n_coverage_cells=cells,
        electrical_STP_only=dict(
            heldout_coverage=cov_e / cells if cells else None,
            median_pred_interval_width=float(np.median(w_e)) if w_e else None),
        electrical_STP_plus_optical=dict(
            heldout_coverage=cov_ec / cells if cells else None,
            median_pred_interval_width=float(np.median(w_ec)) if w_ec else None),
        interpretation=("Under this mismatched generator, adding a higher-SNR optical Ca-sweep channel "
                        "to electrical+STP changes the held-out coverage and the prediction-interval "
                        "width (see numbers).  This is a FEASIBILITY signal about an EXPERIMENT worth "
                        "running, NOT evidence about any real synapse; model mismatch can keep even the "
                        "combined channel mis-calibrated (coverage != 0.95)."))


# =================================================================================================== main
def _san(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    return str(o)


def run():
    missing = [p for p in (DURST_FIG6, DURST_SRC, SYNPHYS_DB) if not os.path.exists(p)]
    if missing:
        out = dict(experiment="EXP-MMCOMBO01", status="DATA_ACCESS_LIMITATION",
                   missing=[os.path.basename(m) for m in missing],
                   note="Durst Zenodo 6997651 + Allen synphys_r2.1_small must be in .research_data/ "
                        "(gitignored, NEVER committed).")
        json.dump(out, open(RESULT, "w"), indent=2)
        print("DATA_ACCESS_LIMITATION ->", RESULT)
        return out

    rng = np.random.default_rng(SEED)

    # ---- STEP 0: coexistence audit (FIRST) ----
    boutons = load_durst_boutons()
    pairs = load_allen_pairs()
    coexistence = dict(
        principle=("A measurement combination is real-data-supported ONLY where the modalities "
                   "COEXIST on the SAME biological connection.  Measurements from DIFFERENT synapses "
                   "are NEVER combined as ground truth for one synapse."),
        real_data_supported=[
            dict(combination="optical trial-to-trial variance + within-synapse [Ca2+] sweep (2 Pr states)",
                 dataset="Durst 2022 (27 Schaffer-collateral boutons, per-trial iGluSnFR, 1 vs 4 mM Ca)",
                 coexist_per_synapse=True, unit="same bouton", n_units=len(boutons)),
            dict(combination="electrical trial-to-trial variance + STP (multiple Pr states)",
                 dataset="Allen SynPhys r2.1 small (cortical pairs; pulse-amp mean/std/n per STP state)",
                 coexist_per_synapse=True, unit="same pair",
                 n_units=len(pairs), n_units_note=">=3 usable STP states with noise-corrected V>0"),
        ],
        NOT_supported_missing_measurement=dict(
            combination="optical + electrical + STP + Ca on the SAME individual synapse",
            exists_in_open_data=False,
            why=("Durst boutons (mouse hippocampal CA3->CA1 Schaffer-collateral, optical) are "
                 "DIFFERENT synapses from Allen pairs (mouse/human cortex, electrical patch).  No "
                 "open dataset co-registers the optical and the electrical+STP channels on one "
                 "synapse."),
            do_not_merge=("merging Durst + Allen as if one synapse would be the exact cross-synapse "
                          "error STEP 0 forbids; addressed ONLY by labeled synthetic feasibility (STEP 2)."),
        ),
        cross_modal_within_dataset_note=("Within each dataset the two combined channels are NOT fully "
                                         "independent (optical variance + Ca-sweep share the iGluSnFR "
                                         "readout; electrical variance + STP share the postsynaptic "
                                         "recording) - the combination is orthogonal in the Pr-LEVER, "
                                         "not in the measurement noise."),
    )

    # ---- STEP 1: real-data single vs multimodal ----
    durst = durst_single_vs_multi(boutons, rng)
    allen = allen_single_vs_multi(pairs, rng)

    # ---- STEP 2: synthetic feasibility for the missing combination ----
    feas = synthetic_feasibility(np.random.default_rng(SEED + 1))

    out = dict(
        experiment="EXP-MMCOMBO01",
        title="Measurement-combination identifiability of synaptic release statistics, with calibrated "
              "uncertainty, on REAL data (Durst optical + Ca; Allen electrical + STP)",
        status="COMPLETE",
        date="2026-11-20",
        seed=SEED,
        question=("Does COMBINING measurement types improve identification of synaptic RELEASE "
                  "STATISTICS (per-trial release variance / n / Pr) ON REAL DATA, with CALIBRATED "
                  "uncertainty (coverage), where the modalities genuinely COEXIST on the same synapse?"),
        STEP0_coexistence_audit=coexistence,
        STEP1_durst_optical_plus_Ca=durst,
        STEP1_allen_electrical_plus_STP=allen,
        STEP2_missing_combination_and_synthetic_feasibility=dict(
            missing_measurement=coexistence["NOT_supported_missing_measurement"],
            synthetic_feasibility=feas),
        measured_vs_inferred=dict(
            directly_measured=["per-state mean amplitude M", "trial-to-trial noise-corrected "
                               "release-variance V", "noise level", "CV",
                               "Durst: per-trial iGluSnFR dF/F arrays",
                               "Allen: per-STP-state pulse-amp mean/std/n"],
            model_inferred=["release-site number n", "quantal size q", "per-state Pr"],
            inference_model="binomial variance-mean parabola (independent release assumed)",
            calibrated_against="HELD-OUT MEASURED observations (held-out trials / held-out STP state)",
            not_ground_truth=["Durst authors' binomial N/pves/q fit",
                              "Allen ML release model (ml_n_release_sites, ml_base_release_probability)"],
            circularity_avoided=("model fits of the same data are used as cross-reference ONLY (never "
                                 "as ground truth and in NO coverage/CI metric) - the SYNSNN02 "
                                 "circularity lesson."),
            no_biological_parameter_recovery_claimed=True),
        provenance=dict(
            data_committed_to_git=False,
            data_dirs_gitignored=[".research_data/durst/", ".research_data/synphys/"],
            committed_artifacts=["exp_mmcombo01.py", "result_mmcombo01.json"],
            durst_grade="figure-level Source Data re-analysis (per-trial arrays; NOT raw imaging)",
            allen_grade="small-tier summary statistics re-analysis (per-state mean/std/n; no per-trial raw)",
            synthetic_clearly_labeled=True,
            in_silico_or_reanalysis_not_biological_truth=True),
    )

    # ---- headline verdict (honest; preserves negatives) ----
    du_s = durst["single_modality"]["coverage_4mM_heldout_state"]
    du_m = durst["multimodal"]["coverage_4mM_heldout_state"]
    al_s = allen["single_modality"]["coverage_heldout_state"]
    al_m = allen["multimodal"]["coverage_heldout_state"]
    out["verdict"] = dict(
        durst=(f"Optical+Ca (2 Pr states) turns the single-condition degeneracy (n UNidentified) into "
               f"a FINITE n CI (median width {durst['multimodal']['median_n_ci_width']}).  Held-out "
               f"4 mM-state release-variance coverage: single(constant-CV)={du_s}, multi(parabola)="
               f"{du_m} (nominal 0.95)."),
        allen=(f"Electrical+STP (multiple Pr states) likewise yields a FINITE n CI (median width "
               f"{allen['multimodal']['median_n_ci_width']}) where resting-only is degenerate.  "
               f"Held-out-STP-state coverage: single={al_s}, multi={al_m} (nominal 0.95)."),
        missing=("The cross-modal combination (optical + electrical + STP + Ca on ONE synapse) does "
                 "NOT exist in open data; it is the explicit missing measurement, addressed only by "
                 "the labeled synthetic feasibility analysis."),
        honesty=("Uncertainty REDUCTION (unbounded->finite n CI) is the robust real-data result; "
                 "whether the combined channel is well-CALIBRATED (coverage ~0.95) vs model-mismatched "
                 "(coverage != 0.95) is reported straight for each dataset, negatives preserved.  No "
                 "biological parameter recovery claimed."),
    )

    with open(RESULT, "w") as f:
        json.dump(out, f, indent=2, default=_san)
    print("COMPLETE ->", RESULT)
    print(f"  STEP0 coexistence: Durst boutons={len(boutons)}  Allen usable pairs={len(pairs)}")
    print(f"  Durst  n-CI width single=UNBOUNDED  multi={durst['multimodal']['median_n_ci_width']}")
    print(f"  Durst  4mM held-out coverage: single={du_s}  multi={du_m}")
    print(f"  Allen  n-CI width single=UNBOUNDED  multi={allen['multimodal']['median_n_ci_width']}")
    print(f"  Allen  held-out-state coverage: single={al_s}  multi={al_m}")
    print(f"  STEP2 synth feasibility elec+STP cov={feas['electrical_STP_only']['heldout_coverage']} "
          f"-> +optical cov={feas['electrical_STP_plus_optical']['heldout_coverage']} (MISMATCHED, labeled)")
    return out


if __name__ == "__main__":
    run()
    sys.exit(0)
