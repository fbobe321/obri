"""Verified 000289 ROI-ordering spec as DATA (no model, no across-fly claim).

Track-C discovery agent, 2026-11-14. Records how the public DANDI:000289 NWB
RoiResponseSeries maps to the Basnak/Wilson analysis pipeline, verified by reading
github.com/mbasnak/analysis_code (cue_brightness_experiment/). The repo has NO license,
so its code is NOT copied here — only the spec, restated, plus a tiny streaming helper
that REUSES projectv.living.fly_nwb.HTTPRangeFile to pull the ROI+cue series from 000289.

CRITICAL (see roi_ordering_spec.md): this does NOT unblock the across-fly absolute-phase
test. The ROI axis origin/handedness is a per-session gauge (hand-drawn midline), AND the
bump<->cue offset is biologically per-fly (plastic ER->EPG; Fisher 2019). So no fixed
feedforward connectome model can predict absolute cue-azimuth->bump-phase across flies.
This helper exposes the spec and lets a follow-up do WITHIN-FLY work only.
"""
from __future__ import annotations

# --- The verified spec (as data) --------------------------------------------------------
ROI_SPEC = {
    "dataset": "DANDI:000289",
    "roi_series": "processing/ophys/Fluorescence/RoiResponseSeries/data",   # (T, ~31) float64
    "cue_series": "processing/behavior/Position/SpatialSeries/data",        # (T,) rad, 0 = cue in front
    "roi_axis": "ordered arc-length position along a HAND-DRAWN PB midline (drawpolyline), "
                "click order == ROI index. Origin = first click; direction = click direction.",
    "bump_phase_recipe": "wrapToPi(vonMises_fit(midline_arclength, dff))  # == k-harmonic phase",
    "cross_fly_registration_present": False,
    "handedness_stored": False,
    "glomerulus_labeling": "GUI field exists but is commented out / unused",
    "across_fly_absolute_test": "NOT unblockable: ROI gauge not standardized AND bump<->cue "
                                "offset is biologically per-fly (Fisher et al. 2019 remapping).",
    "correct_ceiling": "within-fly held-out TIMEPOINTS (NEWDATA01 section 3b).",
}


def stream_roi_and_cue(dandiset="000289", asset_path_contains="sub-30", version="draft"):
    """Within-fly only. Stream (roi_dff[T,R], cue_rad[T]) for one 000289 session.

    Reuses the project's HTTPRangeFile (projectv.living.fly_nwb) — nothing bulk-downloaded.
    Returns None if h5py/network unavailable. Deliberately provides NO across-fly alignment.
    """
    from projectv.living.fly_nwb import list_assets, s3_url, open_nwb
    assets = [a for a in list_assets(dandiset, version) if a[0].endswith(".nwb")
              and asset_path_contains in a[0]]
    if not assets:
        return None
    path, size, aid = sorted(assets, key=lambda a: a[1])[0]
    h, f = open_nwb(s3_url(aid, dandiset, version))
    roi = h[ROI_SPEC["roi_series"]][()]
    cue = h[ROI_SPEC["cue_series"]][()]
    return {"path": path, "size_gb": round(size / 1e9, 3), "roi_dff": roi, "cue_rad": cue,
            "n_http_requests": f.nreq, "note": "WITHIN-FLY ONLY; axis gauge is per-session."}


if __name__ == "__main__":
    import json
    print(json.dumps(ROI_SPEC, indent=2))
    print("\nThis module records a spec; it builds NO model and makes NO across-fly claim.")
