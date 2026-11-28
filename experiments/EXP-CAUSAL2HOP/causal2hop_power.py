"""EXP-CAUSAL2HOP — power & feasibility for DISTINGUISHING the three models.

Uses DANDI-001075 (trials.npz) as the PILOT for noise/variability/clustering, and the
model-predicted fractional silencing effects (causal2hop_predict.py) as the effect sizes.
The discriminating contrast: TWIN predicts dC ~ 0; LDS/NULL predict dC ~ R (the full
A-evoked response at C). So the per-motif minimum detectable effect (MDE) on the
silencing drop dC must be < the predicted response magnitude R to tell the models apart.

Design: N animals x M motifs (repeated motifs within animal -> animal-level clustering).
Primary per-motif endpoint: dC = R_intact - R_silenced (ΔF/F), estimated across animals.
Noise model (pilot-estimated):
  * within-animal trial SD sigma_w ~ 0.09 ΔF/F (median), averaged over k trials/animal/cond.
  * between-animal SD of the response, sigma_b, and ICC for clustering.
"""
import json
from collections import defaultdict
import numpy as np

d = np.load("experiments/EXP-CELEGANS01/cache/trials.npz", allow_pickle=True)
stim, resp, animals, dff = d["stim"], d["resp"], d["animals"], d["dff"]
keep = np.array([r.strip() != "" for r in resp])
stim, resp, animals, dff = stim[keep], resp[keep], animals[keep], dff[keep]

pa = defaultdict(lambda: defaultdict(list))
for s, r, a, v in zip(stim, resp, animals, dff):
    pa[(s, r)][a].append(float(v))

# ---- pilot noise constants (from the data-wide estimates) ----
SIGMA_W = 0.09     # within-animal trial SD (median), ΔF/F
SIGMA_B = 0.045    # between-animal response SD (conservative: mean-ICC implied, >median 0.02)
ICC = 0.15         # between/total; conservative mid-estimate (median 0.066, mean 0.216)

pred = json.load(open("experiments/EXP-CAUSAL2HOP/predictions.json"))
motifs = pred["motifs"]

# response magnitude R at C: use measured |A->C| pooled response as the empirical anchor
# (honest: this is the across-identity pooled 2-hop response; the real same-animal R may differ)
def per_animal_R(A, C):
    dd = pa.get((A, C), {})
    vals = [np.mean(v) for v in dd.values()]
    return np.array(vals)

def power_for_motif(m, N_animals, k_trials=8, alpha=0.05):
    """Can N animals resolve dC=R (LDS/null) from dC=0 (twin) for this motif?
    Per-animal paired dC SE: two conditions (intact, silenced), each the mean of k trials
    plus animal-level response variability. Paired within animal cancels the between-animal
    mean, leaving within-animal measurement noise sqrt(2*sigma_w^2/k) plus a motif-level
    biological variability term. Across N animals the SE scales 1/sqrt(N)."""
    R = float(abs(m["meas_AC"]))
    # per-animal paired-difference SD: measurement (2 conds x k trials) + biological spread of f
    sd_meas = np.sqrt(2.0 * SIGMA_W**2 / k_trials)
    # biological: animal-to-animal spread in the drop itself ~ ICC-driven fraction of R
    sd_bio = np.sqrt(ICC) * max(R, 0.02)
    sd_pair = np.sqrt(sd_meas**2 + sd_bio**2)
    se_across = sd_pair / np.sqrt(N_animals)
    # z-test: detect dC = R against 0 (two-sided)
    z = R / se_across if se_across > 0 else np.inf
    from math import erf, sqrt
    def Phi(x): return 0.5 * (1 + erf(x / sqrt(2)))
    zc = 1.959964
    power = Phi(z - zc) + Phi(-z - zc)
    mde = zc * se_across  # smallest dC detectable at this N (approx, 50% power ~ zc*SE; 80% ~ 2.8*SE)
    mde80 = 2.80 * se_across
    return R, se_across, mde, mde80, power

# pick representative tier-1 (unique intermediate, well sampled) and tier-2 (hub) motifs
def is_tier1(m):
    tf = m["twin_frac"] if np.isfinite(m["twin_frac"]) else 0.0
    return (m["n_inter"] == 1 and m["lds_frac"] >= 0.8 and m["null_frac"] >= 0.8
            and abs(tf) < 0.1 and m["n_anim_AC"] >= 10)

def is_tier2(m):
    return (np.isfinite(m["lds_vs_null_gap"]) and m["lds_vs_null_gap"] >= 1.0
            and m["n_anim_AC"] >= 15)

t1 = sorted([m for m in motifs if is_tier1(m)], key=lambda x: -x["n_anim_AC"])
t2 = sorted([m for m in motifs if is_tier2(m)], key=lambda x: -x["n_anim_AC"])

print(f"pilot: sigma_w={SIGMA_W}, sigma_b={SIGMA_B}, ICC={ICC}")
print(f"\nTier-1 candidate motifs (unique intermediate): {len(t1)}")
print(f"Tier-2 candidate motifs (hub, LDS!=null): {len(t2)}")

print("\n--- PER-MOTIF POWER to resolve dC=R (LDS/null) vs 0 (twin), k=8 trials/cond ---")
for label, pool in [("TIER1", t1[:6]), ("TIER2", t2[:4])]:
    print(f"\n[{label}]  A->B->C      R(|measAC|)  anAC   N=10:pow  N=15:pow  N=20:pow   MDE80(N=15)")
    for m in pool:
        R, se, mde, mde80, _ = power_for_motif(m, 15)
        _, _, _, _, p10 = power_for_motif(m, 10)
        _, _, _, _, p15 = power_for_motif(m, 15)
        _, _, _, _, p20 = power_for_motif(m, 20)
        print(f"  {m['A']:>5}->{m['B']:>5}->{m['C']:>5}   {R:>8.3f}   {m['n_anim_AC']:>3}   "
              f"{p10:>7.2f}   {p15:>7.2f}   {p20:>7.2f}     {mde80:>7.3f}")

# aggregate: with M motifs per animal, the ACROSS-MOTIF discrimination (do LDS/null beat twin
# on average) pools M independent-ish per-motif contrasts -> design effect for clustering.
print("\n--- POOLED model-discrimination power (test mean fractional drop f>0.5 vs ~0) ---")
# Under LDS/null the per-motif f~1; under twin f~0. Pooling M motifs x N animals.
# Effective SE of mean f: within-motif f-SE / sqrt(N*M / DEFF), DEFF = 1+(M-1)*rho_motif.
sigma_f = 0.35   # across-animal SD of the estimated fractional drop (f) per motif (noise-driven)
rho_motif = 0.3  # correlation of f across motifs within an animal (shared animal state)
from math import erf, sqrt
def Phi(x): return 0.5 * (1 + erf(x / sqrt(2)))
for N in (10, 15, 20):
    for M in (5, 10, 15):
        deff = 1 + (M - 1) * rho_motif
        se = sigma_f / np.sqrt(N * M / deff)
        # discriminate f=1.0 (LDS/null) from f=0 (twin): midpoint test at 0.5, effect 0.5
        z = 0.5 / se
        power = Phi(z - 1.96)
        print(f"  N={N:>2} animals x M={M:>2} motifs: DEFF={deff:.1f}  SE(mean f)={se:.3f}  "
              f"power(discriminate f=1 vs 0)={power:.3f}")

# ============ FINAL consolidated pre-registered selection ============
# Require: (a) large inter-model divergence, (b) a DETECTABLE measured baseline response
# |meas_AC| >= 0.04 (so there IS a response to silence), (c) well-sampled (>=10 animals).
def score(m):
    R, se, mde, mde80, power = power_for_motif(m, 15)
    return power
print("\n\n================ RECOMMENDED PRE-REGISTERED MOTIF SET ================")
cand = [m for m in motifs if m["n_anim_AC"] >= 10 and abs(m["meas_AC"]) >= 0.04
        and np.isfinite(m["divergence"])]
# tier1 (twin vs struct): unique or few intermediates, lds&null>=0.8, twin~0
tier1 = [m for m in cand if m["n_inter"] <= 2 and m["lds_frac"] >= 0.8
         and m["null_frac"] >= 0.6 and abs(m["twin_frac"] if np.isfinite(m["twin_frac"]) else 0) < 0.15]
tier1 = sorted(tier1, key=lambda m: -(score(m) + 0.001*m["n_anim_AC"]))
seenB=set(); picked1=[]
for m in tier1:
    picked1.append(m)
    if len(picked1) >= 10: break
print(f"\nPRIMARY DISCRIMINATORS (twin dC~0  vs  LDS/null dC~R): {len(tier1)} candidates")
print(f"{'A':>6}->{'B':>6}->{'C':>6} {'nInt':>4} {'measR':>6} {'anAC':>4} {'twinF':>6} {'ldsF':>6} {'nullF':>6} {'pow@15':>6}")
for m in picked1:
    R,se,mde,mde80,p = power_for_motif(m,15)
    tf = m['twin_frac'] if np.isfinite(m['twin_frac']) else 0.0
    print(f"{m['A']:>6}->{m['B']:>6}->{m['C']:>6} {m['n_inter']:>4} {abs(m['meas_AC']):>6.3f} "
          f"{m['n_anim_AC']:>4} {tf:>6.3f} {m['lds_frac']:>6.3f} {m['null_frac']:>6.3f} {p:>6.2f}")

# tier2 (lds vs null): need detectable R AND lds!=null
tier2 = [m for m in cand if np.isfinite(m["lds_vs_null_gap"]) and m["lds_vs_null_gap"] >= 0.3]
tier2 = sorted(tier2, key=lambda m: -(score(m)*m["lds_vs_null_gap"]))
print(f"\nSECONDARY DISCRIMINATORS (LDS dynamical-share  vs  null structural-share), detectable R: {len(tier2)}")
print(f"{'A':>6}->{'B':>6}->{'C':>6} {'nInt':>4} {'measR':>6} {'anAC':>4} {'ldsF':>6} {'nullF':>6} {'L-vsN':>6} {'pow@15':>6}")
for m in tier2[:8]:
    R,se,mde,mde80,p = power_for_motif(m,15)
    print(f"{m['A']:>6}->{m['B']:>6}->{m['C']:>6} {m['n_inter']:>4} {abs(m['meas_AC']):>6.3f} "
          f"{m['n_anim_AC']:>4} {m['lds_frac']:>6.3f} {m['null_frac']:>6.3f} {m['lds_vs_null_gap']:>6.3f} {p:>6.2f}")
print(f"\nn candidates with detectable R (|measAC|>=0.04) & >=10 animals: {len(cand)} of {len(motifs)} feasible")
