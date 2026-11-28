"""Clean, deterministic F2 verification (agent takeover, 2026-11-27).

Answers three questions the owner's bounded-redesign GO requires, on ONE shared
precomp, tiny CPU cfg so it runs fast and deterministically:

  Q1 (leak?)  mismatched S0 f=0  vs  S4 f=0  -> est_in identical? A identical?
              (code analysis says they MUST be identical; verify empirically)
  Q2 (matched ceiling)  matched S1 f=100 A ~ 1.0 ?
  Q3 (clean mismatch capacity)  mismatched S1 f=100 A_osc over oscillating GT >= 0.50 ?

NOT a GPU job. NOT biological. Verification only.
"""
import sys, time, dataclasses
import torch
torch.manual_seed(0)
import harness, reconstruct, strategies, measurement
from reconstruct import FitConfig
from firewall import build_context

t0 = time.time()
# tiny but non-trivial: enough circuits to see oscillating GT, short sims
CFG = FitConfig(mode="FIT", n_fit_steps=8, lr=0.05, T_fit=300.0, dt_fit=0.05,
                T_score=800.0, dt_score=0.05, record_stride_ms=1.0)
SEED = 0
N_CIRC = 8
DEV = "cuda:0"

pc = harness.prepare_circuits(seed=SEED, n_circuits=N_CIRC, n_neurons=3,
                              regime="pyloric", device=DEV, cfg=CFG)
print(f"[prep] {time.time()-t0:.1f}s  gt_test_osc_frac="
      f"{float(pc['true_read']['oscillating'].float().mean()):.3f}")

def cksum(t):
    return float(t.double().abs().sum().item())

# --- Q1: mismatched S0 f=0 vs S4 f=0, checking shared-state + est_in + A ---
pri_before = cksum(pc["priors_edges"])
val_before = cksum(pc["extracted"]["values"])
gchem_before = cksum(pc["template"].g_chem)

def est_in_for(strategy, f):
    """Replicate harness selection+build_estimate to capture est BEFORE reconstruct."""
    template = pc["template"]; extracted = pc["extracted"]
    names = pc["names"]; edge_pairs = pc["edge_pairs"]
    priors_edges = pc["priors_edges"]; prior_tmpl = pc["prior_tmpl"]
    adjacency = (template.chem_mask + template.gap_mask > 0).float().cpu()
    meta = {"n_neurons": 3, "n_circuits": N_CIRC, "noise": "none",
            "n_candidate_edges": edge_pairs.shape[0]}
    empty = measurement.reveal_edges(extracted, torch.zeros(
        N_CIRC, edge_pairs.shape[0], dtype=torch.bool), noise="none", seed=SEED)
    is_oracle = strategy in strategies.ORACLE_STRATEGIES
    tmpl_for_sel = template if is_oracle else prior_tmpl
    ctx = build_context(extracted=extracted, measured=empty, priors=priors_edges,
                        train_responses={"V": pc["train_target_V"], "note": "t"},
                        adjacency=adjacency, meta=meta, oracle=is_oracle)
    ctx.get_structure()["template"] = tmpl_for_sel
    sel = strategies.REGISTRY[strategy](ctx, f, seed=SEED)
    measured = measurement.reveal_edges(extracted, sel["mask"], noise="none", seed=SEED)
    est = reconstruct.build_estimate(priors_edges, measured)
    return est, int(sel["n_selection_sims"]), int(sel["mask"].sum())

est_s0, ns0, m0 = est_in_for("S0", 0.0)
est_s4, ns4, m4 = est_in_for("S4", 0.0)
print(f"[Q1] shared-state unchanged after S4 probing: "
      f"priors={cksum(pc['priors_edges'])==pri_before} "
      f"values={cksum(pc['extracted']['values'])==val_before} "
      f"gchem={cksum(pc['template'].g_chem)==gchem_before}")
print(f"[Q1] S0 sel_sims={ns0} measured={m0} | S4 sel_sims={ns4} measured={m4}")
print(f"[Q1] est_in identical (S0 vs S4 at f=0): "
      f"{torch.equal(est_s0, est_s4)}  (max|diff|={ (est_s0-est_s4).abs().max().item():.2e})")

# now the full run_cell A for both (deterministic)
r_s0 = harness.run_cell(strategy="S0", budget_frac=0.0, model="mismatched",
                        seed=SEED, n_circuits=N_CIRC, cfg=CFG, device=DEV, precomp=pc)
r_s4 = harness.run_cell(strategy="S4", budget_frac=0.0, model="mismatched",
                        seed=SEED, n_circuits=N_CIRC, cfg=CFG, device=DEV, precomp=pc)
print(f"[Q1] mismatched A_mean  S0={r_s0['A_mean']:.4f}  S4={r_s4['A_mean']:.4f}  "
      f"-> LEAK={'NO' if abs(r_s0['A_mean']-r_s4['A_mean'])<1e-6 else 'YES'}  "
      f"({time.time()-t0:.1f}s)")

# --- Q2: matched S1 f=100 ceiling ---
r_m = harness.run_cell(strategy="S1", budget_frac=1.0, model="matched",
                       seed=SEED, n_circuits=N_CIRC, cfg=CFG, device=DEV, precomp=pc)
print(f"[Q2] matched S1 f=100 A_mean={r_m['A_mean']:.4f}  ({time.time()-t0:.1f}s)")

# --- Q3: clean mismatch capacity, S1 f=100, A over OSCILLATING GT only ---
r_mm = harness.run_cell(strategy="S1", budget_frac=1.0, model="mismatched",
                        seed=SEED, n_circuits=N_CIRC, cfg=CFG, device=DEV, precomp=pc)
A = torch.tensor(r_mm["per_circuit"]["A"])
gt_osc = torch.tensor(r_mm["per_circuit"]["gt_osc"]).bool()
A_osc = float(A[gt_osc].mean()) if gt_osc.any() else float("nan")
print(f"[Q3] mismatched S1 f=100  A_mean={r_mm['A_mean']:.4f}  "
      f"A_over_oscillating_GT={A_osc:.4f}  (n_osc={int(gt_osc.sum())}/{N_CIRC})  "
      f"floor={reconstruct.T_FLOOR}  PASS={A_osc>=reconstruct.T_FLOOR}")
print(f"[done] {time.time()-t0:.1f}s")
