"""Pure-torch surrogate-gradient SNN for SHD (CPU-only).

Zenke/SpyTorch-style leaky integrate-and-fire (LIF) with a fast-sigmoid
(SuperSpike) surrogate gradient. No external SNN library (no snntorch / tonic):
this is a self-contained implementation, which also satisfies PRD Sec. 2
("minimize maintenance burden").

Models:
  RecurrentLIF  (B0) : one recurrent LIF hidden layer + leaky readout. The canonical
                       Cramer/Zenke recurrent SHD baseline.
  FeedforwardLIF     : same budget, NO recurrent weights (literature reports both).

Surrogate gradient (Zenke & Ganguli 2018 SuperSpike; Neftci et al. 2019):
  forward  : S = Heaviside(U - thresh)
  backward : dS/dU = 1 / (scale*|U - thresh| + 1)^2      (fast-sigmoid derivative)

Readout: leaky integrator (non-spiking); logits = max-over-time of readout potential
(sum-over-time also supported). Cross-entropy loss.

The mechanism interface (benchmark.mechanisms) is applied at the presynaptic
interface of BOTH the input projection (`mechanism`, sized n_in) AND the recurrent
projection (`mechanism_rec`, sized n_hidden) — the recurrent synapses are where
STP / probabilistic release matter most, so the seam must cover them. B0 uses an
IdentityMechanism on each, leaving the forward pass bit-for-bit unchanged.

Engineering-utility model only. No biological-fidelity claim; in-silico != biological.
"""
import math
import torch
import torch.nn as nn

from .mechanisms import IdentityMechanism


class SurrGradSpike(torch.autograd.Function):
    """Heaviside forward; fast-sigmoid (SuperSpike) surrogate backward."""

    scale = 10.0  # steepness beta; 10 is the common SpyTorch default

    @staticmethod
    def forward(ctx, inp):
        ctx.save_for_backward(inp)
        return (inp > 0).float()

    @staticmethod
    def backward(ctx, grad_output):
        (inp,) = ctx.saved_tensors
        grad = grad_output / (SurrGradSpike.scale * torch.abs(inp) + 1.0) ** 2
        return grad


spike_fn = SurrGradSpike.apply


def _lif_decays(dt, tau_mem, tau_syn):
    return math.exp(-dt / tau_mem), math.exp(-dt / tau_syn)


class _BaseLIF(nn.Module):
    # fan-in-scaled init gains, tuned so the baseline fires at a healthy spike rate
    # (measured ~0.2 at TEST, not saturating) and learns on CPU within the budget.
    gain_in = 1.0
    gain_ro = 1.0
    gain_rec = 0.5

    def __init__(self, n_in, n_hidden, n_out, dt=1e-2, tau_mem=20e-3, tau_syn=10e-3,
                 thresh=1.0, readout_reduce="max", seed=0, mechanism=None,
                 mechanism_rec=None, plasticity=None, homeostasis=None):
        super().__init__()
        self.n_in, self.n_hidden, self.n_out = n_in, n_hidden, n_out
        self.thresh = thresh
        self.readout_reduce = readout_reduce
        self.beta, self.alpha = _lif_decays(dt, tau_mem, tau_syn)   # mem, syn decays
        # input-synapse mechanism (sized n_in) and recurrent-synapse mechanism
        # (sized n_hidden); B0 = IdentityMechanism on each (bit-exact no-op).
        self.mechanism = mechanism if mechanism is not None else IdentityMechanism()
        self.mechanism_rec = mechanism_rec if mechanism_rec is not None else IdentityMechanism()
        # B3 plasticity seam (fast weights on the recurrent synapses). This is a SEPARATE
        # seam from the presyn `mechanism_rec` gate: it injects a weight-matrix A-current
        # using BOTH pre and post spikes, which a presyn apply() hook cannot express. It is
        # a STRICT no-op when None or disabled -> B0/B1/B2 stay bit-for-bit unchanged.
        self.plasticity = plasticity
        # B4 homeostasis seam (per-unit adaptive threshold on the POSTsynaptic hidden units).
        # A SEPARATE seam from the presyn `mechanism*` gates and the B3 `plasticity` A-current:
        # it modulates the unit's effective THRESHOLD in the LIF update via a detached per-unit
        # gain theta tracked toward a target rate. STRICT no-op when None or disabled -> the
        # effective threshold stays the scalar base_thresh so B0/B1/B2/B3 stay bit-for-bit.
        self.homeostasis = homeostasis

        g = torch.Generator().manual_seed(seed)
        # weight-scale init a la SpyTorch (fan-in scaled)
        self.w_in = nn.Parameter(self._init((n_in, n_hidden), n_in, g, self.gain_in))
        self.w_ro = nn.Parameter(self._init((n_hidden, n_out), n_hidden, g, self.gain_ro))

    @staticmethod
    def _init(shape, fan_in, g, gain):
        return torch.randn(shape, generator=g) * (gain / math.sqrt(fan_in))

    def readout(self, spk_seq):
        """Leaky integrator readout over a (B, T, n_hidden) spike sequence -> logits."""
        B, T, _ = spk_seq.shape
        h = spk_seq @ self.w_ro                       # (B, T, n_out) input currents
        # device-aware: tensors live on the SAME device as the input (CPU by default ->
        # bit-identical to the pre-device-adaptation behaviour; CUDA when the input is CUDA).
        mem = torch.zeros(B, self.n_out, dtype=spk_seq.dtype, device=spk_seq.device)
        out = torch.zeros(B, T, self.n_out, dtype=spk_seq.dtype, device=spk_seq.device)
        for t in range(T):
            mem = self.beta * mem + h[:, t]
            out[:, t] = mem
        if self.readout_reduce == "max":
            return out.max(dim=1).values
        return out.sum(dim=1)


class RecurrentLIF(_BaseLIF):
    """B0: one recurrent LIF hidden layer + leaky readout (canonical SHD baseline)."""

    arch = "recurrent"

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        g = torch.Generator().manual_seed(k.get("seed", 0) + 1000)
        self.w_rec = nn.Parameter(
            self._init((self.n_hidden, self.n_hidden), self.n_hidden, g, self.gain_rec))

    def forward(self, x):
        """x: (B, T, n_in) float spikes -> logits (B, n_out)."""
        B, T, _ = x.shape
        self.mechanism.reset_state(B, self.n_in, x.device, x.dtype)
        self.mechanism_rec.reset_state(B, self.n_hidden, x.device, x.dtype)
        self.mechanism.on_forward(self.training)       # sync train/eval release convention
        self.mechanism_rec.on_forward(self.training)   # (no-op for IdentityMechanism -> B0 bit-exact)
        # B3 plasticity seam: active ONLY when a plasticity object is present AND enabled.
        # When absent/disabled, NO plasticity tensor op runs -> forward is bit-for-bit B0/B1/B2.
        use_plast = self.plasticity is not None and getattr(self.plasticity, "enabled", False)
        if use_plast:
            self.plasticity.reset_state(B, self.n_hidden, x.device, x.dtype)
            self.plasticity.on_forward(self.training)
        # B4 homeostasis seam: active ONLY when a homeostasis object is present AND enabled.
        # When absent/disabled the effective threshold stays the scalar self.thresh, so NO
        # theta tensor op runs -> forward is bit-for-bit B0/B1/B2/B3.
        use_homeo = self.homeostasis is not None and getattr(self.homeostasis, "enabled", False)
        if use_homeo:
            self.homeostasis.reset_state(B, self.n_hidden, x.device, x.dtype)
            self.homeostasis.on_forward(self.training)
        # device-aware state init: device=x.device -> CPU input gives the exact prior default
        # (bit-identical), CUDA input keeps state on-GPU. Mechanism/plasticity/homeostasis state
        # already init with x.device via their reset_state(..., x.device, ...) calls above.
        syn = torch.zeros(B, self.n_hidden, dtype=x.dtype, device=x.device)
        mem = torch.zeros(B, self.n_hidden, dtype=x.dtype, device=x.device)
        spk = torch.zeros(B, self.n_hidden, dtype=x.dtype, device=x.device)
        spikes = []
        for t in range(T):
            pre = self.mechanism.apply(x[:, t])            # input presyn hook (B0 = identity)
            pre_rec = self.mechanism_rec.apply(spk)        # recurrent presyn hook (B0 = identity)
            h = pre @ self.w_in + pre_rec @ self.w_rec
            if use_plast:
                h = h + self.plasticity.current(pre_rec)   # fast-weights associative A-current
            syn = self.alpha * syn + h
            # per-unit effective threshold (B4): base * theta when homeostasis active, else the
            # scalar self.thresh -> bit-exact B0 when absent/disabled. theta is DETACHED state.
            th = self.homeostasis.threshold(self.thresh) if use_homeo else self.thresh
            mem = self.beta * mem + syn - th * spk         # soft reset by last spike
            spk = spike_fn(mem - th)
            if use_plast:
                self.plasticity.update(pre_rec, spk)       # Hebbian update on DETACHED spikes
            if use_homeo:
                self.homeostasis.update(spk)               # rate EMA + threshold nudge (DETACHED)
            spikes.append(spk)
        spk_seq = torch.stack(spikes, dim=1)
        self.last_spike_rate = float(spk_seq.mean().detach())
        return self.readout(spk_seq)


class FeedforwardLIF(_BaseLIF):
    """Feedforward control: same budget, NO recurrent weights."""

    arch = "feedforward"

    def forward(self, x):
        B, T, _ = x.shape
        self.mechanism.reset_state(B, self.n_in, x.device, x.dtype)
        self.mechanism.on_forward(self.training)
        # device-aware state init (CPU input -> bit-identical prior default; CUDA -> on-GPU).
        syn = torch.zeros(B, self.n_hidden, dtype=x.dtype, device=x.device)
        mem = torch.zeros(B, self.n_hidden, dtype=x.dtype, device=x.device)
        spk = torch.zeros(B, self.n_hidden, dtype=x.dtype, device=x.device)
        spikes = []
        for t in range(T):
            pre = self.mechanism.apply(x[:, t])
            h = pre @ self.w_in
            syn = self.alpha * syn + h
            mem = self.beta * mem + syn - self.thresh * spk
            spk = spike_fn(mem - self.thresh)
            spikes.append(spk)
        spk_seq = torch.stack(spikes, dim=1)
        self.last_spike_rate = float(spk_seq.mean().detach())
        return self.readout(spk_seq)


def build_model(arch="recurrent", n_in=700, n_hidden=128, n_out=20, seed=0,
                mechanism=None, plasticity=None, homeostasis=None, **kw):
    cls = RecurrentLIF if arch == "recurrent" else FeedforwardLIF
    if arch == "recurrent":
        return cls(n_in, n_hidden, n_out, seed=seed, mechanism=mechanism,
                   plasticity=plasticity, homeostasis=homeostasis, **kw)
    # feedforward control has no recurrent seam -> no plasticity / homeostasis hook
    return cls(n_in, n_hidden, n_out, seed=seed, mechanism=mechanism, **kw)


def count_params(model):
    return int(sum(p.numel() for p in model.parameters()))
