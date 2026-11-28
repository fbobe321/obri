"""Assertions for EXP-NLRAW01 — bounded signal characterization of the PROVISIONALLY-
authenticated Neuralink Compression-Challenge recordings.

Two layers (both OFFLINE — no network):
  (1) numeric safeguards on the analysis helpers (entropy, AR 1-step R^2, band power) using
      controlled synthetic signals — they prove the metrics behave correctly;
  (2) assertions against the committed experiments/EXP-NLRAW01/result_nlraw01.json:
      the raw data is NOT committed (git-ignored); candidate spikes are LABELED candidate
      threshold crossings (NOT sorted neurons); single-channel / no-geometry is LABELED;
      units are ADU not µV; the required metric families are present and internally consistent.

The raw .zip/.wav are local + gitignored and are NEVER required by this test (it asserts on
the committed JSON). Run: .venv/bin/python -m pytest tests/test_nlraw01.py -q
"""
import os, json, subprocess
import numpy as np
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EXP = os.path.join(ROOT, "experiments", "EXP-NLRAW01", "exp_nlraw01.py")
RESULT = os.path.join(ROOT, "experiments", "EXP-NLRAW01", "result_nlraw01.json")

spec = importlib.util.spec_from_file_location("exp_nlraw01", EXP)
E = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E)          # importing does NOT touch the data (main() guarded)


# ---------------- (1) offline numeric safeguards ----------------
def test_entropy_bounds():
    # constant signal -> 0 bits; uniform over 256 levels -> ~8 bits
    assert E.shannon_entropy_bits(np.zeros(1000, dtype=np.int64)) == 0.0
    rng = np.random.default_rng(0)
    u = rng.integers(0, 256, size=200000).astype(np.int64)
    assert 7.9 < E.shannon_entropy_bits(u) <= 8.0


def test_ar_r2_predictable_vs_white():
    rng = np.random.default_rng(1)
    # strongly autocorrelated AR(1) -> high 1-step R^2; white noise -> ~0
    n = 20000
    w = rng.normal(size=n)
    ar = np.zeros(n)
    for t in range(1, n):
        ar[t] = 0.95 * ar[t - 1] + w[t]
    r2_ar, r1_ar = E.ar_r2(ar, p=4)
    r2_wn, _ = E.ar_r2(w, p=4)
    assert r2_ar > 0.8 and r1_ar > 0.8
    assert r2_wn < 0.05


def test_band_power_localizes_a_tone():
    fs = E.FS
    t = np.arange(fs) / fs
    x = np.sin(2 * np.pi * 1000 * t)                      # 1 kHz tone -> spike band
    from scipy import signal as sg
    f, pxx = sg.welch(x, fs=fs, nperseg=4096)
    p_lfp = E.band_power(f, pxx, *E.LFP_BAND)
    p_spk = E.band_power(f, pxx, *E.SPIKE_BAND)
    p_hi = E.band_power(f, pxx, *E.HIGH_BAND)
    assert p_spk > 50 * (p_lfp + 1e-12)                  # energy concentrated in spike band
    assert p_spk > 50 * (p_hi + 1e-12)


# ---------------- (2) assertions against the committed result ----------------
def _res():
    assert os.path.exists(RESULT), "run experiments/EXP-NLRAW01/exp_nlraw01.py first"
    return json.load(open(RESULT))


def test_data_not_committed_and_gitignored():
    d = _res()
    prov = d["data_provenance"]
    assert prov["committed_to_git"] is False
    assert prov["redistributed"] is False
    assert prov["label"] == "PROVISIONAL"
    assert "no redistribution" in prov["terms_of_use"].lower()
    # the raw data path must be git-ignored (no .zip / .wav ever tracked)
    datapath = os.path.join(ROOT, ".research_data", "neuralink", "A_dovrine_data.zip")
    r = subprocess.run(["git", "-C", ROOT, "check-ignore", datapath],
                       capture_output=True, text=True)
    assert r.returncode == 0 and ".research_data" in r.stdout, "raw data MUST be gitignored"
    # and nothing data-like is tracked under the experiment dir
    tracked = subprocess.run(["git", "-C", ROOT, "ls-files", "experiments/EXP-NLRAW01"],
                             capture_output=True, text=True).stdout.split()
    for p in tracked:
        assert not p.lower().endswith((".wav", ".zip", ".dat", ".bin", ".npy", ".npz")), p


def test_candidate_spikes_labeled_not_sorted_neurons():
    d = _res()
    h = d["honesty"]["candidate_spikes_not_sorted_neurons"]
    assert "CANDIDATE" in h and "NOT" in h
    assert "sorted" in h.lower() and "neuron" in h.lower()
    # waveform block is explicitly a candidate template, not a sorted unit
    wf = d["candidate_spike_waveform_k4"]
    assert "NOT a sorted-unit template" in wf["note"]
    # labeling rule repeats the caveat
    assert "CANDIDATE threshold crossings" in d["labeling_rule"]


def test_single_channel_no_geometry_labeled():
    d = _res()
    sc = d["honesty"]["single_channel_no_geometry"]
    assert "single-channel" in sc.lower()
    assert "NO electrode geometry" in sc or "no electrode geometry" in sc.lower()
    assert "cross-channel" in sc.lower()
    assert d["data_provenance"]["channels"] == 1
    assert "SINGLE-CHANNEL" in d["labeling_rule"]


def test_units_adu_not_uv():
    d = _res()
    u = d["honesty"]["units_adu_not_uv"]
    assert "ADU" in u and "UNKNOWN" in u
    # literature comparison must disclaim µV
    assert "µV" in d["literature_comparison"]["disclaimer"] or "uV" in d["literature_comparison"]["disclaimer"]


def test_metrics_present_and_consistent():
    d = _res()
    agg = d["aggregate"]
    for key in ("bandpower_frac_lfp_lt300", "bandpower_frac_spike_300_3000",
                "bandpower_frac_high_gt3000", "noise_sigma_adu_spikeband",
                "peak_snr_robust", "candidate_spike_rate_hz_k4", "candidate_spike_rate_hz_k5",
                "entropy_bits_per_sample_raw16", "entropy_bits_per_sample_quant8",
                "ar4_1step_prediction_r2", "lag1_autocorr"):
        assert key in agg and np.isfinite(agg[key]["median"]), key
    # band fractions are in [0,1]; quantized entropy <= 8 bits; raw entropy <= 16 bits
    for b in ("bandpower_frac_lfp_lt300", "bandpower_frac_spike_300_3000", "bandpower_frac_high_gt3000"):
        assert 0.0 <= agg[b]["median"] <= 1.0
    assert agg["entropy_bits_per_sample_quant8"]["max"] <= 8.0 + 1e-6
    assert agg["entropy_bits_per_sample_raw16"]["max"] <= 16.0 + 1e-6
    assert 0.0 <= agg["ar4_1step_prediction_r2"]["median"] <= 1.0
    # clipping structure present and concentrated (minority of files)
    cs = d["clipping_structure"]
    assert cs["n_files_with_any_clipping"] < d["n_files_analyzed"]
    assert 0 < cs["overall_clip_fraction"] < 0.05


def test_quality_tiers_partition_and_report_activity():
    d = _res()
    qt = d["quality_tiers"]
    n = d["n_files_analyzed"]
    assert sum(qt["counts"].values()) == n                       # tiers partition the corpus
    assert qt["n_plausible_neural_activity_conservative"] == qt["counts"]["active_cand_spikes"]
    assert qt["n_dead_or_flat"] == qt["counts"]["dead_flat"]
    assert qt["n_non_dead_carrying_spikeband_structure"] == n - qt["counts"]["dead_flat"]
    # conservative active count is a strict subset of non-dead
    assert qt["n_plausible_neural_activity_conservative"] <= qt["n_non_dead_carrying_spikeband_structure"]
    assert "NOT a claim of identified neurons" in qt["note"]


def test_literature_refs_verified_with_dois():
    d = _res()
    refs = d["literature_comparison"]["verified_references"]
    assert len(refs) >= 1
    dois = {r["doi"] for r in refs}
    assert "10.1162/089976604774201631" in dois            # Quian Quiroga et al. 2004 (verified via OpenAlex)
    assert "10.1038/nrn3241" in dois                        # Buzsaki et al. 2012 (verified via OpenAlex)
    for r in refs:
        assert "OpenAlex" in r["verified_via"]
    assert "QUALITATIVE" in d["literature_comparison"]["disclaimer"]


def test_provenance_sha_and_no_large_files():
    d = _res()
    assert d["data_provenance"]["sha256"] == \
        "a2288c85158f05eaf29b4d475c1128e061256511e65322090608ec90c2c2432a"
    assert d["data_provenance"]["sha256_matches_expected"] is True
    expdir = os.path.join(ROOT, "experiments", "EXP-NLRAW01")
    for root, _, files in os.walk(expdir):
        for fn in files:
            fp = os.path.join(root, fn)
            assert not fn.endswith((".wav", ".zip", ".nwb", ".dat", ".bin", ".npz", ".npy")), fn
            assert os.path.getsize(fp) < 2_000_000, (fn, os.path.getsize(fp))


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
