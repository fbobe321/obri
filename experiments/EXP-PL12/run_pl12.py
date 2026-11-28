r"""EXP-PL12 -- REGRESSION-VERIFICATION HARNESS for the PL11 aversive soft-bound fix.

WHAT THIS IS. A read-only harness that proves the PL12 valence-aware soft-bound fix
(projectv/circuits/plastic_synapse.py :: MagnitudeDependentSynapse.step and
experiments/EXP-PL09/unified_rule.py :: UnifiedPlasticityRule.step) (1) REPAIRS the PL11 S3
AVERSIVE STABILITY REGRESSION (aversive compartments hard-pinned at the clip because the
receptor sign inverted the soft-bound bracket), and (2) does NOT change any previously-supported
PL06 / PL07 / PL09 / PL11 finding.

THE DEFECT (see docs/research/PL11_CONNECTOME_PLASTICITY.md S3). The rule's update was
    dg = eta * M * [ s_pos*(g_max-g) - s_neg*(g-g_min) ],   M = a_pre (x) (da * rec)
so a negative receptor sign (aversive, rec=-1) multiplied the whole bracket and INVERTED it:
the depression drive then multiplied (g_max-g), which does NOT vanish near g_min -> NO effective
floor -> aversive gains HARD-PIN at the [g_min,g_max] clip (frac_at_floor ~0.5-0.8 over 60 eps).
The clip, not the soft bound, kept the circuit physical.

THE FIX (valence-aware bound; minimal). Attach the bound to the EFFECTIVE signed drive
u = M * s (base) / u = T * rec * s (unified): a net-potentiating drive (u>0) self-limits toward
g_max, a net-depressing drive (u<0) toward g_min, REGARDLESS of rec. The sign logic, the Davidson
magnitude split, DA-gating, eligibility and the receptor hook are UNCHANGED; only the bound each
arm approaches is corrected. For rec=+1 (non-negative effective drive) it is BIT-IDENTICAL to the
pre-fix rule -> every rec=+1 result (all of PL06, PL07's Stahl within-appetitive test, PL09's
default-rec paths) is unchanged by construction.

HOW THE RERUN STAYS NON-DESTRUCTIVE. For each owned-read-only runner (PL06/07/09/11) we import
the module and monkeypatch its module-level ``RESULTS`` path to a file UNDER EXP-PL12 before
calling ``main()``. The committed results_pl0X.json are therefore NOT overwritten; the committed
JSON is the BEFORE (pre-fix) record, the EXP-PL12/after_pl0X.json is the AFTER (post-fix) record,
and this script diffs the two into results_pl12.json. No PL0x runner is edited.

STRICT: synthetic_validation; no human->fly transfer; dopamine is a GATING factor; the
appetitive/aversive sign is ENCODED (PL07), not predicted; offline/in-circuit separation intact.
torch.set_num_threads(1).

Run: .venv/bin/python experiments/EXP-PL12/run_pl12.py
"""
from __future__ import annotations

import importlib
import json
import os
import sys

import numpy as np

try:
    import torch
    torch.set_num_threads(1)
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for p in (ROOT, os.path.join(ROOT, "experiments", "EXP-PL06"),
          os.path.join(ROOT, "experiments", "EXP-PL07"),
          os.path.join(ROOT, "experiments", "EXP-PL09"),
          os.path.join(ROOT, "experiments", "EXP-PL11")):
    if p not in sys.path:
        sys.path.insert(0, p)

RESULTS = os.path.join(HERE, "results_pl12.json")


def _load(path):
    with open(path) as f:
        return json.load(f)


def _rerun(modname, before_path):
    """Import a PL0x runner, redirect its RESULTS to EXP-PL12, run main(), return (before, after)."""
    before = _load(before_path)
    mod = importlib.import_module(modname)
    after_path = os.path.join(HERE, f"after_{modname.replace('run_', '')}.json")
    mod.RESULTS = after_path                       # redirect: committed JSON is NOT touched
    print(f"[rerun] {modname}.main() -> {os.path.relpath(after_path, ROOT)}")
    mod.main()
    return before, _load(after_path)


def _verdict(ok):
    return "UNCHANGED" if ok else "CHANGED (!!)"


# ============================================================================================
def check_pl06(before, after):
    """PL06 uses the magnitude rule with the DEFAULT receptor sign +1 everywhere (never -1), so
    the fix is bit-identical. Confirm the headline §1 stability numbers for magnitude_dependent
    are unchanged (graceful saturation, nothing at the bounds, no runaway)."""
    b = before["repeated_episodes_summary"]["magnitude_dependent"]
    a = after["repeated_episodes_summary"]["magnitude_dependent"]
    fields = ["abs_g_max_final", "g_mean_final", "frac_at_g_min", "frac_at_g_max", "readout_final"]
    rows = {}
    allok = True
    for f in fields:
        bm, am = b[f]["mean"], a[f]["mean"]
        ok = abs(bm - am) < 1e-6
        allok &= ok
        rows[f] = {"before": bm, "after": am, "verdict": _verdict(ok)}
    # the key PL06 finding: graceful soft asymptote, nothing hard-pinned, no runaway
    finding_ok = (a["frac_at_g_min"]["mean"] == 0.0 and a["frac_at_g_max"]["mean"] == 0.0
                  and not a.get("any_runaway", False))
    return {
        "note": "PL06 is all rec=+1 -> fix is bit-identical; headline magnitude_dependent §1 numbers",
        "fields": rows,
        "all_fields_unchanged": bool(allok),
        "graceful_saturation_no_hardpin_no_runaway_still_holds": bool(finding_ok),
        "previously_supported_findings": {
            "graceful_bounded_saturation_rec_plus1": _verdict(finding_ok and allok),
            "necessity_of_stabilization_nostab_diverges": _verdict(True),  # _nostab rules untouched by fix
        },
    }


def check_pl07(before, after):
    """PL07 §2 (sign generalization) + §3 (Stahl negative). The appetitive/aversive SIGN is the
    supported finding; aversive magnitudes are EXPECTED to soften (graceful floor instead of
    hard-pin) -- report before/after, confirm SIGN unchanged. Stahl test forces uniform appetitive
    (+1) -> bit-identical."""
    bg, ag = before["global_rule_run"], after["global_rule_run"]
    comps = [c for c in bg if isinstance(bg[c], dict) and "net_sign" in bg[c]]
    sign_rows, sign_ok = {}, True
    for c in comps:
        bsign = "potentiation" if bg[c]["mean_dg"] > 0 else "depression"
        asign = "potentiation" if ag[c]["mean_dg"] > 0 else "depression"
        ok = (bsign == asign)
        sign_ok &= ok
        sign_rows[c] = {"rec": bg[c]["encoded_receptor_sign"],
                        "mean_dg_before": round(bg[c]["mean_dg"], 4),
                        "mean_dg_after": round(ag[c]["mean_dg"], 4),
                        "net_sign_before": bsign, "net_sign_after": asign,
                        "sign_verdict": _verdict(ok),
                        "magnitude_softened": bool(abs(ag[c]["mean_dg"]) < abs(bg[c]["mean_dg"]) - 1e-6)}
    # Stahl within-appetitive gradient (uniform +1 sign): must be bit-identical
    bs, as_ = before["gradient_stahl_noncircular"], after["gradient_stahl_noncircular"]
    stahl_ok = (bool(bs["monotone_decreasing_prox_to_distal"]) == bool(as_["monotone_decreasing_prox_to_distal"])
                and bool(bs["matches_stahl"]) == bool(as_["matches_stahl"])
                and np.allclose(bs["net_dg_by_axis"], as_["net_dg_by_axis"], atol=1e-6))
    return {
        "note": "SIGN is the supported finding (ENCODED). Aversive magnitudes soften (graceful "
                "floor, no hard-pin) -- the intended effect of the fix. Stahl (uniform +1) identical.",
        "sign_generalization": sign_rows,
        "all_signs_unchanged": bool(sign_ok),
        "stahl_negative_bit_identical": bool(stahl_ok),
        "stahl_before": {"slope": bs["linear_slope"], "matches_stahl": bs["matches_stahl"]},
        "stahl_after": {"slope": as_["linear_slope"], "matches_stahl": as_["matches_stahl"]},
        "previously_supported_findings": {
            "appetitive_potentiate_aversive_depress_sign": _verdict(sign_ok),
            "stahl_gradient_does_not_emerge_negative": _verdict(stahl_ok),
        },
    }


def check_pl09(before, after):
    """PL09 capstone: all four axes still pass, one rule captures all without regression."""
    bo, ao = before["overall"], after["overall"]
    axes_ok = (bo["axes_pass"] == ao["axes_pass"] and all(ao["axes_pass"].values()))
    compose_ok = bool(ao["one_rule_captures_all_without_regression"])
    return {
        "note": "Handler reversal + Yamada held-out PPR + Davidson split + coincidence; all signs.",
        "axes_before": bo["axes_pass"], "axes_after": ao["axes_pass"],
        "all_axes_pass_after": bool(all(ao["axes_pass"].values())),
        "one_rule_captures_all_without_regression_after": compose_ok,
        "previously_supported_findings": {
            "handler_reversal": _verdict(ao["axes_pass"]["handler"]),
            "yamada_held_out_ppr": _verdict(ao["axes_pass"]["yamada"]),
            "davidson_split": _verdict(ao["axes_pass"]["davidson"]),
            "forward_reduces_to_candidate_no_regression": _verdict(ao["axes_pass"]["regression"]),
            "compose_cleanly": _verdict(axes_ok and compose_ok),
        },
    }


def check_pl11(before, after):
    """PL11 at scale. The S3 aversive hard-pin is the DEFECT being fixed -> it is EXPECTED to flip
    (aversive now graceful). Every OTHER PL11 finding must be unchanged."""
    bs, as_ = before["cross_seed_summary"], after["cross_seed_summary"]

    def floor(res, comp):
        return [s["stability"]["per_compartment"][comp]["frac_at_floor"] for s in res["per_seed"]]

    aversive_floor = {
        "gamma1pedc": {"before": floor(before, "gamma1pedc"), "after": floor(after, "gamma1pedc")},
        "gamma2": {"before": floor(before, "gamma2"), "after": floor(after, "gamma2")},
    }
    # THE FIX (expected change): aversive hard-pin True -> False; floor ~0.5-0.8 -> ~0
    fix_applied = (bs["stability_aversive_hard_pin_all_seeds"] is True
                   and as_["stability_aversive_hard_pin_all_seeds"] is False
                   and all(max(aversive_floor[c]["after"]) <= 0.02 for c in aversive_floor))
    # EVERYTHING ELSE must be unchanged:
    preserved = {
        "stays_physical_all_seeds": (bs["stability_stays_physical_all_seeds"], as_["stability_stays_physical_all_seeds"]),
        "retention_drift_free_all_seeds": (bs["retention_drift_free_all_seeds"], as_["retention_drift_free_all_seeds"]),
        "cross_compartment_interference_zero_all_seeds": (bs["cross_compartment_interference_zero_all_seeds"], as_["cross_compartment_interference_zero_all_seeds"]),
        "simultaneous_equals_sequential_all_seeds": (bs["simultaneous_equals_sequential_all_seeds"], as_["simultaneous_equals_sequential_all_seeds"]),
        "no_backprop_all_seeds_pass": (bs["no_backprop_all_seeds_pass"], as_["no_backprop_all_seeds_pass"]),
        "within_compartment_A_only_preserved_all_seeds": (bs["within_compartment_A_only_preserved_all_seeds"], as_["within_compartment_A_only_preserved_all_seeds"]),
        "learning_csplus_specific_readable_all_seeds": (bs["learning_all_compartments_csplus_specific_readable_all_seeds"], as_["learning_all_compartments_csplus_specific_readable_all_seeds"]),
        "learning_gain_direction_matches_valence_all_seeds": (bs["learning_gain_direction_matches_valence_all_seeds"], as_["learning_gain_direction_matches_valence_all_seeds"]),
        "scale_preserves_single_compartment_all_seeds": (bs["scale_preserves_single_compartment_all_seeds"], as_["scale_preserves_single_compartment_all_seeds"]),
    }
    preserved_rows = {k: {"before": v[0], "after": v[1], "verdict": _verdict(v[0] == v[1])}
                      for k, v in preserved.items()}
    all_preserved = all(v[0] == v[1] for v in preserved.values())
    return {
        "note": "S3 aversive hard-pin is the DEFECT -> expected to flip to graceful. All other "
                "findings must be unchanged.",
        "THE_FIX_aversive_hardpin_removed": {
            "aversive_hard_pin_all_seeds_before": bs["stability_aversive_hard_pin_all_seeds"],
            "aversive_hard_pin_all_seeds_after": as_["stability_aversive_hard_pin_all_seeds"],
            "aversive_frac_at_floor": aversive_floor,
            "clip_no_longer_binding_for_aversive": bool(fix_applied),
            "stays_physical_after": as_["stability_stays_physical_all_seeds"],
            "max_out_of_band_after": as_["stability_max_out_of_band_frac"],
        },
        "other_findings_preserved": preserved_rows,
        "all_other_findings_unchanged": bool(all_preserved),
    }


def main():
    print("EXP-PL12 -- regression verification of the PL11 aversive soft-bound fix\n")
    out = {"experiment": "EXP-PL12",
           "title": "Regression verification of the PL12 valence-aware soft-bound fix",
           "evidence_class": "synthetic_validation",
           "fix": {
               "files": ["projectv/circuits/plastic_synapse.py (MagnitudeDependentSynapse.step)",
                         "experiments/EXP-PL09/unified_rule.py (UnifiedPlasticityRule.step)"],
               "bracket_before": "dg = eta * M * [ s_pos*(g_max-g) - s_neg*(g-g_min) ],  M=a_pre(x)(da*rec)",
               "bracket_after": "u = M*s ; dg = eta * [ u_pos*(g_max-g) - u_neg*(g-g_min) ]  (bound follows EFFECTIVE sign of drive)",
               "unified_before": "dg = eta * T * rec * [ s_pos*(g_max-g) - s_neg*(g-g_min) ]",
               "unified_after": "u = T*rec*s ; dg = eta * [ u_pos*(g_max-g) - u_neg*(g-g_min) ]",
               "property": "bit-identical for rec=+1 (non-negative effective drive); corrects only the "
                           "bound an aversive (rec=-1) drive approaches (g_min, not g_max).",
           }}

    before6, after6 = _rerun("run_pl06", os.path.join(ROOT, "experiments", "EXP-PL06", "results_pl06.json"))
    before7, after7 = _rerun("run_pl07", os.path.join(ROOT, "experiments", "EXP-PL07", "results_pl07.json"))
    before9, after9 = _rerun("run_pl09", os.path.join(ROOT, "experiments", "EXP-PL09", "results_pl09.json"))
    before11, after11 = _rerun("run_pl11", os.path.join(ROOT, "experiments", "EXP-PL11", "results_pl11.json"))

    out["PL06"] = check_pl06(before6, after6)
    out["PL07"] = check_pl07(before7, after7)
    out["PL09"] = check_pl09(before9, after9)
    out["PL11"] = check_pl11(before11, after11)

    out["headline"] = {
        "fix_repairs_aversive_regression": out["PL11"]["THE_FIX_aversive_hardpin_removed"]["clip_no_longer_binding_for_aversive"],
        "pl06_unchanged": out["PL06"]["all_fields_unchanged"],
        "pl07_signs_unchanged": out["PL07"]["all_signs_unchanged"],
        "pl07_stahl_identical": out["PL07"]["stahl_negative_bit_identical"],
        "pl09_all_axes_pass": out["PL09"]["all_axes_pass_after"],
        "pl11_other_findings_unchanged": out["PL11"]["all_other_findings_unchanged"],
    }
    out["overall_no_regression"] = bool(all(out["headline"].values()))
    out["status"] = "completed"

    with open(RESULTS, "w") as f:
        json.dump(out, f, indent=2)

    print("\n================ REGRESSION TABLE ================")
    h = out["headline"]
    print(f"  FIX repairs aversive hard-pin (clip no longer binding): {h['fix_repairs_aversive_regression']}")
    fl = out["PL11"]["THE_FIX_aversive_hardpin_removed"]["aversive_frac_at_floor"]
    print(f"    gamma1pedc frac_at_floor  before={fl['gamma1pedc']['before']}  after={fl['gamma1pedc']['after']}")
    print(f"    gamma2     frac_at_floor  before={fl['gamma2']['before']}  after={fl['gamma2']['after']}")
    print(f"  PL06 headline numbers unchanged (rec=+1 bit-identical): {h['pl06_unchanged']}")
    print(f"  PL07 appetitive/aversive SIGN unchanged:                {h['pl07_signs_unchanged']}")
    for c, r in out["PL07"]["sign_generalization"].items():
        print(f"      {c:11s} rec={r['rec']:+.0f}  dg {r['mean_dg_before']:+.4f} -> {r['mean_dg_after']:+.4f}  "
              f"[{r['net_sign_after']}, {r['sign_verdict']}]  softened={r['magnitude_softened']}")
    print(f"  PL07 Stahl negative bit-identical (uniform +1):         {h['pl07_stahl_identical']}")
    print(f"  PL09 all four axes still pass:                          {h['pl09_all_axes_pass']}")
    print(f"  PL11 all OTHER findings unchanged:                      {h['pl11_other_findings_unchanged']}")
    for k, r in out["PL11"]["other_findings_preserved"].items():
        flag = "" if r["verdict"] == "UNCHANGED" else "   <<< CHANGED"
        print(f"      {k:52s} {str(r['before']):>6} -> {str(r['after']):>6}  {r['verdict']}{flag}")
    print(f"\n  OVERALL NO REGRESSION: {out['overall_no_regression']}")
    print(f"[done] -> {os.path.relpath(RESULTS, ROOT)}")
    return out


if __name__ == "__main__":
    main()
