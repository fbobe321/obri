"""EXP-WORM / A3 closed-loop — the BRIDGE (the new code that closes the loop).

Two couplings, both keyed to the MEASURED connectome:

(a) MOTOR  —  connectome motor-neuron output -> body muscle activation, via the
    MEASURED neuron->muscle (NMJ) map (cect read_muscle_data, exported to
    data/loop_data.npz as nmj_dorsal/nmj_ventral, body-wall muscles MD*/MV*,
    24 rows).  Muscle row r drives body segment r. Per-muscle activation is the
    NMJ-weighted mean of presynaptic graded activations (bounded in [0,1] because
    each presyn activation is in [0,1] and weights are normalised per muscle):
        A_D = (a @ nmj_dorsal)  / (nmj_dorsal.sum(0) + eps)
        A_V = (a @ nmj_ventral) / (nmj_ventral.sum(0) + eps)

(b) PROPRIOCEPTIVE  —  body curvature -> sensory current back INTO the connectome.
    C. elegans proprioception is carried by the B-type motor neurons (DB/VB), which
    have stretch-sensitive processes (Wen et al. 2012), plus the stretch-receptor
    interneuron DVA (Li et al. 2006). We tile DB (dorsal-sensing) and VB (ventral-
    sensing) along the body by index, inject the LOCAL segment curvature as an
    external current, and inject whole-body mean curvature into DVA. This is the
    sensory input port of connectome_ns.ConnectomeNS.inject-style Iext.

Both maps are explicit data structures (swappable). HONESTY: the proprioceptive
neuron assignment is an anterior-posterior tiling of the measured proprioceptive
cell classes, not a measured synapse-level stretch-receptor wiring; the feedback
GAIN is a nominal [INFERRED] constant, not fit. The loop CLOSES regardless (M3);
whether it self-organises into crawling (M4) is the separate, gated question.
"""
import numpy as np

try:
    import torch
except Exception as e:  # pragma: no cover
    raise SystemExit(f"torch required: {e}")


class NMJBridge:
    """connectome motor output -> body muscle activation (measured NMJ map)."""

    def __init__(self, ns, npz_path, device="cpu", dtype=torch.float32):
        z = np.load(npz_path, allow_pickle=True)
        self.n_rows = int(z["n_rows"])
        nmj_d = torch.as_tensor(z["nmj_dorsal"], dtype=dtype, device=device)   # (N, n_rows)
        nmj_v = torch.as_tensor(z["nmj_ventral"], dtype=dtype, device=device)
        self.nmj_d = nmj_d
        self.nmj_v = nmj_v
        self.norm_d = nmj_d.sum(dim=0) + 1e-6   # (n_rows,)
        self.norm_v = nmj_v.sum(dim=0) + 1e-6
        self.N = ns.N
        self.dorsal_neurons = int((nmj_d.sum(1) > 0).sum())
        self.ventral_neurons = int((nmj_v.sum(1) > 0).sum())

    def drive(self, activations):
        """activations: (B,N) graded outputs -> (A_D, A_V) each (B, n_rows) in [0,1]."""
        A_D = (activations @ self.nmj_d) / self.norm_d
        A_V = (activations @ self.nmj_v) / self.norm_v
        return A_D.clamp(0, 1), A_V.clamp(0, 1)


class ProprioceptiveBridge:
    """body curvature -> external current into measured proprioceptive neurons."""

    def __init__(self, ns, n_seg, gain=4.0, device="cpu", dtype=torch.float32,
                 dorsal_class="DB", ventral_class="VB", global_cell="DVA"):
        self.ns = ns
        self.n_seg = n_seg
        self.gain = float(gain)
        self.device = device
        self.dtype = dtype
        names = ns.names

        def group(prefix):
            g = [n for n in names if n[:len(prefix)] == prefix and n[len(prefix):].isdigit()]
            return sorted(g, key=lambda s: int(s[len(prefix):]))

        self.db = group(dorsal_class)   # dorsal-sensing (DB1..DB7)
        self.vb = group(ventral_class)  # ventral-sensing (VB1..VB11)
        # anterior-posterior tiling: assign each neuron the body segment it "sits over"
        self.db_seg = self._tile(self.db, n_seg)
        self.vb_seg = self._tile(self.vb, n_seg)
        self.db_idx = ns.index(self.db)
        self.vb_idx = ns.index(self.vb)
        self.global_idx = ns.index([global_cell])  # DVA stretch interneuron
        self.global_cell = global_cell

    @staticmethod
    def _tile(cells, n_seg):
        # map cell k (k=0..K-1) to segment round((k+0.5)/K * n_seg)
        K = max(len(cells), 1)
        return [min(n_seg - 1, int((k + 0.5) / K * n_seg)) for k in range(len(cells))]

    def feedback(self, body):
        """Return Iext (B,N): curvature-driven current into proprioceptive neurons."""
        B = body.B
        seg_c = body.segment_curvature()                      # (B, n_seg)
        Iext = torch.zeros(B, self.ns.N, device=self.device, dtype=self.dtype)
        # DB senses local curvature (+), VB the opposite side (-): a push-pull stretch signal
        for k, neuron_row in enumerate(self.db_idx):
            Iext[:, neuron_row] += self.gain * seg_c[:, self.db_seg[k]]
        for k, neuron_row in enumerate(self.vb_idx):
            Iext[:, neuron_row] += -self.gain * seg_c[:, self.vb_seg[k]]
        # DVA integrates whole-body mean curvature
        if self.global_idx:
            Iext[:, self.global_idx[0]] += self.gain * seg_c.mean(dim=1)
        return Iext
