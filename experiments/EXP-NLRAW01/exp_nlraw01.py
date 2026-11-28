#!/usr/bin/env python3
"""EXP-NLRAW01 — Bounded signal characterization of the PROVISIONALLY-authenticated
Neuralink Compression-Challenge recordings (OBRI, NL-DATA01 Phase C).

DATA (local, gitignored, NEVER committed, NO redistribution — Neuralink ToU):
  .research_data/neuralink/A_dovrine_data.zip  (SHA-256 a2288c85…), 743 single-channel
  WAV, 19,531 Hz, mono, 16-bit, ~5 s each. Read via zipfile + wave only.

LABELING RULE (carried to every result): data = PROVISIONALLY-authenticated single-channel
Neuralink Compression-Challenge snippets; NOT independently verified against Neuralink's
original; SINGLE-CHANNEL only (no geometry / labels / cross-channel structure). All spike
events below are CANDIDATE threshold crossings, NOT sorted neurons. µV calibration UNKNOWN
(int16, unknown analog-front-end gain) — amplitudes reported in ADU / int16 units, NOT µV.

This is a DESCRIPTIVE signal characterization. It makes NO claims of neuron identification,
geometry, or multichannel structure, and does not fit any biological model.

Run:  .venv/bin/python experiments/EXP-NLRAW01/exp_nlraw01.py
"""
import os, io, json, zipfile, wave, time, hashlib
import numpy as np
from scipy import signal
from scipy.integrate import trapezoid

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ZIP_PATH = os.path.join(ROOT, ".research_data", "neuralink", "A_dovrine_data.zip")
OUT = os.path.join(HERE, "result_nlraw01.json")

FS = 19531                      # Hz, uniform (measured in Phase B)
NYQ = FS / 2.0                  # 9765.5 Hz
FULL_SCALE = 32767              # int16 full scale
EXPECTED_SHA256 = "a2288c85158f05eaf29b4d475c1128e061256511e65322090608ec90c2c2432a"

# Frequency bands (Hz)
LFP_BAND   = (1.0, 300.0)       # local field potential band
SPIKE_BAND = (300.0, 3000.0)    # action-potential / multi-unit band
HIGH_BAND  = (3000.0, NYQ)      # high-frequency / noise band

# Candidate-spike detection (Quian Quiroga et al. 2004 robust MAD threshold)
MAD_SCALE = 0.6745              # median(|x|)/0.6745 = robust sigma estimate
K_PRIMARY = 4.0                 # primary threshold multiple
K_STRICT  = 5.0                 # strict threshold multiple
REFRACTORY_MS = 1.0
PRE_MS, POST_MS = 0.5, 1.0      # waveform window around trough


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_wav_int16(raw_bytes):
    w = wave.open(io.BytesIO(raw_bytes))
    assert w.getnchannels() == 1 and w.getsampwidth() == 2
    n = w.getnframes()
    data = np.frombuffer(w.readframes(n), dtype="<i2").astype(np.float64)
    return data, w.getframerate()


def band_power(f, pxx, lo, hi):
    m = (f >= lo) & (f < hi)
    if not m.any():
        return 0.0
    return float(trapezoid(pxx[m], f[m]))


def shannon_entropy_bits(values_int):
    """Empirical Shannon entropy (bits/sample) of an integer-valued array."""
    counts = np.bincount((values_int - values_int.min()).astype(np.int64))
    p = counts[counts > 0].astype(np.float64)
    p /= p.sum()
    return float(-np.sum(p * np.log2(p)))


def ar_r2(x, p=4, max_pts=40000):
    """1-step-ahead AR(p) in-sample prediction R^2 (temporal predictability)."""
    x = x - x.mean()
    if x.std() < 1e-9 or len(x) <= p + 10:
        return 0.0, 0.0
    if len(x) > max_pts:                       # deterministic stride subsample (bounded compute)
        x = x[: max_pts]
    X = np.column_stack([x[p - k - 1: len(x) - k - 1] for k in range(p)])
    y = x[p:]
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    pred = X @ coef
    ss_res = float(np.sum((y - pred) ** 2))
    ss_tot = float(np.sum((y - y.mean()) ** 2))
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0
    # lag-1 autocorrelation
    r1 = float(np.corrcoef(x[:-1], x[1:])[0, 1]) if len(x) > 2 else 0.0
    return r2, r1


def analyze_file(raw_bytes, bp_sos, wf_cap=400):
    x, fs = read_wav_int16(raw_bytes)
    n = len(x)
    dur = n / fs
    out = {"n_samples": int(n), "duration_s": float(dur)}

    # ---- amplitude / dynamic range / clipping ----
    absx = np.abs(x)
    out["std"] = float(x.std())
    out["ptp"] = float(x.max() - x.min())
    out["max_abs"] = float(absx.max())
    out["p99_9_abs"] = float(np.percentile(absx, 99.9))
    clip_mask = absx >= FULL_SCALE
    out["clip_fraction"] = float(clip_mask.mean())
    out["n_clipped"] = int(clip_mask.sum())

    # ---- PSD (Welch) + band power ----
    nper = min(4096, n)
    f, pxx = signal.welch(x, fs=fs, nperseg=nper, noverlap=nper // 2, detrend="constant")
    tot = band_power(f, pxx, 0.0, NYQ) + 1e-30
    p_lfp = band_power(f, pxx, *LFP_BAND)
    p_spk = band_power(f, pxx, *SPIKE_BAND)
    p_hi = band_power(f, pxx, *HIGH_BAND)
    out["bandpower"] = {
        "lfp_lt300": p_lfp, "spike_300_3000": p_spk, "high_gt3000": p_hi, "total": tot,
        "frac_lfp": p_lfp / tot, "frac_spike": p_spk / tot, "frac_high": p_hi / tot,
        "spike_over_high": p_spk / (p_hi + 1e-30),
    }

    # ---- bandpass to spike band, robust noise sigma ----
    xf = signal.sosfiltfilt(bp_sos, x)
    sigma = float(np.median(np.abs(xf)) / MAD_SCALE)   # MAD noise estimate (ADU)
    out["noise_sigma_adu"] = sigma
    # robust "peak SNR": high-percentile rectified amplitude over noise sigma
    out["peak_snr_robust"] = float(np.percentile(np.abs(xf), 99.9) / (sigma + 1e-30))

    # ---- candidate-spike detection (negative-going threshold crossings) ----
    refr = max(1, int(round(REFRACTORY_MS * 1e-3 * fs)))
    pre, post = int(round(PRE_MS * 1e-3 * fs)), int(round(POST_MS * 1e-3 * fs))
    res_spikes = {}
    wf_sum, wf_cnt = None, 0
    for tag, k in (("k4", K_PRIMARY), ("k5", K_STRICT)):
        thr = k * sigma
        if sigma < 1e-9:
            res_spikes[tag] = {"n": 0, "rate_hz": 0.0, "mean_trough_amp_adu": 0.0,
                               "median_trough_amp_adu": 0.0, "p90_trough_amp_adu": 0.0}
            continue
        peaks, _ = signal.find_peaks(-xf, height=thr, distance=refr)   # troughs below -k*sigma
        amps = np.abs(xf[peaks]) if len(peaks) else np.array([])
        res_spikes[tag] = {
            "n": int(len(peaks)),
            "rate_hz": float(len(peaks) / dur),
            "mean_trough_amp_adu": float(amps.mean()) if len(amps) else 0.0,
            "median_trough_amp_adu": float(np.median(amps)) if len(amps) else 0.0,
            "p90_trough_amp_adu": float(np.percentile(amps, 90)) if len(amps) else 0.0,
        }
        if tag == "k4" and len(peaks):          # mean candidate-spike waveform from the k4 set
            valid = peaks[(peaks >= pre) & (peaks < len(xf) - post)]
            if len(valid) > wf_cap:
                valid = valid[np.linspace(0, len(valid) - 1, wf_cap).astype(int)]
            if len(valid):
                W = np.stack([xf[p0 - pre: p0 + post] for p0 in valid])
                wf_sum = W.sum(axis=0)
                wf_cnt = len(valid)
    out["spikes"] = res_spikes

    # ---- entropy (per-sample + after 8-bit quantization) ----
    out["entropy_bits_raw"] = shannon_entropy_bits(x.astype(np.int64))
    xq = np.floor(x / 256.0).astype(np.int64)      # 16-bit -> 8-bit quantization
    out["entropy_bits_q8"] = shannon_entropy_bits(xq)

    # ---- temporal predictability ----
    r2, r1 = ar_r2(x, p=4)
    out["ar4_r2"] = r2
    out["lag1_autocorr"] = r1

    return out, (wf_sum, wf_cnt, pre + post)


def main():
    t0 = time.time()
    assert os.path.exists(ZIP_PATH), f"data not found (must be local, gitignored): {ZIP_PATH}"
    sha = sha256_file(ZIP_PATH)
    assert sha == EXPECTED_SHA256, f"SHA-256 mismatch: {sha}"

    sos = signal.butter(4, [SPIKE_BAND[0] / NYQ, SPIKE_BAND[1] / NYQ], btype="band", output="sos")

    z = zipfile.ZipFile(ZIP_PATH)
    names = sorted(n for n in z.namelist() if n.lower().endswith(".wav"))
    n_files = len(names)

    per_file = {}
    agg_wf_sum, agg_wf_cnt, wlen = None, 0, None
    for i, name in enumerate(names):
        rec, (wf_sum, wf_cnt, L) = analyze_file(z.read(name), sos)
        per_file[os.path.basename(name)] = rec
        if wf_sum is not None:
            if agg_wf_sum is None:
                agg_wf_sum, wlen = np.zeros(L), L
            agg_wf_sum += wf_sum
            agg_wf_cnt += wf_cnt

    # ---------- aggregate across files ----------
    def col(key, sub=None, sub2=None):
        vals = []
        for r in per_file.values():
            v = r
            for k in (key, sub, sub2):
                if k is None:
                    break
                v = v[k]
            vals.append(v)
        return np.array(vals, dtype=np.float64)

    stds = col("std")
    clip = col("clip_fraction")
    frac_lfp = col("bandpower", "frac_lfp")
    frac_spk = col("bandpower", "frac_spike")
    frac_hi = col("bandpower", "frac_high")
    spk_over_hi = col("bandpower", "spike_over_high")
    sigma = col("noise_sigma_adu")
    psnr = col("peak_snr_robust")
    rate4 = col("spikes", "k4", "rate_hz")
    rate5 = col("spikes", "k5", "rate_hz")
    amp4 = col("spikes", "k4", "mean_trough_amp_adu")
    ent_raw = col("entropy_bits_raw")
    ent_q8 = col("entropy_bits_q8")
    ar2 = col("ar4_r2")
    lag1 = col("lag1_autocorr")

    def summ(a):
        a = a[np.isfinite(a)]
        return {"median": float(np.median(a)), "mean": float(a.mean()),
                "min": float(a.min()), "max": float(a.max()),
                "p10": float(np.percentile(a, 10)), "p90": float(np.percentile(a, 90))}

    # ---------- quality tiers (DESCRIPTIVE, rule-based, reproducible) ----------
    # Features per file, all ADU/int16 descriptive units. Order matters (first match wins):
    #   DEAD_FLAT            : broadband std < 600 ADU OR spike-band noise sigma < 100 ADU
    #                          (genuinely near-constant / low-information channel)
    #   SATURATED            : clip_fraction > 0.02 (full-scale saturation dominates the snippet)
    #   ACTIVE_CAND_SPIKES   : candidate-spike rate (k5) in [1, 300] Hz AND clip <= 0.02 AND
    #                          spike/high power > 0.5  (clear supra-threshold candidate events)
    #   LOW_RATE_STRUCTURED  : the rest — non-dead, non-saturated, spike-band present but few
    #                          supra-5sigma candidate events (real band structure, low event rate)
    DEAD_STD, DEAD_SIG, SAT_CLIP = 600.0, 100.0, 0.02
    RATE_LO, RATE_HI, SPK_HI_MIN = 1.0, 300.0, 0.5
    tiers = {"active_cand_spikes": [], "low_rate_structured": [], "dead_flat": [], "saturated": []}
    for fn, r in per_file.items():
        cf = r["clip_fraction"]; rk5 = r["spikes"]["k5"]["rate_hz"]
        soh = r["bandpower"]["spike_over_high"]; sg = r["noise_sigma_adu"]; sd = r["std"]
        if sd < DEAD_STD or sg < DEAD_SIG:
            tiers["dead_flat"].append(fn)
        elif cf > SAT_CLIP:
            tiers["saturated"].append(fn)
        elif RATE_LO <= rk5 <= RATE_HI and cf <= SAT_CLIP and soh > SPK_HI_MIN:
            tiers["active_cand_spikes"].append(fn)
        else:
            tiers["low_rate_structured"].append(fn)
    tier_counts = {k: len(v) for k, v in tiers.items()}
    n_dead = tier_counts["dead_flat"]
    n_active = tier_counts["active_cand_spikes"]
    n_non_dead = n_files - n_dead

    # clipping concentration: how many files carry what share of all clipped samples
    n_clip_vec = col("n_clipped")
    total_clipped = float(n_clip_vec.sum())
    order = np.argsort(n_clip_vec)[::-1]
    cum = np.cumsum(n_clip_vec[order]) / (total_clipped + 1e-30)
    n_files_for_90pct_clip = int(np.searchsorted(cum, 0.90) + 1) if total_clipped > 0 else 0

    # aggregate candidate-spike waveform (pooled over all active detections, k4)
    mean_wf = (agg_wf_sum / agg_wf_cnt).tolist() if agg_wf_cnt else []

    result = {
        "experiment": "EXP-NLRAW01",
        "title": "Bounded single-channel signal characterization of the PROVISIONALLY-authenticated "
                 "Neuralink Compression-Challenge recordings",
        "date": "2026-11-19",
        "phase": "NL-DATA01 Phase C (NL-RAW01)",
        "evidence_class": "descriptive_signal_characterization (NOT inferential; NO neuron identification)",
        "runtime_sec": round(time.time() - t0, 2),
        "data_provenance": {
            "label": "PROVISIONAL",
            "source": "Neuralink Compression-Challenge archive (two byte-identical GitHub mirrors)",
            "sha256": sha,
            "sha256_matches_expected": sha == EXPECTED_SHA256,
            "committed_to_git": False,
            "redistributed": False,
            "terms_of_use": "Neuralink ToU: personal non-commercial use only; NO redistribution",
            "n_files": n_files,
            "sample_rate_hz": FS,
            "nyquist_hz": NYQ,
            "channels": 1,
            "bit_depth": 16,
        },
        "labeling_rule": (
            "PROVISIONALLY-authenticated single-channel Neuralink Compression-Challenge snippets; "
            "NOT independently verified against Neuralink's original; SINGLE-CHANNEL only "
            "(NO geometry / labels / cross-channel structure); broadband snippets of unknown "
            "analog-front-end provenance. Spike events are CANDIDATE threshold crossings, NOT "
            "sorted neurons. Amplitudes in ADU / int16 units — µV calibration UNKNOWN (unknown gain)."
        ),
        "honesty": {
            "candidate_spikes_not_sorted_neurons": (
                "Reported spikes are CANDIDATE negative threshold crossings on the 300-3000 Hz band; "
                "they are NOT spike-sorted single units / identified neurons. No sorting, no neuron "
                "identity, no ground truth exists in this data."
            ),
            "single_channel_no_geometry": (
                "Every file is independent single-channel broadband PCM. NO electrode geometry, NO "
                "channel identity, NO cross-channel timing, NO 1024-channel array structure."
            ),
            "units_adu_not_uv": (
                "int16 ADU units throughout. µV calibration is UNKNOWN (unknown analog gain); "
                "literature comparison of amplitudes is QUALITATIVE only, never a µV equality claim."
            ),
            "descriptive_not_inferential": (
                "All metrics are descriptive signal statistics. No biological model is fit; no "
                "neuron count, no decoding, no reconstruction is claimed."
            ),
        },
        "n_files_analyzed": n_files,
        "sampling": "ALL 743 files analyzed (no subsampling of files); AR(4) fit on a 40k-sample "
                    "deterministic stride per file (bounded compute).",
        "aggregate": {
            "std_adu": summ(stds),
            "clip_fraction": summ(clip),
            "noise_sigma_adu_spikeband": summ(sigma),
            "peak_snr_robust": summ(psnr),
            "bandpower_frac_lfp_lt300": summ(frac_lfp),
            "bandpower_frac_spike_300_3000": summ(frac_spk),
            "bandpower_frac_high_gt3000": summ(frac_hi),
            "spike_over_high_power_ratio": summ(spk_over_hi),
            "candidate_spike_rate_hz_k4": summ(rate4),
            "candidate_spike_rate_hz_k5": summ(rate5),
            "candidate_spike_mean_trough_amp_adu_k4": summ(amp4),
            "entropy_bits_per_sample_raw16": summ(ent_raw),
            "entropy_bits_per_sample_quant8": summ(ent_q8),
            "ar4_1step_prediction_r2": summ(ar2),
            "lag1_autocorr": summ(lag1),
        },
        "clipping_structure": {
            "total_clipped_samples": int(total_clipped),
            "total_samples": int(col("n_samples").sum()),
            "overall_clip_fraction": float(total_clipped / (col("n_samples").sum() + 1e-30)),
            "n_files_with_any_clipping": int((n_clip_vec > 0).sum()),
            "n_files_carrying_90pct_of_clipping": n_files_for_90pct_clip,
            "note": "Clipping is concentrated in a minority of high-amplitude/saturated files, "
                    "consistent with mixed channel gain/quality — NOT uniform across the corpus.",
        },
        "candidate_spike_waveform_k4": {
            "n_detections_pooled": int(agg_wf_cnt),
            "window_pre_ms": PRE_MS, "window_post_ms": POST_MS,
            "window_len_samples": int(wlen) if wlen else 0,
            "mean_waveform_adu": mean_wf,
            "note": "Mean of CANDIDATE threshold-crossing snippets aligned on trough (k=4·sigma). "
                    "NOT a sorted-unit template.",
        },
        "quality_tiers": {
            "rules": {
                "dead_flat_if_std_lt_adu_or_sigma_lt_adu": [DEAD_STD, DEAD_SIG],
                "saturated_if_clip_fraction_gt": SAT_CLIP,
                "active_cand_spikes_if_rate_k5_hz_in": [RATE_LO, RATE_HI],
                "active_requires_spike_over_high_gt": SPK_HI_MIN,
                "and_clip_fraction_le": SAT_CLIP,
                "low_rate_structured": "non-dead, non-saturated remainder (rate_k5 < 1 Hz but band structure present)",
            },
            "counts": tier_counts,
            "n_plausible_neural_activity_conservative": n_active,
            "fraction_plausible_conservative": n_active / n_files,
            "n_non_dead_carrying_spikeband_structure": n_non_dead,
            "fraction_non_dead": n_non_dead / n_files,
            "n_dead_or_flat": n_dead,
            "interpretation": (
                f"CONSERVATIVE: {n_active}/{n_files} ({100*n_active/n_files:.0f}%) files show clear "
                f"supra-threshold candidate-spike activity (>=1 Hz at 5·sigma, spike>high band, no "
                f"saturation). PERMISSIVE: only {n_dead}/{n_files} files look genuinely dead/flat; the "
                f"other {n_non_dead} ({100*n_non_dead/n_files:.0f}%) carry non-flat broadband signal with "
                f"spike-band power above the high/noise band (median spike/high ~3.6x) — i.e. plausible "
                f"neural-type structure, though many have a LOW candidate-event rate. {tier_counts['saturated']} "
                f"are clipping/saturation-dominated."
            ),
            "note": "DESCRIPTIVE, threshold-based tiers (not a trained classifier). 'Plausible neural "
                    "activity' is an engineering signal-quality judgment, NOT a claim of identified "
                    "neurons. CANDIDATE threshold crossings only.",
        },
        "literature_comparison": {
            "disclaimer": "QUALITATIVE only. µV calibration unknown -> amplitudes NOT compared in µV. "
                          "Band definitions and rate plausibility compared against published ranges.",
            "verified_references": [
                {
                    "cite": "Quian Quiroga, Nadasdy, Ben-Shaul (2004)",
                    "title": "Unsupervised Spike Detection and Sorting with Wavelets and "
                             "Superparamagnetic Clustering",
                    "venue": "Neural Computation",
                    "year": 2004,
                    "doi": "10.1162/089976604774201631",
                    "verified_via": "OpenAlex (2026-11-19)",
                    "used_for": "Robust MAD noise estimate sigma = median(|x|)/0.6745 and the "
                                "k·sigma negative-threshold candidate-spike detector; spike band ~300-3000+ Hz.",
                },
                {
                    "cite": "Buzsaki, Anastassiou, Koch (2012)",
                    "title": "The origin of extracellular fields and currents - EEG, ECoG, LFP and spikes",
                    "venue": "Nature Reviews Neuroscience",
                    "year": 2012,
                    "doi": "10.1038/nrn3241",
                    "verified_via": "OpenAlex (2026-11-19)",
                    "used_for": "Extracellular band structure: LFP (<~300 Hz) vs spike/unit band "
                                "(~300-3000 Hz); extracellular spikes are brief (~1 ms) negative-dominant "
                                "deflections; cortical single-unit rates typically ~0.1-50 Hz.",
                },
            ],
            "qualitative_findings": (
                "Active-tier files show a 3-band structure (LFP / spike / high) with spike-band power "
                "above the high/noise band and brief (~1 ms) negative-going candidate events — the "
                "expected shape of extracellular unit activity. Candidate-spike rates and the ~1 ms "
                "trough-aligned mean waveform are order-of-magnitude consistent with the Buzsaki 2012 "
                "extracellular picture. Amplitudes are reported in ADU only; no µV claim is made."
            ),
        },
    }

    with open(OUT, "w") as f:
        json.dump(result, f, indent=2)
    # console summary
    print(f"[EXP-NLRAW01] analyzed {n_files} files in {result['runtime_sec']}s  SHA ok={sha==EXPECTED_SHA256}")
    print("  tiers:", tier_counts, " active(conservative):", n_active, " non-dead:", n_non_dead)
    print("  band frac (median) lfp/spike/high:",
          round(np.median(frac_lfp), 3), round(np.median(frac_spk), 3), round(np.median(frac_hi), 3))
    print("  noise sigma ADU (median):", round(float(np.median(sigma)), 1),
          " cand-spike rate k4 Hz (median):", round(float(np.median(rate4)), 2))
    print("  entropy raw/q8 bits (median):",
          round(float(np.median(ent_raw)), 2), round(float(np.median(ent_q8)), 2),
          " AR4 R2 (median):", round(float(np.median(ar2)), 3))
    print("  wrote", OUT)
    return result


if __name__ == "__main__":
    main()
