"""Audit of the ARCH-RNN H3 null (agent finalize, 2026-11-27): does ANY reasonable smart
selection beat random? rnn_bench already shows FD-sensitivity (S4) AND the sensitivity-ORACLE
(S2) ~= random. Here add the most intuitive alternative heuristic: measure the LARGEST-|W|
edges (an oracle-structural 'measure the strong connections' strategy). If it ALSO ~= random,
the H3 null is robust across selection criteria. Reuses rnn_bench machinery. NOT biological."""
import time, torch
import rnn_bench as R
import sim_rnn
t0 = time.time()
DEV = "cuda:0"
MODEL_MIS = {"k": 0.6, "tau": sim_rnn.TAU * 1.5}
f = 0.25
print(f"H3 audit: largest-|W| vs random vs FD-sensitivity-oracle at f={f}, mismatched model", flush=True)
for seed in [0, 1, 2]:
    p = sim_rnn.draw_rnn_params(R.B, n_neurons=R.N, seed=seed, regime="decision",
                                device=DEV, gain=1.5)
    W, mask, sign, b, w_out = p.W, p.mask, p.sign, p.b, p.w_out
    gtr = torch.Generator(device="cpu").manual_seed(100 + seed)
    gte = torch.Generator(device="cpu").manual_seed(500 + seed)
    train_batt = (2.0 * torch.randn(R.K_TRAIN, R.N, generator=gtr)).to(DEV)
    test_batt = (2.0 * torch.randn(R.K_TEST, R.N, generator=gte)).to(DEV)
    true_mag = W.abs()
    prior_mag = (true_mag * mask).sum(dim=(1, 2)) / mask.sum(dim=(1, 2)).clamp_min(1)
    prior_mag = prior_mag.view(R.B, 1, 1) * torch.ones_like(W)
    # true TEST choices + valid (non-invariant) circuits
    ct = R.choices(W, b, w_out, test_batt, R.FIT_FP if hasattr(R, 'FIT_FP') else 120, k=1.0)
    valid = ~((ct == ct[:, :1]).all(dim=1))
    # build TRAIN target (true activity) for the fit
    xf_tr = R.fp_batch(W, b, train_batt, 400, k=1.0)
    train_target_r = torch.tanh(xf_tr)
    def recon_A(measured_mask):
        mag = R.reconstruct_fit(W, mask, sign, b, measured_mask, prior_mag,
                                train_target_r, train_batt, MODEL_MIS)
        Wr = R.assemble_W(sign, mask, mag)
        cr = R.choices(Wr, b, w_out, test_batt, 400, k=MODEL_MIS["k"], tau=MODEL_MIS["tau"])
        return R.match_rows(cr, ct)[valid]
    # strategies
    grand = torch.Generator().manual_seed(seed + 11)
    rand_scores = torch.rand(mask.shape, generator=grand).to(DEV)
    m_rand = R.topk_existing(rand_scores, mask, f)
    m_big = R.topk_existing(true_mag * mask, mask, f)          # largest-|W| (oracle-structural)
    a_rand = recon_A(m_rand); a_big = recon_A(m_big)
    margin = (a_big - a_rand)
    import math
    sd = margin.std().item() / math.sqrt(max(1, margin.numel()))
    print(f"seed={seed} nvalid={int(valid.sum())}  random={a_rand.mean():.3f}  "
          f"largest|W|={a_big.mean():.3f}  margin={margin.mean():.4f} +-{1.96*sd:.4f}  "
          f"({time.time()-t0:.1f}s)", flush=True)
print(f"[done] {time.time()-t0:.1f}s", flush=True)
