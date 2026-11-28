# ORI Environment Reality Report

**Generated:** 2026-11-18 · **Pilot:** ORI01 (Phase-1 bounded qualification) · **Host:** ephemeral cloud container

This is a verified, re-runnable snapshot of what the ORI pilot can and cannot do
**from this container**. It exists to keep the PRD's scaling discussion honest:
the NAS-tiered GraphRAG architecture is an **owner-side** step, not something that
can be provisioned here.

## 1. Storage / mounts — NO NAS/NFS/CIFS here (confirmed)

`findmnt -D` / `df -hT` show **local block devices and tmpfs only**. There is no
network-attached storage, no NFS, no CIFS/SMB mount on this host. (The only FUSE
entries are `fuse.portal` = the XDG desktop document portal, not storage.)

| Mount | Device | FS | Size | Avail | Kind |
|---|---|---|---|---|---|
| `/` | `<root-dev>` | ext4 | 916G | 143G | local SSD |
| `${DATA_ROOT}` | `<block-dev>` | ext4 | 9.1T | 3.9T | local disk (working root) |
| `/dev/shm`, `/run`, … | tmpfs | tmpfs | — | — | RAM-backed |

**Network-mount probe:** `findmnt -t nfs,nfs4,cifs,smb3` → *empty*. **No NAS/NFS/CIFS.**

### What ORI needs owner-side vs what runs here
- **Runs here (this pilot):** metadata-only registries + catalog, in-repo under
  `ori/`, a TF-IDF/BM25 retrieval benchmark, and a bounded set of external
  metadata lookups. Local disk is ample (~3.9 TB free on `${DATA_ROOT}`); this pilot
  uses a few hundred KB.
- **Owner-side only (cannot be provisioned from this container):** the proposed
  NAS-tiered hot/warm/cold library (2 TB library + 4 TB experimental cache
  quotas), a persistent graph/vector DB on an SSD compute host, and an
  **independent backup** of unique metadata/manifests/findings (RAID ≠ backup).
  These are deferred by the PRD's HARD ENVIRONMENT CONSTRAINT and are **not**
  attempted here.

## 2. Ingestion API reachability (each probed ONCE with a real minimal query)

Probe = a single real request per source (see `ori/ingest/probe_apis.py` to
reproduce). Verified 2026-11-18.

| Source | Reachable? | HTTP | One-line sample / note |
|---|---|---|---|
| **OpenAlex** | ✅ yes | 200 | `works/doi:10.1038/s41586-023-06683-4` → "Neural signal propagation atlas of C. elegans". **Note:** the `/works/https://doi.org/…` URL form returned **504**; use the `doi:` prefix form. |
| **Crossref** | ✅ yes | 200 | `works/10.1038/s41586-023-06683-4` → title resolves; used as the primary DOI resolver. |
| **Europe PMC** | ✅ yes (RE-VERIFIED) | 200 | `…/europepmc/webservices/rest/search?query=DOI:…&format=json` → 1 hit, title returned. **The earlier error is resolved** with this endpoint + `format=json`. |
| **NCBI eutils** | ✅ yes | 200 | `esearch.fcgi?db=pubmed&term=<doi>&retmode=json` → count=1, PMID 37914938. |
| **bioRxiv** | ✅ yes | 200 | `api.biorxiv.org/details/biorxiv/10.1101/2025.02.03.631599` → status ok, title returned. |
| **DANDI** | ✅ yes | 200 | `api.dandiarchive.org/api/dandisets/001075/` → dandiset name resolves. Used to resolve dataset refs. |
| **Zenodo** | ✅ yes | 200 | `zenodo.org/api/records/19231045` → "Zebrafish hindbrain functional and structural datasets". Used to resolve Zenodo refs. |
| DataCite | ✅ yes (fallback) | 200 | Fallback resolver for data/preprint DOIs that Crossref does not hold. |

**Verdict:** all seven required ingestion APIs are reachable from this container.
The only gotcha is OpenAlex's single-record URL form (504 on the `https://doi.org`
path form; fine with `doi:`). Crossref + DataCite + DANDI + Zenodo are sufficient
to resolve every external reference OBRI actually cites, so the literature catalog
does not depend on OpenAlex.

## 3. Compute / dependency reality (relevant to the benchmark)

- Python `3.12.3` in `.venv`. Available: `numpy 2.3.5`, `scipy 1.18.1`,
  `requests`, `pytest 9.2.0`.
- **NOT installed:** `scikit-learn`, `sentence-transformers`, `rank_bm25`.
  Per the PRD's "do not install heavy deps / download models over the network if
  it risks blocking" rule, the retrieval benchmark uses a **numpy-only TF-IDF
  cosine** semantic retriever and a **numpy-only BM25** keyword retriever — both
  implemented in-repo (`ori/benchmark/retrieval.py`). No model downloads.

## Reproduce
```
.venv/bin/python -m ori.ingest.probe_apis        # re-probe the 7 APIs
findmnt -t nfs,nfs4,cifs,smb3                     # confirm no network mounts (empty)
df -hT
```
