"""Unit tests for the passive SNN scaling observer (benchmark/scaling.py).

Covers (OBRI Harness Amendment): record schema completeness, append/load + dedup,
and the DISCIPLINE guards in the dashboard — WATCH-ONLY below the trend threshold,
saturation guard, an observational trend only with enough non-saturated matched sizes,
the mechanism-vs-capacity-matched-control pairing + increasing-advantage flag, and the
no-measured-energy-on-CPU discipline. No training is launched.

Run: .venv/bin/python -m pytest tests/test_scaling.py -q
"""
import os
import json
import tempfile

from benchmark import scaling as S


def _run(arch="recurrent", nh=128, seed=0, test_acc=0.55, params=None, mech_free=True,
         epochs_cap=60, train_ex=7340, wilson=None):
    """A minimal train_one-style result dict (post-TEST-eval)."""
    params = params if params is not None else (700 * nh + nh * nh + nh * 20)
    return {
        "arch": arch, "seed": seed, "n_hidden": nh, "n_params": params,
        "best_val_acc": test_acc + 0.1, "best_epoch": 20, "epochs_run": 30,
        "epochs_cap": epochs_cap, "train_examples": train_ex, "train_minutes": 2.0,
        "stopped_reason": "early_stop", "test_acc": test_acc,
        "test_spike_rate": 0.2, "test_synops_hidden_per_sample": 1.0e5,
        "test_wilson_ci95": wilson or [test_acc - 0.02, test_acc + 0.02],
        "history": [{"epoch": 20, "train_loss": 0.4, "val_acc": test_acc + 0.1,
                     "val_spike_rate": 0.2}],
    }


def test_record_schema_is_complete_and_honest():
    rec = S.scaling_record(_run(), dataset="SHD", mechanisms=[], n_in=700, n_out=20)
    for k in ("neuron_count_hidden", "synapse_count", "trainable_params", "train_examples",
              "epochs_run", "train_minutes", "final_train_loss", "best_val_acc", "test_acc",
              "epochs_to_best_val", "test_spike_rate", "mechanisms", "model_version", "dataset"):
        assert k in rec, f"missing scaling field {k}"
    # synapse count = input + recurrent + readout weight entries
    assert rec["synapse_count"] == 700 * 128 + 128 * 128 + 128 * 20
    # CPU energy discipline: measured energy is null (no meter), note present
    assert rec["measured_energy_j"] is None
    assert rec["val_loss"] is None and rec["retention_forgetting"] is None   # honest nulls


def test_feedforward_has_no_recurrent_synapses():
    rec = S.scaling_record(_run(arch="feedforward"), dataset="SHD", mechanisms=[], n_in=700, n_out=20)
    assert rec["synapse_count"] == 700 * 128 + 128 * 20   # no nh*nh term


def test_append_load_and_dedup():
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "log.jsonl")
        recs = [S.scaling_record(_run(seed=s), dataset="SHD", mechanisms=[], n_in=700, n_out=20,
                                 model_version="abc") for s in (0, 1)]
        assert S.append_records(recs, path=p) == 2
        assert S.append_records(recs, path=p) == 0           # dedup: identical keys skipped
        assert len(S.load_log(p)) == 2


def test_dashboard_watch_only_below_threshold():
    recs = [S.scaling_record(_run(nh=128, seed=s, test_acc=0.55), dataset="SHD",
                             mechanisms=[], n_in=700, n_out=20, model_version="v") for s in (0, 1, 2)]
    md = S.build_dashboard(recs)
    assert "WATCH ONLY" in md                      # 1 distinct size < 4
    assert "No mechanism-vs-control pairs" in md


def test_dashboard_reports_trend_only_with_enough_sizes():
    # 4 distinct non-saturated sizes, same budget/mech -> observational trend allowed
    recs = []
    for nh, acc in [(64, 0.50), (128, 0.55), (256, 0.60), (512, 0.64)]:
        recs.append(S.scaling_record(_run(nh=nh, test_acc=acc), dataset="SHD",
                                     mechanisms=[], n_in=700, n_out=20, model_version="v"))
    md = S.build_dashboard(recs)
    assert "Observational trend" in md and "increasing" in md
    assert "not a validated scaling law" in md     # labeled observational, not a law


def test_dashboard_saturation_guard():
    recs = []
    for nh, acc in [(64, 0.96), (128, 0.97), (256, 0.98), (512, 0.985)]:
        recs.append(S.scaling_record(_run(nh=nh, test_acc=acc), dataset="SHD",
                                     mechanisms=[], n_in=700, n_out=20, model_version="v"))
    md = S.build_dashboard(recs)
    assert "Near ceiling" in md                    # saturated -> no trend even with 4 sizes
    assert "Observational trend" not in md


def test_increasing_advantage_pairing_and_flag():
    # capacity-matched: a mechanism run and a B0 run at the SAME trainable_params per size
    recs = []
    for nh, mech_acc, ctrl_acc in [(128, 0.60, 0.55), (256, 0.70, 0.60)]:
        params = 700 * nh + nh * nh + nh * 20
        recs.append(S.scaling_record(
            _run(nh=nh, test_acc=ctrl_acc, params=params,
                 wilson=[ctrl_acc - 0.01, ctrl_acc + 0.01]),
            dataset="SHD", mechanisms=[], n_in=700, n_out=20, model_version="v"))
        recs.append(S.scaling_record(
            _run(nh=nh, test_acc=mech_acc, params=params,
                 wilson=[mech_acc - 0.01, mech_acc + 0.01]),
            dataset="SHD", mechanisms=["B2_stp"], n_in=700, n_out=20, model_version="v"))
    pairs = S._mechanism_vs_control_pairs(recs)
    key = ("SHD", "recurrent", ("B2_stp",))
    assert key in pairs
    gaps = [g for (_, g, _) in pairs[key]]
    assert gaps == sorted(gaps) and gaps[0] < gaps[-1]        # advantage grows with size
    md = S.build_dashboard(recs)
    assert "advantage grows with size" in md
    # CI separation computed from wilson intervals (0.59-0.61 vs 0.54-0.56 -> separated)
    assert all(sep for (_, _, sep) in pairs[key])


def test_no_control_means_no_pairs():
    recs = [S.scaling_record(_run(nh=128), dataset="SHD", mechanisms=["B2_stp"],
                             n_in=700, n_out=20, model_version="v")]   # mechanism but no B0 control
    assert S._mechanism_vs_control_pairs(recs) == {}
