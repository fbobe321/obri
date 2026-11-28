"""EXP-CAUSAL2HOP (B-1) — regenerate the causal two-hop SILENCING predictions from the
REAL fitted Creamer connectome-LDS (not the alpha=0.95 linear-anatomy proxy).

Resolves REVIEW.md BLOCKER B-1: the FAMILY-2 / LDS-vs-null claims (esp. the sign-flip
motif #10 RMEL->OLLR->RMER) were a property of the PROXY. Here we compute the SAME
endpoint f = dC/R on the REAL fitted LDS and ask whether the twin-vs-LDS disagreement
SURVIVES.

REAL MODEL: experiments/EXP-SNSR/external/Creamer_LDS_2024/models/connectome_constrained.pkl
  (gitignored external clone; NOT committed). A connectome-constrained latent linear
  dynamical system: latents[t] = W @ latents[t-1] + input_drive[t]; emissions = latents
  (emissions_weights = Identity, emissions_input = 0). dynamics_lags = 1 so W is a plain
  154x154 fitted dynamics matrix, W[post, pre]. Opto-stim enters through a 45-lag diagonal
  input kernel H (dynamics_input_weights). Fit by EM + Kalman smoother (Creamer 2024).

INTERVENTION (node silencing of B), the SAME operator as the proxy's node removal:
  zero B's incoming row and outgoing column of W, and zero B's stim-input row -> B's latent
  is clamped to 0 for all t (verified). Re-simulate the stimulus-triggered response.

ENDPOINT (identical to PREDICTIONS.md): stimulate A with an impulse, integrate C's
emission over the STAM window (= the repo's calculate_stams entry [C, A]); f_LDS = dC/R
with R = response_C(stim A, B intact), dC = R - response_C(stim A, B silenced).

The forward integrator here is validated to match the repo's own
lgssm_utilities.calculate_stams EXACTLY (max|diff| = 0) on sample entries.

HONESTY: PREDICTION, not reconstruction. [MEASURED] = Cook connectome / NeuroPAL identity /
stim identity. [INFERRED] = the LDS's EM-fit W, H and the silencing effect. No new data; no
outreach; external clone stays gitignored and is NOT committed.
"""
import os
import sys
import json
import pickle

import numpy as np

for _v in ("OMP", "MKL", "OPENBLAS", "NUMEXPR"):
    os.environ[_v + "_NUM_THREADS"] = "2"
os.environ.setdefault("MPLBACKEND", "Agg")

HERE = os.path.dirname(os.path.abspath(__file__))
EXT = os.path.join(HERE, "..", "EXP-SNSR", "external")
REPO = os.path.join(EXT, "Creamer_LDS_2024")
STUBS = os.path.join(EXT, "_stubs")
sys.path.insert(0, STUBS)   # stub mpi4py (prediction path never touches MPI)
sys.path.insert(0, REPO)

PRED_JSON = os.path.join(HERE, "predictions.json")
RESP_FLOOR = 0.02   # |integrated response| to call a baseline "real" (avoid f = dust/dust)


def load_model(name="connectome_constrained"):
    with open(os.path.join(REPO, "models", name + ".pkl"), "rb") as f:
        return pickle.load(f)


def main():
    import lgssm_utilities as ssmu
    model_name = sys.argv[1] if len(sys.argv) > 1 else "connectome_constrained"
    m = load_model(model_name)
    cell = list(m.cell_ids)
    idx = {c: i for i, c in enumerate(cell)}
    N = m.dynamics_dim
    SR = m.sample_rate
    NT = int(30 * SR)              # calculate_irfs uses num_t = window[1]*SR = 60
    W = m.dynamics_weights.copy()  # (N,N), lags=1, W[post,pre]
    mask = m.param_props["mask"]["dynamics_weights"]
    print(f"[model={model_name}] N={N} lags={m.dynamics_lags} SR={SR} "
          f"mask_nnz={int(mask.sum())} emissions=Identity")

    def drive_for(A):
        inp = np.zeros((NT, N))
        inp[0, idx[A]] = 1
        dyn_in = m.get_lagged_data(inp, m.dynamics_input_lags, add_pad=True)
        return (m.dynamics_input_weights @ dyn_in[:, :, None])[:, :, 0]   # (NT,N)

    def integ(drive, Wmat):
        lat = np.zeros((NT, N))
        lat[0] = drive[0]
        for t in range(1, NT):
            lat[t] = Wmat @ lat[t - 1] + drive[t]
        return lat.sum(axis=0) / SR        # emissions = latents; STAM[:,A]

    # ---- validate the integrator against the repo's own calculate_stams ----
    stam = ssmu.calculate_stams(m, rng=np.random.default_rng(0), window=(15, 30))
    for A, C in [("AVJR", "AWBR"), ("RMEL", "RMER")]:
        mine = integ(drive_for(A), W)[idx[C]]
        ref = stam[idx[C], idx[A]]
        assert abs(mine - ref) < 1e-9, (A, C, mine, ref)
    print("  [ok] integrator matches repo calculate_stams exactly")

    driveA, Rfull, silcache = {}, {}, {}

    def getdrive(A):
        if A not in driveA:
            driveA[A] = drive_for(A)
        return driveA[A]

    def getRfull(A):
        if A not in Rfull:
            Rfull[A] = integ(getdrive(A), W)
        return Rfull[A]

    def getRsil(A, B):
        k = (A, B)
        if k not in silcache:
            b = idx[B]
            Wm = W.copy()
            Wm[b, :] = 0.0   # B receives nothing (incoming)
            Wm[:, b] = 0.0   # B sends nothing (outgoing)
            dr = getdrive(A).copy()
            dr[:, b] = 0.0   # B not directly stim-driven -> latent_B == 0 for all t
            silcache[k] = integ(dr, Wm)
        return silcache[k]

    pj = json.load(open(PRED_JSON))
    mot = [x for x in pj["motifs"] if x["A"] in idx and x["B"] in idx and x["C"] in idx]
    print(f"feasible(total)={len(pj['motifs'])}  mapped_to_LDS(all 3 of A,B,C in 154)={len(mot)}")

    for x in mot:
        A, B, C = x["A"], x["B"], x["C"]
        R = float(getRfull(A)[idx[C]])
        Rs = float(getRsil(A, B)[idx[C]])
        x["R_lds"] = R
        x["Rsil_lds"] = Rs
        x["dC_lds"] = R - Rs
        x["f_lds_real"] = (R - Rs) / R if abs(R) > 1e-9 else float("nan")
        x["lds_real_resp"] = bool(abs(R) >= RESP_FLOOR)
        x["edgeAB_lds"] = bool(mask[idx[B], idx[A]])
        x["edgeBC_lds"] = bool(mask[idx[C], idx[B]])

    def summ(sub, tag):
        sub = [x for x in sub if np.isfinite(x["f_lds_real"])]
        real = [x for x in sub if x["lds_real_resp"]]
        f = np.array([x["f_lds_real"] for x in real])
        fp = np.array([x["lds_frac"] for x in real if np.isfinite(x["lds_frac"])])
        print(f"\n[{tag}] mapped(finite f)={len(sub)}  with_real_LDS_resp(|R|>={RESP_FLOOR})={len(real)}")
        if len(f):
            print(f"   REAL  f: median {np.median(f):+.3f} IQR[{np.percentile(f,25):+.3f},"
                  f"{np.percentile(f,75):+.3f}] f>0.5={np.mean(f>0.5):.2f} "
                  f"|f|<0.1={np.mean(np.abs(f)<0.1):.2f} f<-0.1={np.mean(f<-0.1):.2f}")
        if len(fp):
            print(f"   PROXY f: median {np.median(fp):+.3f} f>0.5={np.mean(fp>0.5):.2f}")

    fam1 = [x for x in mot if x["n_inter"] == 1]
    fam2 = [x for x in mot if x["n_inter"] >= 2]
    summ(mot, "ALL mapped")
    summ(fam1, "FAMILY-1 unique-intermediate (n_inter==1)")
    summ(fam2, "FAMILY-2 multi-intermediate (n_inter>=2)")

    both = [x for x in mot if x["edgeAB_lds"] and x["edgeBC_lds"]]
    print(f"\nEDGE-SET MISMATCH (motifs enumerated on Cook/frozen_twin vs the LDS's OWN mask):")
    print(f"  both A->B and B->C present in LDS mask: {len(both)}/{len(mot)} "
          f"({100*len(both)/max(len(mot),1):.0f}%)  "
          f"A->B absent={sum(1 for x in mot if not x['edgeAB_lds'])}  "
          f"B->C absent={sum(1 for x in mot if not x['edgeBC_lds'])}")
    f1b = [x for x in fam1 if x["edgeAB_lds"] and x["edgeBC_lds"]
           and x["lds_real_resp"] and np.isfinite(x["f_lds_real"])]
    f = np.array([x["f_lds_real"] for x in f1b])
    print(f"FAMILY-1 unique-inter & BOTH edges in LDS & real response: n={len(f1b)}"
          + (f"  f median {np.median(f):+.3f} f>0.5={np.mean(f>0.5):.2f} "
             f"|f|<0.1={np.mean(np.abs(f)<0.1):.2f}" if len(f) else ""))

    # ---- priority motifs table ----
    pri = [("AVJR", "AVHL", "AWBR", "F1-ff"), ("OLLL", "AVER", "AVDL", "F1-ff"),
           ("RMER", "RMEV", "RMEL", "F1"), ("RMDVL", "AUAL", "AWBL", "F1"),
           ("AVEL", "RMGL", "URXL", "F1"), ("M3R", "NSMR", "I2L", "F1"),
           ("M3L", "I1L", "I3", "F1"), ("URXL", "RICL", "AWBR", "F1"),
           ("AVEL", "AVAL", "URYVR", "F2"), ("RIVR", "SMBVL", "AVJR", "F2"),
           ("AVER", "AVKR", "AQR", "F2"), ("RMEL", "OLLR", "RMER", "F2-signflip"),
           ("RMEL", "RMEV", "RMER", "F2"), ("ASGL", "AIML", "AVJL", "F2")]
    mby = {(x["A"], x["B"], x["C"]): x for x in mot}
    print("\n=== PRIORITY MOTIFS (real fitted LDS) ===")
    print(f"{'A':>6}{'B':>6}{'C':>6} {'fam':>11} {'eAB':>5}{'eBC':>5} "
          f"{'R':>8}{'dC':>8} {'fLDSreal':>9} | {'fProxy':>8}{'fNull':>8}{'fTwin':>8}")
    pri_rows = []
    for A, B, C, fam in pri:
        x = mby.get((A, B, C))
        if x is None:
            print(f"{A:>6}{B:>6}{C:>6} {fam:>11}  (not in mapped feasible set)")
            continue
        print(f"{A:>6}{B:>6}{C:>6} {fam:>11} {str(x['edgeAB_lds'])[0]:>5}{str(x['edgeBC_lds'])[0]:>5} "
              f"{x['R_lds']:>8.4f}{x['dC_lds']:>8.4f} {x['f_lds_real']:>9.3f} | "
              f"{x['lds_frac']:>8.3f}{x['null_frac']:>8.3f}{x['twin_frac']:>8.3f}")
        pri_rows.append({"A": A, "B": B, "C": C, "fam": fam, **{k: x[k] for k in
                        ("edgeAB_lds", "edgeBC_lds", "R_lds", "dC_lds", "f_lds_real",
                         "lds_frac", "null_frac", "twin_frac", "n_anim_AC", "meas_AC")}})

    out = os.path.join(HERE, "lds_predictions.json")
    json.dump({"model": model_name, "n_mapped": len(mot),
               "priority": pri_rows,
               "motifs": [{k: (bool(v) if isinstance(v, (bool, np.bool_)) else v)
                           for k, v in x.items()} for x in mot]},
              open(out, "w"))
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
