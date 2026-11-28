"""Render results.json -> PILOT_RESULT.md (tables + honest verdict)."""
import json

R = json.load(open("results.json"))
L = []
def w(s=""): L.append(s)

m = R["meta"]
w("# EXP-NEURON-RECON (B1) — PILOT RESULT")
w()
w("**Harness-validation + MDE freeze on 2 HELD HUMAN cells** (488386504, 531526539).")
w("CPU only. Date 2026-11-27. This is NOT a promotable individual-specificity result")
w("(2 human cells, no all-active model shipped → any individual-vs-population claim is")
w("**A1-gated**, per REVIEW.md). Primary metric = gamma coincidence factor Γ (Jolivet–")
w(f"Kistler, Δ={m['delta_ms']} ms, chance-normalized). Vm RMSE reported ONLY on")
w("subthreshold / between-spike segments (suprathreshold Vm is NOT a pass/fail channel).")
w()
w(f"Versions: NEURON {m['versions']['NEURON']} (pinned), AllenSDK {m['versions']['allensdk']}, "
  f"scipy {m['versions']['scipy']}, numpy {m['versions']['numpy']}. "
  f"seed={m['seed']}, wall={m.get('wall_s')}s.")
w()
w("## Pre-registered order (enforced in run_pilot.py)")
w("1. Freeze per-cell/per-split manifest (`frozen_manifest.json`) — explicit sweep IDs, "
  "Split-A amplitude gap, Split-C seed-disjoint, fit-only normalization constants.")
w("2. Per-split MDE from the MATCHING protocol's held-out repeats (bootstrap CI on the "
  "reliability ceiling) — computed BEFORE any held-out fit score was read.")
w("3. Fit AdEx (passive prefit + spiking fit) on TRAIN sweeps only; predict held-out; score.")
w()

for cid, c in R["cells"].items():
    w(f"## Cell {cid}")
    p = c["passive"]
    w(f"Passive prefit (fit-split subthreshold only): C={p['C_pF']} pF, gL={p['gL_nS']} nS, "
      f"EL={p['EL_mV']} mV, R_in={p.get('Rin_Mohm')} MΩ, τm={p.get('tau_ms')} ms.")
    w()
    w("### Reliability ceiling + MDE (within-cell repeats, matching protocol)")
    w("| Split | protocol repeats | ceiling Γ | 95% CI | n_pairs | MDE (Γ) |")
    w("|---|---|---|---|---|---|")
    pnames = {"splitA": "Long-Square (mid-range)", "splitB": "Ramp", "splitC": "Noise 2"}
    for sp in ["splitA", "splitB", "splitC"]:
        d = c["mde"][sp]
        ci = d["ci"]; ci_s = f"[{ci[0]:.2f},{ci[1]:.2f}]" if ci else "n/a"
        w(f"| {sp} | {pnames[sp]} | {d['ceiling']} | {ci_s} | {d['n_pairs']} | {d.get('mde')} |")
    w()
    w("### Held-out prediction: AdEx vs baselines (Γ primary)")
    w("| Split | sweep | amp pA | Γ AdEx | Γ pop-template | Γ trivial-null | Γ passive | Vm RMSE sub (mV) | data/model spk |")
    w("|---|---|---|---|---|---|---|---|---|")
    for sp in ["splitA", "splitB", "splitC"]:
        for r in c["splits"][sp]["predict"]:
            w(f"| {sp} | {r['sweep']} | {r.get('amp_pa')} | {r['gamma_adex']} | "
              f"{r.get('gamma_poptemplate')} | {r.get('gamma_trivial_null')} | "
              f"{r['gamma_passive']} | {r.get('rmse_sub_adex')} | "
              f"{r['n_data_spk']}/{r['n_model_spk']} |")
    w()
    # f-I for split A
    if "fI" in c["splits"]["splitA"]:
        w("### Split-A f–I (held-out high amplitudes)")
        w("| amp pA | rate data Hz | rate model Hz |")
        w("|---|---|---|")
        for r in c["splits"]["splitA"]["fI"]:
            w(f"| {r['amp_pa']} | {r['rate_data_hz']} | {r['rate_model_hz']} |")
        w()

w("## Baseline (d): Allen GLIF reference")
w("The AllenSDK GLIF simulator (`allensdk.model.glif.GlifNeuron`) imports and runs in the")
w("pinned venv, BUT the shipped per-cell GLIF configuration/parameter files (Teeter 2018)")
w("are NOT on disk for either held cell, and fetching them requires the Brain-Map API —")
w("outside this pilot's no-bulk-download / no-network bound. **GLIF reference is therefore")
w("DEFERRED, not run** (reported per REVIEW must #4). It is a published-*reference* ceiling,")
w("not one of the decisive pass/fail bars; the decisive bars (passive floor + population-")
w("template transplant) ARE computed here. The all-active ceiling remains A1-gated (neither")
w("held HUMAN cell ships one; mouse 333604946 is an A1 ceiling candidate, fit json on disk).")
w()
w("## Verdict")
w("See the per-cell tables. Harness soundness is assessed on: (i) no leakage (held sweeps")
w("absent from fit/normalization — enforced by frozen_manifest.json ordering); (ii) splits")
w("executed as frozen (amplitude gap for A, seed-disjoint for C); (iii) MDE computed before")
w("reading held-out fit scores; (iv) the full baseline ladder runs on the identical pipeline.")
w("Individual-specificity is NOT claimed: 2 human cells, single transplant each way — A1-gated.")
w()
w("Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>")

open("PILOT_RESULT.md", "w").write("\n".join(L) + "\n")
print("WROTE PILOT_RESULT.md")
