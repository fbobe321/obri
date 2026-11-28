import json, remfile, h5py, numpy as np
url="https://dandiarchive.s3.amazonaws.com/blobs/f5f/175/f5f1752f-5227-47d5-8f75-cd71937878aa"
f=h5py.File(remfile.File(url),'r')
out={}
# intervals = stimulus presentation tables
if "intervals" in f:
    out["intervals"]=list(f["intervals"].keys())
# for drifting_gratings table, columns + N rows + sample values
for tbl in ["drifting_gratings_presentations","natural_scenes_presentations","natural_movie_three_presentations","static_gratings_presentations"]:
    p=f"intervals/{tbl}"
    if p in f:
        cols=[c.decode() if isinstance(c,bytes) else c for c in f[p].attrs.get("colnames",[])]
        nrows=int(f[f"{p}/id"].shape[0])
        rec={"colnames":cols,"n_rows":nrows}
        # sample stimulus param columns
        for col in cols:
            cp=f"{p}/{col}"
            if cp in f and col not in ("tags","timeseries"):
                try:
                    vals=f[cp][:3]
                    rec[f"sample_{col}"]=[v.decode() if isinstance(v,bytes) else float(v) for v in vals]
                except Exception: pass
        out[tbl]=rec
# electrodes -> brain regions
if "general/extracellular_ephys/electrodes" in f:
    e=f["general/extracellular_ephys/electrodes"]
    ecols=[c.decode() if isinstance(c,bytes) else c for c in e.attrs.get("colnames",[])]
    out["electrodes_colnames"]=ecols
    out["n_electrodes"]=int(f["general/extracellular_ephys/electrodes/id"].shape[0])
    if "general/extracellular_ephys/electrodes/location" in f:
        locs=f["general/extracellular_ephys/electrodes/location"][:]
        locs=[l.decode() if isinstance(l,bytes) else l for l in locs]
        uniq,cnt=np.unique(locs,return_counts=True)
        out["electrode_areas"]={str(u):int(c) for u,c in sorted(zip(uniq,cnt),key=lambda x:-x[1])[:20]}
print(json.dumps(out, indent=2, default=str)[:4500])
