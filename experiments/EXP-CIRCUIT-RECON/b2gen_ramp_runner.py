"""
RECON-B2-GENERALIZE — deferred ramp NEURON runner (all-active + step-rheobase diagnostic).

FROZEN-DESIGN execution ONLY (B2GEN_DESIGN.md §6, b2gen_manifest.json scoring_specs):
  * Reuses run_allactive.build_model VERBATIM (NEURON 9.0.2, dt=0.025 ms, truncated
    axon, 1 s zero-current preroll). The ONLY new sim code is the ramp/step clip window
    + tstop; the model build is byte-for-byte the CONFIRMED all-active model (ZERO refit).
  * Imports b2gen_feasibility.ramp_window (identical ramp-on window extraction as the data
    I*_obs). First-spike current I*_model is read from the SAME full-rate i_pA grid with the
    SAME index formula used for I*_obs in b2gen_feasibility.analyze_protocol (k=round(t/dt)).
  * Spike detection identical to data/CONFIRM: -20 mV upward crossing, 2 ms refractory
    (run_allactive.detect_spikes_ms).
  * model_non_spiking_rule (frozen): if no model spike in the ramp-on window, I*_model =
    ramp max current at window end (cap), flag model_non_spiking=true, no silent drop.
  * per_model_step_vs_ramp_diagnostic (frozen): also simulate the model's long-square STEP
    rheobase (min 1-s step amplitude eliciting a spike, bisection) beside its ramp rheobase.

ONE model build per process (fresh NEURON). The ramp model is DETERMINISTIC and the ramp
repeats are identical-slope commanded stimuli, so one representative ramp sim per model
yields I*_model (I*_obs is the mean over the DATA repeats, already in the manifest). The
launcher parallelises <=4-way across cells/donors.

usage:
  b2gen_ramp_runner.py own  <cid>                       # own all-active ramp + step diag
  b2gen_ramp_runner.py donor <donor_cid> <t1,t2,...>    # donor all-active driven on targets' ramps
"""
import sys, os, json, time
sys.path.insert(0, "experiments/EXP-NEURON-RECON")
sys.path.insert(0, "experiments/EXP-NEURON-RECON/allactive")
sys.path.insert(0, "experiments/EXP-CIRCUIT-RECON")
import numpy as np
from loader import Cell
from run_allactive import build_model, detect_spikes_ms, SIM_DT_MS, SPK_THR, REFR_MS
from b2gen_feasibility import ramp_window, STEP_THR_PA

PREROLL_S = 1.0
STEP_DUR_S = 1.0          # long-square step duration for the step-rheobase diagnostic
STEP_BISECT_TOL_PA = 2.0  # rheobase bisection tolerance
STEP_HI_PA = 820.0        # bisection upper bound (> ramp max 800 pA)
CKPT = "experiments/EXP-CIRCUIT-RECON/ckpt_ramp"
os.makedirs(CKPT, exist_ok=True)


# --------------------------------------------------------------- shared helpers
def _first_spike_current(spk_ms_clip, t_on, dt_s, i_pA_full, preroll_s):
    """Map first model spike (clip-relative ms, 0 = t_on-preroll) to the ramp-on window
    and read the injected current on the SAME full-rate i_pA grid / index formula as the
    DATA I*_obs (b2gen_feasibility: k=round(t_ramp/dt_s); i_pA[min(k,N-1)]). Returns
    (I*_model_pA or None, t_first_ramp_s or None)."""
    N = i_pA_full.size
    for t_ms in spk_ms_clip:
        t_clip_s = t_ms / 1e3
        t_ramp_s = (t_on - preroll_s) + t_clip_s        # absolute ramp time
        if t_ramp_s < t_on - 1e-9:                      # spike inside preroll -> ignore
            continue
        k = int(round(t_ramp_s / dt_s))
        k = min(max(k, 0), N - 1)
        return float(i_pA_full[k]), float(t_ramp_s)
    return None, None


def _play_and_detect(utils, v_init, drive_pA, stim_dt_ms):
    """Play an arbitrary current drive (pA -> nA) into the soma, return model spike
    times (ms, clip-relative) via the identical -20 mV/2 ms detector. Tears the drive
    down afterwards so it cannot leak into a subsequent sim in the same process."""
    h = utils.h
    drive_nA = np.asarray(drive_pA, dtype=np.float64) * 1e-3   # pA -> nA
    stim = h.IClamp(h.soma[0](0.5))
    stim.amp = 0.0; stim.delay = 0.0; stim.dur = 1e12
    vec = h.Vector(drive_nA)
    vec.play(stim._ref_amp, stim_dt_ms)
    rec_v = h.Vector(); rec_v.record(h.soma[0](0.5)._ref_v)
    h.dt = SIM_DT_MS
    h.tstop = (len(drive_nA) - 1) * stim_dt_ms
    t_run = time.time()
    h.finitialize(v_init)
    h.run()
    run_s = time.time() - t_run
    v = np.asarray(rec_v)
    spk = detect_spikes_ms(v, SIM_DT_MS, thr=SPK_THR, refr_ms=REFR_MS)
    vec.play_remove(); stim.amp = 0.0; stim.dur = 0.0
    del stim, vec, rec_v
    return spk, run_s, float(v.max())


def ramp_drive(cid, sw):
    """Build the ramp-on drive for a sweep: 1 s zero preroll + the ramp-on window stimulus,
    at the FULL stimulus rate. Returns dict with drive, dt, window, full i_pA for extraction."""
    c = Cell(cid)
    s = c.load_sweep(int(sw), decimate=1)
    i_pA = s["i_pA"]; dt_s = s["dt_s"]
    win = ramp_window(i_pA, dt_s)
    if win is None:
        return None
    t_on, t_off = win
    k_on = int(round(t_on / dt_s)); k_off = int(round(t_off / dt_s))
    stim_dt_ms = dt_s * 1e3
    n_pre = int(round(PREROLL_S / dt_s))
    body = i_pA[k_on:k_off + 1]
    drive = np.concatenate([np.zeros(n_pre, dtype=np.float64), body])
    return {"drive_pA": drive, "stim_dt_ms": stim_dt_ms, "t_on": t_on, "t_off": t_off,
            "dt_s": dt_s, "i_pA_full": i_pA, "ramp_max_pa": float(i_pA[k_on:k_off + 1].max()),
            "n_pre": n_pre}


def sim_ramp(utils, v_init, cid, sw):
    """All-active ramp sim -> I*_model (ramp rheobase). Applies the frozen non-spiking cap."""
    rd = ramp_drive(cid, sw)
    spk, run_s, vmax = _play_and_detect(utils, v_init, rd["drive_pA"], rd["stim_dt_ms"])
    istar, t_first = _first_spike_current(spk, rd["t_on"], rd["dt_s"], rd["i_pA_full"], PREROLL_S)
    non_spiking = istar is None
    if non_spiking:
        istar = rd["ramp_max_pa"]          # frozen cap
    return {"sweep": int(sw), "I_star_model_pa": round(float(istar), 2),
            "t_first_ramp_s": (round(t_first, 4) if t_first is not None else None),
            "model_non_spiking": bool(non_spiking), "n_model_spk": int(spk.size),
            "ramp_max_pa": round(rd["ramp_max_pa"], 1), "vmax_mV": round(vmax, 1),
            "run_s": round(run_s, 1)}


def step_rheobase(utils, v_init, dt_s):
    """Simulated long-square STEP rheobase (frozen diagnostic): min 1-s step amplitude
    eliciting >=1 spike, by bisection. Drive = 1 s zero preroll + 1 s step @ amp.
    Returns (rheobase_pa, n_sims)."""
    stim_dt_ms = dt_s * 1e3
    n_pre = int(round(PREROLL_S / dt_s)); n_step = int(round(STEP_DUR_S / dt_s))

    def spikes_at(amp):
        drive = np.concatenate([np.zeros(n_pre), np.full(n_step, float(amp))])
        spk, _, _ = _play_and_detect(utils, v_init, drive, stim_dt_ms)
        # count only spikes within the step window (clip time >= preroll)
        t_step_ms = PREROLL_S * 1e3
        return int(np.sum(spk >= t_step_ms))

    lo, hi = 0.0, STEP_HI_PA
    nsim = 0
    if spikes_at(hi) == 0:
        return None, 1
    nsim = 1
    while hi - lo > STEP_BISECT_TOL_PA:
        mid = 0.5 * (lo + hi)
        if spikes_at(mid) > 0:
            hi = mid
        else:
            lo = mid
        nsim += 1
    return round(float(hi), 2), nsim


def run_own(cid):
    ck = f"{CKPT}/own_{cid}.json"
    if os.path.exists(ck):
        print(f"SKIP own {cid} (ckpt exists)"); return
    t0 = time.time()
    utils, v_init, nseg = build_model(cid)
    c = Cell(cid)
    ramp_sws = [r["sweep"] for r in c.sweeps_of("Ramp")]
    dt_s = c.load_sweep(ramp_sws[0], decimate=1)["dt_s"]
    # ONE representative ramp sim: the model is a deterministic ODE and the ramp repeats
    # are identical-slope commanded stimuli, so I*_model is identical across repeats
    # (I*_obs is the mean over the DATA repeats, already frozen in the manifest).
    ramp = sim_ramp(utils, v_init, cid, ramp_sws[0])
    step_rheo, nstep = step_rheobase(utils, v_init, dt_s)
    out = {"cid": cid, "model": "all_active", "nseg": nseg, "v_init": v_init,
           "ramp_representative": ramp, "representative_sweep": int(ramp_sws[0]),
           "I_star_model_pa": ramp["I_star_model_pa"],
           "step_rheobase_model_pa": step_rheo, "n_step_sims": nstep,
           "wall_s": round(time.time() - t0, 1)}
    json.dump(out, open(ck, "w"), indent=2, default=float)
    print(f"DONE own {cid}: I*_ramp={ramp['I_star_model_pa']}pA "
          f"step_rheo={step_rheo}pA nseg={nseg} "
          f"nspk={ramp['n_model_spk']} nonspk={ramp['model_non_spiking']} "
          f"({out['wall_s']}s)", flush=True)


def run_donor(donor_cid, targets):
    ck = f"{CKPT}/donor_{donor_cid}.json"
    if os.path.exists(ck):
        print(f"SKIP donor {donor_cid} (ckpt exists)"); return
    t0 = time.time()
    utils, v_init, nseg = build_model(donor_cid)
    per_target = {}
    for tcid in targets:
        c = Cell(tcid)
        ramp_sws = [r["sweep"] for r in c.sweeps_of("Ramp")]
        ramp = sim_ramp(utils, v_init, tcid, ramp_sws[0])   # donor model, target's ramp stim
        per_target[tcid] = {"I_star_donor_pa": ramp["I_star_model_pa"],
                            "model_non_spiking": ramp["model_non_spiking"],
                            "n_model_spk": ramp["n_model_spk"]}
        print(f"   donor {donor_cid} -> target {tcid}: I*={ramp['I_star_model_pa']}pA "
              f"nspk={ramp['n_model_spk']}", flush=True)
    out = {"donor_cid": donor_cid, "model": "all_active_donor", "nseg": nseg,
           "v_init": v_init, "per_target": per_target, "wall_s": round(time.time() - t0, 1)}
    json.dump(out, open(ck, "w"), indent=2, default=float)
    print(f"DONE donor {donor_cid}: {len(targets)} targets ({out['wall_s']}s)", flush=True)


def main():
    if len(sys.argv) < 3:
        print("usage: b2gen_ramp_runner.py own <cid> | donor <donor_cid> <t1,t2,...>")
        sys.exit(1)
    mode = sys.argv[1]
    if mode == "own":
        run_own(sys.argv[2])
    elif mode == "donor":
        run_donor(sys.argv[2], sys.argv[3].split(","))
    else:
        print("unknown mode", mode); sys.exit(1)


if __name__ == "__main__":
    main()
