"""EXP-WORM / A3 closed-loop — the BODY in the loop.

A minimal planar neuromechanical body: a chain of viscoelastic segments (a discrete
elastic rod) driven by dorsal/ventral muscle actuators and embedded in a resistive
medium with ANISOTROPIC drag. This is the "minimal equivalent" sanctioned by the A3
brief (in preference to porting Boyle/Berri/Cohen's stiff semi-implicit DAE solver),
and it physically MOVES: an undulatory muscle wave produces net translation precisely
because normal drag > tangential drag (resistive-force theory; the agar anisotropy ratio
C_perp/C_par ~ 40 is taken from the Boyle-Cohen / RoyalSociety2018 constants).

Mechanics (normalized units; overdamped / low-Reynolds, the correct regime for C. elegans):
  nodes p:(B, n_node, 2); segments e_i = p_{i+1} - p_i; rest length L0 per segment.
  Internal energy  E = E_stretch + E_bend
      E_stretch = 1/2 ks  sum_i (|e_i| - L0)^2
      E_bend    = 1/2 kb  sum_j (theta_j - theta0_j)^2
  where theta_j is the signed turning angle at interior node j and theta0_j is the
  muscle-COMMANDED preferred curvature:  theta0_j = kappa_gain * (A_D - A_V) averaged
  over the two segments meeting at j. Internal forces F = -dE/dp via autograd (exact).
  Overdamped anisotropic update at each node, with t_hat the local tangent:
      v = (F.t_hat)/C_par * t_hat + (F.n_hat)/C_perp * n_hat ;   p += v * dt

HONESTY: constants are nominal/normalized (a minimal physics substrate, not a calibrated
biomechanical fit). The body is deliberately swappable (same interface a Boyle-2012 /
RoyalSoc port would expose: set_muscle_activation -> step -> curvature/stretch read-out).
Movement here is a test that the physics works; whether the MEASURED connectome drives it
into coordinated crawling is the separate, honest question M3 answers (it does not, yet).
"""
import numpy as np

try:
    import torch
except Exception as e:  # pragma: no cover
    raise SystemExit(f"torch required: {e}")


class WormBody:
    def __init__(self, n_seg=24, B=1, device="cpu", dtype=torch.float32,
                 L0=1.0, ks=60.0, kb=8.0, kappa_gain=0.6,
                 C_par=1.0, C_perp=40.0, seed=0):
        self.n_seg = int(n_seg)
        self.n_node = self.n_seg + 1
        self.B = int(B)
        self.device = device
        self.dtype = dtype
        self.L0 = float(L0)
        self.ks = float(ks)
        self.kb = float(kb)
        self.kappa_gain = float(kappa_gain)
        self.C_par = float(C_par)
        self.C_perp = float(C_perp)

        # straight worm along +x, centred on origin.
        xs = (torch.arange(self.n_node, dtype=dtype, device=device) - self.n_seg / 2.0) * L0
        p = torch.zeros(self.B, self.n_node, 2, dtype=dtype, device=device)
        p[:, :, 0] = xs[None, :]
        self.p = p
        # muscle activations per segment, in [0,1]
        self.A_D = torch.zeros(self.B, self.n_seg, dtype=dtype, device=device)
        self.A_V = torch.zeros(self.B, self.n_seg, dtype=dtype, device=device)
        self.t = 0.0
        self.step_count = 0

    # ------------------------------------------------------------------ #
    def set_muscle_activation(self, A_D, A_V):
        """A_D, A_V: (B, n_seg) dorsal / ventral activation in [0,1]."""
        self.A_D = torch.as_tensor(A_D, dtype=self.dtype, device=self.device).reshape(self.B, self.n_seg).clamp(0, 1)
        self.A_V = torch.as_tensor(A_V, dtype=self.dtype, device=self.device).reshape(self.B, self.n_seg).clamp(0, 1)

    def _energy(self, p):
        e = p[:, 1:, :] - p[:, :-1, :]                    # (B, n_seg, 2)
        Lseg = torch.linalg.norm(e, dim=2)                # (B, n_seg)
        E_stretch = 0.5 * self.ks * ((Lseg - self.L0) ** 2).sum(dim=1)
        # signed turning angle at interior nodes
        e0 = e[:, :-1, :]                                 # (B, n_seg-1, 2)
        e1 = e[:, 1:, :]
        cross = e0[..., 0] * e1[..., 1] - e0[..., 1] * e1[..., 0]
        dot = (e0 * e1).sum(dim=2)
        theta = torch.atan2(cross, dot)                   # (B, n_seg-1)
        c_cmd = self.A_D - self.A_V                        # (B, n_seg)
        c_node = 0.5 * (c_cmd[:, :-1] + c_cmd[:, 1:])      # (B, n_seg-1)
        theta0 = self.kappa_gain * c_node
        E_bend = 0.5 * self.kb * ((theta - theta0) ** 2).sum(dim=1)
        return (E_stretch + E_bend).sum()                  # scalar (sum over batch; indep.)

    def _tangents(self, p):
        e = p[:, 1:, :] - p[:, :-1, :]
        eu = e / (torch.linalg.norm(e, dim=2, keepdim=True) + 1e-9)
        t = torch.zeros_like(p)                            # (B, n_node, 2)
        t[:, 1:-1, :] = eu[:, :-1, :] + eu[:, 1:, :]
        t[:, 0, :] = eu[:, 0, :]
        t[:, -1, :] = eu[:, -1, :]
        t = t / (torch.linalg.norm(t, dim=2, keepdim=True) + 1e-9)
        return t

    def step(self, dt):
        """Advance the body by dt under current muscle activation. Overdamped."""
        p = self.p.detach().clone().requires_grad_(True)
        E = self._energy(p)
        (F,) = torch.autograd.grad(E, p)                   # dE/dp
        F = -F                                             # internal force = -grad E
        with torch.no_grad():
            t_hat = self._tangents(self.p)
            n_hat = torch.stack([-t_hat[..., 1], t_hat[..., 0]], dim=-1)
            F_par = (F * t_hat).sum(dim=2, keepdim=True)
            F_perp = (F * n_hat).sum(dim=2, keepdim=True)
            v = (F_par / self.C_par) * t_hat + (F_perp / self.C_perp) * n_hat
            self.p = self.p + dt * v
        self.t += dt
        self.step_count += 1
        return self.p

    # --------------------- sensory / kinematic read-outs --------------- #
    def curvature(self):
        """Signed turning angle per interior node, (B, n_seg-1). Proprioceptive signal."""
        with torch.no_grad():
            e = self.p[:, 1:, :] - self.p[:, :-1, :]
            e0, e1 = e[:, :-1, :], e[:, 1:, :]
            cross = e0[..., 0] * e1[..., 1] - e0[..., 1] * e1[..., 0]
            dot = (e0 * e1).sum(dim=2)
            return torch.atan2(cross, dot)

    def segment_curvature(self):
        """Curvature broadcast to all n_seg segments (pad ends), (B, n_seg)."""
        c = self.curvature()
        pad = torch.zeros(self.B, 1, dtype=self.dtype, device=self.device)
        # average onto segments: seg s sees mean of its bounding interior nodes
        cc = torch.cat([pad, c, pad], dim=1)               # (B, n_seg+1)
        return 0.5 * (cc[:, :-1] + cc[:, 1:])              # (B, n_seg)

    def stretch(self):
        """Per-segment strain (|e|-L0)/L0, (B, n_seg)."""
        with torch.no_grad():
            e = self.p[:, 1:, :] - self.p[:, :-1, :]
            Lseg = torch.linalg.norm(e, dim=2)
            return (Lseg - self.L0) / self.L0

    def com(self):
        """Centre of mass, (B, 2)."""
        with torch.no_grad():
            return self.p.mean(dim=1)

    def state_dict(self):
        return dict(p=self.p.detach().cpu(), t=self.t, step=self.step_count)

    def load_state(self, sd):
        self.p = sd["p"].to(self.device).to(self.dtype)
        self.t = float(sd["t"])
        self.step_count = int(sd["step"])
