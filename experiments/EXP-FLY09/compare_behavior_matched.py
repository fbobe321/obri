"""EXP-FLY09 -- BEHAVIOUR-MATCHED held-out fly calcium prediction (walk-minus-rest differential).

THE QUESTION (OBRI PRD v2.0 primary objective; director's #1 wanted result): does ANATOMY give a
meaningful, held-out increase in fly calcium prediction -- WITHOUT adding free parameters -- once
the behavioural condition is MATCHED? EXP-FLY08b/c found the prior absolute-activity attempt was
null, diagnosed as a CONDITION MISMATCH (a sugar/feeding sim vs a spontaneous-walking recording).
The fix here: stay on data we already have (DANDI 000727, whole-brain GCaMP6f + FicTrac walking),
and predict the WALK-minus-REST DIFFERENTIAL regional calcium pattern, driving the connectome with
a PRE-COMMITTED locomotor drive (descending + central-complex neurons; see drive_spec.json).

PIPELINE (all parameters fixed; nothing tuned to the recording):
  OBSERVED differential o[r]:
    * stream FicTrac MovementSpeed (000727); per calcium volume, mean speed in its window.
    * walk frames = top tercile of per-volume speed; rest frames = bottom tercile (pre-committed).
    * stream a bounded set of walk + rest calcium volumes (HTTP range; nothing downloaded);
      per-voxel dF/F (F0 = median over sampled frames); differential = mean_walk - mean_rest.
    * register voxels to the fly_atlas R2 anat_grid -> per-region observed differential.
  PREDICTED differential p[r]:
    * Shiu LIF driven on the pre-committed locomotor set ("walk") vs undriven ("rest" ~ 0);
      per-neuron spikes -> calcium_obs (FIXED GCaMP6f) peak dF/F0 -> summed per region.
  SCORE: spatial Spearman rho(p, o) across regions populated on both sides, vs
    * ANATOMY-SCRAMBLED null (permute neuron->region among driven neurons), and
    * DEGREE-PRESERVING null (permute region labels within weighted-degree strata).
  UNCERTAINTY: bootstrap CI across flies and across walk/rest epoch splits; orientation-flip
    sensitivity (canonical '000' pre-committed, range reported, never selected to maximise fit).

HONESTY: R2 regional registration, DIFFERENT individuals, unsegmented voxel data -- never R4 /
per-neuron / same-individual. Rest baseline on the predicted side is ~silent (documented
asymmetry). No calcium/registration parameter is fit. A null is preserved as the honest result.

Run: .venv/bin/python experiments/EXP-FLY09/compare_behavior_matched.py
  (requires results/fly/locomotor_<variant>_r<rate>_n<n>.parquet from run_locomotor_drive.py)
"""
from __future__ import annotations

import itertools
import json
import os
import sys
import time

import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
RES = os.path.join(ROOT, "results", "fly")
os.makedirs(RES, exist_ok=True)

from projectv.living import calcium_obs as co   # noqa: E402
from projectv.living import fly_atlas as fa      # noqa: E402
from projectv.living import fly_nwb as fn        # noqa: E402

T_RUN = 1.0
RNG = np.random.default_rng(9)
CALCIUM_SHAPE_XYZ = (256, 128, 49)
CALCIUM_GRID_UM = (2.55381945, 2.67033651, 5.0)
FUNC_RATE_HZ = 1.8797146533005422
FICTRAC_RATE_HZ = 50.0

# Pre-committed primary; sensitivity variants scored too but NOT relabelled as primary.
PRIMARY = ("DN_union_CX", 150)
VARIANTS = [("DN_union_CX", 150), ("DN_only", 150), ("CX_only", 150),
            ("DN_union_CX", 50), ("DN_union_CX", 300)]

# flies to stream (observed differential per fly -> bootstrap across individuals).
# asset ids from fn.list_assets(); smallest-first for bounded streaming.
# The 000727 functional dataset is gzip-CHUNKED as (152, 256, 128, 1): one z-plane x 152
# timepoints per chunk. Scattered single-volume reads are pathological (one chunk per z-plane,
# ~10 MB each). So we read CHUNK-ALIGNED: contiguous 152-frame time-blocks for strided z-planes
# (one chunk per (z, block)), then classify the loaded frames walk/rest by FicTrac. Bounded,
# streamed, nothing downloaded.
N_FLIES = 3
CHUNK_T = 152
N_BLOCKS = 6       # time-blocks (152 frames each) spread across the ~30 min recording
Z_PLANES = list(range(0, 49, 6))   # 9 z-planes (AP axis) -> covers the 3 AP grid bins
XY_STRIDE = 6


def spearman(a, b):
    a = pd.Series(a).rank().to_numpy(); b = pd.Series(b).rank().to_numpy()
    if np.std(a) == 0 or np.std(b) == 0:
        return float("nan")
    return float(np.corrcoef(a, b)[0, 1])


# =============================================================== PREDICTED (locomotor drive)
_UNIT_ACT_CACHE: dict = {}
def unit_activity(spikes_parquet):
    """Per-neuron forward-modelled peak dF/F0 (fixed GCaMP6f), averaged over trials. Cached."""
    if spikes_parquet not in _UNIT_ACT_CACHE:
        df = pd.read_parquet(spikes_parquet)
        p = co.GCaMP6fParams()
        per = {}
        for tr in sorted(df.trial.unique()):
            sub = df[df.trial == tr]
            for uid, g in sub.groupby("flywire_id"):
                _, f = co.spikes_to_calcium(list(g.t.values), T_RUN, p)
                per.setdefault(int(uid), []).append(float(f.max() / p.f_baseline - 1.0))
        _UNIT_ACT_CACHE[spikes_parquet] = {u: float(np.mean(v)) for u, v in per.items()}
    return _UNIT_ACT_CACHE[spikes_parquet]


def predicted_regional(region_of, n_regions, ua):
    out = np.zeros(n_regions)
    for i, r in region_of.items():
        out[int(r)] += ua.get(int(i), 0.0)
    return out


# ================================================================= OBSERVED (walk-rest diff)
def per_volume_speed(h):
    """Mean FicTrac movement speed within each calcium-volume window -> array length T_vol."""
    g = h["processing/behavior/FicTrac/SpatialSeriesMovementSpeed"]
    spd = np.asarray(g["data"][:, 0], dtype=np.float64)
    n_beh = spd.shape[0]
    T_vol = h["acquisition/TwoPhotonSeriesFunctionalGreen/data"].shape[0]
    # behaviour sample index for volume k covers [k/fr, (k+1)/fr) in seconds
    edges = (np.arange(T_vol + 1) / FUNC_RATE_HZ * FICTRAC_RATE_HZ).astype(np.int64)
    edges = np.clip(edges, 0, n_beh)
    out = np.full(T_vol, np.nan)
    for k in range(T_vol):
        a, b = edges[k], max(edges[k] + 1, edges[k + 1])
        b = min(b, n_beh)
        if a < b:
            out[k] = np.nanmean(spd[a:b])
    return out


def observed_differential_fly(aid, rng):
    """Stream one fly CHUNK-ALIGNED: read N_BLOCKS contiguous 152-frame time-blocks for the
    strided Z_PLANES, label each loaded frame walk/rest by FicTrac tercile, and return the
    per-voxel walk-minus-rest dF/F differential + per-frame matrix (for epoch-split bootstrap)."""
    h, fh = fn.open_nwb(fn.s3_url(aid))
    d = h["acquisition/TwoPhotonSeriesFunctionalGreen/data"]
    X, Y, Z = CALCIUM_SHAPE_XYZ
    T_vol = d.shape[0]
    speed = per_volume_speed(h)
    sfin = speed[np.isfinite(speed)]
    lo, hi = np.percentile(sfin, [100 / 3.0, 200 / 3.0])   # pre-committed terciles

    n_chunks = int(np.ceil(T_vol / CHUNK_T))
    block_starts = sorted(set(int(b) * CHUNK_T
                              for b in np.linspace(0, n_chunks - 1, N_BLOCKS).round().astype(int)))
    xs = np.arange(0, X, XY_STRIDE); ys = np.arange(0, Y, XY_STRIDE)
    nx, ny, nz = len(xs), len(ys), len(Z_PLANES)
    gx, gy, gz = np.meshgrid(xs, ys, np.array(Z_PLANES), indexing="ij")
    xi, yi, zi = gx.ravel(), gy.ravel(), gz.ravel()

    frame_rows = []   # (n_kept, nx, ny, nz)
    labels = []       # +1 walk, 0 rest
    for bs in block_starts:
        be = min(bs + CHUNK_T, T_vol)
        tlab = speed[bs:be]
        sel = np.where(np.isfinite(tlab) & ((tlab >= hi) | (tlab <= lo)))[0]
        if len(sel) == 0:
            continue
        cube = np.empty((len(sel), nx, ny, nz), dtype=np.float32)
        for zk, z in enumerate(Z_PLANES):
            blk = np.asarray(d[bs:be, ::XY_STRIDE, ::XY_STRIDE, z], dtype=np.float32)  # (nt,nx,ny)
            cube[:, :, :, zk] = blk[sel]
        frame_rows.append(cube)
        labels.append(np.where(tlab[sel] >= hi, 1, 0))
        print(f"    [stream] block {bs}: kept {len(sel)} frames  reqs={fh.nreq}", flush=True)

    F = np.concatenate(frame_rows, axis=0).reshape(-1, nx * ny * nz)   # (n_kept, n_vox)
    is_walk = np.concatenate(labels).astype(bool)
    f0 = F.mean(0)
    valid = f0 > 1.0
    F = F[:, valid]; xi, yi, zi = xi[valid], yi[valid], zi[valid]; f0 = f0[valid]
    dff = (F - f0) / f0
    diff = dff[is_walk].mean(0) - dff[~is_walk].mean(0)
    meta = {"asset": aid, "n_blocks": len(block_starts),
            "n_walk_frames": int(is_walk.sum()), "n_rest_frames": int((~is_walk).sum()),
            "speed_tercile_lo": float(lo), "speed_tercile_hi": float(hi),
            "n_voxels": int(valid.sum()), "http_requests": int(fh.nreq),
            "z_planes": Z_PLANES, "xy_stride": XY_STRIDE}
    return dict(diff=diff, xi=xi, yi=yi, zi=zi, dff=dff, is_walk=is_walk, meta=meta)


def observed_regional(frame, n_regions, obs, calcium_flip=(False, False, False), diff=None):
    """Bin a per-voxel differential into regions (mean). `diff` overrides obs['diff']."""
    d = obs["diff"] if diff is None else diff
    reg_full = fa.calcium_voxel_regions(frame, CALCIUM_SHAPE_XYZ, CALCIUM_GRID_UM, flip=calcium_flip)
    r = reg_full[obs["xi"], obs["yi"], obs["zi"]]
    sums = np.zeros(n_regions); cnt = np.zeros(n_regions)
    np.add.at(sums, r, d); np.add.at(cnt, r, 1.0)
    return np.where(cnt > 0, sums / np.maximum(cnt, 1), np.nan)


# ================================================================= degree (for degree null)
_DEG = None
def neuron_degree():
    """Weighted total degree (in+out synapse count) per FlyWire id, from the Shiu connectivity."""
    global _DEG
    if _DEG is None:
        con = pd.read_parquet(os.path.join(ROOT, "external", "shiu",
                                            "2023_03_23_connectivity_630_final.parquet"),
                              columns=["Presynaptic_ID", "Postsynaptic_ID", "Connectivity"])
        out_deg = con.groupby("Presynaptic_ID")["Connectivity"].sum()
        in_deg = con.groupby("Postsynaptic_ID")["Connectivity"].sum()
        _DEG = out_deg.add(in_deg, fill_value=0.0).to_dict()
    return _DEG


# ======================================================================= comparison core
def score_variant(spikes_parquet, shiu_ids, frame, obs_reg, n_reg, n_shuffle=1000,
                  degree_strata=6):
    """rho + anatomy-scrambled null + degree-preserving null for one drive, against one
    observed regional differential (obs_reg)."""
    reg_all, _ = fa.assign_regions(shiu_ids, "anat_grid", frame=frame)
    id2reg = {int(i): int(r) for i, r in zip(shiu_ids, reg_all) if r >= 0}
    ua = unit_activity(spikes_parquet)
    driven = [i for i in ua if i in id2reg and ua[i] != 0.0]
    region_of = {i: id2reg[i] for i in driven}
    pred = predicted_regional(region_of, n_reg, ua)
    mask = np.isfinite(obs_reg)
    ov = np.nan_to_num(obs_reg[mask])
    rho = spearman(pred[mask], ov)

    regs = np.array([id2reg[i] for i in driven])
    # anatomy-scrambled: permute region labels among driven neurons
    anull = []
    for _ in range(n_shuffle):
        perm = RNG.permutation(regs)
        pr = predicted_regional({i: int(perm[k]) for k, i in enumerate(driven)}, n_reg, ua)
        anull.append(spearman(pr[mask], ov))
    anull = np.array([x for x in anull if np.isfinite(x)])

    # degree-preserving: permute region labels WITHIN weighted-degree strata
    dnull = []
    if n_shuffle:
        deg = neuron_degree()
        dvals = np.array([deg.get(i, 0.0) for i in driven])
        qs = np.quantile(dvals, np.linspace(0, 1, degree_strata + 1)[1:-1]) if len(dvals) else []
        strata = np.digitize(dvals, qs)
        for _ in range(n_shuffle):
            perm = regs.copy()
            for s in np.unique(strata):
                sel = np.where(strata == s)[0]
                perm[sel] = regs[sel][RNG.permutation(len(sel))]
            pr = predicted_regional({i: int(perm[k]) for k, i in enumerate(driven)}, n_reg, ua)
            dnull.append(spearman(pr[mask], ov))
        dnull = np.array([x for x in dnull if np.isfinite(x)])
    return dict(pred=pred, rho=rho, anull=anull, dnull=np.array(dnull), mask=mask,
                n_driven_mapped=len(driven))


def main():
    t0 = time.time()
    if not fa.annotations_available():
        print(json.dumps({"status": "blocked", "reason": "FlyWire annotations absent"})); return

    comp = pd.read_csv(os.path.join(ROOT, "external", "shiu",
                                    "2023_03_23_completeness_630_final.csv"))
    shiu_ids = comp.iloc[:, 0].astype("int64").values

    # which drive parquets exist
    present = {}
    for v, r in VARIANTS:
        for n in (2, 3):
            pq = os.path.join(RES, f"locomotor_{v}_r{r}_n{n}.parquet")
            if os.path.exists(pq):
                present[(v, r)] = pq
    if not present:
        print(json.dumps({"status": "blocked",
                          "reason": "no locomotor drive parquet; run run_locomotor_drive.py first"}))
        return

    report = {
        "experiment": "EXP-FLY09",
        "goal": ("behaviour-matched held-out regional fly calcium prediction: walk-minus-rest "
                 "differential from a PRE-COMMITTED locomotor connectome drive (NO free params)"),
        "evidence": "held_out_biological_prediction (qualified: R2 regional, different individuals, voxel data)",
        "provenance_connectome": fa.provenance(),
        "dataset": "DANDI 000727 (whole-brain GCaMP6f + FicTrac walking; streamed, nothing downloaded)",
        "pre_committed_drive": "experiments/EXP-FLY09/drive_spec.json",
        "primary_drive": {"variant": PRIMARY[0], "r_poi_hz": PRIMARY[1]},
        "fixed_params": "GCaMP6f forward-model defaults; cell-type-fixed drive; NO fitting",
        "walk_rest_def": "per-volume FicTrac MovementSpeed: top tercile=walk, bottom tercile=rest",
        "condition_note": "BEHAVIOUR-MATCHED (walk vs rest) on the SAME 000727 walking dataset",
    }

    GRID = (3, 3, 3); n_reg = int(np.prod(GRID))
    frame = fa.anat_grid_frame(grid=GRID)

    assets = sorted([(p, s, i) for p, s, i in fn.list_assets() if p.endswith(".nwb")],
                    key=lambda a: a[1])
    fly_assets = [a[2] for a in assets[:N_FLIES]]
    fly_paths = [a[0] for a in assets[:N_FLIES]]

    # ---- stream observed differential per fly (once); cache voxel-level for re-binning
    obs_flies = []
    for p, aid in zip(fly_paths, fly_assets):
        print(f"[fly] streaming {p}", flush=True)
        obs_flies.append(observed_differential_fly(aid, RNG))
    report["observed_meta"] = [o["meta"] for o in obs_flies]
    report["fly_paths"] = fly_paths

    # observed regional differential per fly (canonical frame)
    obs_reg_flies = [observed_regional(frame, n_reg, o) for o in obs_flies]

    # ---- score every present variant against the PRIMARY fly (smallest) + across flies
    variant_scores = {}
    for (v, r), pq in present.items():
        s0 = score_variant(pq, shiu_ids, frame, obs_reg_flies[0], n_reg, n_shuffle=1000)
        # across-fly rho (same predicted map vs each fly's observed differential)
        per_fly_rho = []
        for of in obs_reg_flies:
            sf = score_variant(pq, shiu_ids, frame, of, n_reg, n_shuffle=0)
            per_fly_rho.append(sf["rho"])
        anull_hi = float(np.percentile(s0["anull"], 97.5))
        dnull_hi = float(np.percentile(s0["dnull"], 97.5)) if len(s0["dnull"]) else float("nan")
        variant_scores[f"{v}_r{r}"] = {
            "variant": v, "r_poi_hz": r, "n_driven_mapped": s0["n_driven_mapped"],
            "rho_fly0": round(s0["rho"], 4),
            "per_fly_rho": [round(float(x), 4) for x in per_fly_rho],
            "across_fly_mean_rho": round(float(np.nanmean(per_fly_rho)), 4),
            "anatomy_scrambled_null_mean": round(float(np.mean(s0["anull"])), 4),
            "anatomy_scrambled_null_ci95": [round(float(np.percentile(s0["anull"], 2.5)), 4),
                                            round(anull_hi, 4)],
            "empirical_p_vs_anatomy_null": round(float((s0["anull"] >= s0["rho"]).mean()), 4),
            "beats_anatomy_null": bool(s0["rho"] > anull_hi),
            "degree_null_mean": round(float(np.mean(s0["dnull"])), 4) if len(s0["dnull"]) else None,
            "degree_null_ci95": ([round(float(np.percentile(s0["dnull"], 2.5)), 4), round(dnull_hi, 4)]
                                 if len(s0["dnull"]) else None),
            "empirical_p_vs_degree_null": (round(float((s0["dnull"] >= s0["rho"]).mean()), 4)
                                           if len(s0["dnull"]) else None),
            "beats_degree_null": bool(s0["rho"] > dnull_hi) if len(s0["dnull"]) else None,
        }
    report["variant_scores"] = variant_scores

    # ---- PRIMARY detailed analysis (DN_union_CX @ 150) ---------------------------------
    pk = f"{PRIMARY[0]}_r{PRIMARY[1]}"
    ppq = present.get(PRIMARY)
    if ppq is not None:
        # bootstrap across flies AND across epoch splits for the primary predicted map
        reg_all, _ = fa.assign_regions(shiu_ids, "anat_grid", frame=frame)
        id2reg = {int(i): int(rr) for i, rr in zip(shiu_ids, reg_all) if rr >= 0}
        ua = unit_activity(ppq)
        driven = [i for i in ua if i in id2reg and ua[i] != 0.0]
        pred = predicted_regional({i: id2reg[i] for i in driven}, n_reg, ua)

        # epoch-split bootstrap: resample walk & rest frames (with replacement) per fly,
        # recompute observed differential + rho; pooled across flies -> CI
        boot = []
        for _ in range(400):
            of = obs_flies[RNG.integers(0, len(obs_flies))]
            wi = np.where(of["is_walk"])[0]; ri = np.where(~of["is_walk"])[0]
            bw = wi[RNG.integers(0, len(wi), len(wi))]
            br = ri[RNG.integers(0, len(ri), len(ri))]
            diff_b = of["dff"][bw].mean(0) - of["dff"][br].mean(0)
            oreg = observed_regional(frame, n_reg, of, diff=diff_b)
            m = np.isfinite(oreg)
            boot.append(spearman(pred[m], np.nan_to_num(oreg[m])))
        boot = np.array([b for b in boot if np.isfinite(b)])

        # orientation-flip sensitivity (fly0; re-bin cached voxels; never select best)
        flips = {}
        for fl in itertools.product([False, True], repeat=3):
            oreg = observed_regional(frame, n_reg, obs_flies[0], calcium_flip=fl)
            sf = score_variant(ppq, shiu_ids, frame, oreg, n_reg, n_shuffle=0)
            flips["".join("1" if x else "0" for x in fl)] = round(float(sf["rho"]), 4)

        idx = np.where(np.isfinite(obs_reg_flies[0]))[0]
        report["primary_detail"] = {
            "drive": pk,
            "boot_ci95_flies_x_epochsplits": [round(float(np.percentile(boot, 2.5)), 4),
                                              round(float(np.percentile(boot, 97.5)), 4)],
            "boot_mean": round(float(np.mean(boot)), 4),
            "flip_sensitivity_rho": flips,
            "flip_note": ("range over 8 orientations; canonical '000' pre-committed; selecting the "
                          "best flip would be a free parameter, so it is NOT done."),
            "predicted_per_region_fly0": {int(i): round(float(pred[i]), 3) for i in idx},
            "observed_diff_per_region_fly0": {int(i): round(float(obs_reg_flies[0][i]), 5) for i in idx},
        }

    report["interpretation"] = _interpret(report)
    report["elapsed_s"] = round(time.time() - t0, 1)
    out = os.path.join(RES, "exp_fly09_behavior_matched.json")
    with open(out, "w") as fp:
        json.dump(report, fp, indent=2)
    # also drop a copy into the experiment dir (committed)
    with open(os.path.join(os.path.dirname(__file__), "results.json"), "w") as fp:
        json.dump(report, fp, indent=2)
    print(json.dumps(report, indent=2))
    print(f"\n[written] {out}")


def _interpret(r):
    vs = r.get("variant_scores", {})
    prim = vs.get(f"{PRIMARY[0]}_r{PRIMARY[1]}", {})
    msg = []
    if prim:
        beats_a = prim.get("beats_anatomy_null")
        beats_d = prim.get("beats_degree_null")
        msg.append(
            f"PRIMARY behaviour-matched drive ({PRIMARY[0]} @ {PRIMARY[1]}Hz): predicted-vs-observed "
            f"walk-rest differential rho(fly0)={prim.get('rho_fly0'):+.3f}, across-fly mean "
            f"rho={prim.get('across_fly_mean_rho'):+.3f}; anatomy-scrambled null "
            f"mean={prim.get('anatomy_scrambled_null_mean'):+.3f} "
            f"(p={prim.get('empirical_p_vs_anatomy_null')}), degree-preserving null "
            f"mean={prim.get('degree_null_mean')} (p={prim.get('empirical_p_vs_degree_null')}).")
        if beats_a and beats_d:
            msg.append("Anatomy gives a real, held-out gain over BOTH nulls with NO added free "
                       "parameters -- the first behaviour-matched regional prediction for this fly data.")
        elif beats_a or beats_d:
            msg.append("Anatomy beats one null but not both -- a weak/partial signal; reported honestly.")
        else:
            msg.append("Anatomy does NOT beat the nulls -- an honest NEGATIVE even with behaviour "
                       "matched; likely limited by voxel resolution, inter-individual variance, or "
                       "drive mis-specification. The differential design and no-free-param rule are "
                       "preserved; the drive was NOT tuned to manufacture a positive.")
    msg.append("Caveats: R2 regional registration; DIFFERENT individuals (connectome fly vs each "
               "recording fly); unsegmented voxel calcium; predicted 'rest' is the ~silent undriven "
               "network (documented asymmetry). Evidence = held_out_biological_prediction (qualified).")
    return " ".join(msg)


if __name__ == "__main__":
    main()
