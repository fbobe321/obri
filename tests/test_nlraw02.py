"""Assertions for EXP-NLRAW02 (OBRI NL-DATA01 Phase C, OWNER PRIORITY).

Two layers (OFFLINE — no network):
  (1) numeric safeguards on the core metrics (R^2, binned entropy, uniform quantizer, equal-budget
      PCA-vs-amplitude shape coding) on controlled synthetic signals — they prove the metrics behave;
  (2) assertions against the committed result_nlraw02.json — required by the directive:
        * data NOT committed (no .zip/.wav under the experiment dir; manifest declares gitignored),
        * leakage-free TRAIN/TEST FILE split (disjoint) + held-out time split,
        * equal-bit-budget comparison PRESENT (matched per-event payload, within tolerance),
        * entropy != biological-information disclaimer LABELED,
        * PROVISIONAL label present,
      plus internal consistency of the information-lost story (raw -> events -> counts).

Run: .venv/bin/python -m pytest tests/test_nlraw02.py -q   (or execute directly)
"""
import os
import json
import importlib.util

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EXP = os.path.join(ROOT, "experiments", "EXP-NLRAW02", "exp_nlraw02.py")
RESULT = os.path.join(ROOT, "experiments", "EXP-NLRAW02", "result_nlraw02.json")
MANIFEST = os.path.join(ROOT, "data-manifests", "neuralink_challenge_provisional.yaml")

spec = importlib.util.spec_from_file_location("exp_nlraw02", EXP)
E = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E)   # no network at import


# ---------------- (1) offline numeric safeguards ----------------
def test_r2_bounds():
    rng = np.random.default_rng(0)
    x = rng.normal(size=500)
    assert abs(E.r2(x, x) - 1.0) < 1e-9                       # perfect prediction -> 1
    assert abs(E.r2(x, np.full_like(x, x.mean()))) < 1e-9     # mean predictor -> 0
    assert E.r2(x, -x) < 0                                    # anti-correlated -> negative


def test_binned_entropy_monotone():
    # a 2-level signal has ~1 bit; a uniform 256-level signal ~8 bits
    two = np.array([0, 1] * 1000, dtype=np.int64)
    assert abs(E.binned_entropy_bits(two) - 1.0) < 1e-6
    many = np.tile(np.arange(256, dtype=np.int64), 40)
    assert E.binned_entropy_bits(many) > 7.9


def test_uniform_quantizer_native_depth_detection():
    # a signal that lives on a 10-bit grid is reproduced near-losslessly by a 10-bit quantizer
    rng = np.random.default_rng(1)
    step = 65535 / 1023.0
    codes = rng.integers(0, 1024, size=5000)
    x = (-32768 + codes * step)
    xq10 = E.quant(x, -32768.0, 32767.0, 10)
    assert np.sqrt(np.mean((x - xq10) ** 2)) < 1.0           # 10-bit grid -> near-lossless
    xq8 = E.quant(x, -32768.0, 32767.0, 8)
    assert np.sqrt(np.mean((x - xq8) ** 2)) > 10.0           # 8-bit genuinely lossy


def test_equal_budget_shape_beats_amplitude_when_shape_varies():
    # synthetic: windows = amplitude * base_shape + shape_variation along a 2nd mode.
    rng = np.random.default_rng(2)
    L = 41
    base = np.hanning(L) * -1.0                               # symmetric negative bump
    base = base / np.linalg.norm(base)
    mode2 = np.linspace(-1, 1, L)                             # antisymmetric ramp
    mode2 = mode2 - (mode2 @ base) * base                     # orthogonalize vs base
    mode2 = mode2 / np.linalg.norm(mode2)
    n = 400
    amps = rng.uniform(0.8, 1.2, n)
    s2 = rng.normal(0, 0.3, n)                                # orthogonal shape variation amplitude-coding cannot see
    W = amps[:, None] * base[None, :] + s2[:, None] * mode2[None, :]
    mean_w = W.mean(0)
    comps = np.linalg.svd(W - mean_w, full_matrices=False)[2][:4]
    # amplitude-only reconstruction (R4-like): best scalar scale of the template
    template = mean_w
    tt = template[np.argmin(template)]
    a = W[:, np.argmin(template)]
    r4 = template[None, :] * (a / tt)[:, None]
    # PCA shape reconstruction (R7-like) with K=4
    C = (W - mean_w) @ comps.T
    r7 = mean_w + C @ comps
    gm = W.mean()
    def pr2(p):
        return 1 - np.sum((W - p) ** 2) / np.sum((W - gm) ** 2)
    assert pr2(r7) > pr2(r4) + 0.05                          # shape coding recovers the 2nd mode


# ---------------- (2) assertions against the committed result ----------------
def _res():
    assert os.path.exists(RESULT), "run exp_nlraw02.py first"
    return json.load(open(RESULT))


def test_provisional_and_entropy_disclaimer_labeled():
    d = _res()
    assert d["data"]["provisional"] is True
    h = d["honesty"]
    # entropy != biological information disclaimer must be present and explicit
    key = "entropy_is_not_biological_information"
    assert key in h
    txt = h[key].lower()
    assert "not biological information" in txt
    assert "retained entropy" in txt and "retained neural meaning" in txt
    assert "PROVISIONAL" in h["provisional_label"]
    assert h["single_channel_only"] is True
    assert "candidate" in h["candidate_spikes_not_sorted_neurons"].lower()
    # labeling rule must also be echoed in predeclared primary metric
    assert "R^2" in d["predeclared"]["primary_metric"]


def test_leakage_free_split():
    d = _res()
    s = d["split"]
    assert s["disjoint_files"] is True
    assert s["n_train_files"] > 0 and s["n_test_files"] > 0
    assert "first half" in s["held_out_time"].lower() and "second half" in s["held_out_time"].lower()
    assert "TRAIN files only" in s["codec_fit"]
    # the fitted codec/template/quantizer ranges are TRAIN-only (asserted via the design string)
    assert "template" in s["codec_fit"] and "quantizer ranges" in s["codec_fit"]


def test_equal_bit_budget_comparison_present():
    d = _res()
    eb = d["equal_bit_budget_R7_vs_R4"]
    # matched per-event budget present, within the predeclared tolerance
    assert eb["matched_payload_bits_per_event"] > 0
    assert eb["budget_within_tolerance"] is True
    assert abs(eb["matched_bits_per_sample_R4"] - eb["matched_bits_per_sample_R7"]) <= \
        eb["tolerance"] * max(eb["matched_bits_per_sample_R4"], 1e-9)
    # a real head-to-head with a bootstrap CI and a decision
    assert "R4_shape_r2" in eb and "R7_shape_r2" in eb
    assert len(eb["bootstrap_ci_delta_95"]) == 2
    assert eb["n_boot"] > 100
    # the "hybrid preserves more" verdict must be consistent with the CI lower bound
    assert eb["hybrid_preserves_more_shape"] == (eb["bootstrap_ci_delta_95"][0] > 0)
    # payload sweep is monotone-ish: at the lowest budget R7 does NOT beat R4 (honest negative),
    # and the advantage grows with budget
    sw = eb["payload_sweep"]
    lo = sw[str(min(int(k) for k in sw))]
    hi = sw[str(max(int(k) for k in sw))]
    assert lo["delta_R7_minus_R4"] <= hi["delta_R7_minus_R4"]
    assert lo["delta_R7_minus_R4"] < 0.05                    # near-tie at the lowest budget


def test_information_lost_monotone_raw_events_counts():
    d = _res()
    il = d["information_lost_raw_to_events_to_counts"]
    # events keep SOME spike-shape info; counts keep essentially none (shape R^2 == 0 structurally)
    assert il["raw_to_events_best_spike_shape_r2"] > 0.3
    assert il["events_to_counts_spike_shape_r2"] == 0.0
    # counts waveform R^2 <= events waveform R^2 (information strictly lost events -> counts)
    counts_wf = d["representations"]["R5_binned_counts"]
    for bw, v in counts_wf.items():
        assert v["mean_waveform_r2"] <= d["representations"]["R4_threshold_events"]["mean_waveform_r2"] + 1e-6
        assert v["spike_shape_recoverable"] is False
    # lossless is exact
    assert "0" in str(il["raw_to_lossless"])


def test_native_resolution_finding():
    d = _res()
    nr = d["native_resolution"]
    assert nr["native_bit_depth"] == 10
    assert nr["unique_int16_levels_corpus"] == 1023
    # lossless bits/sample is well below the nominal 16 (container padding)
    assert d["representations"]["R1_lossless_zlib"]["mean_bits_per_sample"] < 12.0
    assert d["representations"]["R1_lossless_zlib"]["bit_exact"] is True


def test_data_not_committed():
    d = _res()
    assert d["data"]["local_only_not_committed"] is True
    # no raw data under the experiment dir, and no oversized blobs committed
    expdir = os.path.join(ROOT, "experiments", "EXP-NLRAW02")
    for root, _, files in os.walk(expdir):
        for fn in files:
            assert not fn.lower().endswith((".zip", ".wav", ".flac", ".npy", ".npz")), fn
            assert os.path.getsize(os.path.join(root, fn)) < 2_000_000, fn
    # the manifest must declare the data gitignored / not redistributed
    assert os.path.exists(MANIFEST), "neuralink_challenge_provisional.yaml missing"
    man = open(MANIFEST).read().lower()
    assert "gitignore" in man or "not committed" in man
    assert "no redistribution" in man or "not redistributed" in man or "no-redistribution" in man


def test_preserved_negatives_present():
    d = _res()
    assert len(d["preserved_negatives"]) >= 4
    joined = " ".join(d["preserved_negatives"]).lower()
    assert "natively 10-bit" in joined or "native" in joined
    assert "not" in joined


if __name__ == "__main__":
    import traceback
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    passed = 0
    for fn in fns:
        try:
            fn(); print("PASS", fn.__name__); passed += 1
        except Exception:
            print("FAIL", fn.__name__); traceback.print_exc()
    print(f"\n{passed}/{len(fns)} passed")
    raise SystemExit(0 if passed == len(fns) else 1)
