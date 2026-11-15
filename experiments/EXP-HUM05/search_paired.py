#!/usr/bin/env python
"""EXP-HUM05 — Discovery probe for PAIRED human structure+function neural datasets.

Goal: find public datasets where the SAME human neuronal specimen carries BOTH
functional activity (calcium / ephys) AND structural characterization
(morphology / connectivity / imaging), i.e. the only route to same-specimen
internal-mechanism validation for OBRI.

This is an INSPECT/METADATA-ONLY probe (urllib, no bulk download). It queries:
  - DANDI archive API (api.dandiarchive.org): 000023 patch-seq, 001336/001603/001850
    organoid sets, + full-text search for structure+function pairings.
  - Allen Institute Cell Types Database (api.brain-map.org RMA): human neurons that
    carry a reconstructed morphology (SWC) AND an ephys_result for the SAME cell.
  - Local DANDI 000023 NWBs: confirm whether per-cell morphology is bundled (it is NOT).

Run: .venv/bin/python experiments/EXP-HUM05/search_paired.py
Writes: experiments/EXP-HUM05/ranked_inventory.json (the concrete ranked inventory).

Findings are summarized in docs/research/PAIRED_STRUCTURE_FUNCTION.md.
"""
import glob
import json
import os
import ssl
import sys
import urllib.parse as up
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CTX = ssl.create_default_context()
UA = {"User-Agent": "OBRI-EXP-HUM05-metadata-probe"}


def _get(url, timeout=35):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
        return r.read()


def _json(url, timeout=35):
    return json.loads(_get(url, timeout))


# ---------------------------------------------------------------------------
# DANDI
# ---------------------------------------------------------------------------
DANDI = "https://api.dandiarchive.org/api"


def dandi_dandiset(ident):
    d = _json("%s/dandisets/%s/" % (DANDI, ident))
    pub = d.get("most_recent_published_version") or d.get("draft_version") or {}
    ver = pub.get("version", "draft")
    vi = _json("%s/dandisets/%s/versions/%s/" % (DANDI, ident, ver))
    m = vi.get("metadata", {}) if isinstance(vi.get("metadata"), dict) else {}
    asum = m.get("assetsSummary", {})
    # asset extension histogram (first page)
    a = _json("%s/dandisets/%s/versions/%s/assets/?page_size=100" % (DANDI, ident, ver))
    exts = {}
    sample = []
    for x in a.get("results", []):
        p = x.get("path", "")
        e = p.rsplit(".", 1)[-1] if "." in p else "?"
        exts[e] = exts.get(e, 0) + 1
        if len(sample) < 6:
            sample.append(p)
    return {
        "identifier": ident,
        "name": pub.get("name"),
        "size_bytes": pub.get("size") or asum.get("numberOfBytes"),
        "asset_count": pub.get("asset_count") or a.get("count"),
        "species": [s.get("name") for s in asum.get("species", [])],
        "measurementTechnique": [t.get("name") for t in asum.get("measurementTechnique", [])],
        "license": m.get("license"),
        "asset_extensions": exts,
        "sample_paths": sample,
    }


def dandi_search(term, n=8):
    url = "%s/dandisets/?search=%s&page_size=%d&draft=true&empty=false" % (
        DANDI, up.quote(term), n)
    r = _json(url)
    out = []
    for x in r.get("results", []):
        dv = x.get("most_recent_published_version") or x.get("draft_version") or {}
        out.append({"identifier": x.get("identifier"), "name": (dv.get("name") or "")[:80]})
    return {"term": term, "count": r.get("count"), "results": out}


# ---------------------------------------------------------------------------
# Allen Institute Cell Types Database (RMA)
# ---------------------------------------------------------------------------
BMA = "http://api.brain-map.org/api/v2/data/query.json"


def _rma(criteria, num_rows=1, extra=""):
    url = BMA + "?criteria=" + up.quote(criteria) + "&num_rows=%d" % num_rows + extra
    return _json(url)


def allen_human_pairing():
    """Count human cells with ephys, with reconstruction, and with BOTH (same cell)."""
    org = "donor(organism[name$eq'Homo Sapiens'])"
    n_ephys = _rma("model::Specimen,rma::criteria,ephys_result,%s" % org).get("total_rows")
    n_both = _rma("model::Specimen,rma::criteria,neuron_reconstructions,ephys_result,%s" % org).get("total_rows")
    # full list of reconstruction specimen_ids (the same-cell structure+function set)
    r = _rma("model::NeuronReconstruction,rma::criteria,specimen(%s)" % org,
             num_rows=500, extra="&tabular=neuron_reconstructions.specimen_id")
    recon_sids = sorted(set(str(x["specimen_id"]) for x in r.get("msg", [])))
    return {"n_human_cells_with_ephys": n_ephys,
            "n_human_cells_with_recon_AND_ephys": n_both,
            "n_unique_recon_specimens": len(recon_sids),
            "recon_specimen_ids": recon_sids}


def allen_probe_cell(specimen_id):
    """Bounded probe: confirm one cell has downloadable SWC morphology + ephys NWB."""
    nr = _rma("model::NeuronReconstruction,rma::criteria,[specimen_id$eq%s],"
              "rma::include,well_known_files" % specimen_id).get("msg") or []
    swc = []
    recon_id = None
    if nr:
        recon_id = nr[0].get("id")
        for w in (nr[0].get("well_known_files") or [])[:4]:
            swc.append({"wkf_id": w.get("id"),
                        "download": "http://api.brain-map.org" + (w.get("download_link") or
                                    "/api/v2/well_known_file_download/%s" % w.get("id"))})
    er = _rma("model::Specimen,rma::criteria,[id$eq%s],rma::include,ephys_result(well_known_files)"
              % specimen_id).get("msg") or []
    ephys = []
    if er and er[0].get("ephys_result"):
        for w in (er[0]["ephys_result"].get("well_known_files") or [])[:4]:
            ephys.append({"wkf_id": w.get("id"),
                          "download": "http://api.brain-map.org" + (w.get("download_link") or "")})
    return {"specimen_id": specimen_id, "reconstruction_id": recon_id,
            "swc_morphology_files": swc, "ephys_nwb_files": ephys}


# ---------------------------------------------------------------------------
# Local DANDI 000023: is per-cell morphology bundled in the NWB? (answer: NO)
# ---------------------------------------------------------------------------
def local_000023_has_morphology():
    try:
        import h5py
    except Exception as e:
        return {"error": "h5py unavailable: %r" % e}
    files = sorted(glob.glob(os.path.join(ROOT, "data/raw/dandi_000023/*.nwb")))
    subj_ids = []
    morph_found = False
    for fn in files:
        f = h5py.File(fn, "r")
        sid = f["general"]["subject"]["subject_id"][()]
        subj_ids.append(sid.decode() if isinstance(sid, bytes) else str(sid))
        # structural groups would live outside intracellular_ephys/stimulus/acquisition
        for top in f:
            kl = top.lower()
            if any(t in kl for t in ("morph", "swc", "reconstruct", "segmentation")):
                morph_found = True
        f.close()
    return {"n_local_files": len(files), "local_subject_ids": subj_ids,
            "morphology_bundled_in_nwb": morph_found,
            "note": "subject_ids are Allen specimen ids; ephys-only deposit"}


def main():
    inv = {"experiment": "EXP-HUM05", "probe": "paired human structure+function discovery"}
    inv["dandi"] = {}
    for ds in ["000023", "001336", "001603", "001850"]:
        try:
            inv["dandi"][ds] = dandi_dandiset(ds)
        except Exception as e:
            inv["dandi"][ds] = {"error": repr(e)}
    inv["dandi_searches"] = []
    for term in ["human organoid morphology", "human patch-seq morphology",
                 "human cortex electron microscopy", "human cortical organoid imaging",
                 "human connectomics calcium"]:
        try:
            inv["dandi_searches"].append(dandi_search(term))
        except Exception as e:
            inv["dandi_searches"].append({"term": term, "error": repr(e)})
    try:
        inv["allen_pairing"] = allen_human_pairing()
    except Exception as e:
        inv["allen_pairing"] = {"error": repr(e)}
    try:
        inv["allen_cell_probe"] = allen_probe_cell("531526539")
    except Exception as e:
        inv["allen_cell_probe"] = {"error": repr(e)}
    try:
        inv["local_000023"] = local_000023_has_morphology()
    except Exception as e:
        inv["local_000023"] = {"error": repr(e)}
    out = os.path.join(HERE, "probe_results.json")
    json.dump(inv, open(out, "w"), indent=2)
    print("wrote", out)
    return inv


if __name__ == "__main__":
    main()
