"""EXP-FLY04b -- Vectorized, time-stepped PyTorch re-implementation of the Shiu
connectome LIF fly-brain network (external/shiu, MIT), runnable on CPU and CUDA.

This is a *software/execution-backend* re-implementation of the SAME equations and
parameters as `external/shiu/model.py` (Brian2), built to MEASURE whether a GPU
accelerates the sparse, low-firing LIF network. It is NOT biological reconstruction
(PRD v2.0 Workstream A, EXP-FLY01/02/03/04 lineage).

Model (alpha-synapse LIF, from model.py default_params):
    dv/dt = (v_0 - v + g) / t_mbr   : volt (unless refractory)
    dg/dt = -g / tau                : volt (unless refractory)
    spike when v > v_th ; reset v -> v_rst, g -> 0 ; refractory t_rfc
    synapse: on_pre 'g += w', delay t_dly, w = (Excitatory x Connectivity) * w_syn
    Poisson drive: 150 Hz onto the 21 sugar neurons, each event adds w_syn*f_poi to v
                   (sugar neurons have rfc = 0, i.e. no refractory period)
Params: v_0=v_rst=-52 mV, v_th=-45 mV, t_mbr=20 ms, tau=5 ms, t_rfc=2.2 ms,
        t_dly=1.8 ms, w_syn=0.275 mV, r_poi=150 Hz, f_poi=250.

Integration: Brian2 uses method='linear' (exact exponential integration of the linear
v,g system). We replicate that exact per-step update (not forward-Euler), so the only
sources of divergence from Brian2 are the RNG (independent Poisson streams) and dt
discretization of the Poisson drive / 1.8 ms delay -- hence we validate on spike
STATISTICS, not bit-identical output.

All state is kept in mV / ms as plain floats; dt is in ms.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import time

import numpy as np
import pandas as pd
import torch


# ---- model parameters (identical to external/shiu/model.py default_params) ----
V_0 = -52.0      # mV  resting potential
V_RST = -52.0    # mV  reset after spike
V_TH = -45.0     # mV  spike threshold
T_MBR = 20.0     # ms  membrane time constant
TAU = 5.0        # ms  synaptic time constant
T_RFC = 2.2      # ms  refractory period
T_DLY = 1.8      # ms  synaptic delay
W_SYN = 0.275    # mV  weight per synaptic contact
F_POI = 250      # Poisson synapse scaling factor
R_POI_HZ = 150.0  # Hz  Poisson drive rate
W_POI = W_SYN * F_POI  # mV added to v per Poisson event (= 68.75 mV)

NEU_SUGAR_FLYID = [
    720575940624963786, 720575940630233916, 720575940637568838, 720575940638202345,
    720575940617000768, 720575940630797113, 720575940632889389, 720575940621754367,
    720575940621502051, 720575940640649691, 720575940639332736, 720575940616885538,
    720575940639198653, 720575940620900446, 720575940617937543, 720575940632425919,
    720575940633143833, 720575940612670570, 720575940628853239, 720575940629176663,
    720575940611875570,
]


def load_network(shiu_dir, device, dtype=torch.float32):
    """Load the 630-release connectivity into a sparse CSR propagation matrix A.

    on_pre does g[post] += w for each edge pre->post, so for a spike vector s
    (1 where a neuron spiked) the induced change is  delta_g[j] = sum_i s[i]*W[i,j]
    where W[i,j] = weight of edge i->j.  That is  delta_g = A @ s  with
    A[post, pre] = weight(pre->post).  We build A in CSR (row = Postsynaptic_Index).
    """
    path_comp = os.path.join(shiu_dir, "2023_03_23_completeness_630_final.csv")
    path_con = os.path.join(shiu_dir, "2023_03_23_connectivity_630_final.parquet")

    comp = pd.read_csv(path_comp, index_col=0)
    n = len(comp)
    flyid2i = {j: i for i, j in enumerate(comp.index)}
    sugar_idx = [flyid2i[s] for s in NEU_SUGAR_FLYID]

    con = pd.read_parquet(
        path_con,
        columns=["Presynaptic_Index", "Postsynaptic_Index", "Excitatory x Connectivity"],
    )
    pre = torch.from_numpy(con["Presynaptic_Index"].to_numpy(np.int64))
    post = torch.from_numpy(con["Postsynaptic_Index"].to_numpy(np.int64))
    w = torch.from_numpy(con["Excitatory x Connectivity"].to_numpy(np.float64)).to(dtype) * W_SYN
    n_edges = int(pre.numel())

    # COO (row=post, col=pre) -> CSR; sort by row for a valid CSR build.
    A = torch.sparse_coo_tensor(
        torch.stack([post, pre]), w, size=(n, n)
    ).coalesce().to_sparse_csr().to(device)

    sugar = torch.tensor(sugar_idx, dtype=torch.long, device=device)
    return A, n, n_edges, sugar, sugar_idx


def regular_drive_steps(n_sugar, period, n_steps):
    """Deterministic 150 Hz drive: neuron i gets an event every `period` steps, staggered
    by a fixed per-neuron offset. Returns a bool [n_steps, n_sugar] drive mask. No RNG."""
    import numpy as _np
    mask = _np.zeros((n_steps, n_sugar), dtype=bool)
    for i in range(n_sugar):
        off = (i * 3) % period
        mask[off::period, i] = True
    return mask


def simulate(A, n, sugar, device, dt=0.1, t_run_ms=1000.0, seed=0, dtype=torch.float32,
             g_refrac="freeze", reset_g=True, drive="poisson", delay_steps=None,
             block_refrac_input=True):
    """Run one trial. dt and t_run_ms in ms. Returns per-neuron spike counts (cpu int64).

    Loop ordering mirrors Brian2's schedule ['groups','thresholds','synapses','resets']:
    state update -> threshold -> (deliver delayed recurrent spikes + Poisson drive) -> reset.
    Sugar neurons (Poisson targets) have refractory period 0 (rfc=0 in model.py's poi()).

    block_refrac_input=True replicates a verified Brian2 semantic of this model: because g
    carries the `(unless refractory)` flag, synaptic events (`on_pre: g += w`) delivered to a
    neuron WHILE it is refractory are DISCARDED, not accumulated (confirmed by a direct 1-neuron
    Brian2 probe). Omitting this makes a small, strongly-recurrent E/I cluster self-amplify
    (~+20% total spikes); with it, the torch run matches Brian2 to ~2.5% total (top-10 all sugar).
    """
    gen = torch.Generator(device=device)
    gen.manual_seed(seed)

    # exact linear (exponential) integration constants for this dt
    a = 1.0 / T_MBR
    b = 1.0 / TAU
    Ev = math.exp(-a * dt)
    Eg = math.exp(-b * dt)
    coef = a * (Eg - Ev) / (a - b)          # g-coupling term in the exact v update
    v_drive = V_0 * (1.0 - Ev)

    n_delay = delay_steps if delay_steps else max(1, round(T_DLY / dt))  # delay in steps
    n_rfc = round(T_RFC / dt)                # refractory in steps
    lam = R_POI_HZ * 1e-3 * dt               # Poisson mean events / step for a sugar neuron
    n_steps = round(t_run_ms / dt)

    v = torch.full((n,), V_0, device=device, dtype=dtype)
    g = torch.zeros(n, device=device, dtype=dtype)
    ref = torch.zeros(n, device=device, dtype=torch.int32)   # refractory steps remaining
    counts = torch.zeros(n, device=device, dtype=torch.int64)

    # per-neuron refractory reload: 0 for sugar (Poisson targets, rfc=0), n_rfc otherwise
    n_rfc_vec = torch.full((n,), n_rfc, device=device, dtype=torch.int32)
    n_rfc_vec[sugar] = 0

    # ring buffer of delayed spike vectors (float: 1.0 where spiked)
    ring = torch.zeros((n_delay, n), device=device, dtype=dtype)
    lam_t = torch.full((len(sugar),), lam, device=device, dtype=dtype)

    drive_mask = None
    if drive == "regular":
        period = round(1000.0 / R_POI_HZ / dt)      # steps between events (150 Hz)
        drive_mask = torch.from_numpy(
            regular_drive_steps(len(sugar), period, n_steps)).to(device)

    for t in range(n_steps):
        # advance refractory timers (start phase)
        ref = torch.clamp(ref - 1, min=0)
        active = ref == 0

        # groups: exact linear integration of v, g (frozen while refractory)
        v = torch.where(active, v * Ev + v_drive + coef * g, v)
        if g_refrac == "decay":
            g = g * Eg                       # g keeps decaying even while refractory
        else:
            g = torch.where(active, g * Eg, g)  # g frozen while refractory (unless refractory)

        # thresholds: refractory neurons cannot spike
        spk = (v > V_TH) & active

        # synapses: deliver events emitted n_delay steps ago (g += A @ delayed_spikes),
        # then the Poisson drive onto sugar neurons (each event adds W_POI to v)
        slot = t % n_delay
        delayed = ring[slot]
        if delayed.any():
            dg = torch.mv(A, delayed)
            if block_refrac_input:
                dg = dg * active.to(dtype)   # drop synaptic input to refractory neurons
            g = g + dg
        if drive == "regular":
            v[sugar] += W_POI * drive_mask[t].to(dtype)
        else:
            v[sugar] += W_POI * torch.poisson(lam_t, generator=gen)
        ring[slot] = spk.to(dtype)

        # resets (after synapses, matching Brian2 schedule)
        counts += spk.to(torch.int64)
        v = torch.where(spk, torch.full_like(v, V_RST), v)
        if reset_g:
            g = torch.where(spk, torch.zeros_like(g), g)
        ref = torch.where(spk, n_rfc_vec, ref)

    if device.type == "cuda":
        torch.cuda.synchronize()
    return counts.cpu()


def spike_stats(counts, sugar_idx, t_run_ms):
    counts_np = counts.numpy()
    total = int(counts_np.sum())
    n_fired = int((counts_np > 0).sum())
    sugar_counts = counts_np[sugar_idx]
    sugar_rate = sugar_counts.mean() / (t_run_ms * 1e-3)
    order = np.argsort(counts_np)[::-1][:10]
    top10 = [(int(i), int(counts_np[i])) for i in order]
    sugar_set = set(sugar_idx)
    top10_sugar = sum(1 for i, _ in top10 if i in sugar_set)
    return {
        "total_spikes": total,
        "n_neurons_fired": n_fired,
        "sugar_mean_rate_hz": float(sugar_rate),
        "sugar_n_fired": int((sugar_counts > 0).sum()),
        "top10_are_sugar": int(top10_sugar),
        "top10": top10,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", default="cpu", choices=["cpu", "cuda"])
    ap.add_argument("--shiu", default="shiu", help="dir with completeness csv + connectivity parquet")
    ap.add_argument("--dt", type=float, default=0.1, help="timestep (ms)")
    ap.add_argument("--t-run", type=float, default=1000.0, help="sim duration (ms)")
    ap.add_argument("--n-run", type=int, default=3, help="number of trials")
    ap.add_argument("--seed-base", type=int, default=1000)
    ap.add_argument("--threads", type=int, default=0, help="torch CPU threads (0=default)")
    ap.add_argument("--dtype", default="float32", choices=["float32", "float64"])
    ap.add_argument("--g-refrac", default="freeze", choices=["freeze", "decay"],
                    help="whether g decays or is frozen while a neuron is refractory")
    ap.add_argument("--no-reset-g", action="store_true",
                    help="do NOT reset g to 0 on spike (test Brian2 reset semantics)")
    ap.add_argument("--drive", default="poisson", choices=["poisson", "regular"],
                    help="sugar drive: stochastic Poisson, or deterministic 150Hz (for RNG-free equivalence)")
    ap.add_argument("--delay-steps", type=int, default=None, help="override synaptic delay in steps (debug)")
    ap.add_argument("--allow-refrac-input", action="store_true",
                    help="(debug) accumulate synaptic input during refractory; default blocks it (Brian2-faithful)")
    ap.add_argument("--out", default=None)
    ap.add_argument("--dump-counts", default=None, help="save per-neuron counts from trial 0 to .npy")
    ap.add_argument("--tag", default=None, help="host/label tag for the results")
    args = ap.parse_args()

    if args.threads > 0:
        torch.set_num_threads(args.threads)

    device = torch.device(args.device)
    if args.device == "cuda" and not torch.cuda.is_available():
        raise SystemExit("ERROR: --device cuda but torch.cuda.is_available() is False")

    gpu_name = torch.cuda.get_device_name(0) if args.device == "cuda" else None
    dtype = torch.float64 if args.dtype == "float64" else torch.float32

    t_load0 = time.time()
    A, n, n_edges, sugar, sugar_idx = load_network(args.shiu, device, dtype=dtype)
    load_s = time.time() - t_load0

    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()
        torch.cuda.synchronize()

    trials = []
    for k in range(args.n_run):
        t0 = time.time()
        counts = simulate(A, n, sugar, device, dt=args.dt, t_run_ms=args.t_run,
                          seed=args.seed_base + k, dtype=dtype, g_refrac=args.g_refrac,
                          reset_g=not args.no_reset_g, drive=args.drive,
                          delay_steps=args.delay_steps,
                          block_refrac_input=not args.allow_refrac_input)
        wall = time.time() - t0
        if k == 0 and args.dump_counts:
            np.save(args.dump_counts, counts.numpy())
        st = spike_stats(counts, sugar_idx, args.t_run)
        st["trial"] = k
        st["wall_s"] = wall
        st["rt_factor"] = (args.t_run * 1e-3) / wall
        trials.append(st)
        print(f"[trial {k}] spikes={st['total_spikes']:,} fired={st['n_neurons_fired']} "
              f"sugar_rate={st['sugar_mean_rate_hz']:.1f}Hz sugar_fired={st['sugar_n_fired']}/21 "
              f"top10_sugar={st['top10_are_sugar']}/10 wall={wall:.2f}s rt={st['rt_factor']:.3f}")

    gpu_peak_mb = None
    if device.type == "cuda":
        gpu_peak_mb = torch.cuda.max_memory_allocated() / 1e6

    run_walls = [t["wall_s"] for t in trials]
    totals = [t["total_spikes"] for t in trials]
    out = {
        "experiment": "EXP-FLY04b",
        "backend": "pytorch",
        "device": args.device,
        "gpu_name": gpu_name,
        "tag": args.tag,
        "torch_version": torch.__version__,
        "cuda_version": torch.version.cuda,
        "cpu_threads": torch.get_num_threads(),
        "dtype": args.dtype,
        "drive": args.drive,
        "refrac_input_blocked": not args.allow_refrac_input,
        "release": "630",
        "n_neurons": n,
        "n_edges": n_edges,
        "dt_ms": args.dt,
        "t_run_ms": args.t_run,
        "n_run": args.n_run,
        "load_s": load_s,
        "mean_wall_s": float(np.mean(run_walls)),
        "min_wall_s": float(np.min(run_walls)),
        "mean_rt_factor": float((args.t_run * 1e-3) / np.mean(run_walls)),
        "mean_total_spikes": float(np.mean(totals)),
        "gpu_peak_mb": gpu_peak_mb,
        "trials": trials,
    }
    print("\n[summary]", json.dumps(
        {k: out[k] for k in ("device", "gpu_name", "n_neurons", "n_edges", "dt_ms",
                             "mean_wall_s", "mean_rt_factor", "mean_total_spikes",
                             "gpu_peak_mb", "load_s")}, indent=2))
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w") as f:
            json.dump(out, f, indent=2)
        print("wrote", args.out)


if __name__ == "__main__":
    main()
