import json, requests, remfile, h5py
API="https://api.dandiarchive.org/api"
r=requests.get(f"{API}/dandisets/000022/versions/draft/assets/", params={"page_size":100}, timeout=60)
aid=None
for a in r.json()["results"]:
    if a["path"].endswith("ses-766640955.nwb"):
        aid=a["asset_id"]; sz=a["size"]; break
info=requests.get(f"{API}/dandisets/000022/versions/draft/assets/{aid}/", timeout=60).json()
url=[u for u in info["contentUrl"] if "s3" in u][0]
f=h5py.File(remfile.File(url),'r')
out={"session_size_GB":round(sz/1e9,2),"intervals":list(f["intervals"].keys()),"n_units":int(f["units/id"].shape[0])}
# drifting gratings repeat count + orientations
p="intervals/drifting_gratings_presentations"
if p in f:
    out["dg_n_rows"]=int(f[p+"/id"].shape[0])
    out["dg_cols"]=[c.decode() if isinstance(c,bytes) else c for c in f[p].attrs.get("colnames",[])]
# genotype
out["genotype"]=f["general/subject/genotype"][()].decode()
print(json.dumps(out,indent=2))
