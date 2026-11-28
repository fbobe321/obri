import json, remfile, h5py, numpy as np
url="https://dandiarchive.s3.amazonaws.com/blobs/f5f/175/f5f1752f-5227-47d5-8f75-cd71937878aa"
rf=remfile.File(url)
f=h5py.File(rf,'r')
out={}
# top-level groups
out["top_level"]=list(f.keys())
# session metadata
def g(path):
    try:
        v=f[path][()]
        return v.decode() if isinstance(v,bytes) else v
    except Exception as e:
        return f"ERR:{e}"
out["session_description"]=g("/session_description")
out["session_start_time"]=g("/session_start_time")
# subject
if "general/subject" in f:
    out["subject"]={k: (lambda x: x.decode() if isinstance(x,bytes) else x)(f[f"general/subject/{k}"][()]) for k in f["general/subject"].keys()}
# units
if "units" in f:
    u=f["units"]
    out["units_colnames"]=list(u.attrs.get("colnames", []))
    out["units_colnames"]=[c.decode() if isinstance(c,bytes) else c for c in out["units_colnames"]]
    # number of units via id
    out["n_units"]=int(f["units/id"].shape[0])
    # spike_times_index tells total spikes count via last offset
    if "units/spike_times_index" in f:
        sti=f["units/spike_times_index"]
        out["spike_times_total_count"]=int(sti[-1])
    # read first unit's spike times (bounded small slice)
    if "units/spike_times" in f:
        n0=int(f["units/spike_times_index"][0])
        out["first_unit_n_spikes"]=n0
        out["first_unit_spike_times_head"]=[float(x) for x in f["units/spike_times"][:5]]
    # quality/firing rate columns sample
    for col in ["quality","firing_rate","snr","isi_violations"]:
        p=f"units/{col}"
        if p in f:
            try:
                vals=f[p][:5]
                out[f"units_{col}_head"]=[v.decode() if isinstance(v,bytes) else float(v) for v in vals]
            except Exception as e:
                out[f"units_{col}_head"]=f"ERR:{e}"
print(json.dumps(out, indent=2, default=str)[:4000])
