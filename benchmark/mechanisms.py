"""Modular biological-mechanism interface for the SHD SNN benchmark.

PURPOSE (PRD Sec. 2, Sec. 4): make it possible to enable/disable/swap biological
synaptic mechanisms WITHOUT rewriting the benchmark. A mechanism is applied at the
*presynaptic* interface of a spiking layer: given the presynaptic spike tensor at
one time step (batch, n_pre), it returns a (possibly) modulated presynaptic signal
of the same shape, while maintaining its own per-synapse dynamic state.

    effective_pre[t] = mechanism.apply(pre_spikes[t])   # shape preserved
    current[t]       = effective_pre[t] @ W             # unchanged downstream

Phase A ships ONLY:
  - SynapticMechanism (base class / contract),
  - IdentityMechanism  == B0 no-op (STRICT: returns the input tensor object),
  - StochasticReleaseStub == a minimal B1-style toggle used ONLY for a smoke test
    (a few steps), NOT trained or evaluated.

Phase B/C mechanisms (B1 probabilistic release, B2 short-term plasticity, B3
long-term plasticity, B4 homeostasis, B5 combined) subclass SynapticMechanism and
are gated on owner review. Stubs/specs for them live in `mechanism_specs()`.

HONEST TRANSFER CAVEAT (PRD Sec. 2): the measured per-synapse mechanisms validated
in EXP-SYNSNN01..05 / EXP-CKPT-MIN01 are driven by Allen SynPhys *measured* release
parameters for a specific connected pair. A trained SHD layer has NO measured
parameters per unit; a per-synapse measured mechanism therefore does NOT transfer
directly and needs a network-level adapter (how mechanism state maps onto learned
weights). This module provides the adapter seam; it does not pretend the biology
transfers for free. Engineering utility only; in-silico != biological.
"""
import math

import torch


class SynapticMechanism:
    """Contract for a toggleable presynaptic mechanism.

    Subclasses keep per-(batch, n_pre) dynamic state. `enabled=False` MUST make
    apply() a strict no-op (return the input tensor unchanged, same object).
    """

    name = "base"

    def __init__(self, enabled=True):
        self.enabled = enabled
        self.training = True   # the model syncs this each forward via on_forward()

    def reset_state(self, batch, n_pre, device, dtype=torch.float32):
        """(Re)initialize dynamic state at the start of a sequence. No-op by default."""
        return

    def on_forward(self, training):
        """Sync train/eval mode from the owning module (model.forward calls this).

        No-op by default; mechanisms whose eval behaviour differs from training (e.g.
        B1's expected-vs-stochastic release) read self.training here. Setting an
        attribute changes NO math for IdentityMechanism, so B0 stays a bit-exact no-op.
        """
        self.training = bool(training)

    def apply(self, pre_spikes):
        """Return modulated presynaptic signal, same shape as pre_spikes (B, n_pre).

        MUST be a strict identity when self.enabled is False.
        """
        if not self.enabled:
            return pre_spikes
        return self._apply(pre_spikes)

    def _apply(self, pre_spikes):
        return pre_spikes  # base = identity even when enabled

    def extra_params(self):
        """Trainable parameters this mechanism contributes (for optimizer). []=none."""
        return []


class IdentityMechanism(SynapticMechanism):
    """B0 baseline mechanism: an exact no-op whether enabled or not.

    Toggling it on/off leaves the network's forward pass bit-for-bit identical.
    """

    name = "B0_identity"

    def _apply(self, pre_spikes):
        return pre_spikes


class StochasticReleaseStub(SynapticMechanism):
    """Minimal B1-style probabilistic-release STUB for the smoke test ONLY.

    When enabled, gates each presynaptic spike with an i.i.d. Bernoulli(p) draw
    (fixed per-unit release probability p). This is NOT the Phase B B1 mechanism
    (no quantal sites, no measured Pr, no STP coupling) and is NOT trained or
    evaluated here. It exists solely to demonstrate that a mechanism can be toggled
    and visibly changes the forward pass over a few steps.
    """

    name = "B1_stochastic_release_stub"

    def __init__(self, p=0.5, seed=0, enabled=True):
        super().__init__(enabled=enabled)
        self.p = float(p)
        self._gen = None
        self._seed = int(seed)

    def reset_state(self, batch, n_pre, device, dtype=torch.float32):
        self._gen = torch.Generator(device="cpu")
        self._gen.manual_seed(self._seed)

    def _apply(self, pre_spikes):
        # CPU generator keeps the random stream identical across devices; move the mask onto
        # the input's device so CPU stays bit-identical and CUDA inputs multiply on-GPU.
        mask = (torch.rand(pre_spikes.shape, generator=self._gen) < self.p).to(
            dtype=pre_spikes.dtype, device=pre_spikes.device)
        return pre_spikes * mask


class ProbabilisticRelease(SynapticMechanism):
    """B1 probabilistic synaptic release (PROMOTED from StochasticReleaseStub).

    ENGINEERING-UTILITY mechanism ONLY. No biological-fidelity claim; in-silico !=
    biological. The measured biological release statistics (EXP-SYNSNN01/SynPhys) do
    NOT transfer to a trained unit; here Pr is a fixed engineering hyperparameter, not a
    measured biological value.

    Each presynaptic spike transmits with a FIXED release probability Pr via an i.i.d.
    Bernoulli(Pr) multiplicative gate per presynaptic unit per time step:

        effective_pre[t] = pre_spikes[t] * Bernoulli(Pr)          (training)

    It adds ZERO trainable parameters (Pr is selected on the speaker-disjoint validation
    split, never learned), so a B0 IdentityMechanism control at the SAME hidden size is
    automatically capacity-matched (identical trainable_params).

    INFERENCE CONVENTION (both numbers are reported by the runner):
      * mode "expected" (DEFAULT at eval): deterministic EXPECTED release -> scale the
        presynaptic signal by Pr (the standard dropout-style inference convention). No RNG.
            effective_pre = pre_spikes * Pr
      * mode "stochastic" (eval_stochastic=True): keep Bernoulli sampling at eval too.
      * training: ALWAYS Bernoulli gating (stochastic release acts as a regularizer).

    `enabled=False` is a STRICT no-op (base.apply returns the SAME input tensor object).
    Pr=1 -> pass-through (torch.rand in [0,1) is always < 1); Pr=0 -> all spikes gated.

    DETERMINISM (paired comparison): each forward() re-seeds a private CPU generator from
    (seed, call_index) and advances call_index, so release masks differ across
    minibatches/epochs yet are reproducible per run. Paired seed k -> identical model init,
    data order and augmentation across arms; the ONLY difference is this release gate.
    """

    name = "B1_probabilistic_release"

    def __init__(self, pr=0.7, seed=0, enabled=True, eval_stochastic=False):
        super().__init__(enabled=enabled)
        if not (0.0 <= float(pr) <= 1.0):
            raise ValueError(f"release probability Pr must be in [0, 1], got {pr}")
        self.pr = float(pr)
        self._seed = int(seed)
        self._call_idx = 0
        self._gen = None
        self.eval_stochastic = bool(eval_stochastic)

    def reset_state(self, batch, n_pre, device, dtype=torch.float32):
        # Fresh deterministic RNG per forward call: reproducible per run, yet distinct
        # draws across minibatches/epochs (call_index advances). CPU generator (model is CPU).
        self._gen = torch.Generator(device="cpu")
        self._gen.manual_seed(self._seed * 1_000_003 + self._call_idx)
        self._call_idx += 1

    def _bernoulli(self, pre_spikes):
        if self._gen is None:                      # defensive: apply() before reset_state()
            self.reset_state(pre_spikes.shape[0], pre_spikes.shape[-1],
                             pre_spikes.device, pre_spikes.dtype)
        # CPU generator keeps the Bernoulli stream device-independent (paired determinism holds
        # across CPU/GPU); move the mask onto the input's device -> CPU bit-identical, CUDA on-GPU.
        mask = (torch.rand(pre_spikes.shape, generator=self._gen) < self.pr).to(
            dtype=pre_spikes.dtype, device=pre_spikes.device)
        return pre_spikes * mask

    def _apply(self, pre_spikes):
        # training OR stochastic-eval -> Bernoulli gating; expected-eval -> scale by Pr.
        if self.training or self.eval_stochastic:
            return self._bernoulli(pre_spikes)
        return pre_spikes * self.pr

    def extra_params(self):
        return []       # zero trainable params -> capacity-matched to B0 by construction


class ShortTermPlasticity(SynapticMechanism):
    """B2 short-term plasticity (Tsodyks-Markram) at the presynaptic seam.

    ENGINEERING-UTILITY mechanism ONLY. No biological-fidelity claim; in-silico !=
    biological. The measured biological TM taus (EXP-SYNSNN01 / Allen SynPhys) do NOT
    transfer to a trained unit; here (U, tau_rec, tau_fac) are FIXED, biologically-
    MOTIVATED engineering hyperparameters (a regime), not measured biological values.

    Each presynaptic unit carries deterministic dynamic state:
      * u = utilization / facilitation variable (rest = U),
      * x = available resources / depression variable (rest = 1).
    Discrete per-time-step mean-field TM update (fixed dt per step; vectorized over
    (batch, n_pre)), matching EXP-SYNSNN01.tm_simulate() applied streaming per step:

        # 1) relax toward rest over one dt (facilitation decays, resources recover)
        u <- u * exp(-dt / tau_fac)              (tau_fac <= 0  ->  factor 0, pure depression)
        x <- 1 - (1 - x) * exp(-dt / tau_rec)
        # 2) at a spike this step: facilitate, transmit u*x, then consume resources
        u_fac = u + U * (1 - u)
        effective_pre[t] = pre_spikes[t] * (u_fac * x)
        x <- x - u_fac * x        (only where a spike occurred; u <- u_fac there)

    Transmission is scaled by u*x: a high-rate burst DEPRESSES (x falls faster than it
    recovers) for a depressing regime, and FACILITATES (u climbs) for a facilitating
    regime -> frequency-dependent filtering of the presynaptic spike train.

    DETERMINISTIC given the spikes: NO RNG is touched (pure arithmetic), so paired
    MECH/CTRL seeds stay bit-for-bit aligned and train == eval (on_forward is mode-only,
    changes no math). It adds ZERO trainable params (the regime is selected on the
    speaker-disjoint val, never learned), so a B0 IdentityMechanism control at the SAME
    hidden size is automatically capacity-matched (identical trainable_params).

    `enabled=False` is a STRICT no-op (base.apply returns the SAME input tensor object),
    so toggling it off is bit-exact B0. SEAM: used at the RECURRENT presyn seam
    (mechanism_rec) where STP matters most; the input seam stays Identity (documented).
    """

    name = "B2_short_term_plasticity"

    def __init__(self, U=0.5, tau_rec=0.1, tau_fac=0.0, dt=1e-2, enabled=True):
        super().__init__(enabled=enabled)
        if not (0.0 <= float(U) <= 1.0):
            raise ValueError(f"utilization U must be in [0, 1], got {U}")
        if float(tau_rec) <= 0.0:
            raise ValueError(f"tau_rec must be > 0 (s), got {tau_rec}")
        if float(tau_fac) < 0.0:
            raise ValueError(f"tau_fac must be >= 0 (s; 0 = pure depression), got {tau_fac}")
        self.U = float(U)
        self.tau_rec = float(tau_rec)
        self.tau_fac = float(tau_fac)
        self.dt = float(dt)
        # per-step relaxation factors (fixed dt). tau_fac==0 -> facilitation fully decays
        # between steps (classic depressing synapse with constant release U).
        self._decay_rec = math.exp(-self.dt / self.tau_rec)
        self._decay_fac = math.exp(-self.dt / self.tau_fac) if self.tau_fac > 0.0 else 0.0
        self.u = None
        self.x = None

    def reset_state(self, batch, n_pre, device, dtype=torch.float32):
        # rest state: u = U (utilization), x = 1 (full resources). Reset each forward.
        self.u = torch.full((batch, n_pre), self.U, device=device, dtype=dtype)
        self.x = torch.ones((batch, n_pre), device=device, dtype=dtype)

    def _apply(self, pre_spikes):
        if self.u is None or self.u.shape != pre_spikes.shape:   # defensive: apply before reset
            self.reset_state(pre_spikes.shape[0], pre_spikes.shape[-1],
                             pre_spikes.device, pre_spikes.dtype)
        # 1) relax toward rest over one dt
        u = self.u * self._decay_fac
        x = 1.0 - (1.0 - self.x) * self._decay_rec
        # 2) spike-driven facilitation + transmission + depression (deterministic, no RNG)
        u_fac = u + self.U * (1.0 - u)
        scale = u_fac * x
        effective = pre_spikes * scale          # non-spiking units have pre=0 -> unaffected
        spiked = (pre_spikes != 0).to(pre_spikes.dtype)
        self.u = u + spiked * (self.U * (1.0 - u))      # where spiked: u <- u_fac
        self.x = x - spiked * (u_fac * x)               # where spiked: deplete resources
        return effective

    def extra_params(self):
        return []       # zero trainable params -> capacity-matched to B0 by construction


class HebbianFastWeights:
    """B3 long-term / Hebbian plasticity as DETACHED inference-time FAST WEIGHTS.

    ENGINEERING-UTILITY mechanism ONLY. No biological-fidelity claim; in-silico !=
    biological. The STDP / calcium plasticity rules validated in EXP-SYNSNN02..05 are
    references for the FORM of a Hebbian rule only; (eta, lambda) here are FIXED
    engineering hyperparameters (a fast-weights regime), not measured biological values.

    This is the FIRST ADAPTIVE (learned, online) mechanism in the SHDBENCH01 series:
    categorically different from the FIXED presynaptic filters B1 (probabilistic release)
    and B2 (short-term plasticity). It is NOT a presynaptic gate (apply() returns a vector
    and cannot express a weight-matrix term), so it does NOT subclass SynapticMechanism;
    it plugs into a SEPARATE `plasticity` seam on RecurrentLIF that has access to BOTH the
    presynaptic recurrent spikes and the postsynaptic hidden spikes and injects an
    additive associative current.

    FAST-WEIGHTS DESIGN (Ba et al. 2016, "Using Fast Weights to Attend to the Recent
    Past"), per-sequence, per-batch-element associative memory A on the RECURRENT synapses,
    ON TOP of the BPTT-trained slow weights W_rec:

      * STATE: A is a (batch, n_hidden_post, n_hidden_pre) matrix, A := 0 at the start of
        each sequence (reset_state). A is a plain tensor, NOT an nn.Parameter -> ZERO
        trainable params -> a B0 control at the same hidden size is TRAINABLE-PARAMETER-
        matched. NOTE: this is NOT full capacity-matching -- the dynamic A matrix adds
        representational/computational capacity (a fast-weights net is strictly more
        expressive at equal trainable params; Ba et al. 2016). Isolating the Hebbian
        STRUCTURE from that capacity requires the B3-CAP shuffled-Hebbian control (see
        docs/research/SHDBENCH01_B3_RESULTS.md).

      * A-CURRENT (the extra recurrent current), using A accumulated through the PREVIOUS
        step and the current presynaptic recurrent spikes pre_rec (the "pre_rec @ A^T"
        inner-loop form, per-batch):
            current_i[t] = sum_j A[b, i, j] * pre_rec[b, j]
                         = bmm(A, pre_rec[..., None]).squeeze(-1)
        injected as  h[t] += current[t]  at the recurrent seam (BEFORE the synaptic /
        membrane update), so the associative memory steers the hidden dynamics.

      * HEBBIAN UPDATE (after the postsynaptic spike spk[t] is computed this step):
            A <- lambda * A + eta * outer(post_spk.detach(), pre_spk.detach())
        with post = spk[t], pre = pre_rec[t]; outer per batch element
            outer[b, i, j] = post[b, i] * pre[b, j] = bmm(post[..., None], pre[:, None, :]).
        A associative entry (i, j) grows when post i and pre j co-fire (Hebb) and decays by
        lambda each step (recency-weighted) -> within-sequence associative adaptation.

    BPTT-SAFETY (the CRITICAL requirement; avoids the gradient-double-counting / reuse-map
    hazard):
      * A is updated ONLY from .detach()ed spikes, so A is built entirely from detached
        tensors -> A.requires_grad is False and A carries NO slow-weight gradient. There is
        therefore NO second BPTT pathway through the A recurrence: A is pure inference-time
        state, re-derived on every forward, never optimized.
      * The A-current bmm(A_detached, pre_rec) is a SINGLE forward pathway with a detached
        (constant) weight matrix A. By default it DOES pass a gradient to the presynaptic
        spikes pre_rec (grad_through_current=True) -> the slow weights co-adapt to the
        fast-weights dynamics, exactly as a normal extra linear term with a (time-varying,
        detached) weight would. This is NOT double-counting: there is one backward pass
        through the slow weights only; A itself is never differentiated.
      * grad_through_current=False makes the A-current a fully detached modulation (its
        VALUE still shifts the membrane and so the forward spike trains the slow weights
        co-adapt to, but no gradient flows through the A-current term). Either way the
        BPTT-safety guarantee holds; the flag only trades a little memory/compute (saving
        A per step for the backward) for a direct co-adaptation gradient.

    DETERMINISM: the A update and A-current are PURE ARITHMETIC (bmm / add / scalar mul) on
    detached tensors -> touch NO global RNG. So the MECH forward consumes no RNG a B0
    forward would not, paired MECH/CTRL seeds stay bit-for-bit aligned, and the CTRL arm
    (no plasticity) reproduces the frozen B0 baseline exactly. on_forward only records the
    train/eval flag and changes NO math (train == eval for a given A trajectory).

    STRICT NO-OP: when the owning layer is given no plasticity object, or when enabled is
    False, the layer skips the plasticity seam ENTIRELY (no tensor ops), so B0, B1, B2 and
    the existing test suite stay bit-for-bit unchanged.

    B3-CAP SHUFFLED-HEBBIAN CONTROL (shuffle=True): the CAPACITY-vs-STRUCTURE control for
    the B3 benchmark. IDENTICAL to B3 in every respect — same A dynamics, same (eta, lambda),
    same magnitude, same bmm A-current, same co-adaptation pathway, same non-negativity and
    spike-rate inflation — EXCEPT the Hebbian outer product permutes the POSTSYNAPTIC index
    by a FIXED DETERMINISTIC permutation so the pre->post association is MEANINGLESS:
        A <- lam*A + eta*outer(post[perm].detach(), pre.detach())
    `perm` is a fixed seeded permutation of the n_hidden post indices computed ONCE (cached
    in reset_state via a LOCAL generator -> touches NO global RNG, per step OR ever), so
    paired bit-exactness holds and CTRL still reproduces the baseline bit-for-bit. A
    permutation matrix is ORTHOGONAL: it only reorders the rows of each outer-product update,
    so for an IDENTICAL (pre, post) trajectory the fast-weight matrix is an exact row
    permutation of the Hebbian A (A_cap = A_hebb[:, perm, :]) -> it preserves A's Frobenius
    norm EXACTLY, preserves non-negativity, the excitatory drift, the SynOp cost and the
    gradient pathway, and destroys ONLY the meaningful i-j association. Thus
    B3 - B3-CAP isolates Hebbian STRUCTURE from fast-weight CAPACITY. ENGINEERING-UTILITY
    control only; in-silico != biological.
    """

    name = "B3_long_term_plasticity"

    def __init__(self, eta=0.02, lam=0.95, enabled=True, grad_through_current=True,
                 shuffle=False, perm_seed=0):
        if float(eta) < 0.0:
            raise ValueError(f"fast-weight learning rate eta must be >= 0, got {eta}")
        if not (0.0 <= float(lam) < 1.0):
            raise ValueError(f"fast-weight decay lambda must be in [0, 1), got {lam}")
        self.eta = float(eta)
        self.lam = float(lam)
        self.enabled = bool(enabled)
        self.grad_through_current = bool(grad_through_current)
        # B3-CAP: destroy the i-j association with a FIXED post-index permutation (capacity
        # control). shuffle=False -> plain B3 (STRICT no change to the B3 code path).
        self.shuffle = bool(shuffle)
        self.perm_seed = int(perm_seed)
        self.perm = None     # fixed permutation of the n_hidden post indices (cached once)
        self.training = True
        self.A = None

    def reset_state(self, batch, n_hidden, device, dtype=torch.float32):
        """A := 0 at the start of each sequence (per-batch-element fast weights).

        For the B3-CAP shuffled control, also compute (ONCE, cached) the fixed deterministic
        post-index permutation via a LOCAL generator -> NO global RNG is touched, so paired
        MECH/CTRL seeds stay bit-for-bit aligned and the per-step update perturbs no RNG."""
        self.A = torch.zeros((batch, n_hidden, n_hidden), device=device, dtype=dtype)
        if self.shuffle and (self.perm is None or self.perm.numel() != n_hidden):
            g = torch.Generator(device="cpu").manual_seed(self.perm_seed)   # LOCAL gen, not global
            self.perm = torch.randperm(n_hidden, generator=g)               # fixed, cached

    def on_forward(self, training):
        """Record train/eval mode (no math change -> train == eval for a given A)."""
        self.training = bool(training)

    def current(self, pre_rec):
        """Extra recurrent current from the associative memory: bmm(A_prev, pre_rec).

        A is detached (constant) state. With grad_through_current the gradient flows to
        pre_rec (co-adaptation of slow weights); otherwise the current is detached too.
        """
        if self.A is None or self.A.shape[0] != pre_rec.shape[0]:   # defensive
            self.reset_state(pre_rec.shape[0], pre_rec.shape[-1], pre_rec.device, pre_rec.dtype)
        pre = pre_rec if self.grad_through_current else pre_rec.detach()
        # A: (B, post, pre); pre: (B, pre) -> current: (B, post)
        return torch.bmm(self.A, pre.unsqueeze(-1)).squeeze(-1)

    def update(self, pre_rec, post_spk):
        """Hebbian decay+accumulate on DETACHED spikes: A <- lam*A + eta*outer(post, pre).

        B3-CAP (shuffle=True): permute the postsynaptic index by the FIXED cached permutation
        BEFORE the outer product -> A <- lam*A + eta*outer(post[perm], pre). This reorders the
        rows of the Hebbian update (orthogonal map): same magnitude / Frobenius norm / non-
        negativity / SynOp cost, but a MEANINGLESS i-j association (capacity without structure).
        No RNG is touched (perm is precomputed)."""
        post = post_spk.detach()
        pre = pre_rec.detach()
        if self.shuffle:
            post = post[:, self.perm]      # fixed deterministic post-index permutation (B3-CAP)
        hebb = torch.bmm(post.unsqueeze(-1), pre.unsqueeze(1))   # (B, post, pre)
        self.A = self.lam * self.A + self.eta * hebb            # new tensor; A stays detached

    def extra_params(self):
        return []       # zero trainable params -> TRAINABLE-PARAM-matched (NOT full capacity-match: A adds dynamic capacity; see B3-CAP)


class Homeostasis:
    """B4 firing-rate homeostasis as a per-unit ADAPTIVE THRESHOLD toward a target rate.

    ENGINEERING-UTILITY mechanism ONLY. No biological-fidelity claim; in-silico !=
    biological. The multiplicative firing-rate homeostasis of EXP-SYNSNN05 (Turrigiano
    1998/2008 synaptic scaling; Zenke-Gerstner 2013 rate detector) is the reference for
    the FORM of the control law only; (r*, beta, tau) here are FIXED engineering
    hyperparameters (a homeostatic regime), not measured biological values.

    This is the SECOND ADAPTIVE (online) mechanism in the SHDBENCH01 series, alongside B3
    (Hebbian fast weights). Unlike B1/B2 (FIXED presynaptic filters) and B3 (a fast-weight
    A-current on the RECURRENT synapses), B4 is POSTsynaptic: it acts on the hidden units'
    effective THRESHOLD in the LIF update (NOT a presynaptic gate and NOT a weight-matrix
    current), so it plugs into a SEPARATE `homeostasis` seam on RecurrentLIF that has access
    to the postsynaptic state. It is NOT a SynapticMechanism subclass (apply() returns a
    presynaptic vector and cannot express a per-unit threshold modulation).

    CONFIG-BLIND MULTIPLICATIVE HOMEOSTASIS (the SYNSNN05 form), per hidden unit i, per step:
      * STATE (per batch element b, per unit i; reset at the start of each sequence):
          theta[b, i] : multiplicative threshold GAIN (rest = 1.0),
          r_est[b, i] : online firing-rate estimate (rest = r*, the target).
      * EFFECTIVE THRESHOLD used in the LIF update this step (theta from through the PREVIOUS
        step, so the regulator reacts to recent history, not the spike it is about to emit):
          thresh_eff[b, i] = base_thresh * theta[b, i]
        used in BOTH the soft-reset term and the spike comparison spike_fn(mem - thresh_eff).
      * UPDATE after the postsynaptic spike spk[t] is computed this step (DETACHED spikes):
          r_est <- decay * r_est + (1 - decay) * spk            # EMA, decay = exp(-1/tau)
          theta <- theta * (1 + beta * (r_est - r*))            # multiplicative nudge
          theta <- clip(theta, theta_min, theta_max)
        A unit firing ABOVE r* (r_est > r*) RAISES its threshold (theta grows -> harder to
        fire -> DOWN-regulates); a unit firing BELOW r* LOWERS its threshold (UP-regulates).
        So the regulator pushes every unit's firing rate toward the single fixed target r*.

    BPTT-SAFETY (mirrors B3's detached design): theta and r_est are built ONLY from
    .detach()ed post spikes -> theta.requires_grad is False and carries NO slow-weight
    gradient; it is pure inference-time state, re-derived every forward, never optimized
    (not an nn.Parameter). thresh_eff is therefore a detached (constant) per-unit threshold:
    its VALUE still shifts the membrane, so the forward spike trains the slow weights
    co-adapt to, but NO gradient flows through theta -> a SINGLE BPTT pathway through the
    membrane / surrogate spike, no second pathway and no gradient double-counting.

    DETERMINISM: the r_est / theta updates are PURE ARITHMETIC (EMA, scalar mul, clamp) on
    detached tensors -> touch NO global RNG. So the MECH forward consumes no RNG a B0 forward
    would not, paired MECH/CTRL seeds stay bit-for-bit aligned, and the CTRL arm (no
    homeostasis) reproduces the frozen B0 baseline exactly. on_forward only records the
    train/eval flag and changes NO math (train == eval for a given spike trajectory).

    ZERO TRAINABLE PARAMS: theta, r_est are plain tensors (not nn.Parameter); (r*, beta, tau)
    are FIXED and selected on the speaker-disjoint val, never learned -> extra_params() == []
    -> a B0 control at the SAME hidden size is capacity-matched by construction. Unlike B3's
    dynamic (n_hidden, n_hidden) fast-weight matrix, B4's state is a per-unit (n_hidden,)
    vector with no learned read-out, so it adds no weight-matrix representational capacity;
    capacity-matching here is on the usual trainable-param axis.

    STRICT NO-OP: when the owning layer is given no homeostasis object, or when enabled is
    False, the layer skips the homeostasis seam ENTIRELY (the effective threshold stays the
    scalar base_thresh, no theta tensor op runs), so B0, B1, B2, B3 and the existing test
    suite stay bit-for-bit unchanged.
    """

    name = "B4_homeostasis"

    def __init__(self, r_star=0.15, beta=0.05, tau=20.0, theta_min=0.2, theta_max=5.0,
                 enabled=True):
        if not (0.0 <= float(r_star) <= 1.0):
            raise ValueError(f"target rate r* must be in [0, 1], got {r_star}")
        if float(beta) < 0.0:
            raise ValueError(f"homeostatic rate beta must be >= 0, got {beta}")
        if float(tau) <= 0.0:
            raise ValueError(f"rate-estimate time constant tau must be > 0 (steps), got {tau}")
        if not (0.0 < float(theta_min) <= float(theta_max)):
            raise ValueError(f"require 0 < theta_min <= theta_max, got "
                             f"({theta_min}, {theta_max})")
        self.r_star = float(r_star)
        self.beta = float(beta)
        self.tau = float(tau)
        self.theta_min = float(theta_min)
        self.theta_max = float(theta_max)
        self.enabled = bool(enabled)
        self._decay = math.exp(-1.0 / self.tau)   # per-step EMA retention of the rate estimate
        self.training = True
        self.theta = None
        self.r_est = None

    def reset_state(self, batch, n_hidden, device, dtype=torch.float32):
        """theta := 1 (no threshold change), r_est := r* (assume at target) per sequence."""
        self.theta = torch.ones((batch, n_hidden), device=device, dtype=dtype)
        self.r_est = torch.full((batch, n_hidden), self.r_star, device=device, dtype=dtype)

    def on_forward(self, training):
        """Record train/eval mode (no math change -> train == eval for a given spike train)."""
        self.training = bool(training)

    def threshold(self, base_thresh):
        """Per-unit effective threshold = base_thresh * theta (theta through the prev step).

        theta is DETACHED state -> the returned threshold carries no gradient to theta, but
        its value still shapes the forward spikes the slow weights co-adapt to (BPTT-safe)."""
        if self.theta is None:
            return base_thresh
        return base_thresh * self.theta

    def update(self, post_spk):
        """Online rate EMA + multiplicative homeostatic nudge of theta toward r*.

        DETACHED post spikes -> theta/r_est carry no slow-weight gradient. Pure arithmetic,
        no RNG. A unit above r* -> theta grows (down-regulate); below r* -> theta shrinks."""
        post = post_spk.detach()
        if self.r_est is None or self.r_est.shape != post.shape:   # defensive: update before reset
            self.reset_state(post.shape[0], post.shape[-1], post.device, post.dtype)
        self.r_est = self._decay * self.r_est + (1.0 - self._decay) * post
        self.theta = self.theta * (1.0 + self.beta * (self.r_est - self.r_star))
        self.theta = self.theta.clamp(self.theta_min, self.theta_max)

    def extra_params(self):
        return []       # zero trainable params -> capacity-matched to B0 by construction


class MetaplasticHomeostasis(Homeostasis):
    """METAPLAST — firing-rate homeostasis whose ADAPTATION RATE is itself regulated by the
    recent activity history (metaplasticity: "the plasticity of synaptic plasticity").

    ENGINEERING-UTILITY mechanism ONLY. No biological-fidelity claim; in-silico != biological.
    See the explicit BIOLOGICALLY-GROUNDED vs SPECULATIVE-ENGINEERING split at the bottom of
    this docstring (owner mandate: separate the two by name).

    MOTIVATION: on the leakage-safe class-IL CL benchmark, B4 firing-rate homeostasis (a FIXED
    target r* and a FIXED gain beta) is the standout single mechanism (run_cl_b2b4: B4 alone is
    the CL winner). The open question is whether a *metaplastic* variant -- where the homeostatic
    plasticity RATE adapts to recent activity -- beats plain fixed-rate B4, or whether B4's simple
    constant-rate control is already the best adaptive mechanism.

    This is a MINIMAL, bounded extension of B4 that reduces EXACTLY to B4 at kappa=0 (a clean
    ablation): it subclasses Homeostasis, keeps the SAME per-unit multiplicative threshold law and
    the SAME (r*, beta, tau, theta bounds), and adds ONE extra per-unit slow state variable plus a
    bounded gain multiplier. It is POSTsynaptic (per-unit threshold seam), ZERO trainable params
    (a_slow is a plain tensor, not an nn.Parameter) -> capacity-matched to B0 and B4 by
    construction, and PURE ARITHMETIC (no RNG) -> same-device bit-for-bit paired with B0/B4.

    UPDATE RULE (per hidden unit i, per batch element b, per time step; DETACHED spikes):
      * STATE (reset at the start of each sequence):
          theta  : multiplicative threshold GAIN           (rest = 1.0)       [inherited from B4]
          r_est  : FAST online firing-rate EMA              (rest = r*)        [inherited from B4]
          a_slow : SLOW trace of the homeostatic ERROR      (rest = 0.0)       [the METAPLASTIC var]
      * PER STEP (after the postsynaptic spike spk[t] is computed, from theta through the PREVIOUS
        step so the regulator reacts to recent history -- identical convention to B4):
          r_est  <- decay      * r_est  + (1 - decay)      * spk        # fast rate EMA (= B4)
          err     = |r_est - r*|                                        # instantaneous homeostatic error
          a_slow <- decay_meta * a_slow + (1 - decay_meta) * err        # SLOW metaplastic trace of recent error
          g       = clip(1 + kappa * a_slow / r*, g_min, g_max)         # BOUNDED metaplastic gain multiplier
          theta  <- theta * (1 + (beta * g) * (r_est - r*))             # B4 nudge, metaplastically GAINED
          theta  <- clip(theta, theta_min, theta_max)                   # BOUNDED (identical to B4)

    INTERPRETATION: a_slow is a slow (tau_meta >> tau) trace of how far the unit's firing has
    recently been from its set-point r*. When a unit has recently sat NEAR target (a_slow -> 0),
    g -> 1 and the law is IDENTICAL to fixed-rate B4. When a unit has recently been driven FAR
    from target -- exactly what a task switch in continual learning does -- a_slow grows, g rises
    (up to g_max), and the homeostatic correction TEMPORARILY ACCELERATES, then relaxes back to
    the B4 rate as the unit re-stabilizes. So the "rate of plasticity adapts to recent activity":
    recent distribution shift transiently speeds homeostasis; at steady state METAPLAST == B4.

    BOUNDED / SELF-REGULATING (no runaway): g is clipped to [g_min, g_max] (g_min>=1 -> never
    slower than B4; g_max caps the acceleration), theta is clipped to [theta_min, theta_max]
    (inherited from B4), and a_slow is an EMA of a quantity in [0, 1] so it is itself bounded.
    kappa=0 -> g==1 -> BIT-FOR-BIT B4.

    BPTT-SAFETY / DETERMINISM / ZERO PARAMS / STRICT NO-OP: all inherited from B4 unchanged.
    a_slow is built ONLY from .detach()ed spikes (via r_est) -> carries no slow-weight gradient;
    the threshold stays a detached per-unit constant in the forward (single BPTT pathway, no
    double-counting). Pure arithmetic (EMA, abs, clamp, scalar mul) -> touches NO global RNG, so
    paired B0/B4/METAPLAST seeds stay bit-for-bit aligned same-device. extra_params() == []
    (a_slow is a plain tensor, like theta/r_est) -> capacity-matched to B0/B4. When enabled=False
    the owning layer skips the homeostasis seam entirely (bit-exact B0).

    ----------------------------------------------------------------------------------------------
    BIOLOGICALLY-GROUNDED vs SPECULATIVE-ENGINEERING (owner mandate -- stated by name):

      BIOLOGICALLY GROUNDED (the FORM / principle, NOT the numeric values):
        * The EXISTENCE of metaplasticity -- that the prior history of activity regulates the
          threshold/rate for subsequent plasticity -- is a well-established experimental
          phenomenon (Abraham & Bear 1996, "Metaplasticity: the plasticity of synaptic
          plasticity"; Abraham 2008, Nat. Rev. Neurosci.).
        * The canonical computational model is the BCM sliding modification threshold
          (Bienenstock, Cooper & Munro 1982): a threshold set by a SLOW trace of recent
          postsynaptic activity gates whether/how strongly subsequent activity drives plasticity.
          The "slow activity trace gates a faster plasticity process" structure used here is that
          principle.
        * Two-timescale homeostatic regulation (a fast rate estimate controlled against a slower
          contextual trace) is consistent with the homeostatic-plasticity literature (Turrigiano
          2008; Zenke, Gerstner & Ganguli 2017, "The temporal paradox of Hebbian learning and
          homeostatic plasticity").

      SPECULATIVE ENGINEERING (choices made for THIS benchmark; NOT measured biology, do NOT
      claim they transfer):
        * The SPECIFIC functional form g = clip(1 + kappa * a_slow / r*, g_min, g_max), and
          gating the homeostatic GAIN (beta) rather than sliding the LTP/LTD boundary on synaptic
          weights as in textbook BCM.
        * Using the ABSOLUTE homeostatic error |r_est - r*| as the metaplastic trace (rather than
          BCM's E[y^2]); applying metaplasticity to a per-unit THRESHOLD-homeostasis gain rather
          than to a Hebbian weight-update rule.
        * ALL numeric hyperparameters -- kappa, tau_meta, g_min, g_max (and the inherited r*,
          beta, tau, theta bounds) -- are FIXED engineering values selected as a pre-registered
          regime, NOT measured biological constants. Real metaplasticity is synaptic and
          weight-specific; this is a unit-level threshold analogy, an engineering approximation.
    """

    name = "METAPLAST_metaplastic_homeostasis"

    def __init__(self, r_star=0.18, beta=0.10, tau=20.0, theta_min=0.2, theta_max=5.0,
                 kappa=2.0, tau_meta=200.0, g_min=1.0, g_max=3.0, enabled=True):
        super().__init__(r_star=r_star, beta=beta, tau=tau, theta_min=theta_min,
                         theta_max=theta_max, enabled=enabled)
        if float(kappa) < 0.0:
            raise ValueError(f"metaplastic gain slope kappa must be >= 0, got {kappa}")
        if float(tau_meta) <= 0.0:
            raise ValueError(f"metaplastic trace time constant tau_meta must be > 0 (steps), "
                             f"got {tau_meta}")
        if not (0.0 < float(g_min) <= float(g_max)):
            raise ValueError(f"require 0 < g_min <= g_max, got ({g_min}, {g_max})")
        self.kappa = float(kappa)
        self.tau_meta = float(tau_meta)
        self.g_min = float(g_min)
        self.g_max = float(g_max)
        self._decay_meta = math.exp(-1.0 / self.tau_meta)   # per-step retention of the slow trace
        self.a_slow = None

    def reset_state(self, batch, n_hidden, device, dtype=torch.float32):
        """theta := 1, r_est := r* (inherited from B4), a_slow := 0 (no error history) per seq."""
        super().reset_state(batch, n_hidden, device, dtype)
        self.a_slow = torch.zeros((batch, n_hidden), device=device, dtype=dtype)

    def update(self, post_spk):
        """Fast rate EMA + SLOW metaplastic error trace -> bounded metaplastic gain on the B4
        threshold nudge. DETACHED post spikes; pure arithmetic (no RNG). kappa=0 -> == B4."""
        post = post_spk.detach()
        if self.r_est is None or self.r_est.shape != post.shape:   # defensive: update before reset
            self.reset_state(post.shape[0], post.shape[-1], post.device, post.dtype)
        self.r_est = self._decay * self.r_est + (1.0 - self._decay) * post
        err = (self.r_est - self.r_star).abs()
        self.a_slow = self._decay_meta * self.a_slow + (1.0 - self._decay_meta) * err
        g = (1.0 + self.kappa * self.a_slow / self.r_star).clamp(self.g_min, self.g_max)
        self.theta = self.theta * (1.0 + (self.beta * g) * (self.r_est - self.r_star))
        self.theta = self.theta.clamp(self.theta_min, self.theta_max)

    def extra_params(self):
        return []       # zero trainable params -> capacity-matched to B0/B4 by construction


# Firing-rate-homeostasis (r*, beta) regimes for the B4 speaker-disjoint-val sweep. r* =
# per-unit target firing rate (the baseline CTRL spike rate is ~0.20 at this operating
# point); beta = homeostatic adaptation rate; tau = EMA time constant (steps, fixed). The
# grid spans target NEAR baseline vs BELOW baseline and WEAK vs MODERATE beta. SELECTED on
# the speaker-disjoint val only, then FROZEN -> zero trainable params either way.
HOMEO_REGIMES = {
    "near_weak":  dict(r_star=0.18, beta=0.02, tau=20.0),   # target ~baseline, gentle control
    "near_mod":   dict(r_star=0.18, beta=0.10, tau=20.0),   # target ~baseline, stronger control
    "low_weak":   dict(r_star=0.10, beta=0.02, tau=20.0),   # target below baseline (down-regulate)
    "low_mod":    dict(r_star=0.10, beta=0.10, tau=20.0),   # target below baseline, stronger
}


# PRE-REGISTERED metaplastic regime for the CL metaplasticity experiment (run_cl_metaplast).
# The (r*, beta, tau) base is INHERITED EXACTLY from the B4 CL winner (HOMEO_REGIMES["near_mod"])
# so METAPLAST is a clean one-knob extension of the incumbent: kappa=0 -> bit-for-bit B4. The
# metaplastic knobs are FIXED engineering values, PRE-REGISTERED (NOT tuned on the CL TEST):
#   kappa    = metaplastic gain slope (how strongly recent error accelerates homeostasis)
#   tau_meta = slow metaplastic-trace time constant in steps (>> tau=20 -> genuine slow timescale)
#   g_min/g_max = bounded gain multiplier (g_min=1 -> never slower than B4; g_max caps speed-up)
META_REGIMES = {
    "near_mod_meta": dict(r_star=0.18, beta=0.10, tau=20.0,
                          kappa=2.0, tau_meta=200.0, g_min=1.0, g_max=3.0),
}


# Fast-weights (eta, lambda) regimes for the B3 speaker-disjoint-val sweep. eta = Hebbian
# learning rate of the associative memory; lambda = per-step recency decay. SELECTED on the
# speaker-disjoint val only, then FROZEN -> zero trainable params either way.
HEBB_REGIMES = {
    "weak_fast":   dict(eta=0.005, lam=0.90),   # small, fast-decaying associative memory
    "moderate":    dict(eta=0.02,  lam=0.95),   # moderate strength, ~20-step memory
    "strong_slow": dict(eta=0.05,  lam=0.97),   # strong, persistent within-sequence memory
}


# Biologically-motivated fixed TM regimes for the B2 speaker-disjoint-val sweep.
# (U, tau_rec, tau_fac) in SI (seconds); dt is the SNN step (10 ms). Regime is SELECTED
# on the speaker-disjoint val only, then FROZEN -> zero trainable params either way.
STP_REGIMES = {
    "depressing_fast":   dict(U=0.5,  tau_rec=0.10, tau_fac=0.0),   # strong depression, tau_rec~100ms
    "depressing_slow":   dict(U=0.5,  tau_rec=0.20, tau_fac=0.0),   # slower recovery, tau_rec~200ms
    "facilitating":      dict(U=0.15, tau_rec=0.05, tau_fac=0.20),  # low U, strong facilitation
    "mixed":             dict(U=0.25, tau_rec=0.15, tau_fac=0.10),  # both depression + facilitation
}


def mechanism_specs():
    """Design-only registry of the Phase B/C mechanisms (NOT implemented here).

    Documents, for each mechanism, the presynaptic hook it uses, the dynamic state
    it must carry, its parameters, the reusable OBRI component, and the transfer
    adapter required. This is the scaffold the B1-B5 campaign plugs into after
    owner review.
    """
    return {
        "B0_identity": {
            "status": "IMPLEMENTED (no-op baseline)",
            "hook": "apply(pre_spikes) -> pre_spikes (identity)",
            "state": "none",
            "params": "none",
            "reuse": "none needed",
            "adapter": "none",
        },
        "B1_probabilistic_release": {
            "status": "IMPLEMENTED (ProbabilisticRelease; EXP-SHDBENCH01 B1)",
            "hook": "Bernoulli/binomial gating of presynaptic spikes by per-synapse Pr",
            "state": "RNG stream; optional per-site occupancy",
            "params": "release probability Pr (per presyn unit or per connection); n_sites",
            "reuse": "EXP-SYNSNN01 measured Pr distribution; StochasticReleaseStub gating pattern",
            "adapter": "map learned |W| onto (n_sites, Pr) so quantal variance is weight-scaled; "
                       "measured Pr does NOT transfer to a trained unit without this mapping",
        },
        "B2_short_term_plasticity": {
            "status": "IMPLEMENTED (ShortTermPlasticity; EXP-SHDBENCH01 B2)",
            "hook": "Tsodyks-Markram multiplicative factor u*x per presyn unit, per time step",
            "state": "dynamic resources (u, x) per (batch, n_pre); deterministic (no RNG)",
            "params": "FIXED (U, tau_rec, tau_fac) regime -> ZERO trainable params (capacity-matched)",
            "reuse": "EXP-SYNSNN01 tm_simulate() mean-field TM update (vectorized over units, "
                     "streamed per 10 ms step)",
            "adapter": "TM factor multiplies pre_spikes at the RECURRENT seam; regime selected on "
                       "the speaker-disjoint val, NOT learned; per-connection measured taus do NOT "
                       "transfer directly -> engineering hyperparameters only, biology OUT",
        },
        "B3_long_term_plasticity": {
            "status": "IMPLEMENTED (HebbianFastWeights; EXP-SHDBENCH01 B3)",
            "hook": "online associative-memory current (NOT a presyn gate): detached fast-weight "
                    "matrix A on the RECURRENT synapses via a separate `plasticity` seam",
            "state": "A = (batch, n_hidden, n_hidden) fast weights, reset to 0 per sequence; "
                     "DETACHED (built from .detach()ed spikes) -> no slow-weight gradient",
            "params": "FIXED (eta, lambda) fast-weights regime -> ZERO trainable params "
                      "(capacity-matched); selected on the speaker-disjoint val, NOT learned",
            "reuse": "EXP-SYNSNN02..05 Hebbian/STDP/calcium rules as the FORM reference; "
                     "Ba et al. 2016 fast-weights inner-loop form",
            "adapter": "A-current h += bmm(A, pre_rec) at the recurrent seam; A updated "
                       "A<-lam*A+eta*outer(post.detach(),pre.detach()) AFTER the post spike -> "
                       "inference-time adaptation, SINGLE BPTT pathway (A never differentiated), "
                       "so NO gradient double-counting; biology OUT, engineering utility only",
        },
        "B4_homeostasis": {
            "status": "IMPLEMENTED (Homeostasis; EXP-SHDBENCH01 B4)",
            "hook": "per-unit multiplicative threshold GAIN theta adapting toward a target "
                    "firing rate r* (POSTsynaptic; NOT a presyn gate / weight current) via a "
                    "separate `homeostasis` seam on RecurrentLIF",
            "state": "theta (per-unit threshold gain, rest 1) + r_est (per-unit EMA firing "
                     "rate, rest r*) per (batch, n_hidden); DETACHED -> no slow-weight gradient",
            "params": "FIXED (r*, beta, tau) regime -> ZERO trainable params (capacity-matched); "
                      "selected on the speaker-disjoint val, NOT learned",
            "reuse": "EXP-SYNSNN05 config-blind multiplicative firing-rate homeostasis "
                     "(Turrigiano 1998/2008 scaling; Zenke-Gerstner 2013 rate detector) as the "
                     "FORM reference; adaptive-LIF threshold adaptation",
            "adapter": "thresh_eff = base_thresh * theta in the LIF update; "
                       "theta <- theta*(1+beta*(r_est-r*)) AFTER the post spike (down-regulate "
                       "above r*, up-regulate below) -> inference-time adaptation, SINGLE BPTT "
                       "pathway (theta never differentiated), no gradient double-counting; "
                       "biology OUT, engineering utility only",
        },
        "B5_combined": {
            "status": "DESIGN ONLY (gated)",
            "hook": "composition of B1-B4 at the presyn + threshold seams",
            "state": "union of the above",
            "params": "union; interaction terms must be controlled",
            "reuse": "EXP-SYNSNN05 combined-mechanism composition",
            "adapter": "compose apply() calls in a fixed order; capacity-matched control required "
                       "so any gain is not attributable to extra parameters/compute",
        },
    }
