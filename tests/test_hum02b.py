"""Light tests for EXP-HUM02b (multi-cell generality of the AdEx-over-LIF advantage).

Fast checks: the aggregation / winner / verdict helpers on synthetic inputs (no simulation),
plus ONE real single-cell run (HH off, to stay quick) exercising the reuse of the validated
EXP-HUM02 task machinery and the held-out split / leakage reporting.
"""
from __future__ import annotations

import importlib.util
import os
import warnings

import pytest

warnings.filterwarnings("ignore")

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RUNNER = os.path.join(ROOT, "experiments", "EXP-HUM02b", "run_multicell.py")
DATA_DIR = os.path.join(ROOT, "data", "raw", "dandi_000023")
CANON_NWB = os.path.join(DATA_DIR, "sub-676839274_ses-677060197_icephys.nwb")


def _load_runner():
    spec = importlib.util.spec_from_file_location("hum02b_runner", RUNNER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_winner_and_tolerance():
    m = _load_runner()
    # lower-is-better: AdEx smaller nrmse -> AdEx wins
    assert m._winner(0.5, 0.8, "nrmse") == 1
    assert m._winner(0.8, 0.5, "nrmse") == -1
    # within tie tolerance -> tie
    assert m._winner(0.50, 0.51, "nrmse") == 0
    # corr is higher-is-better
    assert m._winner(0.9, 0.7, "corr") == 1
    # missing -> None
    assert m._winner(None, 0.5, "nrmse") is None


def test_bootstrap_ci_excludes_zero_on_consistent_advantage():
    m = _load_runner()
    ci = m._bootstrap_ci([0.10, 0.12, 0.14, 0.13])
    assert ci["n"] == 4 and ci["mean"] > 0
    assert ci["ci95"][0] > 0        # all-positive advantage -> CI strictly above 0


def test_aggregate_and_verdict_structure_synthetic():
    m = _load_runner()
    # two synthetic cells where AdEx always beats LIF on E2 nrmse
    def cell(cid, lif_e2_nrmse, adex_e2_nrmse):
        lvl = lambda nr, mae: {"corr": 0.9, "nrmse": nr, "sub_rmse_mV": 5.0,
                               "spike_count_mae": mae, "n_heldout": 1}
        return {"cell": cid, "leakage_check": {"passed": True},
                "candidates": {
                    "LIF": {"E1": lvl(0.5, 5), "E2": lvl(lif_e2_nrmse, 20)},
                    "AdEx": {"E1": lvl(0.5, 5), "E2": lvl(adex_e2_nrmse, 4)}}}
    cells = [cell("A", 0.85, 0.70), cell("B", 0.95, 0.78)]
    agg = m.aggregate(cells)
    assert set(agg) == {"E1", "E2"}
    vd = m._verdict(agg, len(cells))
    assert vd["E2_nrmse"]["tally"]["adex_win"] == 2
    assert vd["E2_nrmse"]["verdict"] == "AdEx wins on ALL cells"
    assert vd["E2_spike_count_mae"]["tally"]["adex_win"] == 2


@pytest.mark.skipif(not os.path.exists(CANON_NWB), reason="DANDI 000023 data not present")
def test_single_real_cell_runs_and_reports_heldout():
    m = _load_runner()
    res = m.run_cell(CANON_NWB, use_hh=False)      # HH off -> fast
    assert res["cell"] == "676839274"
    # amplitude-disjoint split: E1 interior, E2 strictly above training max
    assert res["n_e1_sweeps"] >= 1 and res["n_e2_sweeps"] >= 1
    assert min(res["e2_amps_pA"]) > res["train_max_amp_pA"]
    assert "passed" in res["leakage_check"]
    # E3 is not_evaluable for every candidate (biological)
    for cand in ("LIF", "AdEx"):
        assert res["candidates"][cand]["E3"] == "not_evaluable"
    # canonical cell reproduces the EXP-HUM02 signal: AdEx beats LIF on E2 voltage nrmse
    lif_e2 = res["candidates"]["LIF"]["E2"]["nrmse"]
    adex_e2 = res["candidates"]["AdEx"]["E2"]["nrmse"]
    assert adex_e2 < lif_e2
