import json, sys
import requests

API="https://api.dandiarchive.org/api"
out={}
for ds in ["000021","000022"]:
    r=requests.get(f"{API}/dandisets/{ds}/versions/draft/info/", timeout=60)
    d=r.json()
    meta=d.get("metadata",{})
    lic=meta.get("license")
    name=meta.get("name")
    # asset summary
    asum=meta.get("assetsSummary",{})
    out[ds]={
      "status": r.status_code,
      "name": name,
      "license": lic,
      "version": d.get("version"),
      "numberOfFiles": asum.get("numberOfFiles"),
      "numberOfBytes": asum.get("numberOfBytes"),
      "numberOfSubjects": asum.get("numberOfSubjects"),
      "species": [s.get("name") for s in asum.get("species",[])],
      "approach": [a.get("name") for a in asum.get("approach",[])],
      "measurementTechnique": [m.get("name") for m in asum.get("measurementTechnique",[])],
      "variableMeasured": asum.get("variableMeasured"),
      "citation": meta.get("citation"),
      "doi": meta.get("doi"),
    }
print(json.dumps(out, indent=2, default=str)[:6000])
