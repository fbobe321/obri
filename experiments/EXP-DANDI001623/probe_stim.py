import sys, h5py, numpy as np
from rangefile import RangeFile
url=open(sys.argv[1]).read().strip()
rf=RangeFile(url, block=1024*1024)
def p(*a): print(*a, flush=True)
def dec(x): return x.decode(errors="replace") if isinstance(x,bytes) else x
with h5py.File(rf,"r") as h:
    p("SPECIFICATIONS (ndx extensions):")
    sp=h.get("specifications")
    if sp:
        def walk(g,pre=""):
            for k in g:
                p("  ",pre+k)
        for ns in sp: p("  namespace:",ns, list(sp[ns].keys()) if isinstance(sp[ns],h5py.Group) else "")
    p("\nSTIMULUS/presentation:")
    st=h.get("stimulus")
    pres=st.get("presentation") if st else None
    if pres is None or len(pres)==0:
        p("  <EMPTY or absent>")
    else:
        for s in pres:
            node=pres[s]
            nt=dec(node.attrs.get("neurodata_type",b""))
            p("  ITEM:",s,"type=",nt)
            if isinstance(node,h5py.Group):
                for ch in node:
                    d=node[ch]
                    if isinstance(d,h5py.Dataset):
                        head=""
                        try:
                            if d.shape and int(np.prod(d.shape))>0 and int(np.prod(d.shape))<50:
                                head=str(d[()].tolist() if d.dtype.kind!='O' else [dec(x) for x in d[()].flatten()[:5]])
                            elif d.shape and d.shape[0]>0:
                                head=str([dec(x) if d.dtype.kind=='O' else x for x in d[:5]])
                        except Exception as e: head=f"(err {e})"
                        p("     -",ch,"shape",list(d.shape),"dt",str(d.dtype),"head",head[:200])
                    else:
                        p("     - grp",ch,list(d.keys()))
                for a in node.attrs:
                    if a not in ("neurodata_type","namespace","object_id"):
                        p("     @",a,"=",str(dec(node.attrs[a]))[:120])
    p("\nSTIMULUS/templates:")
    tmp=st.get("templates") if st else None
    p("  ", list(tmp.keys()) if tmp else "<none>")
    p("\nPROCESSING modules:")
    pr=h.get("processing")
    if pr is None or len(pr)==0: p("  <EMPTY>")
    else:
        for m in pr:
            p("  module:",m,"->",list(pr[m].keys()))
            for sub in pr[m]:
                node=pr[m][sub]
                if isinstance(node,h5py.Group): p("     ",sub,"->",list(node.keys()))
    p("\nANALYSIS:")
    an=h.get("analysis"); p("  ", list(an.keys()) if an else "<none>")
    p("\nACQUISITION detail:")
    aq=h.get("acquisition")
    for k in (aq or []):
        node=aq[k]
        if isinstance(node,h5py.Group):
            p("  ",k,"->",list(node.keys()))
            if "data" in node: p("     data shape",list(node["data"].shape),node["data"].dtype)
    p("\nBYTES_MB",round(rf.nbytes_read/1e6,1),"REQS",rf.nreq)
