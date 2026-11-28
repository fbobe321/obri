#!/usr/bin/env python
"""ADVERSARIAL REVIEW re-run for R2 001676 SHAPE claim (lean/vectorized).

Recompute FULL/PDONLY/SHAPE from COMMITTED tuning_tensor.npy to (1) reproduce the
frozen harness and (2) stress-test PD removal with ROBUST alignment + a
PD-matched-distractor test. Pure numpy, single thread, vectorized perm null.
"""
import numpy as np, json, os
A = os.path.join(os.path.dirname(__file__), "artifacts676")
T   = np.load(os.path.join(A, "tuning_tensor.npy"))
REL = np.load(os.path.join(A, "reliability.npy"))
PD  = np.load(os.path.join(A, "pref_dir.npy"))
NG, NS, NB = T.shape
REL_FLOOR, Kmin = 0.2, 5
rng = np.random.default_rng(0)
ang = np.linspace(0, 2*np.pi, NB, endpoint=False)
present = ~np.isnan(T[:, :, 0]); reliable = present & (REL >= REL_FLOOR)
cells = np.where(present.sum(1) >= Kmin)[0]

def zscore(c):
    m=c.mean(-1,keepdims=True); s=c.std(-1,keepdims=True); return (c-m)/np.where(s>0,s,1)
def circmean_bin(c):
    w=c-c.min()
    if w.sum()<=0: return 0
    mu=np.arctan2((w*np.sin(ang)).sum(),(w*np.cos(ang)).sum())%(2*np.pi); return int(round(mu/(2*np.pi)*NB))%NB

Z_full=np.full((NG,NS,NB),np.nan); Z_arg=np.full((NG,NS,NB),np.nan); Z_circ=np.full((NG,NS,NB),np.nan)
for g in range(NG):
    for j in range(NS):
        if reliable[g,j]:
            c=T[g,j]; Z_full[g,j]=zscore(c); Z_arg[g,j]=zscore(np.roll(c,-int(np.argmax(c)))); Z_circ[g,j]=zscore(np.roll(c,-circmean_bin(c)))
tmpl=np.nanmean(Z_arg.reshape(-1,NB),0); tmpl=(tmpl-tmpl.mean())/(tmpl.std() or 1); ft_t=np.fft.fft(tmpl)
Z_xc=np.full((NG,NS,NB),np.nan)
for g in range(NG):
    for j in range(NS):
        if reliable[g,j]:
            c=Z_arg[g,j]; xc=np.real(np.fft.ifft(np.fft.fft(c)*np.conj(ft_t))); Z_xc[g,j]=zscore(np.roll(c,-int(np.argmax(xc))))

pairs=[(e,l) for e in range(NS) for l in range(NS) if l>e]
def circ_sim(a,b): d=np.abs(a[:,None]-b[None,:]); return -np.minimum(d,2*np.pi-d)

def run(rep,label,NPERM=1000,Kmin_pair=10):
    pair_data=[]; pair_top1=[]; percell={int(g):[] for g in cells}; cellpool=np.array(sorted(cells))
    for e,l in pairs:
        qc=np.array([g for g in cells if reliable[g,e] and reliable[g,l]])
        if len(qc)<Kmin_pair: continue
        if rep=="PDONLY": S=circ_sim(PD[qc,l],PD[qc,e])
        else:
            Z={"FULL":Z_full,"arg":Z_arg,"circ":Z_circ,"xc":Z_xc}[rep]; S=(Z[qc,l]@Z[qc,e].T)/NB
        nq=len(qc); eps=1e-9; mx=S.max(1); tied=(S>=mx[:,None]-eps).sum(1)
        ismax=(S>=mx[:,None]-eps)              # nq x nq boolean
        true=S[np.arange(nq),np.arange(nq)]
        top1=np.where(true>=mx-eps,1.0/tied,0.0)
        pair_top1.append(top1.mean()); pair_data.append((ismax,tied,nq))
        for ci,g in enumerate(qc): percell[int(g)].append(top1[ci])
    obs=float(np.mean(pair_top1))
    # vectorized shuffled-identity null
    null=np.zeros(NPERM)
    for ismax,tied,nq in pair_data:
        perms=np.argsort(rng.random((NPERM,nq)),axis=1)           # NPERM random permutations
        cred=ismax[np.arange(nq)[None,:],perms]/tied[None,:]       # NPERM x nq
        null+=cred.mean(1)
    null/=len(pair_data)
    cm=np.array([np.mean(percell[int(g)]) for g in cells if percell[int(g)]])
    boot=np.array([cm[rng.integers(0,len(cm),len(cm))].mean() for _ in range(2000)])
    return {"label":label,"top1":round(obs,4),"null_mean":round(float(null.mean()),4),
            "null_p99":round(float(np.percentile(null,99)),4),"perm_p":round(float((null>=obs).mean()),5),
            "boot_ci95":[round(float(np.percentile(boot,2.5)),4),round(float(np.percentile(boot,97.5)),4)],
            "beats_p99":bool(obs>np.percentile(null,99)),"ci_lo_above_nullmean":bool(np.percentile(boot,2.5)>null.mean()),
            "n_pairs":len(pair_data)}

def run_pdband(rep,W):
    """PD can't discriminate: candidates restricted to |PD_ref-PD_query|<=W. Analytic chance=mean(1/ncand)."""
    Z={"arg":Z_arg,"circ":Z_circ,"FULL":Z_full}[rep]
    per_q_top1=[]; per_q_chance=[]; percell={int(g):[] for g in cells}; qc_all=[]
    for e,l in pairs:
        qc=np.array([g for g in cells if reliable[g,e] and reliable[g,l]])
        if len(qc)<10: continue
        S=(Z[qc,l]@Z[qc,e].T)/NB
        pdq=PD[qc,l]; pdr=PD[qc,e]; d=np.abs(pdq[:,None]-pdr[None,:]); d=np.minimum(d,2*np.pi-d); band=d<=W
        nq=len(qc)
        for i in range(nq):
            cand=np.where(band[i])[0]
            if i not in cand or len(cand)<3: continue
            s=S[i,cand]; eps=1e-9; mx=s.max(); tied=(s>=mx-eps).sum(); tpos=np.where(cand==i)[0][0]
            t1=(1.0/tied) if s[tpos]>=mx-eps else 0.0
            per_q_top1.append(t1); per_q_chance.append(1.0/len(cand)); percell[int(qc[i])].append(t1)
    obs=float(np.mean(per_q_top1)); chance=float(np.mean(per_q_chance))
    cm=np.array([np.mean(percell[int(g)]) for g in cells if percell[int(g)]])
    boot=np.array([cm[rng.integers(0,len(cm),len(cm))].mean() for _ in range(2000)])
    return {"rep":rep,"W_deg":round(np.degrees(W)),"top1":round(obs,4),"analytic_chance":round(chance,4),
            "ratio":round(obs/chance,2),"boot_ci95":[round(float(np.percentile(boot,2.5)),4),round(float(np.percentile(boot,97.5)),4)],
            "ci_lo_above_chance":bool(np.percentile(boot,2.5)>chance),"n_queries":len(per_q_top1)}

out={"reproduce":{},"robust_shape":{},"pd_band":{},"k10":{}}
for rep,lab in [("FULL","FULL"),("PDONLY","PDONLY"),("arg","SHAPE_argmax(frozen)")]:
    out["reproduce"][lab]=run(rep,lab)
for rep,lab in [("circ","SHAPE_circmean(vonMises_mu)"),("xc","SHAPE_xcorr")]:
    out["robust_shape"][lab]=run(rep,lab)
# K>=10 robustness for robust-aligned SHAPE
globals()['cells']=np.where(present.sum(1)>=10)[0]
for rep,lab in [("arg","SHAPE_argmax_K10"),("circ","SHAPE_circmean_K10")]:
    out["k10"][lab]=run(rep,lab)
globals()['cells']=np.where(present.sum(1)>=5)[0]
for rep in ["arg","circ","FULL"]:
    for W in [np.pi/4,np.pi/6]:
        out["pd_band"][f"{rep}_W{round(np.degrees(W))}"]=run_pdband(rep,W)
print(json.dumps(out,indent=2)); json.dump(out,open(os.path.join(A,"review_robust_pd.json"),"w"),indent=2)
