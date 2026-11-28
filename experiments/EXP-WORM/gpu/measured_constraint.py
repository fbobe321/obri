"""EXP-WORM / ADD-MEASURED-PROPERTY — MeasuredConstraint adapter (candidate (b)).

Replaces the per-PRESYNAPTIC-ROW excitatory/inhibitory masks of `worm_infer.Forward`
(`worm_infer.py:145-147`, `Wc_exc = chem_n * (sgn>0)`, `Wc_inh = chem_n * (sgn<0)`) with a
PER-EDGE signed chemical matrix built from the frozen receptor-expression-derived sign table
(`receptor_sign_table.npz`). The six ABC free params (Gl, gsyn_exc, gsyn_inh, ggap, Vth, kw)
are UNCHANGED -> M has the IDENTICAL degrees of freedom as B; only the per-edge sign *pattern*
is imposed.

The adapter:
  * builds the per-edge sign matrix S (N x N, in {+1,-1}; off-edge entries carry the B presyn
    default so that normalization is bit-identical to B);
  * constructs a `SignedForward` (a `Forward` whose Wc_exc/Wc_inh come from S, dtype-selectable
    for the batched==serial equivalence test);
  * exposes `scramble(mode, seed)` for the three attribution nulls:
      - "plain":         shuffle the full per-edge sign pattern preserving the +/- marginal;
      - "flip_matched":  keep each presynaptic neuron's default sign, permute WHICH postsyn
                         targets carry the receptor-driven deviation (same #flips per presyn);
      - "degree_matched":permute signs only within synapse-count strata.

`mode="receptor"` returns the real frozen table (the quantity under test). `mode="default"`
returns B's presynaptic-default matrix (the M superset B sanity control).

NO functional/held data is read here; the adapter consumes only the frozen table + connectome.
"""
import os

import numpy as np

try:
    import torch
except Exception as e:  # pragma: no cover
    raise SystemExit(f"torch required: {e}")

from worm_infer import Forward, FIXED, PARAMS, STEPS, DT, TAIL_FRAC, STIM_AMP

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_TABLE = os.path.join(HERE, "receptor_sign_table.npz")


# ======================================================================================
# dtype-selectable signed Forward (Wc built per-edge instead of per-presyn-row)
# ======================================================================================
class SignedForward(Forward):
    """Forward whose chemical exc/inh masks come from a per-edge sign matrix S (N x N).

    For dtype=float32 and S set to B's presynaptic default, the masks are bit-identical to the
    base `Forward` (M superset B). dtype=float64 is used by the batched==serial equivalence
    test to reach ~1e-12 tolerance (the worm_batch_sim / worm_muscle_fit convention)."""

    def __init__(self, names, chem, gap, sign_matrix, device="cpu", dtype=torch.float32):
        self.device = device
        self.dtype = dtype
        self.N = len(names)
        chem_t = torch.as_tensor(chem, dtype=dtype, device=device)
        gap_t = torch.as_tensor(gap, dtype=dtype, device=device)
        S = torch.as_tensor(np.asarray(sign_matrix), dtype=dtype, device=device)
        # Normalization identical to Forward.__init__ (max incoming chem count; max gap degree).
        chem_scale = float(chem_t.sum(0).max().clamp(min=1.0))
        chem_n = chem_t / chem_scale
        self.Wc_exc = chem_n * (S > 0).to(dtype)
        self.Wc_inh = chem_n * (S < 0).to(dtype)
        gap_scale = float(gap_t.sum(1).max().clamp(min=1.0))
        self.Wg = gap_t / gap_scale
        self.deg_g = self.Wg.sum(1)
        self.chem_scale = chem_scale
        self.gap_scale = gap_scale

    def _settle(self, P, Iext, steps=STEPS, dt=DT, tail_frac=TAIL_FRAC):
        """dtype-aware copy of Forward._settle (identical math; casts to self.dtype so the
        float64 equivalence check is exact and the float32 path matches the base model)."""
        dt_ = self.dtype
        N = self.N
        B = Iext.shape[0]
        Eexc, Einh, El, C = FIXED["Eexc"], FIXED["Einh"], FIXED["El"], FIXED["C"]
        Gl = P["Gl"].to(dt_); ge = P["gsyn_exc"].to(dt_); gi = P["gsyn_inh"].to(dt_)
        gg = P["ggap"].to(dt_); Vth = P["Vth"].to(dt_); kw = P["kw"].to(dt_)
        Iext = Iext.to(dt_)
        V = torch.zeros(B, N, device=self.device, dtype=dt_)
        acc = torch.zeros(B, N, device=self.device, dtype=dt_); accn = 0
        tail = int(steps * (1.0 - tail_frac))

        def deriv(V):
            a = torch.sigmoid((V - Vth) / kw)
            Isyn = ge * ((a @ self.Wc_exc) * (Eexc - V)) + gi * ((a @ self.Wc_inh) * (Einh - V))
            Igap = gg * ((V @ self.Wg) - V * self.deg_g)
            return (-Gl * (V - El) + Isyn + Igap + Iext) / C

        for t in range(steps):
            k1 = deriv(V); k2 = deriv(V + dt * k1); V = V + 0.5 * dt * (k1 + k2)
            if t >= tail:
                acc = acc + V; accn += 1
        Vm = acc / max(accn, 1)
        return Vm, V

    # dtype-consistent copies of Forward.responses / responses_batched. The base versions
    # hard-cast theta and the serial output buffer to float32 (a storage artifact that would
    # mask the float64 batched==serial equivalence); here theta and the output honor self.dtype.
    # For dtype=float32 these reduce to the base behavior bit-for-bit (M superset B holds).
    @property
    def _np_dtype(self):
        return np.float64 if self.dtype == torch.float64 else np.float32

    def responses(self, theta, stim_indices, chunk_stim=True):
        dev = self.device
        theta = torch.as_tensor(np.asarray(theta, self._np_dtype), dtype=self.dtype, device=dev)
        P = theta.shape[0]; S = len(stim_indices); N = self.N
        pd = {k: theta[:, i:i + 1] for i, k in enumerate(PARAMS)}
        Vbase, _ = self._settle(pd, torch.zeros(P, N, device=dev, dtype=self.dtype))
        R = np.empty((P, S, N), self._np_dtype)
        for s_i in range(S):
            Iext = torch.zeros(P, N, device=dev, dtype=self.dtype)
            Iext[:, int(stim_indices[s_i])] = STIM_AMP
            Vm, Vf = self._settle(pd, Iext)
            resp = torch.nan_to_num(Vm - Vbase, nan=0.0, posinf=0.0, neginf=0.0)
            R[:, s_i, :] = resp.detach().cpu().numpy()
        return R

    def responses_batched(self, theta, stim_indices):
        dev = self.device
        theta = torch.as_tensor(np.asarray(theta, self._np_dtype), dtype=self.dtype, device=dev)
        P = theta.shape[0]; S = len(stim_indices); N = self.N
        pd = {k: theta[:, i:i + 1] for i, k in enumerate(PARAMS)}
        Vbase, _ = self._settle(pd, torch.zeros(P, N, device=dev, dtype=self.dtype))
        pe = {k: v.repeat_interleave(S, dim=0) for k, v in pd.items()}
        sidx = torch.as_tensor(list(stim_indices), device=dev).repeat(P)
        Iext = torch.zeros(P * S, N, device=dev, dtype=self.dtype)
        Iext[torch.arange(P * S, device=dev), sidx] = STIM_AMP
        Vm, Vf = self._settle(pe, Iext)
        Vm = Vm.view(P, S, N)
        R = torch.nan_to_num(Vm - Vbase[:, None, :], nan=0.0, posinf=0.0, neginf=0.0)
        bad = (~torch.isfinite(Vf)).view(P, S, N).any(dim=(1, 2))
        return R.detach().cpu().numpy(), bad.detach().cpu().numpy()


# ======================================================================================
# MeasuredConstraint — frozen table -> sign matrices + nulls
# ======================================================================================
class MeasuredConstraint:
    """Loads the frozen receptor-sign table and produces per-edge sign matrices (real + nulls)
    for `SignedForward`. Candidate (b): equal DOF to B (sign pattern imposed, not fit)."""

    SCRAMBLE_MODES = ("receptor", "default", "plain", "flip_matched", "degree_matched")

    def __init__(self, table_path=DEFAULT_TABLE):
        z = np.load(table_path, allow_pickle=True)
        self.names = [str(n) for n in z["names"]]
        self.N = len(self.names)
        self.signB = z["signB"].astype(np.int64)           # per-neuron presyn default (-1/+1)
        self.pre = z["pre"].astype(np.int64)               # chem edge pre indices
        self.post = z["post"].astype(np.int64)             # chem edge post indices
        self.sign = z["sign"].astype(np.int64)             # per-edge receptor/fallback sign
        self.covered = z["covered"].astype(bool)
        self.flip = z["flip"].astype(bool)
        self.chem_count = z["chem_count"].astype(np.int64)
        self.cengen_threshold = int(z["cengen_threshold"])
        self.n_edge = len(self.pre)
        # default per-edge sign = presynaptic default (what B uses for every edge)
        self.default_edge_sign = self.signB[self.pre].astype(np.int64)

    # ---- matrix assembly ----
    def _edge_signs_to_matrix(self, edge_sign):
        """Build the N x N sign matrix: default = presyn default everywhere (so off-edge and
        normalization match B), chem edges overwritten with `edge_sign`."""
        S = np.tile(self.signB.reshape(-1, 1), (1, self.N)).astype(np.int64)  # S[pre,post]=signB[pre]
        S[self.pre, self.post] = edge_sign
        return S

    def default_edge_sign_array(self):
        return self.default_edge_sign.copy()

    # ---- the real table + the three nulls ----
    def edge_signs(self, mode="receptor", seed=0):
        """Return the per-edge sign array (length n_edge) for a given mode."""
        if mode not in self.SCRAMBLE_MODES:
            raise ValueError(f"unknown mode {mode!r}; choose from {self.SCRAMBLE_MODES}")
        if mode == "receptor":
            return self.sign.copy()
        if mode == "default":
            return self.default_edge_sign.copy()
        rng = np.random.default_rng(seed)
        if mode == "plain":
            # shuffle the full per-edge sign pattern, preserving the +/- marginal
            out = self.sign.copy()
            rng.shuffle(out)
            return out
        if mode == "flip_matched":
            # keep each presyn neuron's default sign; permute which of its postsyn targets
            # carry the receptor-driven deviation, same #flips per presyn neuron
            out = self.default_edge_sign.copy()
            by_pre = {}
            for e in range(self.n_edge):
                by_pre.setdefault(int(self.pre[e]), []).append(e)
            for p, idxs in by_pre.items():
                idxs = np.array(idxs)
                n_flip_p = int(self.flip[idxs].sum())
                if n_flip_p == 0:
                    continue
                chosen = rng.choice(idxs, size=n_flip_p, replace=False)
                out[chosen] = -self.signB[p]       # flip away from presyn default
            return out
        if mode == "degree_matched":
            # permute signs only within synapse-count strata (guards sign~strength / hubness)
            out = self.sign.copy()
            # quantile-ish strata on synapse count (small-count edges dominate; use value bins)
            counts = self.chem_count
            edges = np.unique(np.quantile(counts, [0.0, 0.25, 0.5, 0.75, 0.9, 1.0]))
            strata = np.digitize(counts, edges[1:-1], right=True)
            for s in np.unique(strata):
                m = np.where(strata == s)[0]
                perm = rng.permutation(m)
                out[m] = self.sign[perm]
            return out
        raise AssertionError(mode)  # unreachable

    def sign_matrix(self, mode="receptor", seed=0):
        """N x N sign matrix for `SignedForward` (default presyn sign off-edge)."""
        return self._edge_signs_to_matrix(self.edge_signs(mode=mode, seed=seed))

    def make_forward(self, chem, gap, mode="receptor", seed=0, device="cpu",
                     dtype=torch.float32):
        """Construct a SignedForward for the given connectome under `mode`."""
        S = self.sign_matrix(mode=mode, seed=seed)
        return SignedForward(self.names, chem, gap, S, device=device, dtype=dtype)

    # ---- introspection (for tests / reports) ----
    def summary(self):
        return dict(
            n_neurons=self.N, n_chem_edges=self.n_edge,
            n_covered=int(self.covered.sum()), n_flips=int(self.flip.sum()),
            flip_fraction=float(self.flip.sum() / self.n_edge),
            cengen_threshold=self.cengen_threshold)
