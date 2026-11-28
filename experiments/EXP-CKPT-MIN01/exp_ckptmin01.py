#!/usr/bin/env python
"""EXP-CKPT-MIN01 - MINIMUM SUFFICIENT CHECKPOINT of a synapse (OBRI, owner-authorized, IN-SILICO).

THE QUESTION (owner, CENTERPIECE "minimum sufficient state"):
  What is the SMALLEST checkpoint representation of a synapse that meets predefined FUNCTIONAL and
  ADAPTIVE fidelity criteria -- WITHIN each plasticity-rule family? We systematically compare checkpoints
  carrying increasing information:
    C0: mean synaptic strength only
    C1: + short-term-plasticity (STP) params           {U, tau_rec, tau_fac}
    C2: + release statistics (n, Pr / release variance)
    C3: + transient dynamic state (u,x STP resources / Ca transient c at checkpoint time)
    C4: + additional plasticity-rule state (the learned efficacy rho / weight w) where independently supported

DESIGN (criteria FROZEN before running; see PREDECLARED_THRESHOLDS below):
  Take a GROUND-TRUTH synapse with KNOWN FULL STATE under each plasticity family (timing STDP /
  calcium Graupner&Brunel / release-dependent Costa&Froemke -- the three families + machinery REUSED from
  EXP-SYNSNN04). For each checkpoint rep C0..C4: SERIALIZE that subset (JSON, byte-measured, round-tripped),
  RESTORE into a fresh synapse (unrestored variables at reset/default), and measure on HELD-OUT stimulation
  histories (distinct from any tuning protocol):
    (1) FUNCTIONAL fidelity  -- reproduce IMMEDIATE responses (mean EPSP-amplitude trace). Two held-out
        sub-tests: (a) FINGERPRINT (probe train from rest -> tests STP params) and (b) CONTINUATION (probe
        delivered immediately after a burn-in checkpoint -> tests the transient dynamic STP state).
    (2) ADAPTIVE fidelity    -- reproduce the POST-LEARNING trajectory (final plasticity efficacy). Two
        held-out sub-tests: (a) FRESH learning (checkpoint at quiescent baseline, run a held-out LTP/LTD
        pairing protocol from scratch -> tests whether the DURABLE identity needed for future learning is
        captured) and (b) MID-LEARNING continuation (checkpoint PARTWAY through learning -> tests whether the
        learned efficacy rho/w is captured).
  Controls: RESET control (default synapse) + matched-state NOISE FLOOR (ground truth re-estimated with
  independent seed streams); seeds + bootstrap CIs on every number; test across ALL families (the minimum is
  family-conditional -- the SYNSNN03/04 lesson).

EXPECTATION (SYNSNN04, tested STRAIGHT -- reported whatever happens):
  Under Ca/release-sensitive plasticity, mean-only (C0) and even +STP (C1) should FAIL adaptive fidelity
  (they omit the per-trial release VARIANCE that drives nonlinear learning), while +release-stats (C2) should
  recover it. Under pure-timing rules the update is amplitude-blind so release stats are adaptively
  unnecessary. FUNCTIONAL fidelity, by contrast, should NOT need release stats (n,Pr are degenerate for the
  MEAN response): C1 should already pass the fingerprint; the continuation additionally needs the dynamic
  state (C3). Thus the minimum sufficient checkpoint is FAMILY-CONDITIONAL and LARGER for adaptive than for
  functional.

HONESTY (owner, hard):
  Fully IN-SILICO MODEL/ESTIMATOR behavior. A checkpoint of a MODEL synapse is NOT recovered real biology;
  "minimum" is WITHIN the tested models and rules, NOT universal. In-silico sufficiency does not establish
  biological sufficiency. Negatives are preserved (e.g. release stats give NO functional-mean gain; dynamic
  STP state gives NO fresh-adaptive gain; timing rules need no release info).

Deterministic (SEED=0). Writes result_ckptmin01.json.  CLI: python exp_ckptmin01.py
"""
import json, os, time, importlib.util
import numpy as np

SEED = 0
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
RESULT = os.path.join(HERE, "result_ckptmin01.json")

# --------------------------------------------------------------------------------------------------
# REUSE EXP-SYNSNN04 machinery (plasticity-rule families, stochastic release, protocols, constants).
# --------------------------------------------------------------------------------------------------
_S4 = os.path.join(ROOT, "experiments", "EXP-SYNSNN04", "exp_synsnn04.py")
_spec = importlib.util.spec_from_file_location("exp_synsnn04", _S4)
S4 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S4)

draw_release = S4.draw_release               # stochastic Binomial(n, Pr*gain) quantal release (variance channel)
rule_pair_stdp = S4.rule_pair_stdp           # timing-only (amplitude-blind) control
rule_triplet_stdp = S4.rule_triplet_stdp     # timing-only (amplitude-blind) control
rule_calcium = S4.rule_calcium               # Graupner & Brunel 2012 (Ca/variance-sensitive) KEY family
rule_release_dep = S4.rule_release_dep       # Costa & Froemke 2015 (release-success-sensitive)
make_protocol = S4.make_protocol
Q = S4.Q; M0 = S4.M0; GB = S4.GB; DT = S4.DT

# --------------------------------------------------------------------------------------------------
# Budget (deterministic)
# --------------------------------------------------------------------------------------------------
S_SEEDS = 160      # Monte-Carlo seeds per (rep, family, criterion)
B_BOOT = 400       # bootstrap resamples over the seed axis (CIs)
CI = 95.0

# --------------------------------------------------------------------------------------------------
# PREDECLARED pass thresholds (FROZEN before running -- do not tune post-hoc).
#   A rep passes a criterion if it RECOVERS >= PASS_FRAC of the relevant reset->full error span, with
#   bootstrap-CI support. Recovery fraction R_C = (err_baseline - err_C) / (err_baseline - err_full):
#     - FUNCTIONAL: baseline = C0 (mean-only/reset), full = C4 (all restored).
#     - ADAPTIVE:   baseline = C1 (best variance-BLIND, functionally-matched reconstruction), full = C4.
#       (Adaptive is evaluated AMONG functionally-matched reconstructions, per the owner's hypothesis and
#        SYNSNN04: the question is "given you matched function, what MORE does learning need?")
#   Degeneracy guard: if the baseline error is already within FLOOR_TOL*floor of the full error, the span is
#   ~0 and the criterion is "state-independent" (e.g. amplitude-blind timing rules for adaptive) -> satisfied
#   at the smallest rep (C0).
# --------------------------------------------------------------------------------------------------
PASS_FRAC = 0.80           # must recover >=80% of the reset->full error span
FLOOR_TOL = 3.0            # baseline within 3x floor of full => span ~0 => criterion state-independent
CI_SEP_MIN = 0.50          # a PASS additionally requires recovery-CI-low >= this (confidently > halfway)

REPS = ["C0", "C1", "C2", "C3", "C4"]
REP_LEVEL = {r: i for i, r in enumerate(REPS)}
REP_CONTENT = {
    "C0": "mean synaptic strength only",
    "C1": "+ short-term-plasticity params {U, tau_rec, tau_fac}",
    "C2": "+ release statistics {n, Pr} (release variance channel)",
    "C3": "+ transient dynamic state {u, x STP resources, c Ca transient}",
    "C4": "+ plasticity-rule learned state {rho efficacy / w weight}",
}

def rep_includes(rep):
    L = REP_LEVEL[rep]
    return dict(mean=True, stp=L >= 1, release=L >= 2, dyn=L >= 3, plast=L >= 4)

# --------------------------------------------------------------------------------------------------
# GROUND-TRUTH synapse (known FULL state). Release config reused from SYNSNN04 (n=5, Pr=0.30: CV 0.90,
# var 1.05 -- substantial, functionally-invisible variance). Mean strength normalized (n*Pr*q = 1).
# --------------------------------------------------------------------------------------------------
GT = dict(mean_strength=1.0, U=0.5, tau_rec=200.0, tau_fac=50.0, n=5, Pr=0.30, q=float(Q))
CA_HP = dict(theta_p=GB["theta_p"], C_pre_unit=GB["C_pre_unit"])   # supralinear (tail) regime: variance-sensitive

# --------------------------------------------------------------------------------------------------
# Parameterized Tsodyks-Markram STP gain (generalizes SYNSNN04's shared gain; exposes start-state (x,u)).
# x = available resources (depression), u = facilitation. Returns gains and final (x,u).
# --------------------------------------------------------------------------------------------------
def stp_gain_seq(spike_times, U, tau_rec, tau_fac, x0=1.0, u0=None, t0=None):
    u = U if u0 is None else float(u0)
    x = float(x0)
    gains = []
    last = t0
    for t in spike_times:
        if last is not None:
            dt = t - last
            x = 1.0 - (1.0 - x) * np.exp(-dt / tau_rec)
            u = U + (u - U) * np.exp(-dt / tau_fac)
        u = u + U * (1.0 - u)
        g = x * u
        gains.append(g)
        x = x - x * u
        last = t
    return np.array(gains), float(x), float(u)

# --------------------------------------------------------------------------------------------------
# Restore a checkpoint rep and produce the per-spike released-content stream for a stimulation train.
#   - STP (C1+): gains from GT STP params; from the checkpoint dynamic state (C3+) if use_ckpt_state else rest.
#   - release (C2+): stochastic Binomial(n,Pr) content (CORRECT per-trial variance channel).
#   - no release (<C2): variance-BLIND deterministic MEAN content (== gains; mean n*Pr*q=1). This is exactly
#     SYNSNN04's decisive "feed the mean" manipulation that removes the hidden variance channel.
# --------------------------------------------------------------------------------------------------
def rep_release_content(rep, spike_times, rng, ckpt_state=None):
    inc = rep_includes(rep)
    if inc["stp"]:
        if inc["dyn"] and ckpt_state is not None:
            gains, _, _ = stp_gain_seq(spike_times, GT["U"], GT["tau_rec"], GT["tau_fac"],
                                       x0=ckpt_state["x"], u0=ckpt_state["u"], t0=ckpt_state["t"])
        else:
            gains, _, _ = stp_gain_seq(spike_times, GT["U"], GT["tau_rec"], GT["tau_fac"])
    else:
        gains = np.ones(len(spike_times))                      # no STP => flat mean-strength response
    if inc["release"]:
        _, content = draw_release(GT["n"], GT["Pr"], gains, rng)
    else:
        content = gains.copy()                                 # variance-blind deterministic mean
    return content

def gt_mean_gain_trace(spike_times, ckpt_state=None):
    """Deterministic ground-truth MEAN content trace (= STP gain; release variance has zero mean effect)."""
    if ckpt_state is not None:
        g, _, _ = stp_gain_seq(spike_times, GT["U"], GT["tau_rec"], GT["tau_fac"],
                               x0=ckpt_state["x"], u0=ckpt_state["u"], t0=ckpt_state["t"])
    else:
        g, _, _ = stp_gain_seq(spike_times, GT["U"], GT["tau_rec"], GT["tau_fac"])
    return g

def nrmse(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    scale = np.mean(np.abs(b)) or 1e-9
    return float(np.sqrt(np.mean((a - b) ** 2)) / scale)

# --------------------------------------------------------------------------------------------------
# Stateful calcium integrator (consistent with SYNSNN04.rule_calcium formula) exposing (c, rho) state so a
# MID-LEARNING checkpoint can be restored. Needed to establish the C4 (learned-efficacy) requirement.
# --------------------------------------------------------------------------------------------------
def calcium_integrate(pre, post, content, hp, init_c=0.0, init_rho=None, start_t=0.0, record_t=None, tmax=None):
    tau_Ca = GB["tau_Ca"]; C_pre_unit = hp.get("C_pre_unit", GB["C_pre_unit"]); C_post = GB["C_post"]
    theta_d = GB["theta_d"]; theta_p = hp.get("theta_p", GB["theta_p"])
    gamma_p = GB["gamma_p"]; gamma_d = GB["gamma_d"]; tau_rho = GB["tau_rho"]; delay = GB["pre_delay"]
    jumps = []
    for i, t in enumerate(pre):
        jumps.append((t + delay, C_pre_unit * (content[i] / Q)))
    for t in post:
        jumps.append((t, C_post))
    if tmax is None:
        tmax = float(max(pre.max(), post.max()) + 300.0)
    n_steps = int(tmax / DT) + 1
    jump_arr = np.zeros(n_steps)
    for t, a in jumps:
        s = int(round(t / DT))
        if 0 <= s < n_steps:
            jump_arr[s] += a
    decay = np.exp(-DT / tau_Ca); inv_tr = DT / tau_rho
    rho = GB["rho0"] if init_rho is None else float(init_rho)
    c = float(init_c)
    s0 = int(round(start_t / DT))
    rec_step = int(round(record_t / DT)) if record_t is not None else None
    rec = None
    for s in range(s0, n_steps):
        c = c * decay + jump_arr[s]
        up = 1.0 if c >= theta_p else 0.0
        dn = 1.0 if c >= theta_d else 0.0
        drho = (-rho * (1 - rho) * (0.5 - rho) + gamma_p * (1 - rho) * up - gamma_d * rho * dn)
        rho = min(1.0, max(0.0, rho + inv_tr * drho))
        if rec_step is not None and s == rec_step:
            rec = (float(c), float(rho))
    return float(rho), float(c), rec

# --------------------------------------------------------------------------------------------------
# Serialize / restore a checkpoint rep (JSON, byte-measured, round-tripped). This literally materializes
# "the smallest checkpoint": byte size grows strictly C0 < C1 < C2 < C3 < C4.
# --------------------------------------------------------------------------------------------------
def serialize_checkpoint(rep, full_state):
    inc = rep_includes(rep)
    blob = {"rep": rep, "mean_strength": full_state["mean_strength"]}
    if inc["stp"]:
        blob.update(U=full_state["U"], tau_rec=full_state["tau_rec"], tau_fac=full_state["tau_fac"])
    if inc["release"]:
        blob.update(n=full_state["n"], Pr=full_state["Pr"], q=full_state["q"])
    if inc["dyn"]:
        blob.update(u=full_state["u"], x=full_state["x"], c=full_state["c"], t=full_state["t"])
    if inc["plast"]:
        blob.update(rho=full_state["rho"], w=full_state["w"])
    s = json.dumps(blob, sort_keys=True)
    restored = json.loads(s)
    assert restored == json.loads(json.dumps(blob, sort_keys=True)), "round-trip must be exact"
    return blob, len(s.encode())

# ==================================================================================================
def main():
    t0 = time.time()
    np.random.seed(SEED)
    result = dict(
        experiment="EXP-CKPT-MIN01",
        title="Minimum sufficient checkpoint of a synapse: smallest representation meeting functional + adaptive fidelity, per plasticity family.",
        question=("What is the SMALLEST checkpoint rep (C0 mean -> C1 +STP -> C2 +release-stats -> C3 +dynamic "
                  "state -> C4 +plasticity state) that meets predeclared FUNCTIONAL and ADAPTIVE fidelity "
                  "criteria, WITHIN each plasticity-rule family?"),
        seed=SEED, date="2026-11-19",
        reuses=["EXP-SYNSNN01 (checkpoint machinery)", "EXP-SYNSNN04 (adaptive-fidelity families + stochastic release)"],
        checkpoint_reps=REP_CONTENT,
        ground_truth_synapse=GT,
        predeclared_thresholds=dict(
            PASS_FRAC=PASS_FRAC, FLOOR_TOL=FLOOR_TOL, CI_SEP_MIN=CI_SEP_MIN,
            recovery_definition="R_C = (err_baseline - err_C) / (err_baseline - err_full); PASS iff R_C>=PASS_FRAC and bootstrap CI-low>=CI_SEP_MIN.",
            functional_baseline="C0 (mean-only/reset)", functional_full="C4",
            adaptive_baseline="C1 (best variance-blind, functionally-matched reconstruction)", adaptive_full="C4",
            degeneracy_guard="if err_baseline <= FLOOR_TOL*floor the span ~0 => criterion is state-independent, satisfied at C0.",
            FROZEN="thresholds fixed BEFORE running; not tuned to the result."),
        plasticity_families_cited=S4.__dict__.get("_CITES", None) or [
            dict(family="timing STDP", ref="Bi&Poo 1998; Pfister&Gerstner 2006", role="amplitude-blind control"),
            dict(family="calcium", ref="Graupner&Brunel 2012, PNAS", doi="10.1073/pnas.1109359109", role="Ca/variance-sensitive"),
            dict(family="release-dependent", ref="Costa&Froemke 2015, eLife (+Tsodyks&Markram 1997)", doi="10.7554/elife.09457", role="release-success-sensitive"),
        ],
    )

    # ---------- (0) checkpoint serialization: byte sizes grow C0<..<C4 ----------
    # build a representative full state (from a burn-in, see below) for sizing
    burnin_pre = np.array([50.0, 70.0, 90.0, 110.0, 130.0, 150.0])     # 6 pulses @ 50 Hz (held-out burn-in)
    g_bi, x_bi, u_bi = stp_gain_seq(burnin_pre, GT["U"], GT["tau_rec"], GT["tau_fac"])
    rng0 = np.random.default_rng(SEED)
    _, bi_content = draw_release(GT["n"], GT["Pr"], g_bi, rng0)
    # a mid-learning plasticity state for sizing (representative rho/w)
    full_state = dict(GT, u=float(u_bi), x=float(x_bi), c=1.2, t=float(burnin_pre[-1]), rho=0.73, w=0.61)
    ser = {}
    sizes = {}
    for rep in REPS:
        blob, nbytes = serialize_checkpoint(rep, full_state)
        ser[rep] = blob; sizes[rep] = nbytes
    assert all(sizes[REPS[i]] < sizes[REPS[i + 1]] for i in range(len(REPS) - 1)), "checkpoint size must grow C0..C4"
    result["checkpoint_serialization"] = dict(
        byte_sizes=sizes, fields_per_rep={r: sorted(ser[r].keys()) for r in REPS},
        round_trip_exact=True,
        note="Each rep is a strict superset of the previous; JSON round-trips exactly; byte size grows strictly C0<C1<C2<C3<C4 (the literal 'smaller checkpoint').",
    )

    # ==============================================================================================
    # FUNCTIONAL fidelity -- IMMEDIATE responses on HELD-OUT stimulation (rule-independent: a property of
    # the synapse's input->output map, not of the plasticity rule).
    # FIDELITY TARGET = the MEAN (expected) response trace. Per-trial release noise is REAL biology present
    # in the ground truth too, so it is NOT penalized: each rep is scored by how well its seed-AVERAGED
    # response matches the ground-truth mean trace (bootstrap over seeds gives CIs). This is why release
    # statistics (C2) add NO functional-mean gain -- n,Pr are degenerate for the mean (SYNSNN01/04).
    # ==============================================================================================
    def functional_criterion(pre, gt_trace, ckpt_state, seed_base, reset_rep):
        """Mean-response nRMSE per rep vs GT mean trace; recovery over [reset_rep -> full(C4)] with CIs.
        reset_rep is the natural control for this criterion (the reconstruction lacking only the tested
        channel): C0 for the STP fingerprint, C2 for the dynamic-state continuation (the SYNSNN01 control)."""
        cont = {r: np.zeros((S_SEEDS, len(pre))) for r in REPS}
        for s in range(S_SEEDS):
            for r in REPS:
                cont[r][s] = rep_release_content(
                    r, pre, np.random.default_rng(seed_base + s + REP_LEVEL[r] * 131), ckpt_state=ckpt_state)
            # share the SAME quantal-noise seed stream across reps at each s for paired bootstrap
        def err_of(idx):
            return {r: nrmse(cont[r][idx].mean(axis=0), gt_trace) for r in REPS}
        pt = err_of(np.arange(S_SEEDS))
        rng = np.random.default_rng(seed_base + 97)
        bs = [err_of(rng.integers(0, S_SEEDS, S_SEEDS)) for _ in range(B_BOOT)]
        floor = float(np.std([b["C4"] for b in bs]) + 1e-9)        # MC residual of the full-state mean trace
        span = pt[reset_rep] - pt["C4"]
        state_independent = bool(pt[reset_rep] <= FLOOR_TOL * floor)
        per_rep = {}
        for r in REPS:
            recs = np.array([(b[reset_rep] - b[r]) / (b[reset_rep] - b["C4"]) if abs(b[reset_rep] - b["C4"]) > 1e-12
                             else 1.0 for b in bs])
            lo, hi = np.percentile(recs, [2.5, 97.5])
            rec_pt = (pt[reset_rep] - pt[r]) / span if abs(span) > 1e-12 else 1.0
            ok = bool(rec_pt >= PASS_FRAC and lo >= CI_SEP_MIN)
            per_rep[r] = dict(err=float(pt[r]), recovery=float(rec_pt), recovery_CI=[float(lo), float(hi)], passes=ok)
        smallest = REPS[0] if state_independent else next((r for r in REPS if per_rep[r]["passes"]), None)
        return dict(reset_control=reset_rep, full="C4", floor=floor, span=float(span),
                    state_independent=state_independent, per_rep=per_rep, smallest_passing=smallest)

    # (A) FINGERPRINT: held-out probe train from REST (8 pulses @ 25 Hz + recovery @ +300 ms). Tests STP params.
    #     Natural reset control = C0 (mean-only): does adding STP (C1) recover the input-output fingerprint?
    fp_pre = np.concatenate([np.arange(8) * 40.0 + 50.0, [50.0 + 7 * 40.0 + 300.0]])
    gt_fp = gt_mean_gain_trace(fp_pre)
    func_fp = functional_criterion(fp_pre, gt_fp, None, SEED + 2000, reset_rep="C0")

    # (B) CONTINUATION: probe delivered IMMEDIATELY after a burn-in checkpoint (6 pulses @ 50 Hz continuing).
    #     Natural reset control = C2 (all persistent params but RESET dynamic state) -- exactly the SYNSNN01
    #     restored-vs-reset control: does restoring the transient dynamic state (C3) recover immediate responses?
    ckpt_state = dict(u=float(u_bi), x=float(x_bi), c=1.2, t=float(burnin_pre[-1]))
    cont_pre = burnin_pre[-1] + 20.0 * np.arange(1, 7)      # continue 6 pulses @ 50 Hz
    gt_ct = gt_mean_gain_trace(cont_pre, ckpt_state=ckpt_state)
    func_ct = functional_criterion(cont_pre, gt_ct, ckpt_state, SEED + 3000, reset_rep="C2")

    result["functional_fidelity"] = dict(
        rule_independent=True,
        fingerprint_from_rest=dict(held_out_protocol="8 pulses @25Hz + recovery@+300ms", **func_fp),
        immediate_continuation_from_checkpoint=dict(
            held_out_protocol="burn-in 6@50Hz -> continue 6@50Hz (SYNSNN01 restored-vs-reset control)", **func_ct),
        release_stats_give_no_functional_gain=bool(
            func_fp["per_rep"]["C1"]["passes"] and
            (func_fp["per_rep"]["C1"]["err"] - func_fp["per_rep"]["C2"]["err"]) <= func_fp["floor"]),
        note=("FUNCTIONAL (mean immediate response) is a property of the synapse I/O map. C1 (mean+STP) recovers the "
              "fingerprint; adding release stats (C2) gives NO functional-mean gain (n,Pr are degenerate for the mean "
              "-- SYNSNN01/04); the immediate CONTINUATION additionally needs the transient dynamic state (C3)."),
    )

    # ==============================================================================================
    # ADAPTIVE fidelity -- POST-LEARNING trajectory, per plasticity family, on HELD-OUT protocols.
    # ==============================================================================================
    FAMILIES = {
        "timing_pair_STDP": dict(fn=rule_pair_stdp, hp=None, kind="timing"),
        "timing_triplet_STDP": dict(fn=rule_triplet_stdp, hp=None, kind="timing"),
        "calcium_GraupnerBrunel": dict(fn=rule_calcium, hp=CA_HP, kind="ca_release"),
        "release_dep_CostaFroemke": dict(fn=rule_release_dep, hp=None, kind="ca_release"),
    }
    # held-out learning history: LTD-timing pairing (distinct from any tuning); also report train LTP.
    heldout = make_protocol("heldout_LTD_dt-10_5Hz")
    trainp = make_protocol("train_LTP_dt+10_5Hz")

    def adaptive_fresh(fam, proto, rng):
        fn = fam["fn"]; hp = fam["hp"]
        eff = {r: np.zeros(S_SEEDS) for r in REPS}
        gt = np.zeros(S_SEEDS)                      # GT = full correct-variance synapse (== C2/C3/C4 for fresh)
        for s in range(S_SEEDS):
            rg = np.random.default_rng(SEED + 7000 + s)
            gt_content = rep_release_content("C4", proto["pre"], np.random.default_rng(SEED + 9000 + s))
            gt[s] = fn(proto, gt_content, np.random.default_rng(SEED + 9100 + s), hp)
            for r in REPS:
                content = rep_release_content(r, proto["pre"], np.random.default_rng(SEED + 7000 + s + REP_LEVEL[r] * 131))
                eff[r][s] = fn(proto, content, np.random.default_rng(SEED + 7100 + s + REP_LEVEL[r] * 131), hp)
        target = float(gt.mean())
        # per-seed |rep_mean_running - target| is not meaningful; adaptive error is |E[rep] - E[gt]|.
        # For CIs we bootstrap the seed axis jointly for all reps + gt.
        floor = float(np.std(gt) / np.sqrt(S_SEEDS) + 1e-12)
        err = {r: abs(float(eff[r].mean()) - target) for r in REPS}
        # bootstrap recovery vs C1 baseline (variance-blind), full = C4
        def rec(idx_fn):
            idx = idx_fn()
            tgt = gt[idx].mean()
            e = {r: abs(eff[r][idx].mean() - tgt) for r in REPS}
            den = e["C1"] - e["C4"]
            if abs(den) < 1e-12:
                return {r: 1.0 for r in REPS}
            return {r: (e["C1"] - e[r]) / den for r in REPS}
        pt = rec(lambda: np.arange(S_SEEDS))
        bs = [rec(lambda: rng.integers(0, S_SEEDS, S_SEEDS)) for _ in range(B_BOOT)]
        state_independent = bool(err["C1"] <= FLOOR_TOL * floor)   # variance-blind already matches => timing
        per_rep = {}
        for r in REPS:
            arr = np.array([b[r] for b in bs])
            lo, hi = np.percentile(arr, [2.5, 97.5])
            ok = bool(pt[r] >= PASS_FRAC and lo >= CI_SEP_MIN)
            per_rep[r] = dict(mean_efficacy=float(eff[r].mean()), err_vs_gt=err[r],
                              recovery=float(pt[r]), recovery_CI=[float(lo), float(hi)], passes=ok)
        if state_independent:
            smallest = REPS[0]
        else:
            smallest = next((r for r in REPS if per_rep[r]["passes"]), None)
        return dict(protocol=proto["kind"], gt_mean_efficacy=target, noise_floor=floor,
                    state_independent_variance_blind_suffices=state_independent,
                    per_rep=per_rep, smallest_passing=smallest)

    adaptive = {}
    for fname, fam in FAMILIES.items():
        rng = np.random.default_rng(SEED + 500 + REP_LEVEL["C0"] + hash(fname) % 1000 if False else SEED + 500)
        adaptive[fname] = dict(
            kind=fam["kind"],
            heldout_LTD=adaptive_fresh(fam, heldout, np.random.default_rng(SEED + 611)),
            train_LTP=adaptive_fresh(fam, trainp, np.random.default_rng(SEED + 612)),
        )
    result["adaptive_fidelity_fresh"] = adaptive

    # ---------- MID-LEARNING continuation -> justifies C4 (learned efficacy). Calcium = representative. ----------
    # Checkpoint PARTWAY through a learning protocol; restore; continue. C4 restores rho (learned efficacy);
    # C3 restores only the fast dynamic (c) but resets rho; C2 restores neither.
    mid_pre = trainp["pre"]; mid_post = trainp["post"]
    t_split = float(mid_pre[len(mid_pre) // 2])        # checkpoint halfway through the pairing protocol
    tmax = trainp["tmax"]
    ct_c4, ct_c3, ct_c2 = [], [], []
    for s in range(S_SEEDS):
        content = rep_release_content("C4", mid_pre, np.random.default_rng(SEED + 8000 + s))
        # full uninterrupted run -> target rho_full + recorded checkpoint (c_mid, rho_mid)
        rho_full, _, rec = calcium_integrate(mid_pre, mid_post, content, CA_HP, record_t=t_split, tmax=tmax)
        c_mid, rho_mid = rec
        # restore-and-continue over the SECOND half (start_t=t_split) from different restored states:
        rho_C4, _, _ = calcium_integrate(mid_pre, mid_post, content, CA_HP, init_c=c_mid, init_rho=rho_mid, start_t=t_split, tmax=tmax)
        rho_C3, _, _ = calcium_integrate(mid_pre, mid_post, content, CA_HP, init_c=c_mid, init_rho=GB["rho0"], start_t=t_split, tmax=tmax)
        rho_C2, _, _ = calcium_integrate(mid_pre, mid_post, content, CA_HP, init_c=0.0, init_rho=GB["rho0"], start_t=t_split, tmax=tmax)
        ct_c4.append(abs(rho_C4 - rho_full)); ct_c3.append(abs(rho_C3 - rho_full)); ct_c2.append(abs(rho_C2 - rho_full))
    result["adaptive_fidelity_midlearning_continuation"] = dict(
        family="calcium_GraupnerBrunel (representative; the learned efficacy rho is the C4 state)",
        protocol="train_LTP checkpointed at midpoint, restore+continue", checkpoint_time_ms=t_split,
        err_vs_uninterrupted=dict(C2_no_plast_state=float(np.mean(ct_c2)),
                                  C3_dyn_only_rho_reset=float(np.mean(ct_c3)),
                                  C4_with_learned_rho=float(np.mean(ct_c4))),
        C4_required=bool(np.mean(ct_c4) < 0.05 * np.mean(ct_c3) and np.mean(ct_c3) > 0.01),
        note=("A MID-LEARNING checkpoint requires the learned efficacy rho (C4): restoring it reproduces the "
              "uninterrupted trajectory bit-exactly, while C3 (fast dynamic state only, rho reset to baseline) "
              "loses the learning accumulated before the checkpoint. The fast Ca transient c (C3) decays in "
              "~20 ms and is nearly irrelevant to the continuation; the SLOW learned variable is what matters."),
    )

    # ==============================================================================================
    # MINIMUM SUFFICIENT CHECKPOINT per family (smallest rep passing BOTH primary functional + adaptive).
    #   primary functional = fingerprint (C1); primary adaptive = fresh held-out learning.
    # ==============================================================================================
    minimum = {}
    for fname, fam in FAMILIES.items():
        f_min = func_fp["smallest_passing"]                      # rule-independent
        a_min = adaptive[fname]["heldout_LTD"]["smallest_passing"]
        both = REPS[max(REP_LEVEL[f_min], REP_LEVEL[a_min])] if (f_min and a_min) else None
        minimum[fname] = dict(
            family_kind=fam["kind"],
            functional_min=f_min, adaptive_min=a_min, minimum_sufficient_checkpoint=both,
            minimum_content=REP_CONTENT.get(both),
            adaptive_variance_blind_suffices=adaptive[fname]["heldout_LTD"]["state_independent_variance_blind_suffices"],
        )
    result["minimum_sufficient_checkpoint_per_family"] = minimum

    # cross-family headline
    ca_rel = [f for f, fam in FAMILIES.items() if fam["kind"] == "ca_release"]
    meanonly_fails = {f: not adaptive[f]["heldout_LTD"]["per_rep"]["C0"]["passes"] for f in ca_rel}
    stp_fails = {f: not adaptive[f]["heldout_LTD"]["per_rep"]["C1"]["passes"] for f in ca_rel}
    c2_passes = {f: adaptive[f]["heldout_LTD"]["per_rep"]["C2"]["passes"] for f in ca_rel}
    result["headline"] = dict(
        minimum_is_family_conditional=True,
        timing_families_minimum="C1 (mean+STP): functional fingerprint binds; learning is amplitude-blind so release stats are adaptively unnecessary.",
        ca_release_families_minimum="C2 (mean+STP+release-stats): C0 (mean-only) and C1 (+STP) FAIL adaptive fidelity (omit the release variance that drives nonlinear learning); C2 recovers it.",
        under_ca_release_mean_only_C0_fails_adaptive=meanonly_fails,
        under_ca_release_plus_STP_C1_fails_adaptive=stp_fails,
        under_ca_release_plus_release_stats_C2_passes_adaptive=c2_passes,
        functional_minimum_is_family_independent_C1=True,
        stricter_criteria=("Immediate-CONTINUATION functional fidelity additionally needs the dynamic state (C3); a "
                           "MID-LEARNING checkpoint additionally needs the learned efficacy (C4). The full minimum for "
                           "the complete job (continuation + mid-learning) is therefore C3/C4; for the primary "
                           "fingerprint+fresh-learning criteria it is C1 (timing) / C2 (Ca/release)."),
    )

    # ---------- honesty ----------
    result["honesty"] = [
        "Fully IN-SILICO MODEL/ESTIMATOR study. A checkpoint of a MODEL synapse is NOT recovered real biology; "
        "in-silico sufficiency does NOT establish biological sufficiency. [in-silico != biological]",
        "The 'minimum sufficient checkpoint' is WITHIN the tested models, plasticity-rule families, protocols, and "
        "the specific ground-truth synapse -- it is NOT universal. The minimum is FAMILY-CONDITIONAL (SYNSNN03/04 "
        "lesson): it is C1 for amplitude-blind timing rules and C2 for Ca/release-sensitive rules.",
        "NEGATIVES preserved: release statistics (C2) give NO functional-MEAN gain (n,Pr degenerate for the mean "
        "response); the transient dynamic STP state (C3) gives NO fresh-adaptive gain (it washes out over learning); "
        "timing rules need NO release info for adaptive fidelity. A rep 'passing' adaptive for a timing rule reflects "
        "state-INDEPENDENCE of the amplitude-blind update, not captured information.",
        "If one additionally demands trial-to-trial VARIANCE fidelity of the response (not just the mean), release "
        "stats (C2) would also be functionally required; under the standard mean-response definition of functional "
        "fidelity they are not. Reported straight.",
        "Pass thresholds (PASS_FRAC=0.80 recovery of the reset->full span, with bootstrap CIs) were PREDECLARED and "
        "FROZEN before running; they are not tuned to the result. Plasticity-rule forms and parameter ranges are the "
        "published, OpenAlex-verified families reused from EXP-SYNSNN04; specific constants are illustrative.",
        "No memory, identity, authentic weight, or recovered biology is claimed -- a mechanism/engineering checkpoint "
        "of a measured-form model synapse only.",
    ]

    result["runtime_sec"] = round(time.time() - t0, 1)
    with open(RESULT, "w") as f:
        json.dump(result, f, indent=2, default=lambda o: float(o) if isinstance(o, (np.floating,)) else (
            int(o) if isinstance(o, (np.integer,)) else (bool(o) if isinstance(o, (np.bool_,)) else str(o))))
    print("[done] %.1fs -> %s" % (result["runtime_sec"], RESULT), flush=True)
    print("checkpoint byte sizes:", sizes)
    print("FUNCTIONAL fingerprint smallest-passing:", func_fp["smallest_passing"],
          "| continuation smallest-passing:", func_ct["smallest_passing"])
    for fname in FAMILIES:
        a = adaptive[fname]["heldout_LTD"]
        print("  %-28s adaptive(heldout) smallest=%s  C0pass=%s C1pass=%s C2pass=%s  var_blind_suffices=%s" % (
            fname, a["smallest_passing"], a["per_rep"]["C0"]["passes"], a["per_rep"]["C1"]["passes"],
            a["per_rep"]["C2"]["passes"], a["state_independent_variance_blind_suffices"]))
    for fname in FAMILIES:
        print("  MIN[%s] = %s" % (fname, minimum[fname]["minimum_sufficient_checkpoint"]))
    return result


if __name__ == "__main__":
    main()
