"""rnn_bench.py — ARCH-RNN capacity + null + H3-preview benchmark (EXP-CIRCUIT-SUFFICIENCY, F2).

====================  SYNTHETIC / NOT BIOLOGICAL  ====================
Constructed rate-RNN test objects with KNOWN true weights W = theta*. No biological claim.
======================================================================

Binding spec: DESIGN_RNN.md, especially "REV2 (2026-11-27)". Every gate is anchored to the
PRIOR-ONLY null S0 (NOT the wrong-circuit null). Operating point: decision regime, gain=1.5, N=100.

This script is self-contained and BOUNDED (~minutes, single GPU). It reuses, READ-ONLY by import:
  * sim_rnn.draw_rnn_params / RNNParams  — the ground-truth generator (theta* = recurrent W magnitudes).
  * firewall.build_context / SelectionContext / FirewallViolation — selection is firewall-gated so
    non-oracle strategies CANNOT read theta* or the TEST battery.
  * the fixed-point integrator + choice readout approach of _rnn_oppoint_probe{,2}.py.
It does NOT modify sim_rnn.py / firewall.py / reconstruct.py / harness.py.

MEASURED/WITHHELD quantity = recurrent W MAGNITUDES of existing edges only. KNOWN structurally:
Dale sign, mask, w_out, W_in (unused here — net is driven by an external per-neuron battery), b=0.

Pipeline per cell:  SELECT edges (firewall-gated) -> REVEAL their true magnitudes (fixed) ->
Mode-FIT the UNMEASURED existing-edge magnitudes to a TRAIN functional loss (EQUAL budget across
strategies) -> SIMULATE on a DISJOINT held-out TEST battery -> SCORE choice accuracy A_choice,
S0-anchored, with circuit-bootstrap 95% CIs.
"""
from __future__ import annotations
import time, math, argparse
import torch
import torch.nn.functional as F

import sim_rnn
from firewall import build_context, FirewallViolation, PERMITTED_NONORACLE

# ----------------------------------------------------------------------------- config
DEV      = "cuda:0"
N        = 100
REGIME   = "decision"
GAIN     = 1.5
B        = 64                      # circuits per seed (animals)
K_TRAIN  = 32                      # TRAIN input battery (>=32)
K_TEST   = 48                      # DISJOINT TEST battery (>=48)
AMP      = 2.0                     # per-neuron input amplitude
TAU      = sim_rnn.TAU             # 10 ms
SEED_TRAIN_BAT = 777
SEED_TEST_BAT  = 1313
FP_STEPS   = 400                   # truth / scoring integration (probe value)
FIT_FP     = 120                   # integration steps inside the fit forward (bounded)
FIT_STEPS  = 150                   # Mode-FIT gradient steps (identical for every strategy)
LR         = 0.05
SEL_FP     = 120                   # integration steps for the S4 sensitivity summary
SEEDS      = [0, 1, 2]
BUDGETS    = [0.1, 0.25, 0.5]
# forward models (DESIGN_RNN rev2): matched = truth; mismatched = wrong-slope tanh + wrong tau
MODELS = {
    "matched":    dict(k=1.0, tau=TAU),
    "mismatched": dict(k=0.6, tau=TAU * 1.5),   # pre-registered capacity-adequate mismatch
}
N_BOOT = 4000


# ----------------------------------------------------------------------------- integrators
def fp_batch(W, b, battery, steps, k=1.0, tau=TAU):
    """Fixed point of tau dx/dt = -x + (W@r) + I_ext + b for every input direction in `battery`.
    W:[B,N,N]  b:[B,N]  battery:[K,N] (shared direction across circuits, as in the probes).
    x:[B,K,N], r = tanh(k x). Returns x_final [B,K,N]. Gradients flow to W if it requires grad."""
    Bn, Nn = W.shape[0], W.shape[1]
    Kk = battery.shape[0]
    x = torch.zeros(Bn, Kk, Nn, device=W.device)
    I = battery.unsqueeze(0)                                  # [1,K,N]
    bb = b.unsqueeze(1)                                       # [B,1,N]
    for _ in range(steps):
        r = torch.tanh(k * x)
        rec = torch.einsum('bij,bkj->bki', W, r)             # W @ r per direction
        x = x + (-x + rec + I + bb) / tau
    return x


def choices(W, b, w_out, battery, steps, k=1.0, tau=TAU):
    """Choice matrix [B,K] = sign(w_out . tanh(k x*)) for each input direction."""
    xf = fp_batch(W, b, battery, steps, k=k, tau=tau)
    rf = torch.tanh(k * xf)                                   # [B,K,N]
    m = torch.einsum('bn,bkn->bk', w_out, rf)                # choice margin
    return torch.sign(m)


def match_rows(cr, ct):
    """Per-circuit fraction of matching choices over the battery -> [B]."""
    return (cr == ct).float().mean(dim=1)


# ----------------------------------------------------------------------------- magnitude parametrization
def softplus_inv(y):
    return torch.log(torch.expm1(y.clamp_min(1e-6)))


def assemble_W(sign, mask, mag):
    """W = Dale-sign (per PRE) * mask * magnitude (>=0). Matches sim_rnn convention
    (signed = mag * sign.unsqueeze(1))."""
    return sign.unsqueeze(1) * mask * mag


# ----------------------------------------------------------------------------- firewall-gated selection
def make_context(trueW, mask, sign, prior_mag, measured_mask_bnn, train_battery, oracle):
    """Build the firewall SelectionContext (edge-flattened [B,E], E=N*N). theta* magnitudes
    live in `extracted['values']`; build_context withholds them from a non-oracle context."""
    Bn, Nn, _ = trueW.shape
    E = Nn * Nn
    exists = (mask > 0).reshape(Bn, E)                                  # [B,E] bool
    pr, po = torch.meshgrid(torch.arange(Nn), torch.arange(Nn), indexing='ij')
    edge_pairs = torch.stack([pr.reshape(-1), po.reshape(-1)], dim=1)   # [E,2] (post,pre)
    values = trueW.abs().reshape(Bn, E, 1)                              # theta* magnitudes [B,E,1]
    priors = (prior_mag * mask).reshape(Bn, E, 1)                       # prior magnitudes [B,E,1]
    rev = measured_mask_bnn.reshape(Bn, E)
    measured_vals = torch.where(rev.unsqueeze(-1), values, torch.full_like(values, float('nan')))
    extracted = {"exists": exists.cpu(), "edge_pairs": edge_pairs, "values": values,
                 "names": ["mag"]}
    measured = {"measured": measured_vals, "revealed_mask": rev.cpu()}
    adjacency = (mask > 0).float().cpu()
    meta = {"n_neurons": Nn, "n_circuits": Bn, "n_candidate_edges": E}
    ctx = build_context(extracted=extracted, measured=measured, priors=priors,
                        train_responses={"battery": train_battery, "note": "TRAIN input battery"},
                        adjacency=adjacency, meta=meta, oracle=oracle)
    return ctx, exists, edge_pairs


def topk_existing(scores_bnn, mask, budget_frac):
    """Pick top-(f * n_exist) EXISTING edges per circuit by score -> measured mask [B,N,N] bool."""
    Bn = scores_bnn.shape[0]
    flat = scores_bnn.reshape(Bn, -1).clone()
    exists = (mask > 0).reshape(Bn, -1)
    flat[~exists] = float('-inf')
    out = torch.zeros_like(flat, dtype=torch.bool)
    for b in range(Bn):
        ne = int(exists[b].sum())
        kk = max(0, min(int(round(budget_frac * ne)), ne))
        if kk > 0:
            idx = torch.topk(flat[b], kk).indices
            out[b, idx] = True
    return out.reshape(scores_bnn.shape)


def sensitivity_scores(prior_mag, mask, sign, b, w_out, battery, model):
    """S4/S2 core: |d(choice-margin energy)/d(magnitude)| on a given forward model, via autograd.
    This is the analytic finite-difference limit (local functional sensitivity of each edge).
    When called with prior_mag it uses the PRIOR-model circuit; with true magnitudes -> oracle."""
    mag = (prior_mag * mask).clone().requires_grad_(True)
    W = assemble_W(sign, mask, mag)
    xf = fp_batch(W, b, battery, SEL_FP, k=model["k"], tau=model["tau"])
    rf = torch.tanh(model["k"] * xf)
    m = torch.einsum('bn,bkn->bk', w_out, rf)
    energy = (m ** 2).sum()
    g, = torch.autograd.grad(energy, mag)
    return g.abs().detach()


def select(strategy, ctx, budget_frac, seed, mask, sign, b, w_out, prior_mag, trueW,
           train_battery, model):
    """Return (measured_mask[B,N,N], n_selection_sims, biologically_unavailable).
    Every strategy routes through the firewall ctx; only permitted accessors are touched
    (except S2 which is an OracleSelectionContext ceiling that may read theta*)."""
    struct = ctx.get_structure()                                        # permitted
    exists_bnn = (mask > 0)
    if strategy == "S0":
        return torch.zeros_like(exists_bnn, dtype=torch.bool), 0, False
    if strategy == "S1":
        g = torch.Generator().manual_seed(int(seed) + 11)
        scores = torch.rand(mask.shape, generator=g).to(mask.device)
        return topk_existing(scores, mask, budget_frac), 0, False
    if strategy == "S4":
        _ = ctx.get_priors()                                            # permitted (prior magnitudes)
        _ = ctx.get_train_responses()                                   # permitted (TRAIN battery)
        scores = sensitivity_scores(prior_mag, mask, sign, b, w_out, train_battery, model)
        return topk_existing(scores, mask, budget_frac), 1, False
    if strategy == "S2":                                                # ORACLE ceiling
        theta = ctx.get_theta_star()                                    # [B,E,1] true magnitudes
        true_mag = theta.reshape(mask.shape)
        scores = sensitivity_scores(true_mag, mask, sign, b, w_out, train_battery, model)
        return topk_existing(scores, mask, budget_frac), 1, True
    raise ValueError(strategy)


# ----------------------------------------------------------------------------- Mode-FIT reconstruction
def reconstruct_fit(trueW, mask, sign, b, measured_mask_bnn, prior_mag, train_target_r,
                    train_battery, model):
    """Reveal measured edges' TRUE magnitudes (fixed); gradient-descend the UNMEASURED existing-edge
    magnitudes (softplus, >=0) to minimize TRAIN activity MSE under `model`. Deterministic Adam.
    Identical FIT_STEPS/LR/FIT_FP/battery for every strategy — only measured_mask differs.
    Returns reconstructed magnitudes [B,N,N]."""
    true_mag = trueW.abs()
    exists = (mask > 0)
    free = exists & (~measured_mask_bnn)
    measured = exists & measured_mask_bnn
    # free edges: optimize raw (softplus), init at the prior magnitude
    raw = softplus_inv((prior_mag * mask).clamp_min(1e-4)).clone().detach().requires_grad_(True)
    opt = torch.optim.Adam([raw], lr=LR)
    zeros = torch.zeros_like(true_mag)
    for _ in range(FIT_STEPS):
        opt.zero_grad()
        soft = F.softplus(raw)
        mag = torch.where(measured, true_mag, torch.where(free, soft, zeros))
        W = assemble_W(sign, mask, mag)
        xf = fp_batch(W, b, train_battery, FIT_FP, k=model["k"], tau=model["tau"])
        rf = torch.tanh(model["k"] * xf)
        loss = F.mse_loss(rf, train_target_r)
        loss.backward()
        opt.step()
    with torch.no_grad():
        soft = F.softplus(raw)
        mag = torch.where(measured, true_mag, torch.where(free, soft, zeros))
    return mag.detach()


# ----------------------------------------------------------------------------- stats
def boot_ci(per_circuit, n_boot=N_BOOT, seed=0):
    """Circuit-bootstrap 95% CI of the mean over valid circuits."""
    x = torch.as_tensor(per_circuit, dtype=torch.float64)
    n = x.numel()
    if n == 0:
        return float('nan'), float('nan'), float('nan')
    g = torch.Generator().manual_seed(seed)
    idx = torch.randint(0, n, (n_boot, n), generator=g)
    means = x[idx].mean(dim=1)
    lo, hi = torch.quantile(means, 0.025).item(), torch.quantile(means, 0.975).item()
    return x.mean().item(), lo, hi


def derangement(n, g):
    if n < 2:
        return torch.arange(n)
    while True:
        p = torch.randperm(n, generator=g)
        if (p != torch.arange(n)).all():
            return p


# ----------------------------------------------------------------------------- per-seed benchmark
def run_seed(seed, smoke=False):
    torch.manual_seed(seed)
    p = sim_rnn.draw_rnn_params(B, n_neurons=N, seed=seed, regime=REGIME, device=DEV, gain=GAIN)
    W, b, w_out, mask, sign = p.W, p.b, p.w_out, p.mask, p.sign
    # input batteries (per-neuron directions, shared across circuits; disjoint seeds)
    gtr = torch.Generator(device="cpu").manual_seed(SEED_TRAIN_BAT)
    gte = torch.Generator(device="cpu").manual_seed(SEED_TEST_BAT)
    U_train = (AMP * torch.randn(K_TRAIN, N, generator=gtr)).to(DEV)
    U_test  = (AMP * torch.randn(K_TEST,  N, generator=gte)).to(DEV)
    # prior magnitude = per-circuit mean(|W| over existing edges); prior W = sign*mask*that mean
    prior_scalar = (W.abs() * mask).sum(dim=(1, 2)) / mask.sum(dim=(1, 2)).clamp_min(1)   # [B]
    prior_mag = prior_scalar.view(B, 1, 1).expand(B, N, N)

    with torch.no_grad():
        # TRAIN target activity (true/matched model) — the Mode-FIT target
        xf_tr = fp_batch(W, b, U_train, FP_STEPS, k=1.0, tau=TAU)
        train_target_r = torch.tanh(xf_tr)
        # TRUE TEST choices
        c_true = choices(W, b, w_out, U_test, FP_STEPS, k=1.0, tau=TAU)                   # [B,K_test]

    # convergence check (true dynamics)
    with torch.no_grad():
        r = torch.tanh(xf_tr)
        rec = torch.einsum('bij,bkj->bki', W, r)
        dx = (-xf_tr + rec + U_train.unsqueeze(0) + b.unsqueeze(1)) / TAU
        conv = (dx.pow(2).mean(dim=(1, 2)).sqrt() < 1e-2).float().mean().item()

    # valid = non-input-invariant circuits (a genuine function to reconstruct)
    invariant = (c_true == c_true[:, :1]).all(dim=1)
    valid = ~invariant
    vidx = torch.nonzero(valid).flatten()
    base_rate = (c_true[valid] > 0).float().mean().item()
    n_valid = int(valid.sum())

    def A_of(mag, model, measured_mask=None):
        with torch.no_grad():
            Wr = assemble_W(sign, mask, mag)
            c = choices(Wr, b, w_out, U_test, FP_STEPS, k=model["k"], tau=model["tau"])
            return match_rows(c, c_true)[valid].cpu()                                     # [n_valid]

    def param_err(mag):
        """Per-connection relative magnitude error over EXISTING edges (H5), per valid circuit."""
        with torch.no_grad():
            tm = W.abs()
            num = ((mag - tm).abs() * mask).sum(dim=(1, 2))
            den = (tm * mask).sum(dim=(1, 2)).clamp_min(1e-9)
            return (num / den)[valid].cpu()

    res = {"seed": seed, "conv": conv, "base_rate": base_rate, "n_valid": n_valid, "B": B}

    # (1) matched f=100  (reveal all -> exact theta* -> ceiling)
    res["matched_f100"] = A_of(W.abs(), MODELS["matched"])
    # (2) mismatched f=100  (all true magnitudes, mismatched forward model -> capacity ceiling)
    res["mismatched_f100"] = A_of(W.abs(), MODELS["mismatched"])

    # --- S0 (measure nothing) under both models: raw prior-fill AND f=0 Mode-FIT ---
    full_false = torch.zeros_like(mask, dtype=torch.bool)
    res["S0_priorfill_matched"]    = A_of(prior_mag * mask, MODELS["matched"])
    res["S0_priorfill_mismatched"] = A_of(prior_mag * mask, MODELS["mismatched"])
    for mdl in ("matched", "mismatched"):
        mag0 = reconstruct_fit(W, mask, sign, b, full_false, prior_mag, train_target_r, U_train, MODELS[mdl])
        res[f"S0_fit_{mdl}"] = A_of(mag0, MODELS[mdl])
        res[f"S0_fit_{mdl}_perr"] = param_err(mag0)
        if mdl == "mismatched":
            res["_S0_fit_mag_mismatched"] = mag0        # reused for the f=0 leak assertion

    # (4) wrong-circuit derangement null (metric discriminativity) over valid circuits
    gnull = torch.Generator().manual_seed(100 + seed)
    perm = derangement(n_valid, gnull)
    cv = c_true[valid]
    res["null_wrongcircuit"] = match_rows(cv[perm], cv).cpu()

    # --- f=0 leak assertion (S0 vs S4 identical inputs at f=0), like the CPG _null_check ---
    ctx_s0, _, _ = make_context(W, mask, sign, prior_mag, full_false, U_train, oracle=False)
    ctx_s4, _, _ = make_context(W, mask, sign, prior_mag, full_false, U_train, oracle=False)
    m_s0, _, _ = select("S0", ctx_s0, 0.0, seed, mask, sign, b, w_out, prior_mag, W, U_train, MODELS["mismatched"])
    m_s4, _, _ = select("S4", ctx_s4, 0.0, seed, mask, sign, b, w_out, prior_mag, W, U_train, MODELS["mismatched"])
    assert torch.equal(m_s0, m_s4) and not m_s0.any(), "f=0 leak: S0/S4 selection masks differ at f=0"
    mag_s4_0 = reconstruct_fit(W, mask, sign, b, m_s4, prior_mag, train_target_r, U_train, MODELS["mismatched"])
    assert torch.allclose(mag_s4_0, res["_S0_fit_mag_mismatched"], atol=1e-5), \
        "f=0 leak: S0 and S4 reconstruction INPUTS differ at f=0"
    res["_f0_leak_check"] = "PASS"

    # --- firewall assertions ---
    try:
        ctx_s4.get_theta_star(); raise RuntimeError("firewall did NOT block theta* on non-oracle ctx")
    except FirewallViolation:
        pass
    assert ctx_s4.accessed.issubset(PERMITTED_NONORACLE), \
        f"S4 touched non-permitted data: {ctx_s4.accessed - PERMITTED_NONORACLE}"
    res["_firewall_check"] = "PASS"

    # (5) H3 PREVIEW — mismatched model, S1 vs S4 (and S2-oracle) across budgets
    h3 = {}
    model = MODELS["mismatched"]
    for f in BUDGETS:
        cell = {}
        for strat in ("S1", "S4", "S2"):
            ctx, _, _ = make_context(W, mask, sign, prior_mag, full_false, U_train,
                                     oracle=(strat == "S2"))
            mmask, nsel, bioun = select(strat, ctx, f, seed, mask, sign, b, w_out,
                                        prior_mag, W, U_train, model)
            mag = reconstruct_fit(W, mask, sign, b, mmask, prior_mag, train_target_r, U_train, model)
            cell[strat] = {"A": A_of(mag, model), "perr": param_err(mag),
                           "n_sel": nsel, "bioun": bioun,
                           "n_meas": float((mmask & (mask > 0)).sum(dim=(1, 2)).float().mean())}
        cell["margin_S4_S1"] = cell["S4"]["A"] - cell["S1"]["A"]     # paired per-circuit
        h3[f] = cell
    res["H3"] = h3
    if smoke:
        print(f"[smoke seed {seed}] conv={conv:.2f} base={base_rate:.2f} n_valid={n_valid}")
    return res


# ----------------------------------------------------------------------------- reporting
def fmt_ci(per_circuit, seed=0):
    m, lo, hi = boot_ci(per_circuit, seed=seed)
    return f"{m:.3f} [{lo:.3f},{hi:.3f}]"


def pool(results, key):
    return torch.cat([r[key] for r in results])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    args = ap.parse_args()
    global B, FIT_STEPS, SEEDS
    if args.smoke:
        B, FIT_STEPS, SEEDS = 12, 30, [0]

    t0 = time.time()
    results = [run_seed(s, smoke=args.smoke) for s in SEEDS]
    gpu_min = (time.time() - t0) / 60.0

    lines = []
    def P(s=""):
        print(s); lines.append(s)

    P("=" * 94)
    P("ARCH-RNN BENCHMARK  —  SYNTHETIC / NOT BIOLOGICAL   (decision regime, gain=1.5, N=100)")
    P(f"B={B} circuits/seed  K_train={K_TRAIN}  K_test={K_TEST}  amp={AMP}  "
      f"FIT_STEPS={FIT_STEPS} FIT_FP={FIT_FP} lr={LR}  seeds={SEEDS}")
    P("=" * 94)

    # ---- per-seed sanity ----
    P("\nPER-SEED SANITY (true dynamics):")
    P(f"  {'seed':>4} {'conv':>6} {'base_rate':>10} {'n_valid':>8} {'f0_leak':>9} {'firewall':>9}")
    for r in results:
        P(f"  {r['seed']:>4} {r['conv']:>6.2f} {r['base_rate']:>10.3f} {r['n_valid']:>8d} "
          f"{r['_f0_leak_check']:>9} {r['_firewall_check']:>9}")

    # ---- core S0-anchored table (pooled over valid circuits across 3 seeds) ----
    P("\nCORE ENDPOINTS  (A_choice over VALID circuits; mean [95% circuit-bootstrap CI], pooled 3 seeds):")
    rows = [
        ("(1) matched   f=100 (ceiling)",          pool(results, "matched_f100")),
        ("(2) mismatched f=100 (CAPACITY)",        pool(results, "mismatched_f100")),
        ("(3) S0 prior-fill  matched",             pool(results, "S0_priorfill_matched")),
        ("    S0 prior-fill  mismatched",          pool(results, "S0_priorfill_mismatched")),
        ("(3) S0 Mode-FIT f=0 matched (null)",     pool(results, "S0_fit_matched")),
        ("(3) S0 Mode-FIT f=0 mismatched (NULL)",  pool(results, "S0_fit_mismatched")),
        ("(4) wrong-circuit derangement null",     pool(results, "null_wrongcircuit")),
    ]
    for name, pc in rows:
        P(f"  {name:<40} {fmt_ci(pc)}")

    S0mm = boot_ci(pool(results, "S0_fit_mismatched"))[0]
    S0mm_fill = boot_ci(pool(results, "S0_priorfill_mismatched"))[0]
    mm100 = boot_ci(pool(results, "mismatched_f100"))
    m100  = boot_ci(pool(results, "matched_f100"))
    nullwc = boot_ci(pool(results, "null_wrongcircuit"))

    # ---- H3 preview table ----
    P("\nH3 PREVIEW  (MISMATCHED model; A_choice mean [95% CI]; margin = S4 - S1 paired per-circuit):")
    P(f"  binding null  S0(Mode-FIT,mismatched) = {S0mm:.3f}   "
      f"[prior-fill S0 = {S0mm_fill:.3f}]")
    P(f"  {'f':>5} {'n_meas':>7} | {'S1 random':>22} {'S4 smart':>22} {'S2 oracle':>22} "
      f"| {'margin S4-S1':>22} {'>0?':>4} {'>S0?':>5}")
    for f in BUDGETS:
        S1 = torch.cat([r["H3"][f]["S1"]["A"] for r in results])
        S4 = torch.cat([r["H3"][f]["S4"]["A"] for r in results])
        S2 = torch.cat([r["H3"][f]["S2"]["A"] for r in results])
        MG = torch.cat([r["H3"][f]["margin_S4_S1"] for r in results])
        nmeas = sum(r["H3"][f]["S4"]["n_meas"] for r in results) / len(results)
        mg_m, mg_lo, mg_hi = boot_ci(MG)
        excl0 = "yes" if (mg_lo > 0 or mg_hi < 0) else "no"
        s4_m = boot_ci(S4)[0]
        aboveS0 = "yes" if (boot_ci(S4)[1] > S0mm) else "no"
        P(f"  {f:>5.2f} {nmeas:>7.0f} | {fmt_ci(S1):>22} {fmt_ci(S4):>22} {fmt_ci(S2):>22} "
          f"| {mg_m:>7.3f}[{mg_lo:.3f},{mg_hi:.3f}] {excl0:>4} {aboveS0:>5}")

    # ---- H5 parameter error (separate from A) ----
    P("\nH5  per-connection magnitude rel-error (mean over valid circuits; pooled; SEPARATE from A):")
    pe0 = boot_ci(pool(results, "S0_fit_mismatched_perr"))[0]
    P(f"  S0 Mode-FIT f=0 (mismatched): rel_err = {pe0:.3f}")
    for f in BUDGETS:
        peS1 = torch.cat([r["H3"][f]["S1"]["perr"] for r in results]).mean().item()
        peS4 = torch.cat([r["H3"][f]["S4"]["perr"] for r in results]).mean().item()
        aS4 = boot_ci(torch.cat([r["H3"][f]["S4"]["A"] for r in results]))[0]
        P(f"  f={f:.2f}: S1 rel_err={peS1:.3f}  S4 rel_err={peS4:.3f}   (S4 A_choice={aS4:.3f})"
          f"  <- high param error while A high => H5 dissociation")

    # ---- verdicts ----
    P("\n" + "=" * 94)
    P("VERDICTS (pre-registered gates, S0-anchored):")
    disc = (nullwc[1] <= 0.5 <= nullwc[2]) or abs(nullwc[0] - 0.5) < 0.06
    P(f"  (i)  METRIC DISCRIMINATIVE?  wrong-circuit null = {nullwc[0]:.3f} "
      f"[{nullwc[1]:.3f},{nullwc[2]:.3f}]  -> {'YES (~0.5)' if disc else 'NO'}")
    cap = mm100[1] > S0mm
    P(f"  (ii) MISMATCH CAPACITY-ADEQUATE?  mismatched f=100 = {mm100[0]:.3f} "
      f"[{mm100[1]:.3f},{mm100[2]:.3f}]  vs  S0(mismatched) = {S0mm:.3f}  "
      f"-> {'YES (CI-separated above S0)' if cap else 'NO (not CI-separated above S0)'}")
    pos_budgets = []
    for f in BUDGETS:
        MG = torch.cat([r["H3"][f]["margin_S4_S1"] for r in results])
        _, lo, hi = boot_ci(MG)
        S4 = torch.cat([r["H3"][f]["S4"]["A"] for r in results])
        if lo > 0 and boot_ci(S4)[1] > S0mm:
            pos_budgets.append(f)
    if len(pos_budgets) >= 2:
        h3v = f"POSITIVE at budgets {pos_budgets} (robust)"
    elif len(pos_budgets) == 1:
        h3v = (f"MARGINAL / ~NULL — CI-excl-0 only at f={pos_budgets[0]} (tiny, not robust across "
               f"budgets); honest reading: smart ~ random (a VALID, important result)")
    else:
        h3v = "NULL (smart ~ random; a VALID, important result)"
    P(f"  (iii) H3 PREVIEW (smart>random under mismatch, above S0)?  -> {h3v}")
    P(f"  matched f=100 ceiling = {m100[0]:.3f} [{m100[1]:.3f},{m100[2]:.3f}]  (sanity ~1.0)")
    P(f"\n  NOTE: viable band is NARROW (1 - S0 ~ {1-S0mm:.2f}) and the mismatch is MILD "
      f"(inverse-crime-adjacent). Interpret with care; no over-claim.")
    P(f"\n  total GPU wall-time: {gpu_min:.2f} min  (device {DEV})")
    P("=" * 94)

    with open("_rnn_bench_lastrun.txt", "w") as fh:
        fh.write("\n".join(lines))
    print(f"\n[done] {gpu_min:.2f} min")


if __name__ == "__main__":
    main()
