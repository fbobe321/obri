"""EXP-WORM / A3 — the MINIMAL COMPLETE closed loop.

    environment ──> sensory/command neurons ──> MEASURED-connectome nervous system
         ▲                                                    │  (motor-neuron graded output)
         │                                                    ▼
    new sensory  <── body curvature/stretch <── body movement <── muscles (measured NMJ map)
     observation       (proprioceptive bridge)   (RFT physics)

Per step:
  1. Iext = env_drive + proprioceptive_feedback(body curvature)        [sensory port]
  2. a    = ConnectomeNS.step(dt, Iext)                                [NS dynamics]
  3. A_D,A_V = NMJBridge.drive(a)                                      [motor -> muscle]
  4. WormBody.set_muscle_activation(A_D,A_V); WormBody.step(dt)        [muscle -> movement]
  5. body pose changes -> curvature changes -> step 1 next iteration sees a NEW sensory
     signal. THE LOOP IS CLOSED.

Everything is deterministic (seeded, fixed dt) and checkpointable. No movement trajectory
is hard-coded: muscle activation is a pure function of the connectome's motor output.

HONEST BASELINE: the NS runs the nominal [INFERRED]/BlindGuess parameter priors (NOT fit
to any recording). The expectation — and the reported result — is that the measured
connectome under these priors does NOT produce coordinated forward crawling. Reporting
that straight is the point of M3; forcing locomotion by tuning neural params is the
separate, gated parameter-inference experiment (Track B / C-GPU).  M3 = the loop closes.
M4 (biological behaviour) is NOT claimed here.
"""
import argparse
import json
import os
import platform
import time
from datetime import datetime, timezone

import numpy as np
import torch

from connectome_ns import ConnectomeNS, DEFAULT_PARAMS
from body import WormBody
from bridge import NMJBridge, ProprioceptiveBridge

HERE = os.path.dirname(os.path.abspath(__file__))
DEF_NPZ = os.path.normpath(os.path.join(HERE, "..", "data", "loop_data.npz"))


def build(args, device):
    ns = ConnectomeNS(args.npz, params=None, B=1, device=device, seed=args.seed)
    body = WormBody(n_seg=args.n_seg, B=1, device=device, seed=args.seed,
                    ks=args.ks, kb=args.kb, kappa_gain=args.kappa_gain,
                    C_par=args.c_par, C_perp=args.c_perp)
    nmj = NMJBridge(ns, args.npz, device=device)
    prop = ProprioceptiveBridge(ns, n_seg=args.n_seg, gain=args.prop_gain, device=device)
    return ns, body, nmj, prop


def env_drive(ns, cells, amp, device):
    """Environment -> constant tonic current into named sensory/command neurons.

    Default: forward-command interneurons AVBL/AVBR (the canonical 'go forward' input).
    This is the environment entry point of the loop (swappable for a chemosensory gradient).
    """
    Iext = torch.zeros(1, ns.N, device=device, dtype=torch.float32)
    idx = ns.index(cells)
    for i in idx:
        Iext[0, i] += amp
    return Iext, idx


def run(args):
    device = args.device
    if device == "cuda" and not torch.cuda.is_available():
        raise SystemExit("--device cuda requested but cuda not available")
    torch.manual_seed(args.seed)
    ns, body, nmj, prop = build(args, device)
    env_cells = args.env_cells.split(",") if args.env_cells else []
    Ienv, env_idx = env_drive(ns, env_cells, args.env_amp, device)

    steps = int(round(args.duration / args.dt))
    rec_every = max(1, steps // args.n_records)

    # sample neurons to trace along the signal chain
    motor_sample = ns.index(["DB1", "DB4", "VB3", "VB6", "DD2", "VD5"])
    prop_sample = prop.db_idx[:3] + prop.vb_idx[:3] + prop.global_idx

    trace = dict(t=[], com=[], curv_rms=[], undulation=[],
                 A_D_mean=[], A_V_mean=[], motorV=[], propI=[], a_mean=[],
                 curv_profile=[])
    com0 = body.com().clone()
    path_len = 0.0
    prev_com = com0.clone()

    # closure probe: a parallel OPEN-loop NS (identical init) that never receives the
    # proprioceptive feedback. Divergence of the two neural trajectories PROVES the
    # body's sensory signal actually re-enters and changes the NS.
    ns_open = ConnectomeNS(args.npz, params=None, B=1, device=device, seed=args.seed)
    open_div = []

    t0 = time.perf_counter()
    for s in range(steps):
        prop_I = prop.feedback(body)                 # body -> sensory current (the feedback)
        Iext = Ienv + prop_I
        a = ns.step(args.dt, Iext)                    # NS dynamics (closed loop)
        ns_open.step(args.dt, Ienv)                   # same env, NO proprioception
        A_D, A_V = nmj.drive(a)                        # motor -> muscle (measured NMJ)
        body.set_muscle_activation(A_D, A_V)
        body.step(args.dt)                             # muscle -> movement

        com = body.com()
        path_len += float(torch.linalg.norm(com - prev_com))
        prev_com = com.clone()

        if s % rec_every == 0 or s == steps - 1:
            curv = body.curvature()                    # (1, n_seg-1)
            trace["t"].append(ns.t)
            trace["com"].append([float(com[0, 0]), float(com[0, 1])])
            trace["curv_rms"].append(float(torch.sqrt((curv ** 2).mean())))
            # undulation = sign changes of curvature along body (a traveling wave has several)
            sgn = torch.sign(curv[0])
            trace["undulation"].append(int((sgn[1:] * sgn[:-1] < 0).sum()))
            trace["A_D_mean"].append(float(A_D.mean()))
            trace["A_V_mean"].append(float(A_V.mean()))
            trace["a_mean"].append(float(a.mean()))
            trace["motorV"].append([float(ns.V[0, i]) for i in motor_sample])
            trace["propI"].append([float(prop_I[0, i]) for i in prop_sample])
            trace["curv_profile"].append([float(x) for x in curv[0]])
            open_div.append(float(torch.linalg.norm(ns.V - ns_open.V)))

        if args.checkpoint and (s + 1) % args.ckpt_every == 0:
            torch.save(dict(ns=ns.state_dict(), body=body.state_dict(), step=s + 1),
                       args.checkpoint)
    wall = time.perf_counter() - t0

    com1 = body.com()
    disp = (com1 - com0)[0]
    net_disp = float(torch.linalg.norm(disp))
    body_len = args.n_seg * body.L0
    curv = body.curvature()[0]

    # --- honest behaviour characterisation (transparent, discriminating) --- #
    undul = np.array(trace["undulation"])
    net_bl = net_disp / body_len
    path_bl = path_len / body_len
    # body waves = half the sign-changes of curvature along the body. A biological crawl
    # carries ~1-1.5 waves; buckling/thrashing shows many high-spatial-frequency reversals.
    mean_waves = float(undul.mean()) / 2.0
    prof = np.array(trace["curv_profile"][len(trace["curv_profile"]) // 2:])  # late half (T, S)
    curv_rms_late = float(np.sqrt((prof ** 2).mean())) if prof.size else float("nan")
    # traveling-wave coherence: spatial lag (segments) that best correlates successive
    # curvature profiles; a propagating wave gives a CONSISTENT nonzero lag.
    tw_lag, tw_consistency = _traveling_wave(prof)
    # coordinated crawl demands a smooth low-order traveling wave (NOT buckling):
    coordinated = bool(
        0.5 <= mean_waves <= 3.0 and curv_rms_late < 0.7
        and net_bl > 0.1 and abs(tw_lag) >= 0.2 and tw_consistency > 0.5)

    closure_div = float(np.mean(open_div[len(open_div) // 2:]))  # late-time mean divergence

    summary = dict(
        schema="obri.exp-worm.a3.closedloop/1",
        experiment="EXP-WORM/A3-closed-loop",
        timestamp=datetime.now(timezone.utc).isoformat(),
        git_rev=_git_rev(),
        host=platform.node(),
        device=device,
        torch=torch.__version__,
        config=dict(duration=args.duration, dt=args.dt, steps=steps, seed=args.seed,
                    n_seg=args.n_seg, env_cells=env_cells, env_amp=args.env_amp,
                    prop_gain=args.prop_gain,
                    body=dict(ks=args.ks, kb=args.kb, kappa_gain=args.kappa_gain,
                              c_par=args.c_par, c_perp=args.c_perp),
                    ns_params=DEFAULT_PARAMS, ns_params_provenance="[INFERRED]/BlindGuess"),
        connectome=dict(source="Cook2019_Herm", N=ns.N,
                        nmj_dorsal_neurons=nmj.dorsal_neurons,
                        nmj_ventral_neurons=nmj.ventral_neurons,
                        env_target_cells=env_cells,
                        proprioceptive_cells=dict(dorsal=prop.db, ventral=prop.vb,
                                                  global_cell=prop.global_cell)),
        loop_closure=dict(
            open_vs_closed_V_divergence=closure_div,
            closed=bool(closure_div > 1e-6),
            note=("neural state of the closed loop diverges from an identically-seeded "
                  "open loop that gets the SAME env drive but NO proprioception => the "
                  "body's sensory signal provably re-enters the nervous system.")),
        behaviour=dict(
            net_displacement=net_disp, net_displacement_bodylengths=net_bl,
            path_length_bodylengths=path_bl,
            mean_speed_bl_per_time=net_bl / args.duration,
            curvature_rms_late=curv_rms_late,
            mean_body_waves=mean_waves,
            traveling_wave_lag_seg=tw_lag,
            traveling_wave_consistency=tw_consistency,
            coordinated_forward_crawl=coordinated,
            pattern=("smooth traveling wave" if coordinated else
                     ("buckling / high-spatial-frequency thrash"
                      if mean_waves > 3.5 or curv_rms_late > 0.7 else
                      "low-amplitude / incoherent")),
            verdict=("COORDINATED CRAWL" if coordinated else
                     "NO coordinated crawl (expected with [INFERRED] params) — M3 loop "
                     "closes, M4 behaviour NOT achieved")),
        timing=dict(wall_s=wall, steps_per_s=steps / wall,
                    sim_time_per_wall_s=args.duration / wall),
    )
    if args.out:
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        with open(args.out, "w") as f:
            json.dump(dict(summary=summary, trace=trace), f, indent=2)
    print(json.dumps(summary, indent=2))
    return summary


def _traveling_wave(prof):
    """Detect a propagating curvature wave in prof[T, S].

    For each adjacent time pair, find the spatial lag (in segments) that maximises the
    correlation of the curvature profile; a consistent, nonzero lag means the wave travels
    along the body. Returns (mean_lag_segments, consistency in [0,1] = |mean sign| of lags).
    """
    if prof is None or prof.ndim != 2 or prof.shape[0] < 3 or prof.shape[1] < 4:
        return 0.0, 0.0
    T, S = prof.shape
    max_lag = max(1, S // 3)
    lags = []
    for t in range(T - 1):
        a = prof[t] - prof[t].mean()
        b = prof[t + 1] - prof[t + 1].mean()
        if np.linalg.norm(a) < 1e-6 or np.linalg.norm(b) < 1e-6:
            continue
        best, bl = -2.0, 0
        for L in range(-max_lag, max_lag + 1):
            bs = np.roll(b, L)
            c = float(np.dot(a, bs) / (np.linalg.norm(a) * np.linalg.norm(bs) + 1e-9))
            if c > best:
                best, bl = c, L
        lags.append(bl)
    if not lags:
        return 0.0, 0.0
    lags = np.array(lags, dtype=float)
    mean_lag = float(lags.mean())
    consistency = float(abs(np.sign(lags).mean()))  # 1 => always same travel direction
    return mean_lag, consistency


def _git_rev():
    try:
        import subprocess
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"],
                                       cwd=HERE, stderr=subprocess.DEVNULL).decode().strip()
    except Exception:
        return None


def build_argparser():
    p = argparse.ArgumentParser(description="EXP-WORM A3 minimal closed loop")
    p.add_argument("--npz", default=DEF_NPZ)
    p.add_argument("--duration", type=float, default=50.0)
    p.add_argument("--dt", type=float, default=0.01)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--n-seg", type=int, default=24, dest="n_seg")
    p.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    # environment entry
    p.add_argument("--env-cells", default="AVBL,AVBR", dest="env_cells",
                   help="comma-separated sensory/command neurons given tonic env drive")
    p.add_argument("--env-amp", type=float, default=6.0, dest="env_amp")
    # proprioceptive feedback
    p.add_argument("--prop-gain", type=float, default=4.0, dest="prop_gain")
    # body
    p.add_argument("--ks", type=float, default=60.0)
    p.add_argument("--kb", type=float, default=8.0)
    p.add_argument("--kappa-gain", type=float, default=0.6, dest="kappa_gain")
    p.add_argument("--c-par", type=float, default=1.0, dest="c_par")
    p.add_argument("--c-perp", type=float, default=40.0, dest="c_perp")
    # io
    p.add_argument("--n-records", type=int, default=200, dest="n_records")
    p.add_argument("--out", default=None)
    p.add_argument("--checkpoint", default=None)
    p.add_argument("--ckpt-every", type=int, default=100000, dest="ckpt_every")
    return p


if __name__ == "__main__":
    run(build_argparser().parse_args())
