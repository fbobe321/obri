"""EXP-HUM03b — ARTIFACT-REJECTED reanalysis of the human-organoid stim "dose-response".

Context (see docs/research/ORGANOID_ARTIFACT_REJECTION.md): EXP-HUM03 reported a "saturating
recruitment curve" from DANDI 001336 (human brain organoid, shell MEA, subject BO2, session
W1Stim-111723, 5..60 uA, 30 kHz). An independent reviewer showed the measured "evoked response"
is a VOLT-SCALE, MONOTONE post-stimulus decay (peak ~6 V on a ~6 mV baseline, decaying over
hundreds of ms) == stimulation / amplifier-recovery ARTIFACT, not neural activity. Neural field
potentials/MUA are uV-mV and oscillatory/transient; a volt-scale monotone decay is not neural.

This script separates stimulation artifact from genuine physiological signal and asks whether ANY
neural response survives artifact rejection. It deliberately does NOT reproduce the volt-scale
"evoked RMS" as a result; it measures (for each amplitude, over the ~3 pulses, per electrode):

  A. ARTIFACT magnitude & TAIL DURATION in the raw ES (volts): how long the raw signal stays
     volt/100-mV-scale away from baseline after each pulse (the artifact-recovery transient).
  B. EXCLUSION-WINDOW DEPENDENCE: high-pass (>300 Hz) RMS in a post-stim window [W, 500] ms for
     several blanking windows W in {5,20,50,100} ms, vs a matched inter-pulse NULL. If the
     "response" shrinks toward the null as W grows / the measurement window moves later, the
     excess was the slow artifact tail, not a fixed-latency neural burst.
  C. MUA / SPIKE search: threshold crossings in the high-passed signal (robust MAD threshold,
     1 ms refractory), measured ONLY on artifact-MASKED-OUT (clean) samples, as a firing RATE
     (spikes / valid-second) post-stim vs the inter-pulse null. Also reports the fraction of the
     post-stim window that is even usable (un-masked) -- i.e. whether a clean evoked window exists.
  D. THRESHOLD re-examination: is the 5 uA "2/3 pulses respond" a NEURAL threshold or just whether
     a detectable stim ARTIFACT was delivered? Compare artifact magnitude & tail at 5 uA.

Honesty: human brain ORGANOID on a shell MEA; an electrode is not a neuron. Either outcome
(a surviving uV-mV neural signal, or an honest NULL) is a valid result.
"""
from __future__ import annotations

import glob
import json
import os
import re

import numpy as np
from scipy.signal import butter, sosfiltfilt

RATE = 30000.0
MS = RATE / 1000.0
RAW_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data", "raw", "organoid_001336")
OUT_JSON = os.path.join(os.path.dirname(__file__), "results.json")

HP_FC = 300.0          # high-pass cutoff (Hz) to remove the slow volt-scale recovery, keep MUA
HP_ORDER = 4
EXCL_WINDOWS_MS = [5, 20, 50, 100]   # post-stim blanking windows to test
POST_END_MS = 500                     # end of the post-stim analysis window
BASE_LO_MS, BASE_HI_MS = 510, 10      # pre-pulse baseline window [-510, -10] ms
SPIKE_K = 5.0                         # spike threshold = SPIKE_K * baseline MAD-sigma
ARTIFACT_K = 8.0                      # artifact mask: |raw-base| > ARTIFACT_K * baseline std
REFRAC_MS = 1.0
# A genuinely CLEAN late window AFTER the volt-scale artifact has fully decayed, and a matched
# pre-stim null of the same length -- the decisive test for any surviving evoked/sustained firing.
LATE_LO_MS, LATE_HI_MS = 700, 1200
NULL_LO_MS, NULL_HI_MS = 700, 200     # matched pre-stim window [-700, -200] ms


def detect_pulses(stim_col, frac=0.5, min_gap=50):
    thr = frac * np.abs(stim_col).max()
    over = np.where(np.abs(stim_col) > thr)[0]
    if len(over) == 0:
        return np.array([], dtype=int), thr
    gaps = np.where(np.diff(over) > min_gap)[0]
    onsets = np.concatenate([[over[0]], over[gaps + 1]])
    return onsets.astype(int), thr


def highpass(es):
    sos = butter(HP_ORDER, HP_FC, btype="high", fs=RATE, output="sos")
    return sosfiltfilt(sos, es, axis=0)


def mad_sigma(x):
    """Robust sigma estimate = 1.4826 * MAD (per column if 2-D along axis 0)."""
    med = np.median(x, axis=0)
    return 1.4826 * np.median(np.abs(x - med), axis=0)


def artifact_tail_ms(raw_seg, base_mu, base_std, thr_k=ARTIFACT_K):
    """Latency (ms) from pulse at which |raw-base| (10 ms rolling-max) last exceeds thr_k*base_std.
    Measures how long the raw artifact-recovery transient persists. raw_seg starts AT the pulse."""
    dev = np.abs(raw_seg - base_mu)
    win = int(2 * MS)  # 2 ms rolling max to be robust to zero-crossings of the decay
    if win < 1:
        win = 1
    # rolling max via cumulative trick (simple, vectorized enough for our sizes)
    k = np.ones(win)
    # use max-pool by stride reshape-free approach: convolution of boolean exceedance
    exc = dev > (thr_k * base_std)
    # smear exceedance by win so brief dips don't end the tail
    smeared = np.convolve(exc.astype(float), k, mode="same") > 0
    idx = np.where(smeared)[0]
    if len(idx) == 0:
        return 0.0
    return float((idx[-1] + 1) / MS)


def count_spikes(hp_col, valid_mask, thr):
    """Count negative threshold crossings (|hp|>thr) among valid samples, with refractory.
    Returns (n_spikes, n_valid_samples)."""
    refr = int(REFRAC_MS * MS)
    cross = (np.abs(hp_col) > thr) & valid_mask
    idx = np.where(cross)[0]
    n = 0
    last = -10 ** 9
    for i in idx:
        if i - last >= refr:
            n += 1
            last = i
    return n, int(valid_mask.sum())


def main():
    files = sorted(glob.glob(os.path.join(RAW_DIR, "*.nwb")),
                   key=lambda p: int(re.search(r"-(\d+)uA", p).group(1)))
    assert files, f"no NWB in {RAW_DIR}"
    import h5py

    results = {
        "experiment": "EXP-HUM03b",
        "title": "Artifact-rejected reanalysis of the EXP-HUM03 organoid stim dose-response",
        "dandiset": "001336", "version": "0.250911.2228", "subject": "BO2",
        "session": "W1Stim-111723", "sampling_rate_hz": RATE, "n_channels": 3,
        "highpass_hz": HP_FC, "exclusion_windows_ms": EXCL_WINDOWS_MS,
        "post_end_ms": POST_END_MS, "spike_threshold_k_mad": SPIKE_K,
        "artifact_mask_k_std": ARTIFACT_K,
        "data_label": "biological_recording (artifact-dominated)",
        "amplitudes": [],
    }

    base_lo, base_hi = int(BASE_LO_MS * MS), int(BASE_HI_MS * MS)
    post_end = int(POST_END_MS * MS)

    # Accumulate the inter-pulse NULL across all files (HP RMS & spike rate on quiet segments).
    null_hp_rms = {W: [] for W in EXCL_WINDOWS_MS}
    null_spk_rate = []

    for f in files:
        amp = int(re.search(r"-(\d+)uA", f).group(1))
        h = h5py.File(f, "r")
        es = h["acquisition/ES/data"][:]            # (N,3) volts
        stim = h["acquisition/ES_STIM/data"][:, 0]
        N = es.shape[0]
        onsets, _ = detect_pulses(stim)
        late_hi = int(LATE_HI_MS * MS)
        onsets = onsets[(onsets - base_lo >= 0) & (onsets + max(post_end, late_hi) < N)]
        hp = highpass(es)                           # >300 Hz, whole recording

        per_pulse = []   # list of dicts
        for t0 in onsets:
            t0 = int(t0)
            base_raw = es[t0 - base_lo:t0 - base_hi, :]
            base_mu = base_raw.mean(axis=0)
            base_std = base_raw.std(axis=0)
            hp_base = hp[t0 - base_lo:t0 - base_hi, :]
            base_mad = mad_sigma(hp_base)           # robust noise floor of HP signal
            base_hp_rms = hp_base.std(axis=0)

            raw_post = es[t0:t0 + post_end, :]
            hp_post = hp[t0:t0 + post_end, :]

            # A. raw artifact magnitude (volts) & tail duration (ms), per channel
            art_peak = np.abs(raw_post - base_mu).max(axis=0)
            art_rms_5_505 = np.sqrt(((es[t0 + int(5 * MS):t0 + int(505 * MS), :]
                                      - base_mu) ** 2).mean(axis=0))  # reproduces HUM03 metric
            tail = np.array([artifact_tail_ms(raw_post[:, c], base_mu[c], base_std[c])
                             for c in range(3)])

            # B. exclusion-window dependence: HP RMS over [W, POST_END] ms per channel
            hp_rms_by_w = {}
            for W in EXCL_WINDOWS_MS:
                seg = hp[t0 + int(W * MS):t0 + post_end, :]
                hp_rms_by_w[W] = np.sqrt((seg ** 2).mean(axis=0))

            # C. MUA spikes on ARTIFACT-MASKED (clean) samples in [0, POST_END] ms
            #    mask-out any sample whose raw deviates > ARTIFACT_K*base_std from baseline
            dev = np.abs(raw_post - base_mu)
            spk_n = np.zeros(3); spk_valid = np.zeros(3)
            for c in range(3):
                valid = dev[:, c] <= (ARTIFACT_K * base_std[c])
                thr = SPIKE_K * base_mad[c]
                n, nv = count_spikes(hp_post[:, c], valid, thr)
                spk_n[c] = n; spk_valid[c] = nv
            valid_frac = spk_valid / post_end

            # E. DECISIVE clean-late-window test: spikes in [LATE_LO,LATE_HI] ms (artifact gone)
            #    vs a matched pre-stim null window, same per-pulse MAD threshold, per channel.
            late_lo_s = int(LATE_LO_MS * MS)
            late_dur_s = int((LATE_HI_MS - LATE_LO_MS) * MS)
            null_lo_s = int(NULL_LO_MS * MS)
            late_n = np.zeros(3); nullw_n = np.zeros(3)
            late_raw_std = (es[t0 + late_lo_s:t0 + late_hi, :]).std(axis=0)
            for c in range(3):
                thr = SPIKE_K * base_mad[c]
                ls, _ = count_spikes(hp[t0 + late_lo_s:t0 + late_hi, c],
                                     np.ones(late_dur_s, bool), thr)
                ns, _ = count_spikes(hp[t0 - null_lo_s:t0 - int(NULL_HI_MS * MS), c],
                                     np.ones(int((NULL_LO_MS - NULL_HI_MS) * MS), bool), thr)
                late_n[c] = ls; nullw_n[c] = ns
            late_rate = late_n / (late_dur_s / RATE)       # spikes/s per channel
            nullw_rate = nullw_n / (int((NULL_LO_MS - NULL_HI_MS) * MS) / RATE)

            per_pulse.append({
                "late_rate_hz": late_rate, "nullw_rate_hz": nullw_rate,
                "late_raw_std_mv": late_raw_std * 1e3,
                "t0": t0,
                "art_peak_v": art_peak, "art_rms_5_505_v": art_rms_5_505,
                "tail_ms": tail, "base_hp_rms_mv": base_hp_rms * 1e3,
                "base_mad_mv": base_mad * 1e3,
                "hp_rms_by_w_mv": {W: hp_rms_by_w[W] * 1e3 for W in EXCL_WINDOWS_MS},
                "spk_n": spk_n, "spk_valid": spk_valid, "valid_frac": valid_frac,
            })

        # ---- NULL from inter-pulse quiet segments (between/after pulses, >2 s from any pulse) ----
        if len(onsets) >= 1:
            guard = int(1.5 * RATE)  # stay 1.5 s clear of any pulse
            segs = []
            edges = list(onsets) + [N]
            prev = base_lo
            for e in edges:
                a, b = prev + guard, int(e) - guard
                if b - a > post_end:
                    segs.append((a, b))
                prev = int(e)
            # sham triggers inside quiet segments, spaced by ~700 ms
            for (a, b) in segs:
                for st in range(a, b - post_end, int(700 * MS)):
                    sb = es[st - base_lo:st - base_hi, :] if st - base_lo >= 0 else es[max(0, st-base_lo):st, :]
                    if sb.shape[0] < 10:
                        continue
                    smu = sb.mean(0); sstd = sb.std(0)
                    hb = hp[st - base_lo:st - base_hi, :] if st - base_lo >= 0 else hp[max(0, st-base_lo):st, :]
                    smad = mad_sigma(hb)
                    for W in EXCL_WINDOWS_MS:
                        seg = hp[st + int(W * MS):st + post_end, :]
                        null_hp_rms[W].append(float(np.sqrt((seg ** 2).mean()) * 1e3))
                    # spike rate on this clean window (all samples valid by construction)
                    hp_post = hp[st:st + post_end, :]
                    nn = 0
                    for c in range(3):
                        n, _ = count_spikes(hp_post[:, c], np.ones(post_end, bool), SPIKE_K * smad[c])
                        nn += n
                    null_spk_rate.append(nn / 3.0 / (POST_END_MS / 1000.0))  # spikes/s/channel

        # ---- aggregate per amplitude (mean over 3 ch within pulse, then mean/std over pulses) ----
        def agg(key, scale=1.0):
            vals = np.array([pp[key].mean() * scale for pp in per_pulse])
            n = len(vals)
            return {"per_pulse": vals.tolist(), "mean": float(vals.mean()),
                    "std": float(vals.std(ddof=1)) if n > 1 else 0.0, "n": n}

        hp_w_agg = {}
        for W in EXCL_WINDOWS_MS:
            vals = np.array([pp["hp_rms_by_w_mv"][W].mean() for pp in per_pulse])
            n = len(vals)
            hp_w_agg[W] = {"per_pulse": vals.tolist(), "mean": float(vals.mean()),
                           "std": float(vals.std(ddof=1)) if n > 1 else 0.0}
        # spike rate per channel (post-stim), valid-fraction
        spk_rate_pp = np.array([pp["spk_n"].sum() / max(1e-9, pp["spk_valid"].sum())
                                * RATE for pp in per_pulse])  # spikes/s over valid samples
        vfrac_pp = np.array([pp["valid_frac"].mean() for pp in per_pulse])

        results["amplitudes"].append({
            "amplitude_uA": amp, "file": os.path.basename(f), "n_pulses": len(onsets),
            "art_peak_v": agg("art_peak_v"),
            "art_rms_5_505_v": agg("art_rms_5_505_v"),
            "artifact_tail_ms": agg("tail_ms"),
            "base_hp_rms_mv": agg("base_hp_rms_mv"),
            "base_mad_mv": agg("base_mad_mv"),
            "hp_rms_post_mv_by_excl_ms": hp_w_agg,
            "spike_rate_post_hz_per_ch": {"per_pulse": spk_rate_pp.tolist(),
                                          "mean": float(spk_rate_pp.mean()),
                                          "std": float(spk_rate_pp.std(ddof=1)) if len(spk_rate_pp) > 1 else 0.0},
            "post_valid_fraction": {"per_pulse": vfrac_pp.tolist(),
                                    "mean": float(vfrac_pp.mean())},
            "clean_late_rate_hz_per_ch": agg("late_rate_hz"),
            "matched_prestim_null_rate_hz_per_ch": agg("nullw_rate_hz"),
            "clean_late_raw_std_mv": agg("late_raw_std_mv"),
        })
        h.close()
        a = results["amplitudes"][-1]
        print(f"{amp:>2}uA n={a['n_pulses']}  artPeak={a['art_peak_v']['mean']:.2f}V "
              f"tail={a['artifact_tail_ms']['mean']:.0f}ms  "
              f"HPrms[W=5]={hp_w_agg[5]['mean']:.2f} [W=100]={hp_w_agg[100]['mean']:.2f}mV "
              f"(base {a['base_hp_rms_mv']['mean']:.2f}mV)  "
              f"spkRate={a['spike_rate_post_hz_per_ch']['mean']:.1f}Hz "
              f"validFrac={a['post_valid_fraction']['mean']*100:.0f}%  | "
              f"CLEAN-LATE rate={a['clean_late_rate_hz_per_ch']['mean']:.2f} vs "
              f"null={a['matched_prestim_null_rate_hz_per_ch']['mean']:.2f}Hz "
              f"(lateRawStd={a['clean_late_raw_std_mv']['mean']:.0f}mV)", flush=True)

    # ---- null summary ----
    results["null"] = {
        "n_sham": len(null_spk_rate),
        "hp_rms_mv_by_excl_ms": {W: {"mean": float(np.mean(null_hp_rms[W])),
                                     "std": float(np.std(null_hp_rms[W], ddof=1)),
                                     "p95": float(np.percentile(null_hp_rms[W], 95))}
                                 for W in EXCL_WINDOWS_MS},
        "spike_rate_hz_per_ch": {"mean": float(np.mean(null_spk_rate)),
                                 "std": float(np.std(null_spk_rate, ddof=1)),
                                 "p95": float(np.percentile(null_spk_rate, 95))},
        "note": "inter-pulse quiet segments (>1.5 s from any pulse), identical windows/detector.",
    }

    # ---- verdict logic ----
    amps = [a["amplitude_uA"] for a in results["amplitudes"]]
    verdict = {}
    # Does HP RMS post-stim exceed null at long exclusion (W=100)?
    nullW = results["null"]["hp_rms_mv_by_excl_ms"]
    for a in results["amplitudes"]:
        row = {}
        for W in EXCL_WINDOWS_MS:
            row[W] = {"post_mv": a["hp_rms_post_mv_by_excl_ms"][W]["mean"],
                      "null_mv": nullW[W]["mean"],
                      "over_null": a["hp_rms_post_mv_by_excl_ms"][W]["mean"] / nullW[W]["mean"]}
        verdict[a["amplitude_uA"]] = {
            "hp_rms_over_null_by_W": {W: round(row[W]["over_null"], 2) for W in EXCL_WINDOWS_MS},
            "spike_rate_post": a["spike_rate_post_hz_per_ch"]["mean"],
            "spike_rate_null": results["null"]["spike_rate_hz_per_ch"]["mean"],
            "artifact_tail_ms": a["artifact_tail_ms"]["mean"],
            "clean_late_rate_hz": a["clean_late_rate_hz_per_ch"]["mean"],
            "matched_prestim_null_rate_hz": a["matched_prestim_null_rate_hz_per_ch"]["mean"],
            "clean_late_raw_std_mv": a["clean_late_raw_std_mv"]["mean"],
        }
    results["verdict_table"] = verdict
    with open(OUT_JSON, "w") as fh:
        json.dump(results, fh, indent=2, default=float)
    print(f"\nwrote {OUT_JSON}")
    print("null HP RMS mV by W:", {W: round(nullW[W]['mean'], 2) for W in EXCL_WINDOWS_MS})
    print(f"null spike rate {results['null']['spike_rate_hz_per_ch']['mean']:.2f} "
          f"(p95 {results['null']['spike_rate_hz_per_ch']['p95']:.2f}) Hz/ch")


if __name__ == "__main__":
    main()
