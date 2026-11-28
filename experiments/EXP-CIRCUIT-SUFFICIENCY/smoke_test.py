"""Smoke test for the EXP-CIRCUIT-SUFFICIENCY (F2) STABLE SIMULATOR CORE.

Agent C, 2026-11-26.

This VALIDATES that the simulators WORK. It is explicitly NOT the consequential
measurement-budget experiment (that awaits DESIGN.md gate-1/2 sign-off and is not built).

Checks:
  CPG  - draws a few synthetic circuits, runs forward on CPU and (if present) one GPU,
         asserts a RHYTHM exists (finite nonzero burst period; majority of cells burst)
         and that readouts are STABLE across a repeat with the same seed (determinism).
  RNN  - decision regime CONVERGES to a fixed point and separates opposite-drive choices;
         chaotic regime does NOT converge and DIVERGES from nearby initial conditions.
  MEAS - reveal_edges roundtrips noiselessly and honours the subset/noise interface.
  CKPT - theta* and a trajectory save/load (checkpoint-friendly for the fleet runner).

Honours JOB_CHECKPOINT_DIR if set (fleet_runner passes it) -> writes checkpoints there.
Run:  ${ENV_PREFIX}/bin/python smoke_test.py
"""
from __future__ import annotations
import os
import sys
import time
import tempfile
import torch

import sim_cpg
import sim_rnn
import measurement

CKPT = os.environ.get("JOB_CHECKPOINT_DIR") or tempfile.mkdtemp(prefix="circsuff_smoke_")
os.makedirs(CKPT, exist_ok=True)


def banner(s):
    print("\n" + "=" * 72 + f"\n{s}\n" + "=" * 72)


def test_cpg(device, n=4, T=4000.0):
    tag = f"CPG[{device}]"
    t0 = time.time()
    p = sim_cpg.draw_cpg_params(n, n_neurons=3, seed=11, device=device)
    tr = sim_cpg.forward(p, T=T, dt=0.05, seed=11)
    r = sim_cpg.readouts(tr)
    el = time.time() - t0
    per = r["network_period_ms"]
    osc = r["oscillating"]
    frac_osc = osc.float().mean().item()
    valid_per = per[~per.isnan()]
    print(f"{tag} {el:.1f}s  circuits={n}")
    print(f"  network period (ms): {[round(x,0) for x in per.tolist()]}")
    print(f"  oscillating: {osc.tolist()}  frac={frac_osc:.2f}")
    print(f"  duty cycle (median): {float(r['duty_cycle'].nanmedian()):.2f}   "
          f"spikes/burst (median): {float(r['spikes_per_burst'][r['spikes_per_burst']>0].median()):.1f}")
    # phase relationships for an oscillating circuit
    if osc.any():
        b = int(osc.float().argmax())
        print(f"  phase (rel cell0) circuit {b}: {[round(x,2) for x in r['phase_rel_cell0'][b].tolist()]}")
    # --- assertions ---
    assert frac_osc >= 0.5, f"{tag}: <50% circuits oscillate ({frac_osc:.2f})"
    assert valid_per.numel() >= 1 and bool((valid_per > 0).all()), f"{tag}: no nonzero burst period"
    # determinism: identical readouts on a repeat with the same seed (same device)
    tr2 = sim_cpg.forward(p, T=T, dt=0.05, seed=11)
    r2 = sim_cpg.readouts(tr2)
    assert torch.equal(torch.nan_to_num(per, nan=-1.0),
                       torch.nan_to_num(r2["network_period_ms"], nan=-1.0)), \
        f"{tag}: readouts not stable across identical-seed repeat"
    print(f"  determinism (identical-seed repeat): PASS")
    return p, tr, r


def test_rnn(device):
    tag = f"RNN[{device}]"
    dec = sim_rnn.draw_rnn_params(8, n_neurons=100, seed=5, regime="decision", device=device)
    cha = sim_rnn.draw_rnn_params(8, n_neurons=100, seed=5, regime="chaotic", device=device)
    rd = sim_rnn.readouts(sim_rnn.forward(dec, T=300), dec)
    sep = sim_rnn.choice_separation(dec, T=300)["separates"].float().mean().item()
    rc = sim_rnn.readouts(sim_rnn.forward(cha, T=400), cha)
    dv = sim_rnn.divergence(cha, T=400)["diverges"].float().mean().item()
    dec_conv = rd["converged"].float().mean().item()
    cha_conv = rc["converged"].float().mean().item()
    print(f"{tag}")
    print(f"  decision: converged frac={dec_conv:.2f}  end_speed={float(rd['end_speed'].mean()):.2e}  "
          f"choice-separates frac={sep:.2f}")
    print(f"  chaotic : converged frac={cha_conv:.2f}  end_speed={float(rc['end_speed'].mean()):.2e}  "
          f"traj_var={float(rc['traj_var'].mean()):.2f}  diverges frac={dv:.2f}")
    assert dec_conv >= 0.9, f"{tag}: decision regime failed to converge ({dec_conv:.2f})"
    assert sep >= 0.75, f"{tag}: decision regime choices do not separate ({sep:.2f})"
    assert cha_conv <= 0.2, f"{tag}: chaotic regime wrongly converged ({cha_conv:.2f})"
    assert dv >= 0.5, f"{tag}: chaotic regime did not diverge ({dv:.2f})"
    print(f"  assertions (decision converges+separates; chaotic diverges, no convergence): PASS")
    return dec, cha


def test_measurement(cpg_params):
    ex = measurement.extract_edges(cpg_params)
    B, E, P = ex["values"].shape
    mask = torch.zeros(B, E, dtype=torch.bool)
    mask[:, ::2] = True
    none = measurement.reveal_edges(ex, mask, noise="none")
    noisy = measurement.reveal_edges(ex, mask, noise="single_trial_0.43")
    rt = torch.allclose(none["measured"][none["revealed_mask"]],
                        ex["values"][none["revealed_mask"]])
    unmeasured_nan = bool(none["measured"][~none["revealed_mask"]].isnan().all())
    # noisy g_chem differs from truth on revealed edges (channel 0), E_syn (ch1) exact
    rev = noisy["revealed_mask"]
    g_true = ex["values"][..., 0][rev]
    g_meas = noisy["measured"][..., 0][rev]
    noised = not torch.allclose(g_true, g_meas)
    esyn_exact = torch.allclose(noisy["measured"][..., 1][rev], ex["values"][..., 1][rev])
    print("MEAS")
    print(f"  edges/circuit={E}  revealed/circuit={none['n_revealed'].tolist()}")
    print(f"  noiseless roundtrip exact: {rt}   unmeasured are NaN: {unmeasured_nan}")
    print(f"  single-trial noise perturbs g_chem: {noised}   sign/E_syn measured exact: {esyn_exact}")
    for fn in ("select_strategy", "reconstruct", "run_budget_sweep"):
        try:
            getattr(measurement, fn)()
            raise AssertionError(f"{fn} should be NotImplemented")
        except NotImplementedError:
            pass
    assert rt and unmeasured_nan and noised and esyn_exact
    print("  assertions (roundtrip, NaN-fill, noise, strategies-not-implemented): PASS")


def test_checkpoint(cpg_params, cpg_traj, rnn_params):
    pth = os.path.join(CKPT, "cpg_theta.pt")
    cpg_params.save(pth)
    p2 = sim_cpg.CPGParams.load(pth, device="cpu")
    ok_p = torch.allclose(cpg_params.g_chem.cpu(), p2.g_chem.cpu())
    tpath = os.path.join(CKPT, "cpg_traj.pt")
    torch.save({"V": cpg_traj["V"].cpu(), "dt": cpg_traj["dt"]}, tpath)
    ok_t = os.path.getsize(tpath) > 0
    rpth = os.path.join(CKPT, "rnn_theta.pt")
    rnn_params.save(rpth)
    r2 = sim_rnn.RNNParams.load(rpth, device="cpu")
    ok_r = torch.allclose(rnn_params.W.cpu(), r2.W.cpu())
    print("CKPT")
    print(f"  checkpoint dir: {CKPT}")
    print(f"  CPG theta* save/load match: {ok_p}   trajectory saved: {ok_t}   "
          f"RNN theta* save/load match: {ok_r}")
    assert ok_p and ok_t and ok_r
    print("  assertions (theta*+trajectory checkpoint roundtrip): PASS")


def main():
    has_cuda = torch.cuda.is_available()
    banner("EXP-CIRCUIT-SUFFICIENCY (F2) SIMULATOR-CORE SMOKE TEST  [SYNTHETIC; NOT the experiment]")
    print(f"torch {torch.__version__}  cuda={has_cuda}  "
          f"device0={torch.cuda.get_device_name(0) if has_cuda else 'cpu'}")

    banner("ARCH-CPG (conductance-based central pattern generator)")
    cpg_p, cpg_tr, _ = test_cpg("cpu")
    if has_cuda:
        test_cpg("cuda")

    banner("ARCH-RNN (rate recurrent network: decision vs chaotic)")
    rnn_dec, _ = test_rnn("cuda" if has_cuda else "cpu")

    banner("MEASUREMENT primitive (reveal stub)")
    test_measurement(cpg_p)

    banner("CHECKPOINTING")
    test_checkpoint(cpg_p, cpg_tr, rnn_dec)

    banner("SMOKE TEST PASSED  (simulators only; measurement-budget sweep NOT built/run)")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as e:
        print(f"\nSMOKE TEST FAILED: {e}", file=sys.stderr)
        sys.exit(1)
