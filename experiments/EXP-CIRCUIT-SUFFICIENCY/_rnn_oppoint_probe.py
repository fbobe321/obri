"""ARCH-RNN operating-point probe (agent, 2026-11-27) — decides F2-RNN viability
after design-review NO-GO. The review showed: at gain 0.85 the choice is feed-forward
dominated, so prior-only S0 (~0.74) >> wrong-circuit null (0.5), and the linearized
mismatch ceiling (~0.63) sits BELOW S0 -> measured recurrent weights barely matter.

For H3 to be answerable we need an operating point where the choice function MATERIALLY
depends on the recurrent weights W: i.e. a WIDE band between S0 (prior-only, no measurement)
and the matched ceiling (=1.0, exact W), AND a genuine mismatch model that reconstructs
ABOVE S0 with all W revealed (capacity-adequate against the CORRECT null).

Sweep effective gain; use a REAL multi-direction input battery (K external input vectors,
not sim_rnn's single scalar W_in). Report per gain: converged frac, base-rate, wrong-circuit
null, S0(prior-only), linearized-mismatch-f100, (matched=1 by construction). NOT biological."""
import time, math, torch
import sim_rnn
t0 = time.time()
DEV = "cuda:0"
B, N, K = 64, 100, 24
AMP = 2.0           # input amplitude (per-direction); moderate drive
torch.manual_seed(0)

def true_fixed_point(W, b, Iext, gain_unused, steps=400, dt=1.0, tau=sim_rnn.TAU,
                     nonlin="tanh", kslope=1.0):
    """Integrate tau dx/dt = -x + (W@r) + Iext + b to a fixed point. r=tanh(kslope*x) or x.
    W already carries the spectral scaling (gain folded in). Returns x_final [B,N]."""
    Bn, Nn = W.shape[0], W.shape[1]
    x = torch.zeros(Bn, Nn, device=W.device)
    for _ in range(steps):
        r = torch.tanh(kslope * x) if nonlin == "tanh" else x
        dx = (-x + torch.bmm(W, r.unsqueeze(2)).squeeze(2) + Iext + b) / tau
        x = x + dt * dx
    return x

def choices(W, b, w_out, battery, nonlin="tanh", kslope=1.0, linear=False):
    """Return choice matrix [B,K] = sign(w_out . r(x*_k)) for each input direction k."""
    Bn, Nn = W.shape[0], W.shape[1]
    out = torch.zeros(Bn, K, device=W.device)
    for k in range(K):
        Iext = battery[k].unsqueeze(0).expand(Bn, Nn)          # shared direction across circuits
        if linear:
            # closed-form-ish: integrate linear dynamics r=x (same integrator, fair compare)
            xf = true_fixed_point(W, b, Iext, None, nonlin="lin")
            rf = xf
        else:
            xf = true_fixed_point(W, b, Iext, None, nonlin=nonlin, kslope=kslope)
            rf = torch.tanh(kslope * xf)
        out[:, k] = torch.sign((w_out * rf).sum(dim=1))
    return out

def match(cr, ct):
    return (cr == ct).float().mean(dim=1)                      # [B] per-circuit over K inputs

print(f"B={B} N={N} K={K} amp={AMP}", flush=True)
for gain in [0.85, 1.0, 1.2, 1.5, 2.0, 3.0]:
    p = sim_rnn.draw_rnn_params(B, n_neurons=N, seed=1, regime="decision",
                                device=DEV, gain=gain)
    W, b, w_out, mask, sign = p.W, p.b, p.w_out, p.mask, p.sign
    # input battery: K random directions in neuron space, fixed across gains
    gb = torch.Generator(device="cpu").manual_seed(777)
    battery = (AMP * torch.randn(K, N, generator=gb)).to(DEV)
    # true choices (tanh, true W)
    ct = choices(W, b, w_out, battery, nonlin="tanh")
    # convergence check at this gain (true dynamics, direction 0)
    xf0 = true_fixed_point(W, b, battery[0].unsqueeze(0).expand(B, N), None)
    r0 = torch.tanh(xf0)
    dx0 = (-xf0 + torch.bmm(W, r0.unsqueeze(2)).squeeze(2) + battery[0].unsqueeze(0).expand(B, N) + b) / sim_rnn.TAU
    conv = (dx0.pow(2).mean(1).sqrt() < 1e-2).float().mean().item()
    # base rate + input-invariant circuits
    base = (ct > 0).float().mean().item()
    invariant = ((ct == ct[:, :1]).all(dim=1)).float().mean().item()
    # wrong-circuit null (derangement)
    gperm = torch.Generator().manual_seed(5)
    perm = torch.randperm(B, generator=gperm)
    null_wc = match(ct[perm], ct).mean().item()
    # S0 prior-only: prior W = sign * mask * mean|W| per circuit (type-mean magnitude), tanh dyn
    meanmag = (W.abs() * mask).sum(dim=(1, 2)) / mask.sum(dim=(1, 2)).clamp_min(1)   # [B]
    Wprior = sign.unsqueeze(1) * mask * meanmag.view(B, 1, 1)
    c_s0 = choices(Wprior, b, w_out, battery, nonlin="tanh")
    a_s0 = match(c_s0, ct).mean().item()
    # linearized mismatch, full true W (capacity against correct null)
    c_lin = choices(W, b, w_out, battery, linear=True)
    a_lin = match(c_lin, ct).mean().item()
    band = 1.0 - a_s0
    print(f"gain={gain:4.2f} conv={conv:.2f} base={base:.2f} invar={invariant:.2f} | "
          f"null_wc={null_wc:.3f}  S0={a_s0:.3f}  lin_mis_f100={a_lin:.3f}  "
          f"matched=1.000  band(1-S0)={band:.3f}  lin>S0={a_lin>a_s0+0.03}  "
          f"({time.time()-t0:.1f}s)", flush=True)
print(f"[done] {time.time()-t0:.1f}s", flush=True)
