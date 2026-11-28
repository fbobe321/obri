r"""EXP-PL09 — a UNIFIED local plasticity rule: magnitude/receptor sign split (Davidson/
Yamada) COMPOSED with an STDP-like pre/post TIMING kernel (the mechanism PL08 found
NECESSARY for Handler's across-zero timing->sign reversal).

MOTIVATION (PL08, docs/research/PL08_TIMING_SIGN.md). PL08 showed the v2.1
``magnitude_dependent`` rule CANNOT reproduce Handler 2019's timing-dependent SIGN: its
sign is set by the local Ca magnitude vs theta (+ receptor hook), which is ORTHOGONAL to
odor<->DA timing, and its single odor-driven eligibility trace is ZERO for DA-before-odor,
so the reverse side is structurally silent -> no forward/reverse reversal. PL08 concluded a
timing->sign mechanism is NECESSARY and that ONLY a rule carrying BOTH a pre trace AND a
post trace (STDP-like) can give the across-zero reversal (DA-before-odor still leaves a
trace that signs the update when odor arrives).

THIS MODULE adds exactly that mechanism, WITHOUT editing ``plastic_synapse.py``. The unified
rule is a read-only SUBCLASS of the v2.1 candidate ``MagnitudeDependentSynapse`` (reusing its
Ca/eligibility state, local_sign, soft bounds and trace machinery verbatim) that overrides
ONLY ``step`` to compose two factors in ONE Delta_g update:

    u_ij = T_ij * rec_j * s_ij                 (EFFECTIVE signed drive; PL12 valence-aware bound)
    Delta_g_ij = eta * [ u_pos_ij (g_max - g_ij) - u_neg_ij (g_ij - g_min) ]
                        \_______/   \__________/   \________/
                     TIMING*RECEPTOR*MAGNITUDE     the bound follows the EFFECTIVE sign of the
                     drive u (so aversive rec=-1 self-limits at g_min, not g_max -- PL11 S3 fix)
                     (signs &   (cAMP/cGMP          (Davidson: strong bouton -> s_neg -> depress;
                      gates the   pathway sign,      weak bouton -> s_pos -> potentiate), from the
                      eligibility) Yamada)           local Ca proxy vs theta (REUSED, read-only)

BIOLOGICALLY-MOTIVATED COMPOSITION (documented, not fit).
  * The TIMING kernel ``T_ij`` is an online STDP-style pre/post coincidence built from TWO
    traces: the module's odor (pre) trace ``x_pre`` and a NEW dopamine trace ``y_da`` (DA is
    the instructive post channel -- Handler's instructive signal IS dopamine, so this is a
    biologically natural mapping, not the arbitrary "DA->post" of PL08's STDP probe):

        T_ij = A+ * x_pre_i * da_j      (odor-before-DA: forward, odor->DA) -> POSITIVE
             - A- * pre_i   * y_da_j     (DA-before-odor: reverse, DA->odor) -> NEGATIVE

    With A+ >= A- the forward AND coincident windows give T>0 while the reverse window gives
    T<0, crossing zero just below delay 0. T is intrinsically DA-GATED (every term carries a
    dopamine factor -- current ``da`` or its trace ``y_da``) and scales with DA amplitude, so
    it PLAYS THE ROLE OF the eligibility*dopamine product e*d of the three-factor form, but
    now SIGNED by timing. This is the pre+post structure PL08 identified as necessary.
  * The RECEPTOR hook ``rec_j`` (set_receptor_mod; Stahl/Handler's "distinct DA receptors ->
    opposing plasticity") carries the SECOND-MESSENGER pathway sign (Yamada cAMP->LTD /
    cGMP->LTP), exactly as PL03 used it. ENCODED biological input, not predicted.
  * The MAGNITUDE bracket (s_pos/s_neg from the reused ``local_sign``) carries the Davidson
    strong-depress / weak-potentiate WITHIN-bouton split, exactly as PL02/PL03/PL05.

WHY IT COMPOSES (the key observation). Yamada (PL03) and Davidson (PL02) used COINCIDENT /
forward (odor->DA) pairing: there T>0, so the unified rule REDUCES to the magnitude/receptor
candidate and inherits its LTD fit + held-out LTP PPR direction + bidirectional split
unchanged. Handler (PL08) VARIED the timing: there the signed T flips on the reverse side,
adding the across-zero reversal the v2.1 rule lacked. The two biological axes therefore live
on different parts of the SAME timing axis and the one rule covers both -- UNLESS the
coincidence/stability invariants break, which PL09's runner tests honestly.

ENCODED vs PREDICTED (explicit, as PL03/PL08).
  * PREDICTED (non-circular): the timing-kernel SHAPE that gives Handler's across-zero
    reversal (an intrinsic antisymmetry of the pre/post kernel, not fit to Handler points);
    and the held-out Yamada cGMP/LTP PPR DIRECTION (from the LTD-only release coupling).
  * ENCODED (biological input, not predicted): the receptor/valence SIGN of each arm
    (cAMP->LTD, cGMP->LTP), and the DIRECTION convention of the timing kernel (which side
    potentiates -- the A+/A- sign + the DA->post mapping). Stated, never hidden.

SAFEGUARDS (S4.4). Observation (Ca/ACh/EPSC/PPR) stays in the SEPARATE observation/release
models (ObservationModel in plastic_synapse.py; ReleaseModel in EXP-PL03/synapse_ppr.py).
This module only changes the synapse-local GAIN g. No human->fly transfer. Dopamine is a
GATING third factor, not universal reward. Evidence class = synthetic_validation;
e3_biological = not_evaluable (Handler plot-only, Yamada summary N=5-7; audit 12b151c).

STRICT: NEW file; ``plastic_synapse.py`` and all PL0x files are reused READ-ONLY (never
edited). A PL09 test asserts that at forward/coincident timing the unified rule's sign
behaviour matches the intact magnitude_dependent candidate (no silent regression).
"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass

import numpy as np

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from projectv.circuits.plastic_synapse import (  # noqa: E402  (READ-ONLY reuse)
    MagnitudeDependentSynapse,
    PlasticityParams,
)


@dataclass
class TimingParams:
    """Documented, plausible defaults for the added STDP-like timing kernel (NOT fit).

    A_plus >= A_minus so the forward (odor->DA) AND coincident windows give a POSITIVE
    timing factor (the unified rule then reduces to the magnitude/receptor candidate for the
    Yamada/Davidson coincident protocols), while the reverse (DA->odor) window gives a
    NEGATIVE factor -> Handler's across-zero reversal. The A_plus dominance (A+ > A-) makes
    the coincident drive strong and positive (so the magnitude/receptor machinery, not the
    timing dip at delay 0, sets the Yamada/Davidson sign); its exact value is the direction
    convention + relative-window-strength -- an ENCODED representational choice, flagged in
    the report (as PL08's STDP direction was)."""
    A_plus: float = 0.60      # odor-before-DA (forward) timing amplitude
    A_minus: float = 0.20     # DA-before-odor (reverse) timing amplitude
    tau_pre: float = 6.0      # odor (pre) trace decay used by the kernel (= base tau_plus)
    tau_da: float = 6.0       # dopamine (instructive post) trace decay


class UnifiedPlasticityRule(MagnitudeDependentSynapse):
    """v2.1 magnitude/receptor three-factor (reused) + an STDP-like pre/post TIMING kernel,
    composed in one Delta_g update. See module docstring for the biology and the
    encoded-vs-predicted split. Only ``step`` is overridden; all state/soft-bound/Ca/sign
    machinery is inherited READ-ONLY from ``MagnitudeDependentSynapse``."""

    name = "unified"
    da_gated = True
    bidirectional = True

    def __init__(self, w0, bouton_strength, params: PlasticityParams | None = None,
                 timing: TimingParams | None = None):
        self._timing = timing or TimingParams()
        super().__init__(w0, bouton_strength, params)  # calls reset() -> inits y_da

    # ---- state: add a dopamine (instructive post) trace alongside the reused traces ----
    def reset(self):
        super().reset()
        # NEW local trace: dopamine ("post") trace for the timing kernel. Kept here (not an
        # edit to the base module). Mirrors the base y_post form but driven by DA, so the
        # kernel has BOTH a pre trace (x_pre) and a post trace (y_da) -- the pre+post
        # structure PL08 found necessary for the across-zero reversal.
        self.y_da = np.zeros(self.n_post, dtype=np.float64)

    def timing_factor(self, pre, da):
        """Signed, DA-gated STDP-like timing factor T_ij (n_pre x n_post).

        POSITIVE for odor-before-DA (forward) and coincident pairing; NEGATIVE for
        DA-before-odor (reverse). Uses the reused odor trace ``x_pre`` and the local
        dopamine trace ``y_da``. Both terms carry a dopamine factor -> DA-gated and graded."""
        t = self._timing
        pre = np.asarray(pre, dtype=np.float64)
        da = np.asarray(da, dtype=np.float64)
        ltp = t.A_plus * np.outer(self.x_pre, da)     # odor trace meets DA now  -> forward +
        ltd = t.A_minus * np.outer(pre, self.y_da)    # odor now meets DA trace  -> reverse  -
        return ltp - ltd

    def step(self, pre, post, da, dt: float = 1.0):
        # reuse the base LOCAL trace updates (a_pre, ca, x_pre, y_post); post is unused by
        # this rule's update (the instructive signal is dopamine, tracked as y_da below).
        pre, post = self._update_traces(pre, post, dt)
        da = np.asarray(da, dtype=np.float64)
        # NEW dopamine (post) trace update (local, same leaky-integrator form as the base
        # traces); not an edit to plastic_synapse.py.
        self.y_da += dt * (-self.y_da / self._timing.tau_da) + da

        # (1) TIMING factor: signs + gates the eligibility (forward +, reverse -, DA-gated).
        T = self.timing_factor(pre, da)                       # (n_pre, n_post)
        # (2) MAGNITUDE within-bouton split (reused local_sign from the Ca proxy).
        s = self.local_sign()                                  # (n_pre, n_post)
        # (3) RECEPTOR/second-messenger pathway sign (cAMP/cGMP; Yamada), per compartment.
        rec = self.receptor_mod[None, :]                       # (1, n_post)

        # --- VALENCE-AWARE soft bound (PL12 fix; mirrors plastic_synapse.MagnitudeDependent) ----
        # The EFFECTIVE signed drive is  u = T * rec * s  (timing * receptor sign * magnitude
        # split). The bound each arm approaches must follow the EFFECTIVE sign of u, not the raw
        # s_pos/s_neg split: a net-potentiating drive (u>0) self-limits toward g_max, a
        # net-depressing drive (u<0) toward g_min -- for ANY sign of rec and T. Previously the
        # bracket s_pos*(g_max-g) - s_neg*(g-g_min) was multiplied by T*rec, so a negative receptor
        # sign (aversive) inverted the bound: the depression drive approached g_max (no floor) ->
        # hard-pin at the clip (PL11 S3). ONLY the bound-approach changes here; the timing kernel,
        # the Davidson magnitude split, the receptor hook and DA-gating are all UNCHANGED, and the
        # net per-synapse direction of Delta_g is identical. At the forward/coincident pairing used
        # by PL03/PL05/PL09 (T>0, g near naive) this reduces to the previous bracket.
        u = T * rec * s
        u_pos = np.clip(u, 0.0, None)                          # net potentiation -> approach g_max
        u_neg = np.clip(-u, 0.0, None)                         # net depression  -> approach g_min
        dg = self.p.eta * (u_pos * (self.p.g_max - self.g) - u_neg * (self.g - self.p.g_min))
        self.g += dt * dg
        self._bounded()


def make_unified(w0, bouton_strength, params: PlasticityParams | None = None,
                 timing: TimingParams | None = None) -> UnifiedPlasticityRule:
    """Factory mirroring plastic_synapse.make_rule for the unified rule."""
    return UnifiedPlasticityRule(w0, bouton_strength, params, timing)
