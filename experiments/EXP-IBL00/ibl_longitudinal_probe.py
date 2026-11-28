#!/usr/bin/env python
"""EXP-IBL00 — resolve the longitudinal question: for subjects with multiple BWM
recording days, are the probe insertions at the SAME stereotaxic location (same
neurons potentially trackable) or DIFFERENT locations tiling the brain?

Bounded: queries insertions for a handful of multi-day subjects only.
"""
import json, collections, os
from one.api import ONE

# IBL's OWN published public demo credentials for the read-only openalyx mirror
# (default "intbrainlab"/"international"; not an OBRI secret, not a bypass). Overridable via env.
ONE_c = ONE(base_url=os.environ.get("IBL_ALYX_URL", "https://openalyx.internationalbrainlab.org"),
            username=os.environ.get("IBL_ALYX_USER", "intbrainlab"),
            password=os.environ.get("IBL_ALYX_PWD", "international"), silent=True)

OUT = {}

subjects = ["KS096", "NR_0020", "PL015", "KS094"]
for subj in subjects:
    try:
        ins = ONE_c.alyx.rest("insertions", "list", subject=subj,
                              tag="2022_Q4_IBL_et_al_BWM", no_cache=True)
        rows = []
        for p in ins:
            traj = None
            # insertion record carries 'session' and 'name'; coords via trajectory
            rows.append({
                "probe_name": p.get("name"),
                "session": p.get("session"),
                "x": p.get("x"), "y": p.get("y"), "z": p.get("z"),
                "depth": p.get("depth"), "theta": p.get("theta"),
                "phi": p.get("phi"),
            })
        OUT[subj] = {"n_insertions": len(rows), "insertions": rows}
    except Exception as e:
        OUT[subj] = f"FAIL: {type(e).__name__}: {e}"

# Repeated-site: the canonical reproducible-ephys coordinate recorded across many
# animals. Count insertions tagged with the repeated-ephys release.
for tag in ["2022_Q2_IBL_et_al_RepeatedSite", "Repeated Site"]:
    try:
        ins = ONE_c.alyx.rest("insertions", "list", tag=tag, no_cache=True)
        try:
            n = len(ins)
        except Exception:
            n = "?"
        OUT.setdefault("repeated_site", {})[tag] = n
    except Exception as e:
        OUT.setdefault("repeated_site", {})[tag] = f"FAIL: {type(e).__name__}: {e}"

# CRUX: insertion coords are null on the insertions endpoint; pull per-probe
# TRAJECTORIES to test same-location-vs-tiling across an animal's days.
OUT["trajectories"] = {}
for subj in ["KS096", "KS094", "NR_0020"]:
    try:
        ins = ONE_c.alyx.rest("insertions", "list", subject=subj,
                              tag="2022_Q4_IBL_et_al_BWM", no_cache=True)
        rows = []
        for p in ins:
            trajs = ONE_c.alyx.rest("trajectories", "list",
                                    probe_insertion=p.get("id"), no_cache=True)
            coords = [{"provenance": t.get("provenance"), "x": t.get("x"),
                       "y": t.get("y"), "z": t.get("z"), "depth": t.get("depth"),
                       "theta": t.get("theta"), "phi": t.get("phi")} for t in trajs]
            rows.append({"probe": p.get("name"), "session": p.get("session"),
                         "trajs": coords})
        OUT["trajectories"][subj] = rows
    except Exception as e:
        OUT["trajectories"][subj] = f"FAIL: {type(e).__name__}: {e}"

print(json.dumps(OUT, indent=2, default=str))
with open("experiments/EXP-IBL00/_longitudinal_out.json", "w") as f:
    json.dump(OUT, f, indent=2, default=str)
