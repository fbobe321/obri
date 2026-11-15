#!/usr/bin/env python3
"""V-042(a) — is the 100 Hz under-prediction partly a DECONVOLUTION/OVERLAP ARTIFACT?

V-040 found single-TM systematically under-predicts strong high-frequency (100 Hz)
depression (structured residual). Before adding biology, rule out a measurement
artifact: at high frequency PSPs overlap, so the deconvolution that yields the
PRIMARY per-pulse amplitude (dec_amp) may systematically mis-estimate (likely
UNDER-estimate) late pulses -> masquerades as extra "depression".

The medium DB happens to store a SECOND, INDEPENDENT per-pulse amplitude:
fit_amp = aisynphys per-event TEMPLATE-FITTED PSP/PSC amplitude (pulse_response_fit).
Template fitting handles pulse overlap by a different mechanism than deconvolution,
so if the extra high-frequency depression is a deconvolution artifact, dec_amp
should report MORE depression than fit_amp, and the gap should GROW with frequency.
If dec and fit agree, the depression is real (artifact rejected).

Throwaway diagnostic. Does NOT modify any project file / commit anything.
"""
from __future__ import annotations
import json, os, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, "data", "raw", "aisynphys", "pulse_responses.json")
FREQS = [10, 20, 50, 100, 200]
LATE = [4, 5, 6, 7]          # induction pulses 5-8 (0-indexed) -> steady depression
NORM = 0                     # normalise to pulse 1 (0-indexed)


def matched_pulse_means(cond, field_dec="dec_amp", field_fit="fit_amp"):
    """Per-pulse means of dec and fit computed on IDENTICAL (pulse,trial) samples.

    For each pulse index, average over exactly the trials where fit_amp is present
    (and dec_amp present) — so dec and fit see the same sweeps for that pulse. This
    removes the survivorship confound (hard-to-fit late pulses being dropped)."""
    trials = cond["single_trials"]
    npulse = 12
    dec_m = [np.nan] * npulse
    fit_m = [np.nan] * npulse
    n_m = [0] * npulse
    for p in range(npulse):
        dv, fv = [], []
        for t in trials:
            da = t[field_dec][p] if p < len(t[field_dec]) else None
            fa = t[field_fit][p] if p < len(t[field_fit]) else None
            if da is not None and fa is not None:
                dv.append(da); fv.append(fa)
        if dv:
            dec_m[p] = float(np.mean(dv)); fit_m[p] = float(np.mean(fv)); n_m[p] = len(dv)
    return dec_m, fit_m, n_m


def induction_ratio(means, n_m, min_n=3):
    """mean(late pulses)/pulse-NORM, using only pulses with >=min_n matched samples."""
    if n_m[NORM] < min_n or np.isnan(means[NORM]) or abs(means[NORM]) < 1e-13:
        return None
    late = [means[p] for p in LATE if n_m[p] >= min_n and not np.isnan(means[p])]
    if len(late) < 2:
        return None
    return float(np.mean(late) / means[NORM])


def main():
    d = json.load(open(DATA))
    print(f"# connections: {d['n_connections']}   schema amplitude fields: dec_amp(primary,~96%), fit_amp(template,~56%)\n")

    for CLAMP in ["ic", "vc"]:
        print(f"================= CLAMP = {CLAMP} =================")
        print(f"{'Hz':>5} {'n_syn':>6} {'dec_ratio':>10} {'fit_ratio':>10} {'fit-dec':>9} "
              f"{'p(dec<fit)':>10}  interpretation(dec vs fit depression)")
        gap_by_freq = {}
        for F in FREQS:
            dec_ratios, fit_ratios = [], []
            for r in d["connections"]:
                cond = r["conditions"].get(CLAMP, {}).get(str(F))
                if not cond:
                    continue
                dm, fm, nm = matched_pulse_means(cond)
                dr = induction_ratio(dm, nm)
                fr = induction_ratio(fm, nm)
                if dr is None or fr is None:
                    continue
                # keep physiological ratios only (same-sign, not blown up)
                if not (0.0 < dr < 3.0 and 0.0 < fr < 3.0):
                    continue
                dec_ratios.append(dr); fit_ratios.append(fr)
            dec_ratios = np.array(dec_ratios); fit_ratios = np.array(fit_ratios)
            if len(dec_ratios) < 3:
                print(f"{F:>5} {len(dec_ratios):>6}   (too few matched synapses)")
                continue
            gap = fit_ratios - dec_ratios          # >0 => dec reports MORE depression than fit
            frac_dec_more = float(np.mean(gap > 0))
            gap_by_freq[F] = (float(np.median(dec_ratios)), float(np.median(fit_ratios)),
                              float(np.median(gap)))
            interp = ("dec MORE depressed (artifact-consistent)" if np.median(gap) > 0.02
                      else "dec LESS depressed (opposite)" if np.median(gap) < -0.02
                      else "dec==fit (NO artifact)")
            print(f"{F:>5} {len(dec_ratios):>6} {np.median(dec_ratios):>10.3f} "
                  f"{np.median(fit_ratios):>10.3f} {np.median(gap):>+9.3f} {frac_dec_more:>10.2f}  {interp}")
        # monotonic-with-frequency check (artifact must worsen with overlap)
        fs = [f for f in [50, 100, 200] if f in gap_by_freq]
        if len(fs) >= 2:
            seq = [round(gap_by_freq[f][2], 3) for f in fs]
            print(f"  overlap-scaling (median fit-dec gap) at {fs} Hz = {seq}  "
                  f"-> {'MONOTONIC up (artifact-like)' if seq == sorted(seq) and seq[-1] > seq[0] else 'NOT monotonic up'}")
        print()

    # ---- QC sensitivity: does dropping low-QC sweeps change dec depression at 100 Hz? ----
    print("================= QC sensitivity (ic, dec_amp, 100 Hz induction ratio) =================")
    for F in [50, 100, 200]:
        all_r, qc_r = [], []
        for r in d["connections"]:
            cond = r["conditions"].get("ic", {}).get(str(F))
            if not cond:
                continue
            for pool, flag in ((all_r, None), (qc_r, True)):
                dm = [np.nan] * 12; nm = [0] * 12
                for p in range(12):
                    vals = [t["dec_amp"][p] for t in cond["single_trials"]
                            if (flag is None or t.get("qc_pass")) and p < len(t["dec_amp"])
                            and t["dec_amp"][p] is not None]
                    if vals:
                        dm[p] = float(np.mean(vals)); nm[p] = len(vals)
                ir = induction_ratio(dm, nm)
                if ir is not None and 0 < ir < 3:
                    pool.append(ir)
        if all_r and qc_r:
            print(f"  {F:>3}Hz  all-trials median={np.median(all_r):.3f} (n={len(all_r)})   "
                  f"qc_pass-only median={np.median(qc_r):.3f} (n={len(qc_r)})   "
                  f"delta={np.median(qc_r)-np.median(all_r):+.3f}")


if __name__ == "__main__":
    main()
