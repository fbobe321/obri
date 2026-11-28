"""Track B cellular module tests.

The analytic passive-fit math is tested without NEURON. The NEURON-dependent
smoke tests are skipped automatically if NEURON is not installed (it is an
optional, gate-specific dependency — see requirements-track-b.txt).
"""

import math

import pytest

from projectv.cellular.single_cell import fit_passive


def test_fit_passive_recovers_targets_analytically():
    # τ = cm/g_pas (cm in µF/cm², τ in ms) ; Rin = 1/(g_pas·area)
    pf = fit_passive(rin_Mohm=78.0, tau_ms=27.3, vrest_mV=-80.5, cm_uF_cm2=1.0)
    # g_pas = cm*1e-3/tau
    assert pf.g_pas_S_cm2 == pytest.approx(1e-3 / 27.3, rel=1e-6)
    # Rin reconstructed from fitted params
    rin_recovered = 1.0 / (pf.g_pas_S_cm2 * pf.area_cm2) / 1e6
    assert rin_recovered == pytest.approx(78.0, rel=1e-6)
    # area = π·diam·L with L=diam, µm²→cm²
    assert pf.area_cm2 == pytest.approx(math.pi * pf.diam_um ** 2 * 1e-8, rel=1e-6)
    assert pf.e_pas_mV == -80.5


neuron = pytest.importorskip("neuron", reason="NEURON optional (Track B dep)")


def test_neuron_environment_smoke():
    from projectv.cellular import verify_electrical, verify_rxd
    elec = verify_electrical()
    assert elec["passed"] and elec["spike_count"] > 0 and elec["reproducible"]
    chem = verify_rxd()
    assert chem["passed"] and chem["max_relative_error"] < 0.02


def test_passive_fit_simulates_close_to_targets():
    from projectv.cellular.single_cell import SomaModel, fit_passive
    pf = fit_passive(rin_Mohm=78.0, tau_ms=27.3, vrest_mV=-80.5)
    m = SomaModel(pf)
    assert abs(m.resting_potential() - (-80.5)) < 2.0        # within 2 mV
    assert abs(m.input_resistance() - 78.0) / 78.0 < 0.05    # within 5%
