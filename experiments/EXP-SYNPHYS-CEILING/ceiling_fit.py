#!/usr/bin/env python3
"""EXP-SYNPHYS-CEILING (CPU, LLM-free). Design rev2 — all design-review fixes applied.

Estimates the measurement-reliability of synaptic amplitude from repeated RECOVERED FIRST-PULSE
responses, to split the EXP-SYNPHYS-WEIGHTS residual (~93% unexplained by cell type) into
measurement-noise vs biological. Fixes from design review (DB-verified):
  (1) first pulse = stim_pulse.pulse_number==0 AND previous_pulse_dt>0.5s (0-indexed; ==1 is the
      STP-depressed 2nd pulse). (2) clamp_mode='ic' ONLY (vc is in amps, ~7 orders off; ic matches
      psp_amplitude). (3) one-way random-effects ANOVA ICC with unequal n, on log|amp|.
Interpretation is a back-of-envelope BOUND, not an exact partition (note #5): weight R²=0.071 is on
the high-n psp-fit held-out-by-experiment; this ICC is within/between at finite n.
"""
import sqlite3, json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DB = "${OBRI_DATA_DIR}/synphys/synphys_r2.0_medium.sqlite"
N_MIN = 10            # min clean first-pulse repeats per synapse
RECOVER_DT = 0.5     # s; recovered (first) pulse


def load():
    c = sqlite3.connect(DB)
    # per-pulse ic first-pulse amplitude, sign-appropriate, with synapse + psp_amplitude
    q = """select s.id, s.synapse_type, s.psp_amplitude,
             case when s.synapse_type='ex' then prs.pos_amp else prs.neg_amp end as amp
           from synapse s
           join pair p on p.id=s.pair_id
           join pulse_response pr on pr.pair_id=p.id
           join pulse_response_strength prs on prs.pulse_response_id=pr.id
           join stim_pulse sp on pr.stim_pulse_id=sp.id
           join patch_clamp_recording pcr on pr.recording_id=pcr.recording_id
           where pcr.clamp_mode='ic'
             and sp.pulse_number=0 and sp.previous_pulse_dt > %f
             and ((s.synapse_type='ex' and pr.ex_qc_pass=1) or (s.synapse_type='in' and pr.in_qc_pass=1))
             and prs.pos_amp is not null and prs.neg_amp is not null""" % RECOVER_DT
    rows = c.execute(q).fetchall(); c.close()
    return rows


def icc_oneway(groups):
    """one-way random-effects ANOVA ICC on a dict synapse_id -> array of log|amp| values.
    Returns sigma2_b, sigma2_w, ICC(single), n_bar, k, N."""
    ks = [g for g in groups.values() if len(g) >= N_MIN]
    k = len(ks); N = sum(len(g) for g in ks)
    grand = np.concatenate(ks).mean()
    ms_within = sum(((g - g.mean()) ** 2).sum() for g in ks) / (N - k)
    ms_between = sum(len(g) * (g.mean() - grand) ** 2 for g in ks) / (k - 1)
    n0 = (N - sum(len(g) ** 2 for g in ks) / N) / (k - 1)   # adjusted group size (unequal n)
    s2b = max((ms_between - ms_within) / n0, 0.0)
    s2w = ms_within
    icc = s2b / (s2b + s2w) if (s2b + s2w) > 0 else np.nan
    nbar = N / k
    return s2b, s2w, icc, nbar, k, N


def main():
    rows = load()
    # group per synapse; use log|amp|, drop non-physiological/zero amps
    groups = {}
    psp = {}
    for sid, stype, psp_amp, amp in rows:
        if amp is None or abs(amp) < 1e-6:
            continue
        groups.setdefault(sid, []).append(np.log(abs(amp)))
        psp[sid] = psp_amp
    groups = {k: np.array(v) for k, v in groups.items() if len(v) >= N_MIN}
    if not groups:
        print("no synapses with >=N_MIN clean first-pulse ic repeats"); return

    s2b, s2w, icc, nbar, k, N = icc_oneway(groups)
    # reliability of the per-synapse MEAN at the ACTUAL n_bar recovered first-pulse repeats.
    # (Corrected after owner flag: the earlier n=464 conflated ALL ic pulses incl. STP-train pulses,
    #  which are NOT independent repeats of first-pulse amplitude; actual recovered first-pulse
    #  repeats/synapse = ~34. This n_bar is the defensible averaging for a clean per-synapse estimate.)
    mean_rel_nbar = s2b / (s2b + s2w / nbar) if (s2b + s2w / nbar) > 0 else np.nan
    mean_rel_hi = mean_rel_nbar   # primary = reliability at actual n_bar (no inflated n assumption)
    # consistency spot-check: mean(first-pulse log|amp|) vs log|psp_amplitude|
    chk = [(np.exp(groups[s].mean()), abs(psp[s])) for s in list(groups)[:300] if psp.get(s) and abs(psp[s]) > 1e-6]
    import numpy as _np
    corr = float(_np.corrcoef(_np.log([a for a, b in chk]), _np.log([b for a, b in chk]))[0, 1]) if len(chk) > 10 else None

    R2_weight_ex = 0.071   # EXP-SYNPHYS-WEIGHTS excitatory held-out R2 (on log|amp|)
    out = {
        "n_synapses": k, "n_pulses": N, "mean_pulses_per_synapse": round(nbar, 1),
        "sigma2_between_biological": round(s2b, 4), "sigma2_within_trial_noise": round(s2w, 4),
        "ICC_single_trial": round(float(icc), 4),
        "reliability_of_per_synapse_mean_at_nbar": round(float(mean_rel_nbar), 4),
        "reliability_of_psp_amplitude_est_n464": round(float(mean_rel_hi), 4),
        "consistency_logcorr_firstpulse_vs_psp_amplitude": round(corr, 3) if corr else None,
        "recontextualization": {
            "weight_celltype_heldout_R2_on_log_amp": R2_weight_ex,
            "ceiling_for_well_averaged_psp": round(float(mean_rel_hi), 4),
            "fraction_of_reproducible_variance_explained_by_celltype": round(R2_weight_ex / mean_rel_hi, 4) if mean_rel_hi > 0 else None,
            "residual_is_measurement_noise_fraction": round(1 - float(mean_rel_hi), 4),
            "residual_is_biological_unexplained_fraction": round(float(mean_rel_hi) - R2_weight_ex, 4),
        },
        "caveats": ["ic/current-clamp only; recovered first pulse (pulse_number=0, prev_dt>0.5s)",
                    "detectable synapses only (ceiling for detectable connections)",
                    "R2/ceiling is a back-of-envelope BOUND (R2 is high-n psp-fit held-out-by-experiment; ICC is finite-n within/between) - not an exact partition",
                    "mammalian, mechanism-testing"],
    }
    json.dump(out, open(os.path.join(HERE, "results.json"), "w"), indent=2)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
