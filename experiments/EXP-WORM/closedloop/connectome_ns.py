"""EXP-WORM / A3 closed-loop — the NERVOUS SYSTEM in the loop.

A lightweight, graded-potential (non-spiking) membrane model on the MEASURED Cook 2019
connectome (cect), NOT an evolved CPG. This is the load-bearing biological-grounding
piece: the controller is the measured connectome.

Model (field-standard single-compartment graded model: Wicks/Roberts/Rankin 1996;
Kunert/Shlizerman/Kutz 2014), normalized units, rest ~ 0:
    C dV_i/dt = -Gl (V_i - El) + Isyn_i + Igap_i + Iext_i
    a_j       = sigmoid((V_j - Vth)/kw)                     # graded presyn activation
    Isyn_i    = gsyn [ (a @ Wc_exc)_i (Eexc - V_i) + (a @ Wc_inh)_i (Einh - V_i) ]
    Igap_i    = ggap [ (V @ Wg)_i - V_i * deg_g_i ]

Wc_exc/Wc_inh = chemical synapse-count matrix [pre,post] split by presynaptic sign
(GABA -> inhibitory). Wg = symmetric gap matrix. This is the SAME dynamics as the C-GPU
batched runner (gpu/worm_batch_sim.py) so a fitted/ batched param set can later be dropped
in unchanged; here it is wrapped as a STATEFUL, seedable stepper with an external-current
input port (for proprioceptive feedback) and a named read-out (for NMJ drive).

PARAMETER HONESTY: the default conductances/time-constants/thresholds below are the nominal
[INFERRED] priors (cf. c302's `SRC: BlindGuess, certainty 0.1`). They are NOT fit to any
recording. This NS is a mechanistic substrate for closing the loop (M3), not a calibrated
predictor of behaviour (M4). Do not read coordinated locomotion into it.

Interfaces kept explicit and swappable:
  * tensor-shaped state V:(B,N), batchable/GPU-ready, seedable, checkpointable;
  * `inject` external current by neuron name (sensory input port);
  * `activations()` graded output read-out, and `name_index` for the NMJ bridge.
"""
import numpy as np

try:
    import torch
except Exception as e:  # pragma: no cover
    raise SystemExit(f"torch required: {e}")


# Nominal [INFERRED] membrane constants (normalized units; rest ~ 0). BlindGuess priors.
DEFAULT_PARAMS = dict(
    C=1.0,        # membrane capacitance
    Gl=0.10,      # leak conductance -> tau = C/Gl
    El=0.0,       # leak reversal (= rest)
    gsyn=0.60,    # chemical conductance scale
    ggap=0.20,    # gap-junction conductance scale
    Eexc=30.0,    # excitatory reversal (normalized)
    Einh=-30.0,   # inhibitory reversal
    Vth=0.0,      # graded-release half-activation
    kw=5.0,       # graded-release slope
)


class ConnectomeNS:
    """Stateful graded-potential model on the measured connectome.

    Parameters
    ----------
    npz_path : path to data/loop_data.npz (names, chem, gap, sign).
    params   : dict overriding DEFAULT_PARAMS (nominal [INFERRED] priors).
    B        : batch size (independent worms sharing the connectome); default 1.
    device   : "cpu" / "cuda".
    seed     : RNG seed for the initial state.
    """

    def __init__(self, npz_path, params=None, B=1, device="cpu", seed=0,
                 dtype=torch.float32):
        z = np.load(npz_path, allow_pickle=True)
        self.names = [str(x) for x in z["names"]]
        self.name_index = {n: i for i, n in enumerate(self.names)}
        self.N = len(self.names)
        self.B = int(B)
        self.device = device
        self.dtype = dtype
        self.seed = int(seed)

        chem = torch.as_tensor(z["chem"], dtype=dtype, device=device)
        gap = torch.as_tensor(z["gap"], dtype=dtype, device=device)
        sign = torch.as_tensor(z["sign"], dtype=dtype, device=device)  # (N,)
        exc = (sign > 0).to(dtype)[:, None]
        inh = (sign < 0).to(dtype)[:, None]
        self.Wc_exc = chem * exc   # zero inhibitory presyn rows
        self.Wc_inh = chem * inh
        self.Wg = gap
        self.deg_g = gap.sum(dim=1)  # (N,)

        p = dict(DEFAULT_PARAMS)
        if params:
            p.update(params)
        self.p = p

        g = torch.Generator(device="cpu").manual_seed(self.seed)
        # small deterministic initial perturbation so the network is not frozen at rest
        self.V = (0.1 * torch.randn(self.B, self.N, generator=g)).to(device=device, dtype=dtype)
        self.t = 0.0
        self.step_count = 0

    # ------------------------------------------------------------------ #
    def activations(self, V=None):
        """Graded output a = sigmoid((V - Vth)/kw), shape (B,N) in [0,1]."""
        V = self.V if V is None else V
        return torch.sigmoid((V - self.p["Vth"]) / self.p["kw"])

    def index(self, names):
        """Row indices for a list of neuron names (silently drops unknown)."""
        return [self.name_index[n] for n in names if n in self.name_index]

    def _deriv(self, V, Iext):
        p = self.p
        a = torch.sigmoid((V - p["Vth"]) / p["kw"])
        exc_in = a @ self.Wc_exc
        inh_in = a @ self.Wc_inh
        Isyn = p["gsyn"] * (exc_in * (p["Eexc"] - V) + inh_in * (p["Einh"] - V))
        Igap = p["ggap"] * ((V @ self.Wg) - V * self.deg_g)
        Ileak = -p["Gl"] * (V - p["El"])
        return (Ileak + Isyn + Igap + Iext) / p["C"]

    def _exp_step(self, V, Iext, dt):
        """Exponential-Euler (conductance-based) step: unconditionally stable and keeps
        V bounded between the reversal potentials. Conductances and the (linear) gap and
        synaptic drive are frozen at the start of the step; the leaky-conductance ODE
        dV/dt = (I0 - gtot V)/C is then integrated exactly over dt.
        """
        p = self.p
        a = torch.sigmoid((V - p["Vth"]) / p["kw"])
        exc_in = a @ self.Wc_exc            # total excitatory presyn conductance (B,N)
        inh_in = a @ self.Wc_inh
        gtot = (p["Gl"] + p["gsyn"] * (exc_in + inh_in) + p["ggap"] * self.deg_g)
        I0 = (p["Gl"] * p["El"]
              + p["gsyn"] * (exc_in * p["Eexc"] + inh_in * p["Einh"])
              + p["ggap"] * (V @ self.Wg)
              + Iext)
        Veff = I0 / (gtot + 1e-9)
        decay = torch.exp(-(gtot / p["C"]) * dt)
        return Veff + (V - Veff) * decay

    def step(self, dt, Iext=None, method="exp"):
        """Advance the membrane state by dt. Iext: (B,N) external current (sensory port).

        Returns the graded activations (B,N) AFTER the step. method="exp" (default) is the
        stable conductance-based exponential-Euler; "euler"/"heun" are explicit (require a
        small dt relative to total conductance).
        """
        if Iext is None:
            Iext = torch.zeros(self.B, self.N, device=self.device, dtype=self.dtype)
        V = self.V
        if method == "exp":
            V = self._exp_step(V, Iext, dt)
        elif method == "euler":
            V = V + dt * self._deriv(V, Iext)
        else:  # heun (2nd order predictor-corrector)
            k1 = self._deriv(V, Iext)
            Vp = V + dt * k1
            k2 = self._deriv(Vp, Iext)
            V = V + 0.5 * dt * (k1 + k2)
        self.V = V
        self.t += dt
        self.step_count += 1
        return self.activations(V)

    # ------------------------------------------------------------------ #
    def state_dict(self):
        return dict(V=self.V.detach().cpu(), t=self.t, step=self.step_count,
                    seed=self.seed, params=self.p, names=self.names)

    def load_state(self, sd):
        self.V = sd["V"].to(self.device).to(self.dtype)
        self.t = float(sd["t"])
        self.step_count = int(sd["step"])
