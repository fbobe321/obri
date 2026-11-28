"""ARCH-RNN viability probe v2 (agent, 2026-11-27): is the capacity wall robust to a
MILDER structural mismatch, and does a weight-sensitive input subset exist?
Builds on v1 (coarse choice is weight-robust: S0=0.78-0.90; linear mismatch < S0 always).
Here: test wrong-slope tanh + wrong-tau mismatch (milder) f=100 vs S0, and the 'hard-input
subset' (inputs where prior-only S0 is at chance) to see if weights carry recoverable info
there. NOT biological."""
import time, torch
import sim_rnn
t0 = time.time()
DEV = "cuda:0"
B, N, K, AMP = 64, 100, 24, 2.0

def fp(W, b, Iext, steps=400, dt=1.0, tau=sim_rnn.TAU, nonlin="tanh", k=1.0):
    x = torch.zeros(W.shape[0], W.shape[1], device=W.device)
    for _ in range(steps):
        r = (torch.tanh(k * x) if nonlin == "tanh" else x)
        x = x + dt * ((-x + torch.bmm(W, r.unsqueeze(2)).squeeze(2) + Iext + b) / tau)
    return x

def choice_mat(W, b, w_out, battery, nonlin="tanh", k=1.0, tau=sim_rnn.TAU):
    Bn, Nn = W.shape[0], W.shape[1]
    out = torch.zeros(Bn, K, device=W.device)
    for j in range(K):
        Iext = battery[j].unsqueeze(0).expand(Bn, Nn)
        xf = fp(W, b, Iext, tau=tau, nonlin=nonlin, k=k)
        rf = (torch.tanh(k * xf) if nonlin == "tanh" else xf)
        out[:, j] = torch.sign((w_out * rf).sum(dim=1))
    return out

for gain in [1.2, 1.5]:
    p = sim_rnn.draw_rnn_params(B, n_neurons=N, seed=1, regime="decision", device=DEV, gain=gain)
    W, b, w_out, mask, sign = p.W, p.b, p.w_out, p.mask, p.sign
    gb = torch.Generator(device="cpu").manual_seed(777)
    battery = (AMP * torch.randn(K, N, generator=gb)).to(DEV)
    ct = choice_mat(W, b, w_out, battery)                               # true
    meanmag = (W.abs() * mask).sum(dim=(1, 2)) / mask.sum(dim=(1, 2)).clamp_min(1)
    Wp = sign.unsqueeze(1) * mask * meanmag.view(B, 1, 1)
    c_s0 = choice_mat(Wp, b, w_out, battery)
    s0_elem = (c_s0 == ct).float()                                      # [B,K]
    a_s0 = s0_elem.mean().item()
    # milder structural mismatches with FULL true W (capacity vs correct S0 null)
    variants = {
        "tanh_k0.6_tau1.5": dict(nonlin="tanh", k=0.6, tau=sim_rnn.TAU * 1.5),
        "tanh_k1.5_tau0.7": dict(nonlin="tanh", k=1.5, tau=sim_rnn.TAU * 0.7),
        "tanh_k0.8_tau1.0": dict(nonlin="tanh", k=0.8, tau=sim_rnn.TAU),
    }
    outs = []
    for nm, kw in variants.items():
        cm = choice_mat(W, b, w_out, battery, **kw)
        outs.append(f"{nm}={ (cm==ct).float().mean().item():.3f}")
    # hard-input subset: elements where prior-only is WRONG — does true-model info live there?
    # (matched=exact=1 by construction; here measure how many 'hard' elements exist = the
    #  genuinely weight-dependent fraction the experiment could ever reward)
    hard_frac = (1.0 - s0_elem).mean().item()
    print(f"gain={gain}: S0={a_s0:.3f}  hard_frac(weight-dependent)={hard_frac:.3f}  "
          f"mismatch_f100[{'  '.join(outs)}]  (cap-adequate needs > S0)  ({time.time()-t0:.1f}s)",
          flush=True)
print(f"[done] {time.time()-t0:.1f}s", flush=True)
