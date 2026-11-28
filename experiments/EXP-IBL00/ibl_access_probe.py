#!/usr/bin/env python
"""EXP-IBL00 — IBL Brain-Wide Map access-verification probe (PRD v2.3 Workstream A, M1).

Evidence class: data_characterization. NO modeling. Bounded metadata queries only
(remote REST, small `limit`s). No bulk download. Does NOT bypass access controls:
uses the PUBLIC read-only openalyx server with the published public password.

Run: .venv/bin/python experiments/EXP-IBL00/ibl_access_probe.py
Writes: experiments/EXP-IBL00/_probe_out.json (scratch; the curated ibl_access.json is hand-authored).
"""
import json, sys, time, collections, os

OUT = {}
t0 = time.time()

from one.api import ONE
import one
OUT["one_api_version"] = one.__version__

# PUBLIC read-only server. The default username/password below are IBL's OWN
# PUBLISHED public demo credentials for the openalyx read-only mirror
# (https://int-brain-lab.github.io/ONE/ — "intbrainlab"/"international"); they are
# NOT an OBRI secret and do NOT bypass any access control. Overridable via env.
one_kwargs = dict(base_url=os.environ.get("IBL_ALYX_URL", "https://openalyx.internationalbrainlab.org"),
                  username=os.environ.get("IBL_ALYX_USER", "intbrainlab"),
                  password=os.environ.get("IBL_ALYX_PWD", "international"), silent=True)

try:
    ONE_c = ONE(**one_kwargs)
    OUT["connect"] = "ok"
    OUT["mode"] = str(getattr(ONE_c, "mode", "?"))
except Exception as e:
    OUT["connect"] = f"FAIL: {type(e).__name__}: {e}"
    print(json.dumps(OUT, indent=2)); sys.exit(1)

def rest(endpoint, action="list", **kw):
    """Bounded REST helper."""
    return ONE_c.alyx.rest(endpoint, action, **kw)

# ---- 1. Prove access: list a few sessions (bounded) --------------------------
try:
    # tag filters to the Brain Wide Map public release
    sess = ONE_c.alyx.rest("sessions", "list",
                           tag="2022_Q4_IBL_et_al_BWM", no_cache=True)
    # sess is a paginated list proxy; count + sample a few
    try:
        total = len(sess)
    except Exception:
        total = "?"
    sample = []
    for i, s in enumerate(sess):
        if i >= 5:
            break
        sample.append({k: s.get(k) for k in ("id", "subject", "start_time",
                                             "lab", "task_protocol", "number")})
    OUT["bwm_sessions"] = {"tag": "2022_Q4_IBL_et_al_BWM",
                           "total": total, "sample": sample}
except Exception as e:
    OUT["bwm_sessions"] = f"FAIL: {type(e).__name__}: {e}"

# ---- 2. One session's datasets (bounded) -------------------------------------
try:
    eid = OUT["bwm_sessions"]["sample"][0]["id"]
    dsets = ONE_c.alyx.rest("datasets", "list", session=eid, no_cache=True)
    try:
        nd = len(dsets)
    except Exception:
        nd = "?"
    names = []
    for i, d in enumerate(dsets):
        if i >= 40:
            break
        names.append(d.get("name") or d.get("dataset_type"))
    OUT["example_session_datasets"] = {"eid": eid, "n_datasets": nd,
                                       "sample_names": sorted(set(names))}
except Exception as e:
    OUT["example_session_datasets"] = f"FAIL: {type(e).__name__}: {e}"

# ---- 3. Insertions / probes count -------------------------------------------
try:
    ins = ONE_c.alyx.rest("insertions", "list",
                          tag="2022_Q4_IBL_et_al_BWM", no_cache=True)
    try:
        n_ins = len(ins)
    except Exception:
        n_ins = "?"
    OUT["bwm_insertions_total"] = n_ins
except Exception as e:
    OUT["bwm_insertions_total"] = f"FAIL: {type(e).__name__}: {e}"

# ---- 4. CRITICAL: same-animal repeated recordings ----------------------------
# Walk a bounded page of BWM sessions, group by subject, count sessions/subject.
try:
    subj_sessions = collections.defaultdict(list)
    for i, s in enumerate(sess):
        if i >= 600:  # BWM is ~459 sessions; cap defensively
            break
        subj_sessions[s.get("subject")].append(
            (s.get("start_time"), s.get("id"), s.get("number")))
    per_subject = {k: len(v) for k, v in subj_sessions.items()}
    n_subjects = len(per_subject)
    counts = sorted(per_subject.values(), reverse=True)
    multi = {k: v for k, v in per_subject.items() if v > 1}
    # distinct recording DAYS per subject (date part of start_time)
    multi_day = {}
    for k, v in subj_sessions.items():
        days = set((t or "")[:10] for t, _, _ in v)
        if len(days) > 1:
            multi_day[k] = sorted(days)
    OUT["longitudinal_probe"] = {
        "n_bwm_sessions_walked": sum(per_subject.values()),
        "n_distinct_subjects": n_subjects,
        "max_sessions_per_subject": counts[0] if counts else 0,
        "sessions_per_subject_distribution_top": counts[:15],
        "n_subjects_with_multiple_bwm_sessions": len(multi),
        "n_subjects_with_multiple_recording_DAYS": len(multi_day),
        "example_multi_day_subjects": {k: multi_day[k] for k in list(multi_day)[:8]},
    }
except Exception as e:
    OUT["longitudinal_probe"] = f"FAIL: {type(e).__name__}: {e}"

# ---- 5. License / data access doc fields -------------------------------------
try:
    # subjects endpoint carries no PII; check a session's project/license hints
    OUT["access_meta"] = {
        "base_url": one_kwargs["base_url"],
        "note": "license is declared in IBL data-use terms, not per-record; verify via web.",
    }
except Exception as e:
    OUT["access_meta"] = f"FAIL: {e}"

OUT["elapsed_s"] = round(time.time() - t0, 1)
with open("experiments/EXP-IBL00/_probe_out.json", "w") as f:
    json.dump(OUT, f, indent=2, default=str)
print(json.dumps(OUT, indent=2, default=str))
