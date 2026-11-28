#!/usr/bin/env python
"""FRESH out-of-sample confirmation (frozen prereg PREREG_FRESH.md). This is a THIN RUNNER only:
it imports the BYTE-IDENTICAL richer scorer (confirm_676_richer.py, freeze 5140cb1) and runs its
unmodified `run_subject_cohort` on a THIRD, as-yet-unscored subject (sub-A0667) ONLY. No scoring,
fingerprint, floor, null, bootstrap, or HD-shuffle logic is reimplemented or changed here — all of it
comes from confirm_676_richer unchanged. Output goes to artifacts676/r2_fresh_result.json; the richer
result (r2_richer_result.json) is NOT touched.

Fingerprint + floor reused EXACTLY (PREREG_RICHER 5140cb1 fingerprint; PREREG_CONFIRM a071dc1 floor:
gate A obs>null_mean+5SD, gate B boot-CI-lower>=1.5x within-band chance, PD-matched +/-45 tie-fair top-1,
predict-later-from-earlier, nperm=2000, within-band shuffled-identity null, cell-unit bootstrap,
HD-shuffle artifact control). CellReg = scoring label only. Light-CPU single-threaded. NO NEURON.
"""
import os, json, sys
sys.path.insert(0, os.path.dirname(__file__))
import confirm_676_richer as R  # byte-identical frozen scorer (5140cb1)

SUBJECT = "sub-A0667"  # the fresh, as-yet-unscored confirmation subject (PREREG_FRESH sec 1)


def main():
    by_sub = R.get_cohorts()
    if SUBJECT not in by_sub:
        print("MISSING", SUBJECT, "- data not present under", R.DATA, flush=True)
        sys.exit(2)
    out = {"test": "FRESH out-of-sample confirmation on a 3rd unscored subject (sub-A0667)",
           "prereg": "PREREG_FRESH.md",
           "scorer_reused_byte_identical_from": "confirm_676_richer.py (5140cb1)",
           "fingerprint_reused_from": "PREREG_RICHER.md (5140cb1, UNCHANGED)",
           "floor_reused_from": "a071dc1 (PREREG_CONFIRM.md, UNCHANGED)",
           "metric": "negative standardized Euclidean distance (amplitude-sensitive)",
           "band_deg": 45, "align": "circular-mean (vonMises mu)", "nperm_primary": 2000,
           "subjects": {}}
    out["subjects"][SUBJECT] = R.run_subject_cohort(SUBJECT, by_sub[SUBJECT])
    outpath = os.path.join(R.OUT, "r2_fresh_result.json")
    json.dump(out, open(outpath, "w"), indent=2)
    print("WROTE", outpath, flush=True)


if __name__ == "__main__":
    main()
