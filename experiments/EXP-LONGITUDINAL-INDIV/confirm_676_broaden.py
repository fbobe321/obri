#!/usr/bin/env python
"""R2-BROADEN subject-generality test (frozen prereg PREREG_BROADEN.md). THIN RUNNER only: it imports
the BYTE-IDENTICAL richer scorer (confirm_676_richer.py, freeze 5140cb1) and runs its unmodified
`run_subject_cohort` on the 5 FROZEN target subjects (chosen score-blind by acquisition footprint:
session count desc, then raw size asc — the identical criterion that picked A0667), NONE of them the
already-scored A0642/A0670/A0667. No scoring, fingerprint, floor, null, bootstrap, or HD-shuffle logic
is reimplemented or changed here — all of it comes from confirm_676_richer unchanged. Output goes to
artifacts676/r2_broaden_result.json; r2_fresh_result.json / r2_richer_result.json are NOT touched.

Fingerprint + floor reused EXACTLY (PREREG_RICHER 5140cb1 fingerprint; PREREG_CONFIRM a071dc1 floor:
gate A obs>null_mean+5SD, gate B boot-CI-lower>=1.5x within-band chance, PD-matched +/-45 tie-fair top-1,
predict-later-from-earlier, nperm=2000, within-band shuffled-identity null, cell-unit bootstrap,
HD-shuffle artifact control). CellReg = scoring label only. Light-CPU single-threaded. NO NEURON.

Subjects with zero scorable (>=8-session) CellReg cohorts yield an empty result and register as
NOT-CONFIRMED (structural), reported as such per PREREG_BROADEN sec 1a/3 — a dataset ceiling, not a
signal failure.
"""
import os, json, sys
sys.path.insert(0, os.path.dirname(__file__))
import confirm_676_richer as R  # byte-identical frozen scorer (5140cb1)

# FROZEN target set (PREREG_BROADEN sec 1), in score-blind footprint order:
TARGETS = ["sub-A0668", "sub-A0662", "sub-A0683", "sub-A0682", "sub-A0678"]


def main():
    by_sub = R.get_cohorts()
    out = {"test": "R2-BROADEN subject-generality (5 frozen score-blind targets)",
           "prereg": "PREREG_BROADEN.md",
           "scorer_reused_byte_identical_from": "confirm_676_richer.py (5140cb1)",
           "fingerprint_reused_from": "PREREG_RICHER.md (5140cb1, UNCHANGED)",
           "floor_reused_from": "a071dc1 (PREREG_CONFIRM.md, UNCHANGED)",
           "metric": "negative standardized Euclidean distance (amplitude-sensitive)",
           "band_deg": 45, "align": "circular-mean (vonMises mu)", "nperm_primary": 2000,
           "frozen_targets": TARGETS, "subjects": {}}
    for sub in TARGETS:
        if sub not in by_sub:
            print("MISSING", sub, "- data not present under", R.DATA, flush=True)
            out["subjects"][sub] = {"error": "data_missing"}
            continue
        print("=== scoring", sub, "===", flush=True)
        out["subjects"][sub] = R.run_subject_cohort(sub, by_sub[sub])
        json.dump(out, open(os.path.join(R.OUT, "r2_broaden_result.json"), "w"), indent=2)
    outpath = os.path.join(R.OUT, "r2_broaden_result.json")
    json.dump(out, open(outpath, "w"), indent=2)
    print("WROTE", outpath, flush=True)


if __name__ == "__main__":
    main()
