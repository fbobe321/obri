#!/usr/bin/env python3
"""EXP-STAHL -- exhaustive public-availability probe for Stahl et al. 2022.

Paper: Stahl, Noyes, Boto, Botero, Broyles, Jing, Zeng, King, Li, Davis & Tomchik (2022)
"Associative learning drives longitudinally graded presynaptic plasticity of
neurotransmitter release along axonal compartments." eLife 11:e76712.
DOI 10.7554/eLife.76712 | PMID 35285796 | PMC8956283.
Advertised data deposit: Dryad doi:10.5061/dryad.dfn2z353h.

OBRI PRD v2.1 P0 data-acquisition. Establishes EXACTLY what is PUBLIC across every
plausible channel. Streamed/bounded metadata probes only -- NO bulk download (PRD §9).
Re-run:  .venv/bin/python experiments/EXP-STAHL/probe_channels.py

Honesty rule (director pre-check): the paper DESCRIBES raw recordings; that does NOT
mean they are public. This script records the ACTUAL response of each channel.
"""
from __future__ import annotations

import datetime
import json
import os
import urllib.error
import urllib.parse
import urllib.request

UA = {"User-Agent": "OBRI-dataacq/1.0 (OBRI PRD v2.1; research data-availability probe)",
      "Accept": "application/json"}
DRYAD_DOI = "doi:10.5061/dryad.dfn2z353h"
ENC = urllib.parse.quote(DRYAD_DOI, safe="")
OUT = os.path.join(os.path.dirname(__file__), "stahl2022_inventory.json")


def _now() -> str:
    return datetime.datetime.now(datetime.UTC).isoformat()


def probe(url: str, headers: dict | None = None, method: str = "GET",
          timeout: int = 30, cap: int = 2000) -> dict:
    """Single bounded probe. Returns {http, snippet, error, final_url, time}."""
    h = dict(UA)
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h, method=method)
    rec: dict = {"url": url, "method": method, "time": _now()}
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read(cap * 4).decode("utf-8", "replace")
            rec.update(http=r.status, final_url=r.geturl(), snippet=body[:cap])
    except urllib.error.HTTPError as e:
        rec.update(http=e.code, error="HTTPError",
                   snippet=e.read(cap * 2).decode("utf-8", "replace")[:cap])
    except Exception as e:  # noqa: BLE001 -- record, do not raise (policy blocks = findings)
        rec.update(http=None, error=f"{type(e).__name__}: {str(e)[:200]}")
    return rec


def elife_sourcedata_summary() -> dict:
    """Parse the eLife VoR JSON: data-availability text, generated datasets, source-data count."""
    h = {**UA, "Accept": "application/vnd.elife.article-vor+json; version=8, "
                         "application/vnd.elife.article-vor+json; version=7"}
    rec = {"url": "https://api.elifesciences.org/articles/76712", "time": _now()}
    try:
        art = json.loads(urllib.request.urlopen(
            urllib.request.Request(rec["url"], headers=h), timeout=30).read())
    except Exception as e:  # noqa: BLE001
        rec["error"] = f"{type(e).__name__}: {e}"
        return rec
    blob = json.dumps(art)
    ds = art.get("dataSets", {})
    rec.update(
        http=200,
        license=art.get("copyright", {}).get("license"),
        data_availability=[p.get("text") for p in ds.get("availability", [])],
        generated_datasets=[{"doi": g.get("doi"), "title": g.get("title"),
                             "details": g.get("details")} for g in ds.get("generated", [])],
        source_data_blocks=blob.count('"sourceData"'),
        supplement_blocks=blob.count('"supplements"'),
        additional_files=[f.get("filename") for f in art.get("additionalFiles", [])],
    )
    return rec


def main() -> None:
    channels: dict[str, dict] = {}

    # 1. Dryad (the advertised deposit) -- API dataset / versions / download / search
    channels["dryad_dataset"] = probe(f"https://datadryad.org/api/v2/datasets/{ENC}")
    channels["dryad_versions"] = probe(f"https://datadryad.org/api/v2/datasets/{ENC}/versions")
    channels["dryad_download"] = probe(f"https://datadryad.org/api/v2/datasets/{ENC}/download")
    channels["dryad_search_doi"] = probe("https://datadryad.org/api/v2/search?q=dfn2z353h")
    channels["dryad_search_title"] = probe(
        "https://datadryad.org/api/v2/search?q=" +
        urllib.parse.quote("longitudinally graded presynaptic plasticity"))
    channels["dryad_landing_stash"] = probe(
        "https://datadryad.org/stash/dataset/" + DRYAD_DOI, cap=200)

    # 2. DOI / DataCite -- is the DOI even registered & findable?
    channels["datacite_doi"] = probe("https://api.datacite.org/dois/10.5061/dryad.dfn2z353h")
    channels["datacite_query_doi"] = probe("https://api.datacite.org/dois?query=dfn2z353h")
    channels["datacite_query_title"] = probe(
        "https://api.datacite.org/dois?query=" +
        urllib.parse.quote('"longitudinally graded presynaptic plasticity"') + "&page[size]=5")
    channels["doi_org_resolve"] = probe("https://doi.org/10.5061/dryad.dfn2z353h",
                                        headers={"Accept": "application/vnd.citationstyles.csl+json"},
                                        cap=300)

    # 3. eLife -- data availability statement + per-figure source data + supplements
    channels["elife_article"] = elife_sourcedata_summary()

    # 4. EuropePMC -- datalinks (any deposited dataset?) for the PMID
    channels["europepmc_datalinks"] = probe(
        "https://www.ebi.ac.uk/europepmc/webservices/rest/MED/35285796/datalinks?format=json")

    # 5. EBI BioStudies -- exact PMC record + topical search
    channels["biostudies_exact_pmc"] = probe(
        "https://www.ebi.ac.uk/biostudies/api/v1/studies/S-EPMC8956283")
    channels["biostudies_search"] = probe(
        "https://www.ebi.ac.uk/biostudies/api/v1/search?query=" +
        urllib.parse.quote("longitudinally graded presynaptic plasticity mushroom body"), cap=400)

    # 6. Zenodo
    channels["zenodo_title"] = probe(
        "https://zenodo.org/api/records?q=" +
        urllib.parse.quote("longitudinally graded presynaptic plasticity") + "&size=3", cap=400)

    # 7. figshare (POST search)
    try:
        data = json.dumps({"search_for":
            "longitudinally graded presynaptic plasticity acetylcholine mushroom body"}).encode()
        req = urllib.request.Request("https://api.figshare.com/v2/articles/search",
                                     data=data,
                                     headers={"Content-Type": "application/json", **UA})
        body = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
        channels["figshare_search"] = {"url": "https://api.figshare.com/v2/articles/search",
                                       "method": "POST", "http": 200,
                                       "snippet": body[:400], "time": _now()}
    except Exception as e:  # noqa: BLE001
        channels["figshare_search"] = {"error": f"{type(e).__name__}: {e}", "time": _now()}

    # 8. OSF
    channels["osf_nodes"] = probe(
        "https://api.osf.io/v2/nodes/?filter[title]=" +
        urllib.parse.quote("longitudinally graded presynaptic"), cap=300)

    # 9. OpenAIRE (aggregates Datacite/Zenodo/repos) -- DOI + title
    channels["openaire_doi"] = probe(
        "https://api.openaire.eu/search/datasets?doi=10.5061/dryad.dfn2z353h&format=json", cap=400)

    # 10. NCBI GEO (functional imaging would not normally live here; checked for completeness)
    channels["ncbi_geo"] = probe(
        "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=gds&term=" +
        urllib.parse.quote("35285796[PMID]") + "&retmode=json", cap=400)

    inv = {
        "experiment": "EXP-STAHL",
        "paper": {"doi": "10.7554/eLife.76712", "pmid": "35285796", "pmcid": "PMC8956283",
                  "elife": "11:e76712", "year": 2022,
                  "preprint_biorxiv": "10.1101/2021.06.08.447536"},
        "advertised_deposit": DRYAD_DOI,
        "generated_at": _now(),
        "probe_tool": "experiments/EXP-STAHL/probe_channels.py",
        "channels": channels,
    }
    with open(OUT, "w") as f:
        json.dump(inv, f, indent=2)
    # one-line human summary
    for name, rec in channels.items():
        print(f"{name:24} http={rec.get('http')!s:5} "
              f"{rec.get('error','') or (rec.get('snippet','') or '')[:70]!s}")
    print(f"\nwrote {OUT}")


if __name__ == "__main__":
    main()
