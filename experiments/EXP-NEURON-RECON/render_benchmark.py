"""Render BENCHMARK_RESULT.md tables from frozen_manifest_full.json + results_full.json.
Emits the per-cell table + aggregate block to /tmp so the human-written verdict can
wrap them. Numbers only here; prose verdict is composed separately (honesty)."""
import json
HERE = "experiments/EXP-NEURON-RECON"
man = json.load(open(f"{HERE}/frozen_manifest_full.json"))
res = json.load(open(f"{HERE}/results_full.json"))
cm = res["cells"]

print("### Per-cell PRIMARY table (held-out Noise1->Noise2 Γ, Δ=3 ms)\n")
print("| cell | cre-line | L | N1/N2 | Γ own | Γ within-type tmpl | Δ(own−tmpl) | Γ null | Γ passive | ceiling | per-cell MDE | %ceil | reliab-valid | below-det |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for cid in man["primary_eligible_cells"]:
    c = cm[cid]; p = c["primary"]; r = c["reliability"]
    ceil = r.get("ceiling"); mde = r.get("mde")
    print(f"| {cid} | {c['cre']} | {c['layer']} | {man['cells'][cid]['n_noise1']}/{man['cells'][cid]['n_noise2']} "
          f"| {p['gamma_own_mean']} | {p['gamma_template_mean']} | {p['delta_own_minus_template']:+} "
          f"| {p['gamma_null_mean']} | 0.0 | {round(ceil,3) if ceil is not None else '—'} "
          f"| {round(mde,3) if mde is not None else '—'} | {p['frac_ceiling']} "
          f"| {'Y' if p['reliability_valid'] else 'NO'} | {'YES' if p['below_detection'] else 'no'} |")

print("\n### Aggregate (cell-bootstrap over reliability-valid included cells)\n")
agg = res["aggregate"]
for k, v in agg.items():
    print(f"- **{k}**: {v}")

print("\n### Split-A f-I (secondary, rheobase-aware; held-out high amplitudes)\n")
for cid in man["primary_eligible_cells"]:
    c = cm[cid]
    if "splitA" not in c: continue
    sa = c["splitA"]
    rows = ", ".join(f"{f['amp_pa']:.0f}pA:d{f['rate_data_hz']}/m{f['rate_model_hz']}Hz(Γ{f['gamma']})" for f in sa["fI"])
    print(f"- {cid} rheobase={sa['rheobase_pa']}pA fit_amps={sa['fit_amps']} → {rows}")

print("\n### Excluded cells (pre-registered, counted — not dropped)\n")
print("| cell | cre-line | N1/N2 | reason |")
print("|---|---|---|---|")
for cid, m in man["cells"].items():
    if not m["primary_eligible"]:
        print(f"| {cid} | {m['cre']} | {m['n_noise1']}/{m['n_noise2']} | {m['exclusion_reason']} |")
