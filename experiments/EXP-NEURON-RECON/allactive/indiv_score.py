"""
INDIV all-active individual-specificity SCORER.

Per recipient R (27 eligible, grouped by cre line):
  Gamma_own(R)            = R's OWN shipped all-active model gamma on held-out
                            Noise-2 (from allactive/ckpt/{R}.json, mean over sweeps)
  Gamma_donor_raw(R)      = mean over within-type donors D of D's all-active gamma
                            driven by R's literal stimulus (g=1)           [context]
  Gamma_donor_matched(R)  = mean over donors D of D's all-active gamma AFTER the
                            operating-point (spike-COUNT) match to R        [DECISIVE]
  Delta_raw      = Gamma_own - Gamma_donor_raw
  Delta_matched  = Gamma_own - Gamma_donor_matched   <-- PRIMARY contrast

Aggregate: cell-grouped bootstrap 95% CI over the 27 Delta_matched (seed 20261127).
Decision rule (FROZEN in INDIV_PREREG.md before any donor sim was scored):
  PRIMARY = Delta_matched, pooled 27 recipients.
  POSITIVE  iff mean>0 AND bootstrap 95% CI lower bound > 0 (CI-separated from 0)
            -> all-active carries INDIVIDUAL timing beyond type (new signal).
  NEGATIVE  iff CI includes 0 (collapses under the match) -> individual-specificity
            is still excitability/type, as B1 at the reduced level.
  Per-type n reported for UNDERPOWERED context. Secondary: Delta_raw (un-matched),
  E2 rate-robust coincidence-index unnecessary (gamma already count-matched here).
"""
import sys, os, json
sys.path.insert(0, "experiments/EXP-NEURON-RECON")
import numpy as np

HERE = "experiments/EXP-NEURON-RECON"
AA = f"{HERE}/allactive"
IND = f"{AA}/indiv"
OUT = f"{AA}/results_indiv.json"
SEED = 20261127
rng = np.random.default_rng(SEED)


def boot(deltas, n=10000):
    d = np.asarray(deltas, float)
    if len(d) < 2:
        return [None, None], None
    b = [rng.choice(d, len(d), replace=True).mean() for _ in range(n)]
    lo, hi = np.percentile(b, [2.5, 97.5])
    from math import comb
    npos = int((d > 0).sum()); N = len(d)
    psign = sum(comb(N, k) for k in range(npos, N + 1)) / (2 ** N)
    return {"n": N, "mean": round(float(d.mean()), 4),
            "ci95": [round(float(lo), 4), round(float(hi), 4)],
            "ci_sep": bool(lo > 0 or hi < 0), "n_pos": npos,
            "sign_p_1s": round(psign, 4)}


def main():
    man = json.load(open(f"{AA}/indiv_manifest.json"))
    cells = man["cells"]
    recips = man["eligible_recipients"]
    donors_map = man["donors_map"]

    # gather donor->recipient scores
    donor_res = {}
    for dn in {d for ds in donors_map.values() for d in ds}:
        p = f"{IND}/{dn}.json"
        if os.path.exists(p):
            donor_res[dn] = json.load(open(p))

    per_cell = {}
    for R in recips:
        own = cells[R]["own_gamma_AA"]
        donors = donors_map[R]
        raws, matcheds, rows = [], [], {}
        for dn in donors:
            dr = donor_res.get(dn)
            if dr is None or R not in dr["served"]:
                continue
            s = dr["served"][R]
            raws.append(s["raw"]["gamma_mean"])
            matcheds.append(s["matched"]["gamma_mean"])
            rows[dn] = {"raw_g": s["raw"]["gamma_mean"], "raw_count": s["raw"]["count"],
                        "matched_g": s["matched"]["gamma_mean"],
                        "matched_count": s["matched"]["count"], "Nd": s["Nd"],
                        "gain": s["matched"]["gain"], "flag": s["matched"]["flag"]}
        g_raw = round(float(np.mean(raws)), 4) if raws else None
        g_match = round(float(np.mean(matcheds)), 4) if matcheds else None
        per_cell[R] = {
            "cre": cells[R]["cre"], "coarse": cells[R]["coarse"],
            "n_donors": len(rows), "own_gamma_AA": own,
            "gamma_donor_raw": g_raw, "gamma_donor_matched": g_match,
            "delta_raw": None if (own is None or g_raw is None) else round(own - g_raw, 4),
            "delta_matched": None if (own is None or g_match is None) else round(own - g_match, 4),
            "donor_rows": rows,
        }

    scored = [R for R in recips if per_cell[R]["delta_matched"] is not None]
    dmatch = [per_cell[R]["delta_matched"] for R in scored]
    draw = [per_cell[R]["delta_raw"] for R in scored]

    # match quality
    flags = [row["flag"] for R in scored for row in per_cell[R]["donor_rows"].values()]
    nflag = {f: flags.count(f) for f in set(flags)}
    gains = [row["gain"] for R in scored for row in per_cell[R]["donor_rows"].values()]

    agg = {
        "primary_delta_matched": boot(dmatch),
        "secondary_delta_raw": boot(draw),
    }
    # per cre type
    bytype = {}
    for t in ("Htr3a", "Pvalb", "Nr5a1", "Rorb", "Scnn1a"):
        ds = [per_cell[R]["delta_matched"] for R in scored if per_cell[R]["coarse"] == t]
        if ds:
            bytype[t] = {"n": len(ds), "mean_delta_matched": round(float(np.mean(ds)), 4),
                         "n_pos": int((np.array(ds) > 0).sum())}
    # drop dominant (largest |delta_matched|) robustness
    if len(scored) >= 2:
        dom = max(scored, key=lambda R: abs(per_cell[R]["delta_matched"]))
        rest = [per_cell[R]["delta_matched"] for R in scored if R != dom]
        agg["primary_drop_dominant"] = {"dropped": dom,
                                        "dropped_delta": per_cell[dom]["delta_matched"],
                                        **boot(rest)}

    pm = agg["primary_delta_matched"]
    if pm["mean"] > 0 and pm["ci_sep"] and pm["ci95"][0] > 0:
        verdict = "POSITIVE"
        rationale = (f"Delta_matched mean={pm['mean']} CI={pm['ci95']} SEP>0, "
                     f"{pm['n_pos']}/{pm['n']} positive. All-active carries individual "
                     f"timing beyond type under the operating-point match.")
    else:
        verdict = "NEGATIVE"
        rationale = (f"Delta_matched mean={pm['mean']} CI={pm['ci95']} includes 0 "
                     f"({pm['n_pos']}/{pm['n']} positive). Individual-specificity collapses "
                     f"under the operating-point match (excitability/type, as B1).")

    res = {"meta": {"seed": SEED, "delta_ms": 3.0, "epoch_s": [10, 21],
                    "n_scored": len(scored), "match_flags": nflag,
                    "gain_median": round(float(np.median(gains)), 3) if gains else None,
                    "gain_min": round(float(np.min(gains)), 3) if gains else None,
                    "gain_max": round(float(np.max(gains)), 3) if gains else None},
           "per_cell": per_cell, "scored": scored,
           "aggregate": agg, "by_type": bytype,
           "verdict": verdict, "verdict_rationale": rationale}
    json.dump(res, open(OUT, "w"), indent=2, default=float)

    print("=== INDIV all-active individual-specificity ===")
    for R in scored:
        c = per_cell[R]
        print(f"  {R} {c['coarse']:7} own={c['own_gamma_AA']:.3f} "
              f"raw_donor={c['gamma_donor_raw']:.3f} matched_donor={c['gamma_donor_matched']:.3f} "
              f"| dRAW={c['delta_raw']:+.3f} dMATCHED={c['delta_matched']:+.3f}")
    print(f"\nmatch flags: {nflag}  gains[min/med/max]="
          f"{res['meta']['gain_min']}/{res['meta']['gain_median']}/{res['meta']['gain_max']}")
    print(f"PRIMARY Delta_matched: {json.dumps(pm)}")
    print(f"RAW     Delta_raw    : {json.dumps(agg['secondary_delta_raw'])}")
    if "primary_drop_dominant" in agg:
        print(f"drop-dominant({agg['primary_drop_dominant']['dropped']}): "
              f"mean={agg['primary_drop_dominant']['mean']} CI={agg['primary_drop_dominant']['ci95']}")
    print(f"by_type: {json.dumps(bytype)}")
    print(f"\nVERDICT: {verdict}\n  {rationale}")
    print(f"WROTE {OUT}")


if __name__ == "__main__":
    main()
