import json, sys, h5py
from rangefile import RangeFile
url=open(sys.argv[1]).read().strip()
out=sys.argv[2]
rf=RangeFile(url)
rep={"size_gb":round(rf.size/1e9,2),"root":[],"stimulus":{},"processing":{},"intervals":{},
     "acquisition":{},"scalars":{},"datasets_interesting":[]}
def s(h,p):
    try:
        v=h[p][()]; return v.decode() if hasattr(v,"decode") else (v.tolist() if hasattr(v,"tolist") else str(v))
    except Exception as e: return f"ERR:{e}"
with h5py.File(rf,"r") as h:
    rep["root"]=list(h.keys())
    for sc in ("session_description","identifier","session_start_time"):
        if sc in h: rep["scalars"][sc]=s(h,sc)
    g=h.get("general")
    if g:
        for k in ("institution","lab","related_publications"):
            if k in g: rep["scalars"]["general/"+k]=s(g,k)
        if "optogenetics" in g:
            rep["scalars"]["HAS_general/optogenetics"]=list(g["optogenetics"].keys())
        if "devices" in g: rep["scalars"]["devices"]=list(g["devices"].keys())
    # stimulus
    st=h.get("stimulus")
    if st:
        for sub in st:
            grp=st[sub]
            rep["stimulus"][sub]={k:(list(grp[k].keys()) if isinstance(grp[k],h5py.Group) else "dset") for k in grp} if isinstance(grp,h5py.Group) else "dset"
    # processing
    pr=h.get("processing")
    if pr:
        for mod in pr:
            rep["processing"][mod]=list(pr[mod].keys())
    # intervals
    iv=h.get("intervals")
    if iv:
        for t in iv:
            cols=[c for c in iv[t] if isinstance(iv[t][c],h5py.Dataset)]
            n=iv[t][cols[0]].shape[0] if cols else 0
            rep["intervals"][t]={"cols":cols,"n":int(n)}
    # acquisition shapes
    aq=h.get("acquisition")
    if aq:
        for k in aq:
            node=aq[k]
            rep["acquisition"][k]=list(node.keys()) if isinstance(node,h5py.Group) else "dset"
    # hunt for opto/stim/behavior datasets anywhere
    def visit(name,obj):
        ln=name.lower()
        if any(w in ln for w in ("opto","stim","behav","velocity","position","segment","roi","label","identit","dff","dfof","voltage","trial","target","neuron")):
            if isinstance(obj,h5py.Dataset):
                rep["datasets_interesting"].append({"p":name,"shape":list(obj.shape),"dt":str(obj.dtype)})
            else:
                rep["datasets_interesting"].append({"p":name+"/","grp":list(obj.keys())})
    h.visititems(visit)
    rep["bytes_mb"]=round(rf.nbytes_read/1e6,1); rep["reqs"]=rf.nreq
json.dump(rep,open(out,"w"),indent=1)
print(json.dumps(rep,indent=1))
