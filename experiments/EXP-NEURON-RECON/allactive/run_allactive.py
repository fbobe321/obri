"""
RECON-B1b all-active held-out reconstruction runner.

Builds each cell's SHIPPED Allen all-active multi-compartment model (morphology
SWC + all-active fit.json) via the official AllenSDK biophysical pipeline, scores
its prediction of HELD-OUT Noise-2 frozen-noise sweeps with the SAME gamma metric
/ epoch / data-spikes as B1, and compares to the B1 AdEx own-fit + passive floor.

NO re-fit (all-active is Allen's own fit) -> model-class fidelity test.
CPU only, NEURON 9.0.2, venv310. dt=0.025ms, clipped window [9,21]s (scored [10,21]).
One process per cell (fresh NEURON), per-cell checkpoint (resumable).

Reuses: ../frozen_manifest_full.json (splits), ../results_full.json (B1 AdEx,
reliability ceiling, MDE). Does NOT rewrite the metric (imports adex.gamma_factor).
"""
import sys, os, json, time
sys.path.insert(0, "experiments/EXP-NEURON-RECON")
import numpy as np
from loader import Cell
import adex

HERE = "experiments/EXP-NEURON-RECON"
AA = f"{HERE}/allactive"
RAW = "data/raw/allen_celltypes"
MECH = f"{AA}/mech"
CKPT = f"{AA}/ckpt"
os.makedirs(CKPT, exist_ok=True)

EPOCH = (10.0, 21.0)       # scored epoch (B1-frozen)
PREROLL_S = 1.0            # zero-current pre-roll (cell at rest at t=10)
SIM_DT_MS = 0.025          # 40 kHz NEURON floor
DELTA_MS = 3.0
SPK_THR = -20.0
REFR_MS = 2.0


def detect_spikes_ms(v_mV, dt_ms, thr=SPK_THR, refr_ms=REFR_MS):
    above = v_mV >= thr
    cross = np.where((~above[:-1]) & (above[1:]))[0] + 1
    if cross.size == 0:
        return np.array([])
    out = [cross[0] * dt_ms]
    for idx in cross[1:]:
        t = idx * dt_ms
        if t - out[-1] >= refr_ms:
            out.append(t)
    return np.asarray(out)


def build_model(cid):
    """Build the shipped all-active model in a per-cell working dir. Returns utils."""
    wd = f"{AA}/work_{cid}"
    os.makedirs(f"{wd}/modfiles", exist_ok=True)
    os.makedirs(f"{wd}/work", exist_ok=True)
    # symlink corpus assets + compiled mechanisms
    for src, dst in [(f"{RAW}/{cid}_allactive_fit.json", f"{wd}/fit.json"),
                     (f"{RAW}/{cid}_recon.swc", f"{wd}/morph.swc"),
                     (f"{RAW}/{cid}_ephys.nwb", f"{wd}/stim.nwb"),
                     (f"{MECH}/x86_64", f"{wd}/x86_64")]:
        if not os.path.lexists(dst):
            os.symlink(src, dst)
    for m in os.listdir(MECH):
        if m.endswith(".mod") and not os.path.lexists(f"{wd}/modfiles/{m}"):
            os.symlink(f"{MECH}/{m}", f"{wd}/modfiles/{m}")
    manifest = {
        "biophys": [{"model_file": ["manifest.json", "fit.json"],
                     "model_type": "Biophysical - all active"}],
        "runs": [{"sweeps": []}],
        "neuron": [{"hoc": ["stdgui.hoc", "import3d.hoc"]}],
        "manifest": [
            {"type": "dir", "spec": ".", "key": "BASEDIR"},
            {"type": "dir", "spec": "work", "key": "WORKDIR", "parent": "BASEDIR"},
            {"type": "file", "spec": "morph.swc", "key": "MORPHOLOGY"},
            {"type": "dir", "spec": "modfiles", "key": "MODFILE_DIR"},
            {"type": "file", "format": "NWB", "spec": "stim.nwb", "key": "stimulus_path"},
            {"parent_key": "WORKDIR", "type": "file", "format": "NWB",
             "spec": "stim.nwb", "key": "output_path"},
        ],
    }
    json.dump(manifest, open(f"{wd}/manifest.json", "w"))
    os.chdir(wd)
    from allensdk.model.biophysical.runner import load_description
    from allensdk.model.biophysical.utils import create_utils
    desc = load_description({"manifest_file": "manifest.json", "axon_type": "truncated"})
    utils = create_utils(desc)
    utils.generate_morphology(desc.manifest.get_path("MORPHOLOGY"))
    utils.load_cell_parameters()
    # v_init / celsius from fit.json conditions
    fit = json.load(open("fit.json"))
    cond = fit["conditions"][0]
    utils.h.celsius = float(cond.get("celsius", 34))
    v_init = float(cond.get("v_init", -90))
    nseg = sum(s.nseg for s in utils.h.allsec())
    return utils, v_init, nseg


def sim_sweep(utils, v_init, cid, sw):
    """Simulate clipped [9,21]s, return model spike times (ms, epoch-relative) in [10,21]."""
    h = utils.h
    nwb = Cell(cid).nwb
    swd = nwb.get_sweep(int(sw))
    hz = float(swd["sampling_rate"])
    stim_nA = np.asarray(swd["stimulus"], dtype=np.float64) * 1.0e9  # A -> nA (Allen SI)
    t0, t1 = EPOCH[0] - PREROLL_S, EPOCH[1]
    k0, k1 = int(round(t0 * hz)), int(round(t1 * hz))
    clip = stim_nA[k0:k1]
    stim_dt_ms = 1.0e3 / hz
    stim = h.IClamp(h.soma[0](0.5))
    stim.amp = 0.0; stim.delay = 0.0; stim.dur = 1e12
    vec = h.Vector(clip)
    vec.play(stim._ref_amp, stim_dt_ms)
    rec_v = h.Vector(); rec_v.record(h.soma[0](0.5)._ref_v)
    h.dt = SIM_DT_MS
    h.tstop = (len(clip) - 1) * stim_dt_ms
    t_run = time.time()
    h.finitialize(v_init)
    h.run()
    run_s = time.time() - t_run
    v = np.asarray(rec_v)
    spk_ms_clip = detect_spikes_ms(v, SIM_DT_MS)            # rel to t0 (=9s)
    spk_abs = spk_ms_clip + t0 * 1e3                         # absolute ms
    lo, hi = EPOCH[0] * 1e3, EPOCH[1] * 1e3
    spk_epoch = spk_abs[(spk_abs >= lo) & (spk_abs < hi)] - lo  # rel to epoch start
    # tear down this sweep's drive so it cannot inject into the next sweep
    vec.play_remove()
    stim.amp = 0.0; stim.dur = 0.0
    del stim, vec, rec_v
    return spk_epoch, run_s, int(len(spk_abs))


def data_spikes_epoch(cid, sw):
    """Full-rate data spike times (ms, epoch-relative) in [10,21] — identical to B1."""
    c = Cell(cid)
    s = c.load_sweep(int(sw), decimate=1)
    spk = s["spk_t_s"]
    lo, hi = EPOCH
    return (spk[(spk >= lo) & (spk < hi)] - lo) * 1e3


def run_cell(cid, pred_sweeps):
    ck = f"{CKPT}/{cid}.json"
    if os.path.exists(ck):
        return cid, json.load(open(ck))
    t_cell = time.time()
    utils, v_init, nseg = build_model(cid)
    per = []
    for sw in pred_sweeps:
        d_ms = data_spikes_epoch(cid, sw)
        T = EPOCH[1] - EPOCH[0]
        m_ms, run_s, n_tot = sim_sweep(utils, v_init, cid, sw)
        g = adex.gamma_factor(d_ms, m_ms, T, DELTA_MS)
        per.append({"sweep": int(sw), "n_data_spk": int(len(d_ms)),
                    "n_model_spk_epoch": int(len(m_ms)), "n_model_spk_total": n_tot,
                    "gamma_allactive": None if np.isnan(g) else round(float(g), 3),
                    "run_s": round(run_s, 1)})
        print(f"   {cid} sw{sw}: n_data={len(d_ms)} n_model={len(m_ms)} "
              f"Gamma_AA={g:.3f} ({run_s:.0f}s)", flush=True)
    out = {"cid": cid, "nseg": nseg, "v_init": v_init,
           "per_sweep": per, "cell_wall_s": round(time.time() - t_cell, 1)}
    json.dump(out, open(ck, "w"), indent=2, default=float)
    return cid, out


def main():
    # One cell per process invocation (fresh NEURON) — launcher parallelizes.
    man = json.load(open(f"{HERE}/frozen_manifest_full.json"))
    if len(sys.argv) < 2:
        print("usage: run_allactive.py <cid>"); sys.exit(1)
    cid = sys.argv[1]
    sws = man["cells"][cid]["splitC"]["predict_Noise2"]
    _, out = run_cell(cid, sws)
    gs = [p["gamma_allactive"] for p in out["per_sweep"] if p["gamma_allactive"] is not None]
    print(f"DONE {cid}: nseg={out['nseg']} mean_gamma_AA={np.mean(gs):.3f} "
          f"({out['cell_wall_s']}s)", flush=True)


if __name__ == "__main__":
    main()
