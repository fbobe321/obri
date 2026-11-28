"""Render ALLACTIVE_RESULT.md from results_allactive.json (+ versions)."""
import json
HERE = "experiments/EXP-NEURON-RECON"
AA = f"{HERE}/allactive"
r = json.load(open(f"{AA}/results_allactive.json"))
cells = r["cells"]; agg = r["aggregate"]
order = sorted(agg["cells"])

def fmt(x, d=3):
    return "—" if x is None else (f"{x:.{d}f}" if isinstance(x, float) else str(x))

rows = []
for c in order:
    x = cells[c]
    rows.append("| {c} | {cre} | {L} | {nseg} | {aa} | {ad} | {dl:+.3f} | {pas} | {ceil} | "
                "{aapc} | {adpc} | {mde} | {bd} |".format(
        c=c, cre=x["cre"], L=x["layer"], nseg=x["nseg"],
        aa=fmt(x["gamma_AA_mean"]), ad=fmt(x["gamma_AdEx_mean"]),
        dl=x["delta_AA_minus_AdEx"], pas="0.0", ceil=fmt(x["ceiling"]),
        aapc=f"{int(round(x['AA_frac_ceiling']*100))}%" if x["AA_frac_ceiling"] is not None else "—",
        adpc=f"{int(round(x['AdEx_frac_ceiling']*100))}%" if x["AdEx_frac_ceiling"] is not None else "—",
        mde=fmt(x["mde"]), bd="yes" if x["below_detection_vs_AdEx"] else "**no**"))

print("\n".join(rows))
print("\nAGG:", json.dumps(agg, indent=2))
