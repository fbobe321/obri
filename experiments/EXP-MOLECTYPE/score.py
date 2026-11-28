#!/usr/bin/env python
"""EXP-MOLECTYPE scoring — run ONLY after PREREG commit 9411c23.

4a. Held-out type prediction (GPU torch logistic regression), LOO-CV, shuffled null.
4b. Variance partition: eta-squared per feature, cluster-bootstrap CIs.
4c. Residual individual structure: 3-level nested variance components + ICC_cell.

Run: .venv_gpu/bin/python score.py   (GPU torch; h5py not needed)
Feature CSVs are read with csv (no pandas dependency).
"""
import csv, json, os
import numpy as np
import torch

OUT = os.path.dirname(os.path.abspath(__file__))
DEV = "cuda" if torch.cuda.is_available() else "cpu"
rng = np.random.default_rng(20261128)
torch.manual_seed(20261128)

FEATS = ["resting_vm","input_resistance_Mohm","sag_ratio","rheobase_pA","latency_ms",
         "max_firing_rate_hz","fi_slope_hz_per_pA","ap_threshold","ap_peak","ap_amplitude",
         "ap_halfwidth_ms","ahp_depth","upstroke_downstroke_ratio","adaptation_index"]
SUBTHRESH = ["resting_vm","input_resistance_Mohm","sag_ratio"]
EI = {"IT":"E","PT":"E","CT":"E","Pvalb":"I","Sst":"I","Lamp5":"I","Vip":"I","Sncg":"I"}

def load():
    rows=list(csv.DictReader(open(f"{OUT}/features_cell.csv")))
    rows=[r for r in rows if r["RNA_family"]!="low quality"]
    X=np.array([[float(r[f]) for f in FEATS] for r in rows])
    fam=np.array([r["RNA_family"] for r in rows])
    return rows,X,fam

# ---------- 4a: held-out classification ----------
# Exact leave-one-out via closed-form regularized-linear (ridge) classifier on GPU.
# Ridge on one-hot targets; LOO predictions from the hat matrix (exact, no refit per
# fold); permutation null = relabel + one matmul. Methods note (vs PREREG's "logistic"):
# a closed-form regularized-linear classifier is used so exact LOO + a 1000-perm null are
# cheap; the decision rule (vs shuffled null & majority baseline) is unchanged.
LAMBDA = 1.0

def _hat(Xz):
    """Return hat matrix H and its diagonal for ridge with unpenalized bias.
    Xz: (n,d) standardized features (torch)."""
    n, d = Xz.shape
    Xb = torch.cat([Xz, torch.ones(n, 1, device=Xz.device)], 1)  # bias col
    D = torch.eye(d + 1, device=Xz.device); D[d, d] = 0.0        # don't penalize bias
    A = Xb.T @ Xb + LAMBDA * D
    Ainv = torch.linalg.inv(A)
    H = Xb @ Ainv @ Xb.T
    return H, torch.diagonal(H)

def _bal_acc(pred, y, nclass):
    accs = []
    for c in range(nclass):
        m = y == c
        if m.sum() > 0:
            accs.append(float((pred[m] == c).mean()))
    return float(np.mean(accs))

def loo_balacc_from_H(H, hdiag, Yoh, y, nclass):
    """Exact LOO predictions: Yhat_loo_i = (H@Y)_i - Hii*Y_i)/(1-Hii)."""
    Yhat = H @ Yoh
    loo = (Yhat - hdiag[:, None] * Yoh) / (1.0 - hdiag[:, None]).clamp(min=1e-6)
    pred = loo.argmax(1).cpu().numpy()
    return _bal_acc(pred, y, nclass), pred

def null_dist(X, y, nclass, nperm=1000):
    # global z-score (identical pipeline for obs and null -> fair comparison)
    Xz = torch.tensor((X - X.mean(0)) / (X.std(0) + 1e-9), dtype=torch.float32, device=DEV)
    H, hdiag = _hat(Xz)
    Yoh = torch.zeros(len(y), nclass, device=DEV)
    Yoh[torch.arange(len(y)), torch.tensor(y, device=DEV)] = 1.0
    obs, pred = loo_balacc_from_H(H, hdiag, Yoh, y, nclass)
    null = np.empty(nperm)
    for p in range(nperm):
        yp = rng.permutation(y)
        Yp = torch.zeros(len(yp), nclass, device=DEV)
        Yp[torch.arange(len(yp)), torch.tensor(yp, device=DEV)] = 1.0
        null[p], _ = loo_balacc_from_H(H, hdiag, Yp, yp, nclass)
    pval = (np.sum(null >= obs) + 1) / (nperm + 1)
    return dict(observed=obs, null_mean=float(null.mean()), null_p95=float(np.percentile(null, 95)),
                null_max=float(null.max()), p_value=float(pval),
                majority=float(max(np.bincount(y)) / len(y)),
                classifier="closed-form ridge LOO (lambda=%.1f)" % LAMBDA)

# ---------- 4b: variance partition (eta-squared) ----------
def eta_squared(x, groups):
    """one-way eta^2 = SS_between/SS_total for feature x by group label array."""
    gm=x.mean(); ss_tot=((x-gm)**2).sum()
    ss_bet=0.0
    for g in np.unique(groups):
        xg=x[groups==g]; ss_bet+=len(xg)*(xg.mean()-gm)**2
    return ss_bet/ss_tot if ss_tot>0 else 0.0

def variance_partition(X, fam, nboot=2000):
    use=np.array([f for f in np.unique(fam) if np.sum(fam==f)>=3])
    keep=np.isin(fam,use)
    Xs=(X[keep]-X[keep].mean(0))/(X[keep].std(0)+1e-9)
    fk=fam[keep]
    per={}
    for j,fn in enumerate(FEATS):
        per[fn]=float(eta_squared(Xs[:,j],fk))
    med=float(np.median(list(per.values())))
    # cluster bootstrap over cells
    boot=np.empty(nboot)
    idx=np.arange(len(fk))
    for b in range(nboot):
        bi=rng.choice(idx,len(idx),replace=True)
        etas=[eta_squared(Xs[bi,j],fk[bi]) for j in range(len(FEATS))]
        boot[b]=np.median(etas)
    return dict(per_feature=per, median_eta2=med,
                ci=[float(np.percentile(boot,2.5)),float(np.percentile(boot,97.5))],
                families_used=list(use))

# ---------- 4c: 3-level nested variance / ICC ----------
def nested_icc(nboot=2000):
    rows=list(csv.DictReader(open(f"{OUT}/features_sweep.csv")))
    rows=[r for r in rows if r["RNA_family"]!="low quality"]
    apf=["threshold","amplitude","halfwidth_ms","ahp_depth"]
    subj=np.array([r["subject"] for r in rows])
    fam=np.array([r["RNA_family"] for r in rows])
    data={f:np.array([float(r[f]) for r in rows]) for f in apf}
    cells=np.unique(subj)
    # map cell->family
    cf={c:fam[subj==c][0] for c in cells}

    def icc_for(x):
        # remove family mean, then variance components: between-cell vs within-cell(sweep)
        xr=x.copy()
        for g in np.unique(fam):
            m=fam==g; xr[m]=xr[m]-xr[m].mean()
        cell_means=np.array([xr[subj==c].mean() for c in cells])
        var_cell=cell_means.var()
        var_sweep=np.mean([xr[subj==c].var() for c in cells if (subj==c).sum()>1])
        return var_cell/(var_cell+var_sweep) if (var_cell+var_sweep)>0 else np.nan

    res={}
    for f in apf:
        obs=icc_for(data[f])
        # cluster bootstrap over cells
        bvals=np.empty(nboot)
        for b in range(nboot):
            bc=rng.choice(cells,len(cells),replace=True)
            sel=np.concatenate([np.where(subj==c)[0] for c in bc])
            xb=data[f][sel]; sb=subj[sel].copy(); fb=fam[sel].copy()
            # relabel bootstrapped cells uniquely to avoid merging
            # (use position-based cell ids)
            offsets=[]; newid=[]; k=0
            for c in bc:
                cnt=(subj==c).sum(); newid+=[k]*cnt; k+=1
            sb2=np.array(newid)
            # family-center
            xr=xb.copy()
            for g in np.unique(fb):
                m=fb==g; xr[m]=xr[m]-xr[m].mean()
            cm=np.array([xr[sb2==i].mean() for i in range(k)])
            vc=cm.var()
            vs=np.mean([xr[sb2==i].var() for i in range(k) if (sb2==i).sum()>1])
            bvals[b]=vc/(vc+vs) if (vc+vs)>0 else np.nan
        bvals=bvals[~np.isnan(bvals)]
        res[f]=dict(icc_cell=float(obs),
                    ci=[float(np.percentile(bvals,2.5)),float(np.percentile(bvals,97.5))],
                    n_sweeps_per_cell_median=float(np.median([ (subj==c).sum() for c in cells])))
    return res

def main():
    print(f"device={DEV}")
    rows,X,fam=load()
    print(f"labeled cells={len(fam)} (low-quality excluded)")

    # 4a primary: binary E/I
    ei=np.array([EI[f] for f in fam])
    yb=(ei=="E").astype(int)  # 1=E,0=I
    print("\n[4a] Binary E/I (n_E=%d n_I=%d)"%(int(yb.sum()),int((1-yb).sum())))
    binres=null_dist(X,yb,2,nperm=1000)
    print("  ",binres)

    # 4a secondary: multi-family restricted n>=4
    big=[f for f in np.unique(fam) if np.sum(fam==f)>=4]
    keep=np.isin(fam,big)
    fam_map={f:i for i,f in enumerate(sorted(big))}
    ym=np.array([fam_map[f] for f in fam[keep]])
    print("\n[4a] Multi-family restricted:", {f:int(np.sum(fam==f)) for f in sorted(big)})
    multres=null_dist(X[keep],ym,len(big),nperm=1000)
    multres["classes"]=sorted(big)
    print("  ",multres)

    # 4b variance partition
    print("\n[4b] Variance partition (eta^2)")
    vp=variance_partition(X,fam)
    print("  median_eta2=%.3f CI=%s"%(vp["median_eta2"],vp["ci"]))
    for k,v in sorted(vp["per_feature"].items(),key=lambda x:-x[1]):
        print(f"    {k}: {v:.3f}")

    # 4b sensitivity: subthreshold-only classifier (binary E/I)
    sub_idx=[FEATS.index(f) for f in SUBTHRESH]
    sub=null_dist(X[:,sub_idx],yb,2,nperm=500)
    print("\n[4b-sens] Subthreshold-only E/I:",sub)

    # 4c nested ICC
    print("\n[4c] Residual individual structure (3-level ICC_cell)")
    icc=nested_icc()
    for f,v in icc.items():
        print(f"    {f}: ICC_cell={v['icc_cell']:.3f} CI={v['ci']}")

    out=dict(prereg_commit="9411c23", device=DEV, n_labeled=len(fam),
             a_binary_EI=binres, a_multifamily=multres,
             b_variance_partition=vp, b_subthreshold_only_EI=sub,
             c_nested_icc=icc)
    json.dump(out,open(f"{OUT}/results.json","w"),indent=1,default=float)
    print("\nwrote results.json")

if __name__=="__main__":
    main()
