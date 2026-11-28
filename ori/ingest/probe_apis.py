"""Probe each ORI ingestion API ONCE with a real minimal query.

Records HTTP status + a one-line sample per source. Metadata-only, polite
spacing. Reproduces the table in ori/ENVIRONMENT_REALITY.md.

Run:  .venv/bin/python -m ori.ingest.probe_apis
"""

from __future__ import annotations

import time

import requests

UA = {"User-Agent": "OBRI-ORI-pilot/0.1 (mailto:research@example.org)"}
DOI = "10.1038/s41586-023-06683-4"  # Randi/Leifer 2023 (used across OBRI)


def probe(name, url, parse):
    try:
        r = requests.get(url, timeout=30, headers=UA)
        try:
            sample = parse(r) if r.status_code == 200 else r.text[:80]
        except Exception as e:  # parsing a 200 that isn't shaped as expected
            sample = f"(200 but parse failed: {e})"
        print(f"{name}\tHTTP {r.status_code}\t{sample}")
    except Exception as e:
        print(f"{name}\tERROR\t{type(e).__name__}: {e}")
    time.sleep(0.8)


def main():
    # OpenAlex: use the `doi:` prefix form -- the https://doi.org/ path form 504s.
    probe("OpenAlex",
          f"https://api.openalex.org/works/doi:{DOI}",
          lambda r: r.json().get("display_name", "?")[:70])
    probe("Crossref",
          f"https://api.crossref.org/works/{DOI}",
          lambda r: r.json()["message"]["title"][0][:70])
    probe("EuropePMC",
          f"https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=DOI:{DOI}&format=json&pageSize=1",
          lambda r: f"{r.json().get('hitCount')} hits; "
                    f"{r.json().get('resultList',{}).get('result',[{}])[0].get('title','?')[:50]}")
    probe("NCBI-eutils",
          f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&term={DOI}&retmode=json",
          lambda r: "count=" + r.json()["esearchresult"]["count"]
                    + " ids=" + str(r.json()["esearchresult"]["idlist"]))
    probe("bioRxiv",
          "https://api.biorxiv.org/details/biorxiv/10.1101/2025.02.03.631599",
          lambda r: r.json()["messages"][0]["status"] + "; "
                    + str(r.json().get("collection", [{}])[0].get("title", "?"))[:50])
    probe("DANDI",
          "https://api.dandiarchive.org/api/dandisets/001075/",
          lambda r: r.json().get("most_recent_published_version", {}).get("name", "?")[:70])
    probe("Zenodo",
          "https://zenodo.org/api/records/19231045",
          lambda r: r.json().get("metadata", {}).get("title", "?")[:70])


if __name__ == "__main__":
    main()
