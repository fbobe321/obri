"""Allen Cell Types Database access for human neurons (G-N1.0, FR-09/FR-10).

Lightweight, dependency-free (urllib) access to the Allen Cell Types Database
RMA API. We fetch, for an individual human neuron:
  * summary electrophysiology features (``ef__*``) — MEASURED biological values,
  * the morphology reconstruction (SWC) — a MEASURED biological reconstruction,
  * donor / structure / dendrite-type metadata.

We do NOT vendor AllenSDK (its pins conflict with numpy 2); the API shape used
here (``ApiCellTypesSpecimenDetail``) is the same record AllenSDK caches.

Honesty: every value fetched here is a measurement of ONE biological cell (or
the Allen pipeline's feature extraction from it). The uncertainty ledger tags
them MEASURED with the specimen id as source. Model outputs are never recorded
through this path.
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request

API = "https://api.brain-map.org/api/v2/data/query.json"
WKF_DOWNLOAD = "https://api.brain-map.org/api/v2/well_known_file_download/"
_HEADERS = {"User-Agent": "projectv/0.1 (whole-brain-emulation research)"}


def _query(criteria: str, timeout: int = 90) -> list[dict]:
    url = API + "?criteria=" + urllib.parse.quote(criteria, safe="$,:[]'")
    req = urllib.request.Request(url, headers=_HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as fh:
        data = json.load(fh)
    if not data.get("success"):
        raise RuntimeError(f"Allen API error: {data.get('msg')}")
    return data["msg"]


def list_human_spiny_with_morphology(limit: int = 200) -> list[dict]:
    """Human spiny neurons that have BOTH a reconstruction and ephys features."""
    crit = (f"model::ApiCellTypesSpecimenDetail,rma::criteria,"
            f"[donor__species$il'homo sapiens'],rma::options[num_rows$eq'{limit}']")
    rows = _query(crit)
    return [r for r in rows
            if r.get("nrwkf__id") and r.get("tag__dendrite_type") == "spiny"
            and r.get("ef__ri")]


def fetch_specimen_detail(specimen_id: int) -> dict:
    crit = (f"model::ApiCellTypesSpecimenDetail,rma::criteria,"
            f"[specimen__id$eq{specimen_id}]")
    rows = _query(crit)
    if not rows:
        raise KeyError(f"no ApiCellTypesSpecimenDetail for specimen {specimen_id}")
    return rows[0]


# The Allen summary ephys features we treat as biological validation targets.
# Units per Allen: ri=MΩ, tau=ms, vrest=mV, threshold_i_long_square=pA,
# f_i_curve_slope=Hz/pA, adaptation=unitless, ap_width=ms, upstroke/downstroke=mV/ms.
EPHYS_FEATURES = {
    "ef__vrest": ("resting_potential_mV", "mV"),
    "ef__ri": ("input_resistance_Mohm", "MOhm"),
    "ef__tau": ("membrane_tau_ms", "ms"),
    "ef__threshold_i_long_square": ("rheobase_pA", "pA"),
    "ef__f_i_curve_slope": ("f_i_slope_Hz_per_pA", "Hz/pA"),
    "ef__adaptation": ("adaptation_index", "unitless"),
    "ef__avg_isi": ("avg_isi_ms", "ms"),
    "ef__ap_width": ("ap_width_ms", "ms"),
    "ef__upstroke_downstroke_ratio_long_square": ("upstroke_downstroke_ratio", "unitless"),
    "ef__peak_v_long_square": ("ap_peak_mV", "mV"),
    "ef__fast_trough_v_long_square": ("fast_trough_mV", "mV"),
}


def ephys_features(detail: dict) -> dict:
    """Extract the biological ephys feature summary with clean names + units."""
    out = {}
    for raw, (name, unit) in EPHYS_FEATURES.items():
        if detail.get(raw) is not None:
            out[name] = {"value": detail[raw], "unit": unit, "allen_field": raw}
    return out


def download_swc(wkf_id: int, dest_path: str, timeout: int = 120) -> str:
    """Download a morphology reconstruction (SWC) by its well-known-file id."""
    url = WKF_DOWNLOAD + str(wkf_id)
    req = urllib.request.Request(url, headers=_HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as fh:
        content = fh.read()
    with open(dest_path, "wb") as out:
        out.write(content)
    return dest_path


def summarize_swc(path: str) -> dict:
    """Parse an SWC file into compartment-type counts + bounding stats.

    SWC type codes: 1=soma, 2=axon, 3=basal dendrite, 4=apical dendrite.
    """
    type_names = {1: "soma", 2: "axon", 3: "basal_dendrite", 4: "apical_dendrite"}
    counts: dict[str, int] = {}
    n_points = 0
    radii = []
    with open(path) as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            if len(parts) < 7:
                continue
            t = int(parts[1])
            counts[type_names.get(t, f"type_{t}")] = counts.get(
                type_names.get(t, f"type_{t}"), 0) + 1
            radii.append(float(parts[5]))
            n_points += 1
    return {"n_points": n_points, "compartment_counts": counts,
            "has_apical": counts.get("apical_dendrite", 0) > 0}
