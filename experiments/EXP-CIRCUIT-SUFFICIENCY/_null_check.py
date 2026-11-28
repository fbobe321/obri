"""Null-corrected re-anchoring of the F2 functional metric (agent, 2026-11-27),
per the independent review's NO-GO. The review showed (seed 0) a WRONG-CIRCUIT NULL
scores 0.688 > committed mismatched 0.637 and clears the 0.50 floor, i.e. the metric
is non-discriminative. Confirm across seeds 0/1/2. Cheap: nulls need only true_read.

For each seed: over OSCILLATING GT circuits, compute score_functional of
  (a) true-vs-true (sanity, =1.0)
  (b) wrong-circuit null: rec = a DERANGEMENT of other oscillating circuits' TRUE readouts
  (c) shuffled-phase null: rec = true but phase_rel_cell0 permuted across oscillating circuits
Compare to the already-measured matched(f100) and mismatched(f100) A_over_oscGT.
NOT biological."""
import time, torch
import harness, reconstruct
from reconstruct import FitConfig, score_functional
t0 = time.time()
CFG = FitConfig()
N_CIRC, DEV = 16, "cuda:0"
# already-measured A_over_oscGT from BENCHMARK_VALIDATION (committed)
MEAS = {0: (1.000, 0.637), 1: (0.956, 0.681), 2: (1.000, 0.740)}  # (matched, mismatched)

def sub_readout(r, idx):
    return {"oscillating": r["oscillating"][idx], "network_period_ms": r["network_period_ms"][idx],
            "duty_cycle": r["duty_cycle"][idx], "phase_rel_cell0": r["phase_rel_cell0"][idx]}

def derangement(n, g):
    while True:
        p = torch.randperm(n, generator=g)
        if n < 2 or (p != torch.arange(n)).all():
            return p

for seed in [0, 1, 2]:
    pc = harness.prepare_circuits(seed=seed, n_circuits=N_CIRC, n_neurons=3,
                                  regime="pyloric", device=DEV, cfg=CFG)
    tr = pc["true_read"]
    osc = tr["oscillating"].bool()
    idx = torch.nonzero(osc).flatten()
    no = idx.numel()
    g = torch.Generator().manual_seed(100 + seed)
    # (a) true vs true, over oscillating
    a_true = float(torch.tensor(score_functional(tr, tr)["A"])[osc].mean())
    # (b) wrong-circuit null: rec = derangement of oscillating circuits mapped back
    perm = idx[derangement(no, g)]
    full_perm = torch.arange(N_CIRC); full_perm[idx] = perm
    rec_wrong = sub_readout(tr, full_perm)
    a_wrong = float(torch.tensor(score_functional(rec_wrong, tr)["A"])[osc].mean())
    # (c) shuffled-phase null: rec = true but phase rows permuted among oscillating
    rec_ph = {k: (v.clone() if torch.is_tensor(v) else v) for k, v in tr.items()}
    rec_ph["phase_rel_cell0"] = tr["phase_rel_cell0"].clone()
    rec_ph["phase_rel_cell0"][idx] = tr["phase_rel_cell0"][idx][derangement(no, g)]
    a_phase = float(torch.tensor(score_functional(rec_ph, tr)["A"])[osc].mean())
    m, mm = MEAS[seed]
    print(f"seed={seed} n_osc={no}  matched={m:.3f}  MISMATCHED={mm:.3f}  "
          f"|| null_wrongcircuit={a_wrong:.3f}  null_shuffphase={a_phase:.3f}  "
          f"(true-vs-true={a_true:.3f})  mismatch_beats_null={mm>max(a_wrong,a_phase)}  "
          f"({time.time()-t0:.1f}s)", flush=True)
print(f"[done] {time.time()-t0:.1f}s", flush=True)
