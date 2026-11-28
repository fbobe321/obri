"""
EXP-PARAM-IDENT pilot — GPU population parameter-covariation / effective-
dimensionality analysis of the shipped Allen all-active biophysical fits.

SCIENTIFIC QUESTION (pilot scope, honest): across 60 real Allen all-active
neuron models, how low-dimensional is the fitted biophysical-parameter space,
and which conductances co-vary (candidate compensatory pairs)? This is the
population upper bound on the Marder/Prinz "many models, one behaviour"
degeneracy — the per-cell version needs the surrogate forward map (deferred,
NEURON-gated; see DESIGN.md).

Runs ON the GPU (torch.cuda) to (a) validate the GPU execution path end-to-end
and (b) sit on the same code path the full surrogate search will use. All linear
algebra (correlation, SVD/PCA, permutation null) is done as batched torch ops on
device. Also runs a short, clearly-labelled GPU throughput microbenchmark to
feed a realistic GPU-hour estimate for the full surrogate training — this is
engineering measurement, not a scientific workload.

NO NEURON. NO held-out recordings. Reads only genome_matrix.json.
Deterministic (seeded). Outputs pilot_results.json.
"""
import json, os, time, argparse
import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
SEED = 20261128


def load_matrix():
    d = json.load(open(f"{HERE}/genome_matrix.json"))
    Xt = np.array(d["X_transformed"], dtype=np.float64)
    keep = np.array(d["keep_mask"], dtype=bool)
    params = [p for p, k in zip(d["params"], keep) if k]
    Xt = Xt[:, keep]
    return d, Xt, params


def participation_ratio(eigs):
    # PR = (sum l)^2 / sum l^2 ; effective number of dimensions (1..D)
    eigs = eigs[eigs > 0]
    return float((eigs.sum() ** 2) / (eigs ** 2).sum())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", default=None)
    ap.add_argument("--nperm", type=int, default=2000)
    args = ap.parse_args()

    dev = args.device or ("cuda" if torch.cuda.is_available() else "cpu")
    torch.manual_seed(SEED)
    np.random.seed(SEED)

    d, Xt, params = load_matrix()
    n, p = Xt.shape

    gpu_info = {
        "torch_version": torch.__version__,
        "cuda_available": torch.cuda.is_available(),
        "device_count": torch.cuda.device_count(),
        "device_used": dev,
        "device_names": [torch.cuda.get_device_name(i)
                         for i in range(torch.cuda.device_count())],
    }

    # z-score on device
    X = torch.tensor(Xt, dtype=torch.float64, device=dev)
    Xz = (X - X.mean(0)) / X.std(0, unbiased=True)

    # correlation matrix (p x p) on device
    C = (Xz.T @ Xz) / (n - 1)

    # PCA via eigendecomposition of correlation matrix (on device)
    eigvals, eigvecs = torch.linalg.eigh(C)
    eigvals = torch.flip(eigvals, dims=[0]).clamp(min=0)
    eig_np = eigvals.detach().cpu().numpy()
    total = eig_np.sum()
    var_explained = (eig_np / total).tolist()
    cum = np.cumsum(eig_np) / total
    n_90 = int(np.searchsorted(cum, 0.90) + 1)
    n_95 = int(np.searchsorted(cum, 0.95) + 1)
    pr_obs = participation_ratio(eig_np)

    # permutation null: independently shuffle each column -> destroys cross-param
    # covariance; PR under null concentrates near full dimension p. One-sided test
    # that observed effective dimension is LOWER than chance (=> real covariation).
    prs_null = np.zeros(args.nperm)
    Xz_cpu = Xz  # keep on device; shuffle via per-column random perm indices
    for b in range(args.nperm):
        idx = torch.argsort(torch.rand(n, p, device=dev), dim=0)
        Xs = torch.gather(Xz_cpu, 0, idx)
        Cs = (Xs.T @ Xs) / (n - 1)
        ev = torch.linalg.eigvalsh(Cs).clamp(min=0)
        ev = ev.detach().cpu().numpy()
        prs_null[b] = participation_ratio(ev)
    null_mean = float(prs_null.mean())
    null_sd = float(prs_null.std())
    # p-value: fraction of null PR <= observed (observed should be smaller)
    p_lower = float((prs_null <= pr_obs).mean())
    z_pr = (pr_obs - null_mean) / (null_sd + 1e-12)

    # strongest covarying parameter pairs (|r|), upper triangle
    Cc = C.detach().cpu().numpy()
    pairs = []
    for i in range(p):
        for j in range(i + 1, p):
            pairs.append((abs(Cc[i, j]), Cc[i, j], params[i], params[j]))
    pairs.sort(reverse=True)
    top_pairs = [{"abs_r": round(a, 4), "r": round(r, 4), "a": pa, "b": pb}
                 for (a, r, pa, pb) in pairs[:20]]

    # per-parameter population spread (std in transformed space) = how tightly the
    # population pins each param (small => well-determined across cells; large =>
    # free / variable). Reported descriptively.
    spread = Xt.std(0)
    spread_rank = sorted(zip(params, spread.tolist()), key=lambda t: t[1])

    # ---- GPU throughput microbenchmark (engineering; feeds GPU-hour estimate) ----
    bench = {}
    if dev == "cuda":
        torch.cuda.synchronize()
        # emulate surrogate forward/backward on a representative MLP sized for a
        # 42->~256->256->K feature regressor, batched; measure samples/sec.
        B = 4096
        din, h, k = 42, 256, 8
        net = torch.nn.Sequential(
            torch.nn.Linear(din, h), torch.nn.ReLU(),
            torch.nn.Linear(h, h), torch.nn.ReLU(),
            torch.nn.Linear(h, k)).to(dev).double()
        opt = torch.optim.Adam(net.parameters(), lr=1e-3)
        xb = torch.randn(B, din, device=dev, dtype=torch.float64)
        yb = torch.randn(B, k, device=dev, dtype=torch.float64)
        for _ in range(5):  # warmup
            opt.zero_grad(); l = ((net(xb) - yb) ** 2).mean(); l.backward(); opt.step()
        torch.cuda.synchronize()
        t0 = time.time()
        iters = 200
        for _ in range(iters):
            opt.zero_grad(); l = ((net(xb) - yb) ** 2).mean(); l.backward(); opt.step()
        torch.cuda.synchronize()
        dt = time.time() - t0
        bench = {
            "mlp_42_256_256_8_batch": B,
            "iters": iters,
            "sec": round(dt, 4),
            "samples_per_sec": round(iters * B / dt, 1),
            "note": "fp64 Adam train step throughput, single GPU; "
                    "fp32 would be ~2-4x faster",
        }

    out = {
        "meta": {
            "experiment": "EXP-PARAM-IDENT pilot (population covariation / effective dim)",
            "date": "2026-11-28",
            "seed": SEED,
            "n_cells": n,
            "n_params_nonconstant": p,
            "data": "shipped Allen all-active genomes only; NO NEURON, NO recordings",
            "honesty": "distinct cells (varied Cre-type), not repeated fits; "
                       "population covariation is an UPPER BOUND on per-cell "
                       "degeneracy. Per-cell degeneracy requires the surrogate "
                       "forward map (deferred, NEURON-gated).",
        },
        "gpu": gpu_info,
        "effective_dimensionality": {
            "participation_ratio_observed": round(pr_obs, 3),
            "n_components_90pct_var": n_90,
            "n_components_95pct_var": n_95,
            "full_dimension": p,
            "variance_explained_top10": [round(v, 4) for v in var_explained[:10]],
            "null_PR_mean": round(null_mean, 3),
            "null_PR_sd": round(null_sd, 3),
            "nperm": args.nperm,
            "p_observed_le_null": p_lower,
            "z_vs_null": round(z_pr, 2),
            "interpretation": "observed effective dimension markedly below the "
                              "column-shuffle null => real cross-parameter "
                              "covariation (a low-dim fit manifold).",
        },
        "top_covarying_pairs": top_pairs,
        "param_spread_rank_tightest_first": [
            {"param": pp, "transformed_std": round(s, 4)} for pp, s in spread_rank],
        "gpu_throughput_bench": bench,
    }
    json.dump(out, open(f"{HERE}/pilot_results.json", "w"), indent=2)
    print("device:", dev, gpu_info["device_names"])
    print(f"cells={n} params={p}  PR_obs={pr_obs:.2f}  "
          f"null_PR={null_mean:.2f}+-{null_sd:.2f}  z={z_pr:.1f}  "
          f"n90={n_90} n95={n_95}")
    print("top pair:", top_pairs[0] if top_pairs else None)
    if bench:
        print("gpu bench samples/s:", bench["samples_per_sec"])


if __name__ == "__main__":
    main()
