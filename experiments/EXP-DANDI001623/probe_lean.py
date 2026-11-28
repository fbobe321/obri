import json, sys, h5py, numpy as np
from rangefile import RangeFile
url=open(sys.argv[1]).read().strip(); out=sys.argv[2]
rf=RangeFile(url, block=1024*1024)
R={"size_gb":round(rf.size/1e9,2)}
def sv(node):
    try:
        v=node[()]; 
        if hasattr(v,"decode"): return v.decode(errors="replace")
        if isinstance(v,np.ndarray):
            return {"shape":list(v.shape),"dtype":str(v.dtype),"head":v.flatten()[:8].tolist()}
        return v
    except Exception as e: return f"ERR:{e}"
with h5py.File(rf,"r") as h:
    R["root"]=list(h.keys())
    for k in ("session_description","identifier"):
        if k in h: R[k]=sv(h[k])
    g=h.get("general")
    R["general_keys"]=list(g.keys()) if g else None
    if g and "related_publications" in g: R["related_pub"]=sv(g["related_publications"])
    if g and "optogenetics" in g:
        og=g["optogenetics"]; R["optogenetics_sites"]={k:(sv(og[k]["description"]) if "description" in og[k] else list(og[k].keys())) for k in og}
    # STIMULUS presentation — the decisive part
    st=h.get("stimulus")
    R["stimulus_presentation"]={}; R["stimulus_templates"]={}
    if st:
        for cat,dst in (("presentation",R["stimulus_presentation"]),("templates",R["stimulus_templates"])):
            c=st.get(cat)
            if c:
                for s in c:
                    node=c[s]
                    if isinstance(node,h5py.Group):
                        e={"type":node.attrs.get("neurodata_type",b"").decode() if isinstance(node.attrs.get("neurodata_type",b""),bytes) else str(node.attrs.get("neurodata_type")),
                           "children":list(node.keys())}
                        for fld in ("data","timestamps","site","field_of_view"):
                            if fld in node:
                                d=node[fld]
                                if isinstance(d,h5py.Dataset):
                                    e[fld]={"shape":list(d.shape),"dtype":str(d.dtype),"head":(d[:5].tolist() if d.shape and d.shape[0]>0 else [])}
                        dst[s]=e
                    else:
                        dst[s]="dset"
    # processing modules
    pr=h.get("processing"); R["processing"]={}
    if pr:
        for m in pr:
            R["processing"][m]=list(pr[m].keys())
            # look one level deeper for behavior/DFF/segmentation
            for sub in pr[m]:
                node=pr[m][sub]
                if isinstance(node,h5py.Group):
                    R["processing"][m+"/"+sub]=list(node.keys())
    iv=h.get("intervals"); R["intervals"]={}
    if iv:
        for t in iv:
            cols=[c for c in iv[t] if isinstance(iv[t][c],h5py.Dataset)]
            R["intervals"][t]={"cols":cols,"n":int(iv[t][cols[0]].shape[0]) if cols else 0}
    R["bytes_mb"]=round(rf.nbytes_read/1e6,1); R["reqs"]=rf.nreq
json.dump(R,open(out,"w"),indent=1); print(json.dumps(R,indent=1))
