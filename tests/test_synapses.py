"""Tests for Track C/P synapse + plasticity components (PRD v1.3)."""

import numpy as np
import pytest

from projectv.living.reconstruction import Passive
from projectv.synapses import chemical, circuit
from projectv.synapses.receptors import AMPA, NMDA, GABAA
from projectv.synapses.chemical import TsodyksMarkram
from projectv.synapses.plasticity import STDP
from projectv.synapses.electrical import GapJunction

P = Passive(rin_Mohm=150.0, tau_ms=12.0, vrest_mV=-70.0)


# -- receptors --------------------------------------------------------------
def test_ampa_conductance_rises_then_decays():
    r = AMPA(gmax_nS=1.0)
    r.add_release(1.0)
    gs = []
    for _ in range(400):
        r.step(0.05)
        gs.append(r.conductance_nS())
    assert max(gs) > 0
    assert gs[-1] < max(gs) * 0.1          # decayed back down


def test_nmda_mg_block_monotonic_in_voltage():
    r = NMDA(gmax_nS=1.0)
    b = [r.block(v) for v in (-80, -40, 0, 40)]
    assert all(x < y for x, y in zip(b, b[1:]))   # unblocks with depolarisation


# -- short-term plasticity --------------------------------------------------
def test_tsodyks_markram_depression_and_facilitation():
    dep = TsodyksMarkram(U=0.6, tau_f_ms=50, tau_d_ms=800)
    r1 = dep.release(0.0); r2 = dep.release(20.0)
    assert r2 < r1                                  # depressing

    fac = TsodyksMarkram(U=0.15, tau_f_ms=500, tau_d_ms=50)
    f1 = fac.release(0.0); f2 = fac.release(20.0)
    assert f2 > f1                                  # facilitating


# -- chemical synapse into a cell ------------------------------------------
def test_glutamatergic_epsp_depolarises():
    res = circuit.simulate_pair([0.05], chemical.glutamatergic(gmax_ampa=1.0),
                                passive=P, dur_s=0.3)
    assert res["psp_amplitude_mV"] > 0


def test_gabaergic_outward_current_when_depolarised():
    res = circuit.simulate_pair([0.05], chemical.gabaergic(gmax=1.0),
                                v_clamp_mV=-50.0, dur_s=0.2)
    assert res["peak_i_syn_pA"] > 0                 # outward/hyperpolarising


def test_paired_pulse_depressing_vs_facilitating():
    dep = circuit.paired_pulse_ratio([], chemical.glutamatergic(depressing=True), P, 50)
    fac = circuit.paired_pulse_ratio([], chemical.glutamatergic(depressing=False), P, 50)
    assert dep < 1.0 < fac


# -- STDP -------------------------------------------------------------------
def test_saturating_is_compressive():
    from projectv.synapses import stp_models as sm
    t = [i * 20.0 for i in range(8)]                 # 50 Hz train
    base = sm.rel_single_tm(t, 0.5, 100.0, 400.0)
    big_k = sm.rel_saturating(t, 0.5, 100.0, 400.0, 100.0)   # k large -> ~ single-TM
    assert np.allclose(np.array(big_k) / big_k[0], np.array(base) / base[0], atol=0.02)
    # saturation COMPRESSES -> amplitude ratio is LESS depressed (closer to 1)
    small_k = sm.rel_saturating(t, 0.5, 100.0, 400.0, 0.1)
    assert (small_k[-1] / small_k[0]) > (base[-1] / base[0])


def test_desensitization_increases_depression():
    from projectv.synapses import stp_models as sm
    t = [i * 20.0 for i in range(8)]
    base = sm.rel_single_tm(t, 0.5, 100.0, 400.0)
    # desensitization adds multiplicative run-down -> MORE depressed ratio
    des = sm.rel_desensitizing(t, 0.5, 100.0, 400.0, 0.2, 200.0)
    assert (des[-1] / des[0]) < (base[-1] / base[0])
    # d -> 0 recovers single-TM behaviour
    none = sm.rel_desensitizing(t, 0.5, 100.0, 400.0, 0.0, 200.0)
    assert np.allclose(np.array(none) / none[0], np.array(base) / base[0], atol=1e-6)


def test_combined_increases_depression_and_reduces_to_single_tm():
    from projectv.synapses import stp_models as sm
    t = [i * 10.0 for i in range(12)]              # 100 Hz, 12-pulse train
    base = sm.rel_single_tm(t, 0.5, 100.0, 400.0)
    # coupled release-depletion + release-dependent desensitization -> MORE depressed
    comb = sm.rel_combined(t, 0.5, 100.0, 400.0, 0.5, 200.0)
    assert (comb[-1] / comb[0]) < (base[-1] / base[0])
    # d -> 0 recovers single-TM behaviour exactly (nested)
    none = sm.rel_combined(t, 0.5, 100.0, 400.0, 0.0, 200.0)
    assert np.allclose(np.array(none) / none[0], np.array(base) / base[0], atol=1e-9)
    # jointly-constrained (tau_des = tau_d) variant: also more depressed, also nested
    tied = sm.rel_combined_tied(t, 0.5, 100.0, 400.0, 0.5)
    assert (tied[-1] / tied[0]) < (base[-1] / base[0])
    tied0 = sm.rel_combined_tied(t, 0.5, 100.0, 400.0, 0.0)
    assert np.allclose(np.array(tied0) / tied0[0], np.array(base) / base[0], atol=1e-9)
    # D stays a valid fraction even at large d (clamp): amplitudes never go negative
    big = sm.rel_combined(t, 0.9, 100.0, 400.0, 3.0, 50.0)
    assert all(x >= 0.0 for x in big)


def test_fast_refractory_increases_depression_and_reduces_to_single_tm():
    from projectv.synapses import stp_models as sm
    t = [i * 10.0 for i in range(12)]              # 100 Hz, 12-pulse train
    base = sm.rel_single_tm(t, 0.5, 100.0, 400.0)
    # multiplicative fast refractory pool -> MORE depressed ratio
    fr = sm.rel_fast_refractory(t, 0.5, 100.0, 400.0, 0.4, 25.0)
    assert (fr[-1] / fr[0]) < (base[-1] / base[0])
    # f -> 0 recovers single-TM behaviour exactly (nested)
    none = sm.rel_fast_refractory(t, 0.5, 100.0, 400.0, 0.0, 25.0)
    assert np.allclose(np.array(none) / none[0], np.array(base) / base[0], atol=1e-9)
    # amplitudes stay non-negative
    assert all(x >= 0.0 for x in fr)
    # HIGH-FREQUENCY-SPECIFIC: at 10 Hz (ISI=100ms >> tau_r) the fast pool recovers
    # between pulses, so the extra depression is far smaller than at 100 Hz.
    t_lo = [i * 100.0 for i in range(12)]          # 10 Hz
    fr_lo = sm.rel_fast_refractory(t_lo, 0.5, 100.0, 400.0, 0.4, 25.0)
    base_lo = sm.rel_single_tm(t_lo, 0.5, 100.0, 400.0)
    extra_hi = (base[-1] / base[0]) - (fr[-1] / fr[0])
    extra_lo = (base_lo[-1] / base_lo[0]) - (fr_lo[-1] / fr_lo[0])
    assert extra_hi > extra_lo                     # bites more at high frequency


def test_use_dependent_increases_depression_and_reduces_to_single_tm():
    from projectv.synapses import stp_models as sm
    t = [i * 10.0 for i in range(12)]              # 100 Hz, 12-pulse train
    base = sm.rel_single_tm(t, 0.5, 100.0, 400.0)
    # use-dependent decline of release probability -> MORE depressed ratio
    ud = sm.rel_use_dependent(t, 0.5, 100.0, 400.0, 0.2, 200.0)
    assert (ud[-1] / ud[0]) < (base[-1] / base[0])
    # g -> 0 recovers single-TM behaviour exactly (nested)
    none = sm.rel_use_dependent(t, 0.5, 100.0, 400.0, 0.0, 200.0)
    assert np.allclose(np.array(none) / none[0], np.array(base) / base[0], atol=1e-9)
    assert all(x >= 0.0 for x in ud)
    # NOTE (V-045 finding): unlike fast_refractory, a use-dependent decline of U is
    # NOT high-frequency-selective in the induction RATIO — resource depletion
    # already dominates at high frequency, so its marginal effect on the ratio is
    # actually larger at LOW frequency. We therefore assert only direction+nesting
    # here; the held-out experiment quantifies the (lack of) high-freq benefit.


def test_dittman_calcium_recovery_direction_and_reduces_to_single_tm():
    from projectv.synapses import stp_models as sm
    t = [i * 10.0 for i in range(12)]              # 100 Hz, 12-pulse train
    base = sm.rel_single_tm(t, 0.5, 100.0, 400.0)

    # STANDARD DRS Ca-dependent recovery ACCELERATES recovery at high activity
    # -> LESS depression (WRONG direction for V-040's residual).
    acc = sm.rel_dittman(t, 0.5, 100.0, 400.0, 3.0, 100.0)
    assert (acc[-1] / acc[0]) > (base[-1] / base[0])      # less depressed than single_tm

    # Activity-dependent SLOWING of recovery -> MORE depression (right direction).
    slow = sm.rel_dittman_slowed(t, 0.5, 100.0, 400.0, 3.0, 100.0)
    assert (slow[-1] / slow[0]) < (base[-1] / base[0])    # more depressed than single_tm

    # rho -> 0 makes recovery Ca-INdependent => EXACTLY single_tm (both variants, nested).
    none_a = sm.rel_dittman(t, 0.5, 100.0, 400.0, 0.0, 100.0)
    assert np.allclose(np.array(none_a) / none_a[0], np.array(base) / base[0], atol=1e-9)
    none_s = sm.rel_dittman_slowed(t, 0.5, 100.0, 400.0, 0.0, 100.0)
    assert np.allclose(np.array(none_s) / none_s[0], np.array(base) / base[0], atol=1e-9)

    # amplitudes stay non-negative (x remains a valid resource fraction)
    assert all(x >= 0.0 for x in acc) and all(x >= 0.0 for x in slow)

    # NOTE (V-048 finding): like use_dependent, the SLOWING variant's effect on the
    # induction RATIO is NOT high-frequency-selective — at high frequency resource
    # depletion already dominates (x near 0), so suppressing recovery changes the
    # ratio LESS than at low frequency, where there is more recovery to suppress.
    # We therefore assert only direction + exact nesting here; the held-out
    # experiment (exp_vf048) quantifies the (lack of) high-freq benefit.


def test_stdp_window_sign():
    s = STDP()
    assert s.pair(10.0) > 0        # pre before post -> potentiation
    assert s.pair(-10.0) < 0       # post before pre -> depression


def test_stdp_potentiates_on_causal_pairing():
    s = STDP(w0=0.5)
    dt, period, reps = 0.5, 100.0, 20
    pre_k = {int(round((r * period + 10) / dt)) for r in range(reps)}   # pre at +10 ms
    post_k = {int(round((r * period + 15) / dt)) for r in range(reps)}  # post at +15 ms
    for k in range(int(reps * period / dt)):
        s.step(dt, k in pre_k, k in post_k)
    assert s.w > 0.5              # net potentiation (pre consistently before post)


# -- gap junction -----------------------------------------------------------
def test_gap_junction_current_sign():
    gj = GapJunction(g_nS=1.0)
    # j more depolarised than i -> current should depolarise i (negative in
    # the subtracted convention)
    assert gj.current_into_i_pA(v_i_mV=-70, v_j_mV=-50) < 0
