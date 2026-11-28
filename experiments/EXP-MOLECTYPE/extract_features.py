#!/usr/bin/env python
"""EXP-MOLECTYPE: light, single-threaded intrinsic ephys feature extraction.

Scala et al. 2021 mouse M1 Patch-seq (DANDI:000008), "Current clamp square" step
protocol. 25 kHz, 1 s sweeps. Voltage stored in mV (labeled 'volts'), current in
pA (labeled 'amperes') -- standard for this dataset.

No NEURON, no ipfx/allensdk. Pure numpy, single sweep at a time. Produces:
  - cell-level feature matrix (cells x features)  -> features_cell.csv / .json
  - per-suprathreshold-sweep AP-shape features     -> features_sweep.csv
    (used for the 3-level variance decomposition: type / cell / sweep)

Run with the h5py venv:  .venv/bin/python extract_features.py
"""
import glob, json, os, re
import numpy as np
import h5py

DATA = "${OBRI_DATA_DIR}/dandi/000008"
OUT = os.path.dirname(os.path.abspath(__file__))
RATE = 25000.0  # Hz (verified from starting_time attrs)

def suffix(name):
    m = re.search(r"(\d+)$", name)
    return int(m.group(1)) if m else -1

def detect_step(stim, rate):
    """Return (amp_pA, i0, i1) for the square step vs holding baseline."""
    nb = int(0.1 * rate)
    base = np.median(stim[:nb])
    dev = stim - base
    # step region = where |dev| is appreciable
    thr = max(5.0, 0.2 * np.max(np.abs(dev)))
    on = np.abs(dev) > thr
    if not on.any():
        return 0.0, None, None
    idx = np.where(on)[0]
    i0, i1 = idx[0], idx[-1]
    amp = np.median(stim[i0:i1]) - base
    return float(amp), int(i0), int(i1)

def find_spikes(v, rate, i0, i1):
    """Detect spikes in [i0,i1]. Returns list of dicts with per-spike features.
    Threshold = first time dV/dt crosses 20 mV/ms before the peak."""
    dt_ms = 1000.0 / rate
    seg = v[i0:i1]
    dvdt = np.gradient(seg) / dt_ms  # mV/ms
    # candidate peaks: local maxima above -20 mV
    peaks = []
    above = seg > -20.0
    j = 1
    while j < len(seg) - 1:
        if above[j] and seg[j] >= seg[j-1] and seg[j] > seg[j+1]:
            # local max; refine to true max within a small window
            w0 = max(0, j-30); w1 = min(len(seg), j+30)
            pk = w0 + int(np.argmax(seg[w0:w1]))
            peaks.append(pk)
            j = w1
        else:
            j += 1
    peaks = sorted(set(peaks))
    spikes = []
    for n, pk in enumerate(peaks):
        # threshold = first index in upstroke window where dV/dt rises through 20 mV/ms
        win0 = max(0, pk - 100)
        up_dv = dvdt[win0:pk+1]
        cross = np.where(up_dv > 20.0)[0]
        thr_idx = (win0 + int(cross[0])) if len(cross) else win0
        thr_idx = min(thr_idx, pk)
        v_thr = seg[thr_idx]
        v_pk = seg[pk]
        amp = v_pk - v_thr
        # validity gate: real AP overshoots and has a real amplitude
        if amp < 20.0 or v_pk < -15.0:
            continue
        # half-width at (v_thr + amp/2)
        half = v_thr + amp/2.0
        # rising crossing
        lo = thr_idx
        while lo < pk and seg[lo] < half:
            lo += 1
        # falling crossing
        hi = pk
        end = peaks[n+1] if n+1 < len(peaks) else len(seg)
        while hi < end and seg[hi] > half:
            hi += 1
        halfwidth_ms = (hi - lo) * dt_ms
        # AHP: min after peak before next spike (or 10 ms window)
        ahp_end = min(end, pk + int(0.01*rate))
        if ahp_end > pk+1:
            v_ahp = float(np.min(seg[pk:ahp_end]))
        else:
            v_ahp = v_thr
        ahp_depth = v_thr - v_ahp  # positive = hyperpolarized below threshold
        up = float(np.max(dvdt[thr_idx:pk+1])) if pk > thr_idx else np.nan
        down = float(np.min(dvdt[pk:ahp_end])) if ahp_end > pk else np.nan
        spikes.append(dict(
            t_ms=(i0+pk)/rate*1000.0, idx=i0+pk,
            threshold=float(v_thr), peak=float(v_pk), amplitude=float(amp),
            halfwidth_ms=float(halfwidth_ms), ahp_depth=float(ahp_depth),
            upstroke=up, downstroke=down,
        ))
    return spikes

def process_cell(f):
    h = h5py.File(f, "r")
    acq = h["acquisition"]; stim = h["stimulus/presentation"]
    amap = {suffix(k): k for k in acq.keys()}
    smap = {suffix(k): k for k in stim.keys()}
    sweeps = []
    for n in sorted(amap):
        if n not in smap:
            continue
        v = acq[amap[n]]["data"][()].astype(np.float64)
        s = stim[smap[n]]["data"][()].astype(np.float64)
        rate = float(acq[amap[n]]["starting_time"].attrs.get("rate", RATE))
        amp, i0, i1 = detect_step(s, rate)
        if i0 is None:
            continue
        nb = int(0.1 * rate)
        base_v = float(np.median(v[:nb]))
        step_dur = (i1 - i0) / rate
        rec = dict(sweep=n, amp=amp, base_v=base_v, i0=i0, i1=i1, step_dur=step_dur)
        if amp > 5:  # depolarizing
            sp = find_spikes(v, rate, i0, i1)
            rec["n_spikes"] = len(sp)
            rec["rate_hz"] = len(sp) / step_dur if step_dur > 0 else 0.0
            rec["spikes"] = sp
            if sp:
                rec["latency_ms"] = sp[0]["t_ms"] - i0/rate*1000.0
        elif amp < -5:  # hyperpolarizing
            steady = float(np.median(v[i1-int(0.1*rate):i1]))  # last 100ms of step
            vmin = float(np.min(v[i0:i1]))
            rec["ss_defl"] = steady - base_v           # mV (negative)
            rec["vmin"] = vmin
            denom = (vmin - base_v)
            rec["sag_ratio"] = float((vmin - steady) / denom) if denom != 0 else np.nan
        sweeps.append(rec)
    h.close()
    return sweeps

def cell_features(sweeps):
    F = {}
    # resting Vm
    F["resting_vm"] = float(np.median([s["base_v"] for s in sweeps]))
    # input resistance from hyperpolarizing steps (linear fit dV vs dI, |amp|<=150pA)
    hs = [s for s in sweeps if s["amp"] < -5 and "ss_defl" in s]
    lin = [s for s in hs if abs(s["amp"]) <= 150]
    if len(lin) >= 2:
        I = np.array([s["amp"] for s in lin]) * 1e-12  # A
        V = np.array([s["ss_defl"] for s in lin]) * 1e-3  # V
        slope = np.polyfit(I, V, 1)[0]  # Ohms
        F["input_resistance_Mohm"] = float(slope / 1e6)
    else:
        F["input_resistance_Mohm"] = np.nan
    # sag at most hyperpolarizing step
    if hs:
        most = min(hs, key=lambda s: s["amp"])
        F["sag_ratio"] = float(most.get("sag_ratio", np.nan))
    else:
        F["sag_ratio"] = np.nan
    # rheobase + f-I
    ds = sorted([s for s in sweeps if s["amp"] > 5], key=lambda s: s["amp"])
    spk = [s for s in ds if s.get("n_spikes", 0) >= 1]
    if spk:
        rheo_sweep = spk[0]
        F["rheobase_pA"] = float(rheo_sweep["amp"])
        F["latency_ms"] = float(rheo_sweep.get("latency_ms", np.nan))
        # f-I slope over monotonic rising portion (up to peak firing)
        amps = np.array([s["amp"] for s in ds])
        rates = np.array([s.get("rate_hz", 0.0) for s in ds])
        pk_i = int(np.argmax(rates))
        F["max_firing_rate_hz"] = float(rates[pk_i])
        rising = (amps >= F["rheobase_pA"]) & (amps <= amps[pk_i])
        if rising.sum() >= 2:
            F["fi_slope_hz_per_pA"] = float(np.polyfit(amps[rising], rates[rising], 1)[0])
        else:
            F["fi_slope_hz_per_pA"] = np.nan
        # AP shape from FIRST spike of rheobase sweep
        s0 = rheo_sweep["spikes"][0]
        F["ap_threshold"] = s0["threshold"]
        F["ap_peak"] = s0["peak"]
        F["ap_amplitude"] = s0["amplitude"]
        F["ap_halfwidth_ms"] = s0["halfwidth_ms"]
        F["ahp_depth"] = s0["ahp_depth"]
        ud = (s0["upstroke"]/abs(s0["downstroke"])) if s0["downstroke"] not in (0,None) and not np.isnan(s0["downstroke"]) else np.nan
        F["upstroke_downstroke_ratio"] = float(ud)
        # adaptation index: reference sweep = first with >=5 spikes
        ref = next((s for s in ds if s.get("n_spikes",0) >= 5), None)
        if ref:
            t = np.array([sp["t_ms"] for sp in ref["spikes"]])
            isi = np.diff(t)
            if len(isi) >= 2:
                adapt = np.mean((isi[1:]-isi[:-1])/(isi[1:]+isi[:-1]))
                F["adaptation_index"] = float(adapt)
            else:
                F["adaptation_index"] = np.nan
        else:
            F["adaptation_index"] = np.nan
    else:
        for k in ["rheobase_pA","latency_ms","max_firing_rate_hz","fi_slope_hz_per_pA",
                  "ap_threshold","ap_peak","ap_amplitude","ap_halfwidth_ms","ahp_depth",
                  "upstroke_downstroke_ratio","adaptation_index"]:
            F[k] = np.nan
    return F

def main():
    files = sorted(glob.glob(f"{DATA}/sub-mouse-*/*.nwb"))
    labels = {r["subject"]: r for r in json.load(open("/tmp/molectype_labels.json"))}
    cellrows = []
    sweeprows = []
    for f in files:
        h = h5py.File(f, "r"); subj = h["general/subject/subject_id"][()].decode(); h.close()
        sweeps = process_cell(f)
        F = cell_features(sweeps)
        lab = labels.get(subj, {})
        row = dict(subject=subj, RNA_family=lab.get("RNA_family"), RNA_type=lab.get("RNA_type"),
                   RNA_conf=lab.get("RNA_conf"), inferred_layer=lab.get("inferred_layer"),
                   cre=lab.get("cre"), genotype=lab.get("genotype"), n_sweeps=len(sweeps))
        row.update(F)
        cellrows.append(row)
        # per-sweep AP-shape rows (first spike of each suprathreshold sweep)
        for s in sweeps:
            if s.get("n_spikes", 0) >= 1 and s.get("spikes"):
                sp = s["spikes"][0]
                sweeprows.append(dict(subject=subj, RNA_family=lab.get("RNA_family"),
                    amp=s["amp"], threshold=sp["threshold"], amplitude=sp["amplitude"],
                    halfwidth_ms=sp["halfwidth_ms"], ahp_depth=sp["ahp_depth"]))
        print(f"{subj}: {len(sweeps)} sweeps, rheo={F.get('rheobase_pA')}, "
              f"halfwidth={F.get('ap_halfwidth_ms')}, family={lab.get('RNA_family')}")
    json.dump(cellrows, open(f"{OUT}/features_cell.json", "w"), indent=1, default=float)
    # CSVs
    import csv
    ckeys = list(cellrows[0].keys())
    with open(f"{OUT}/features_cell.csv","w",newline="") as fo:
        w=csv.DictWriter(fo, fieldnames=ckeys); w.writeheader()
        for r in cellrows: w.writerow(r)
    skeys = list(sweeprows[0].keys())
    with open(f"{OUT}/features_sweep.csv","w",newline="") as fo:
        w=csv.DictWriter(fo, fieldnames=skeys); w.writeheader()
        for r in sweeprows: w.writerow(r)
    print(f"\nWrote {len(cellrows)} cells, {len(sweeprows)} suprathreshold sweeps")

if __name__ == "__main__":
    main()
