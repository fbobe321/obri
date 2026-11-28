"""Smoke + invariant tests for B1-FEAS (CPU-only, fast). Run:
  external/venv-eworm/bin/python validation/b1_feasibility/test_b1_feasibility.py
Does NOT touch the frozen receptor-sign run; reads the DANDI cache READ-ONLY."""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import calibrate_noise as C
import realistic_sizing as R

FAILS = []


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        FAILS.append(name)


# 1. noise<->reliability map is a correct inverse (rho = 1/(1+noise^2)).
for rho in (0.2, 0.5, 0.9):
    noise = C.noise_from_rho(rho)
    check(f"noise_from_rho inverse rho={rho}", abs(1.0 / (1.0 + noise ** 2) - rho) < 1e-9)

# 2. Spearman-Brown doubling increases reliability and is bounded in (0,1).
sb = C.spearman_brown(0.4, parts=0.5)
check("spearman_brown doubles up", 0.4 < sb < 1.0)

# 3. Two-level decomposition reproduces BOTH measured anchors (intra 0.61, across 0.11).
alpha, nu = R.ALPHA, R.NU
intra1 = (1 + alpha) / (1 + alpha + nu)
across1 = 1.0 / (1 + alpha + nu)
check("two-level reproduces intra single-trial ~0.61", abs(intra1 - 0.61) < 0.02)
check("two-level reproduces across single-trial ~0.11", abs(across1 - 0.11) < 0.02)
# across-animal ceiling (k->inf) stays well below intra ceiling -> idiosyncrasy-limited
check("across ceiling (k->inf) < 0.25", 1.0 / (1 + alpha) < 0.25)

# 4. add_noise: across-regime variance strictly exceeds same-regime (idiosyncrasy term adds).
rng = np.random.default_rng(0)
truth = rng.standard_normal((20, 50)).astype(np.float32)
sv = float(truth.var())
v_same = (R.add_noise(truth, "same", 8, np.random.default_rng(1), sv) - truth).var()
v_acro = (R.add_noise(truth, "across", 8, np.random.default_rng(1), sv) - truth).var()
check("across-regime adds idiosyncrasy variance", v_acro > v_same)

# 5. per-id amp-Spearman: identical fields -> ~1.0; shuffled -> lower.
ridx = [np.arange(50) for _ in range(20)]
s_self = np.nanmean(R._per_id_scores(truth, truth, ridx))
check("amp-Spearman self ~ 1.0", s_self > 0.99)

# 6. noise-ceiling sizing returns sane pair counts (more pairs for tighter CI).
nc = R.noise_ceiling_sizing()
p = nc["pairs_for_corr_CI"]
check("tighter CI needs more pairs", p["half_width_0.03"] > p["half_width_0.1"])

print("\n" + ("ALL PASS" if not FAILS else f"{len(FAILS)} FAILURES: {FAILS}"))
sys.exit(1 if FAILS else 0)
