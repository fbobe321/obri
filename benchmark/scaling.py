"""Passive SNN scaling observation (OBRI Harness Amendment, 2026-11-20).

SECONDARY OBSERVATION ONLY. Biological reconstruction is OBRI's primary mission;
this module just *records* scaling covariates on every benchmark run and renders a
lightweight, disciplined dashboard. It launches NO training and infers NO scaling law
from thin or saturated data.

Two pieces:
  1. a per-run scaling RECORD (append-only JSONL, committed as metrics, never data), and
  2. a dashboard BUILDER that groups records so size effects are not confounded with
     data / compute / architecture / optimization changes, and that refuses to call a
     trend unless there are enough matched, non-saturated comparable points.

Guarded by design (owner directive + prior energy discipline):
  - no trend / no fitted exponent unless >= MIN_POINTS_FOR_TREND matched sizes AND the
    group is not near a performance ceiling; otherwise "WATCH ONLY".
  - energy is recorded only when measured; on this CPU box there is none -> null, and any
    neuromorphic figure is a clearly-labeled estimate, never a measurement.
  - "increasing advantage" requires mechanism-ON vs capacity-matched-OFF pairs at >= 2
    sizes with separating CIs; until the B1-B5 campaign logs such pairs it reports none.
  - do NOT launch dedicated large-scale training without separate owner authorization.
"""
import os
import json
import subprocess
import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCALING_LOG = os.path.join(HERE, "scaling_log.jsonl")          # committed (metrics, not data)
DASHBOARD = os.path.join(ROOT, "docs", "research", "SHDBENCH01_SCALING_DASHBOARD.md")

# ---- discipline constants (conservative) ----
MIN_POINTS_FOR_TREND = 4     # distinct matched sizes required before any trend is named
SATURATION_ACC = 0.95        # at/above this the benchmark is near ceiling -> scaling uninformative
RECORD_SCHEMA_VERSION = 1


def git_short_hash():
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                              capture_output=True, text=True, timeout=10).stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def scaling_record(run, *, dataset, mechanisms, n_in, n_out, model_version=None,
                   peak_mem_mb=None, measured_energy_j=None, estimated_neuromorphic_energy_j=None):
    """Build one passive scaling record from a per-run result dict `run`.

    `run` is the train_one(...) result after TEST eval: it carries arch, seed, n_hidden,
    n_params, best_val_acc, best_epoch, epochs_run, train_minutes, history, and the
    test_* fields added by run_baseline. We only READ it; we never claim biology here.
    """
    arch = run["arch"]
    nh = run["n_hidden"]
    # synapse count = trainable weight-matrix entries (no biases in this model):
    #   input n_in*nh ; recurrent nh*nh (recurrent arch only) ; readout nh*n_out
    n_syn = n_in * nh + (nh * nh if arch == "recurrent" else 0) + nh * n_out
    hist = run.get("history") or []
    final_train_loss = hist[-1]["train_loss"] if hist else None
    best_epoch = run.get("best_epoch")
    train_loss_at_best = next((h["train_loss"] for h in hist if h.get("epoch") == best_epoch), None)
    train_examples = run.get("train_examples")   # set by caller if known
    # learning-efficiency PROXY (lower = faster): epochs / examples to reach best val.
    epochs_to_best = (best_epoch + 1) if isinstance(best_epoch, int) and best_epoch >= 0 else None
    examples_to_best = (epochs_to_best * train_examples
                        if epochs_to_best and train_examples else None)
    return {
        "schema_version": RECORD_SCHEMA_VERSION,
        "logged_at_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "model_version": model_version or git_short_hash(),
        "dataset": dataset,
        "arch": arch,
        "mechanisms": sorted(mechanisms or []),         # enabled biological mechanisms ([] = B0)
        "seed": run.get("seed"),
        # --- size ---
        "neuron_count_hidden": nh,
        "n_input_channels": n_in,
        "n_output": n_out,
        "synapse_count": int(n_syn),
        "trainable_params": run.get("n_params"),
        # --- training budget / compute ---
        "train_examples": train_examples,
        "epochs_run": run.get("epochs_run"),
        "epochs_cap": run.get("epochs_cap"),
        "train_minutes": run.get("train_minutes"),
        "test_synops_per_sample": run.get("test_synops_hidden_per_sample"),
        "stopped_reason": run.get("stopped_reason"),
        # --- loss ---
        "final_train_loss": final_train_loss,
        "train_loss_at_best_val": train_loss_at_best,
        "val_loss": None,   # not collected by train_one (val_acc only); honest null
        # --- performance / efficiency / retention ---
        "best_val_acc": run.get("best_val_acc"),
        "test_acc": run.get("test_acc"),
        "test_wilson_ci95": run.get("test_wilson_ci95"),
        "epochs_to_best_val": epochs_to_best,              # learning-efficiency proxy
        "examples_to_best_val": examples_to_best,
        "retention_forgetting": None,   # requires the CL protocol (Phase B/C); null until then
        # --- runtime / memory / activity / energy (4-channel discipline) ---
        "test_spike_rate": run.get("test_spike_rate"),
        "peak_mem_mb": peak_mem_mb,                         # null unless measured
        "measured_energy_j": measured_energy_j,             # null on CPU (no meter)
        "estimated_neuromorphic_energy_j": estimated_neuromorphic_energy_j,  # labeled ESTIMATE if set
        "energy_note": "measured_energy_j is null on CPU (no calibrated meter); any "
                       "neuromorphic figure is a labeled ESTIMATE, never a measurement.",
    }


def _dedup_key(rec):
    return (rec.get("model_version"), rec.get("dataset"), rec.get("arch"),
            tuple(rec.get("mechanisms") or []), rec.get("neuron_count_hidden"),
            rec.get("seed"), rec.get("epochs_cap"), rec.get("train_examples"))


def append_records(records, path=SCALING_LOG, dedup=True):
    """Append records to the JSONL log, skipping exact (version,arch,mech,size,seed,...) dups."""
    existing = load_log(path)
    seen = {_dedup_key(r) for r in existing} if dedup else set()
    added = 0
    with open(path, "a") as f:
        for r in records:
            if dedup and _dedup_key(r) in seen:
                continue
            f.write(json.dumps(r) + "\n")
            seen.add(_dedup_key(r))
            added += 1
    return added


def load_log(path=SCALING_LOG):
    if not os.path.exists(path):
        return []
    out = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


# ------------------------------------------------------------------ dashboard
def _group_key(r):
    """Confound control: a comparison is size-controlled only WITHIN a fixed
    (dataset, arch, mechanisms, training-budget) cell; size is the only thing allowed
    to vary. training-budget bucket = (epochs_cap, train_examples)."""
    return (r.get("dataset"), r.get("arch"), tuple(r.get("mechanisms") or []),
            r.get("epochs_cap"), r.get("train_examples"))


def _fmt_mech(mech):
    return "+".join(mech) if mech else "B0(none)"


def build_dashboard(records, min_points=MIN_POINTS_FOR_TREND):
    """Render a conservative markdown dashboard. Defaults to WATCH ONLY; only names a
    trend inside a matched, non-saturated group with >= min_points distinct sizes."""
    lines = []
    lines.append("# SHDBENCH01 — Passive SNN Scaling Dashboard")
    lines.append("")
    lines.append("> **Secondary observation only** (OBRI Harness Amendment, 2026-11-20). Biological "
                 "reconstruction remains the primary mission. This dashboard is auto-generated from "
                 "`benchmark/scaling_log.jsonl`; it records trends/uncertainties/ceilings and launches "
                 "NO training. No scaling law is inferred from thin or saturated data.")
    lines.append("")
    lines.append(f"- records: **{len(records)}** · trend threshold: "
                 f"**>= {min_points} matched sizes** · saturation guard: acc >= {SATURATION_ACC}")
    lines.append("- **Escalation trigger** (to justify a dedicated scaling study, as a NEW owner "
                 "decision): a mechanism must first show a CI-separated practical benefit AND that "
                 "benefit must strengthen with size. Do NOT launch large-scale training without "
                 "separate authorization.")
    lines.append("- **Compute-scaling caveat (preserve):** equal-training-budget comparisons are "
                 "valid for *controlled* size experiments but are NOT sufficient to establish "
                 "*compute* scaling — that needs multiple compute budgets at each model size. "
                 "Future consideration; this dashboard does not attempt compute-scaling claims.")
    lines.append("")

    if not records:
        lines.append("_No scaling records yet._")
        return "\n".join(lines) + "\n"

    # group for size-controlled comparison
    groups = {}
    for r in records:
        groups.setdefault(_group_key(r), []).append(r)

    lines.append("## Size-controlled groups (size is the ONLY varying covariate within a group)")
    lines.append("")
    for key, recs in sorted(groups.items(), key=lambda kv: str(kv[0])):
        dataset, arch, mech, epochs_cap, train_ex = key
        lines.append(f"### {dataset} · {arch} · mech={_fmt_mech(list(mech))} · "
                     f"budget(epochs_cap={epochs_cap}, train_ex={train_ex})")
        # aggregate per size (mean test_acc across seeds + min/max)
        by_size = {}
        for r in recs:
            by_size.setdefault(r.get("neuron_count_hidden"), []).append(r)
        sizes = sorted(s for s in by_size if s is not None)
        lines.append("")
        lines.append("| hidden | params | synapses | seeds | test_acc mean | per-seed min/max | "
                     "val_acc | epochs→best | spike_rate |")
        lines.append("|---|---|---|---|---|---|---|---|---|")
        accs_by_size = {}
        max_acc = 0.0
        for s in sizes:
            rs = by_size[s]
            accs = [x["test_acc"] for x in rs if x.get("test_acc") is not None]
            if accs:
                accs_by_size[s] = sum(accs) / len(accs)
                max_acc = max(max_acc, max(accs))
            val = [x["best_val_acc"] for x in rs if x.get("best_val_acc") is not None]
            e2b = [x["epochs_to_best_val"] for x in rs if x.get("epochs_to_best_val") is not None]
            sr = [x["test_spike_rate"] for x in rs if x.get("test_spike_rate") is not None]
            r0 = rs[0]
            amean = f"{accs_by_size.get(s, float('nan')):.4f}" if accs else "—"
            ammm = f"{min(accs):.4f}/{max(accs):.4f}" if accs else "—"
            vmean = f"{sum(val)/len(val):.4f}" if val else "—"
            lines.append(f"| {s} | {r0.get('trainable_params')} | {r0.get('synapse_count')} | "
                         f"{len(rs)} | {amean} | {ammm} | {vmean} | "
                         f"{(sum(e2b)/len(e2b)):.1f} | {(sum(sr)/len(sr)):.3f} |"
                         if (e2b and sr) else
                         f"| {s} | {r0.get('trainable_params')} | {r0.get('synapse_count')} | "
                         f"{len(rs)} | {amean} | {ammm} | {vmean} | — | — |")
        # verdict for this group
        n_sizes = len([s for s in sizes if s in accs_by_size])
        lines.append("")
        if max_acc >= SATURATION_ACC:
            lines.append(f"> **Near ceiling** (max test_acc {max_acc:.3f} >= {SATURATION_ACC}) — "
                         "scaling is uninformative here; no trend inferred.")
        elif n_sizes < min_points:
            lines.append(f"> **WATCH ONLY** — {n_sizes} distinct matched size(s) < {min_points} "
                         "required. Direction (if any) shown above is NOT a trend; accumulating "
                         "more comparable sizes before any scaling statement.")
        else:
            # enough points, not saturated -> report a DIRECTION + provisional log-log slope
            xs = [s for s in sizes if s in accs_by_size]
            ys = [accs_by_size[s] for s in xs]
            direction = "increasing" if ys[-1] > ys[0] else ("flat/decreasing")
            slope = _loglog_slope(xs, ys)
            lines.append(f"> **Observational trend** (n={n_sizes} sizes, not saturated): test_acc is "
                         f"**{direction}** with size; provisional log-log slope ≈ **{slope:.3f}** "
                         "(OBSERVATIONAL, not a validated scaling law; noisy at this n). Needs more "
                         "sizes + seeds before any law-like claim.")
        lines.append("")

    # increasing-advantage section (mechanism vs capacity-matched control)
    lines.append("## Increasing-advantage watch (mechanism vs capacity-matched control)")
    lines.append("")
    pairs = _mechanism_vs_control_pairs(records)
    if not pairs:
        lines.append("_No mechanism-vs-control pairs logged yet (B0 baseline only). This section "
                     "activates when the gated B1–B5 campaign logs paired runs at >= 2 sizes._")
    else:
        for (dataset, arch, mech), rows in sorted(pairs.items(), key=lambda kv: str(kv[0])):
            lines.append(f"### {dataset} · {arch} · {_fmt_mech(list(mech))} vs capacity-matched B0")
            lines.append("| hidden | mech test_acc | control test_acc | gap (mech−control) | CIs separate? |")
            lines.append("|---|---|---|---|---|")
            gaps = []
            for s, gap, sep in rows:
                gaps.append((s, gap))
                lines.append(f"| {s} | — | — | {gap:+.4f} | {'yes' if sep else 'no'} |")
            grows = len(gaps) >= 2 and all(gaps[i][1] >= gaps[i - 1][1] for i in range(1, len(gaps)))
            lines.append("")
            lines.append(f"> {'**FLAG: advantage grows with size**' if grows else 'advantage does not grow monotonically'} "
                         "— a dedicated scaling study is justified only if the advantage is CI-separated "
                         "AND strengthens with size (then: new owner decision).")
            lines.append("")
    return "\n".join(lines) + "\n"


def _loglog_slope(xs, ys):
    """Crude OLS slope of log(acc) vs log(size). Observational only."""
    import math
    lx = [math.log(x) for x in xs]
    ly = [math.log(max(y, 1e-6)) for y in ys]
    n = len(lx)
    mx = sum(lx) / n
    my = sum(ly) / n
    num = sum((lx[i] - mx) * (ly[i] - my) for i in range(n))
    den = sum((lx[i] - mx) ** 2 for i in range(n))
    return num / den if den else float("nan")


def _mechanism_vs_control_pairs(records):
    """Find, per (dataset, arch, mechanism-set), the per-SIZE (mech - capacity-matched B0)
    test-acc gap, AGGREGATED ACROSS SEEDS (one row per distinct hidden size — NOT one row
    per seed, so the size-trend check is never spoofed by multiple seeds at a single size).
    A 'capacity-matched' control is a B0 (mechanisms==[]) run at the SAME trainable_params.
    Returns {} until such pairs exist (Phase A has B0 only)."""
    # control pool keyed ALSO by training-budget bucket (epochs_cap, train_examples) so a
    # control is matched to a mechanism run at the SAME budget -- never pooled across budgets
    # (adversarial-review MINOR: previously mixed epochs_cap 15/60).
    b0 = {}   # (dataset, arch, params, epochs_cap, train_examples) -> list of B0 records
    for r in records:
        if not r.get("mechanisms") and r.get("test_acc") is not None:
            b0.setdefault((r["dataset"], r["arch"], r.get("trainable_params"),
                           r.get("epochs_cap"), r.get("train_examples")), []).append(r)
    # collect mech accuracies per (dataset, arch, mech, size, params, budget)
    mech_by = {}
    for r in records:
        mech = tuple(r.get("mechanisms") or [])
        if not mech or r.get("test_acc") is None:
            continue
        key = (r["dataset"], r["arch"], mech, r.get("neuron_count_hidden"),
               r.get("trainable_params"), r.get("epochs_cap"), r.get("train_examples"))
        mech_by.setdefault(key, []).append(r)
    out = {}
    for (dataset, arch, mech, size, params, epochs_cap, train_ex), mrecs in mech_by.items():
        ctrl = b0.get((dataset, arch, params, epochs_cap, train_ex))
        if not ctrl:
            continue
        m_accs = [x["test_acc"] for x in mrecs]
        c_accs = [c["test_acc"] for c in ctrl]
        gap = (sum(m_accs) / len(m_accs)) - (sum(c_accs) / len(c_accs))
        # nonparametric across-seed separation: do the arms' per-seed ranges stay disjoint?
        sep = (max(m_accs) < min(c_accs)) or (min(m_accs) > max(c_accs))
        out.setdefault((dataset, arch, mech), []).append((size, gap, sep))
    for k in out:
        out[k].sort()           # one entry per distinct size
    return out


def build_and_write_dashboard(log_path=SCALING_LOG, dashboard_path=DASHBOARD):
    """Load the log, render the dashboard, write it. Returns the record count."""
    records = load_log(log_path)
    md = build_dashboard(records)
    os.makedirs(os.path.dirname(dashboard_path), exist_ok=True)
    with open(dashboard_path, "w") as f:
        f.write(md)
    return len(records)


def backfill_from_baseline(result_json, dataset="SHD", n_in=700, n_out=20):
    """Create scaling records from an existing baseline result JSON (Phase A B0 runs)."""
    r = json.load(open(result_json))
    mv = None  # use current git hash
    cfg = r.get("config", {})
    train_ex = None
    ds = r.get("data_summary") or {}
    # train_examples = 90% of train after val split (val_frac 0.1); n_samples is nested
    n_train = (ds.get("train") or {}).get("n_samples") or ds.get("n_samples")
    if n_train:
        train_ex = int(round(n_train * 0.9))
    recs = []
    for arch, runs in (r.get("per_arch_runs") or {}).items():
        for run in runs:
            run = dict(run)
            run["epochs_cap"] = cfg.get("epochs")
            run["train_examples"] = train_ex
            recs.append(scaling_record(run, dataset=dataset, mechanisms=[], n_in=n_in,
                                       n_out=n_out, model_version=mv))
    return recs


def main():
    import argparse
    ap = argparse.ArgumentParser(description="Passive SNN scaling dashboard (no training).")
    ap.add_argument("--backfill_baseline", type=str, default=None,
                    help="path to result_shdbench01_baseline.json to seed records from")
    ap.add_argument("--log", type=str, default=SCALING_LOG)
    ap.add_argument("--dashboard", type=str, default=DASHBOARD)
    args = ap.parse_args()
    if args.backfill_baseline:
        recs = backfill_from_baseline(args.backfill_baseline)
        added = append_records(recs, path=args.log)
        print(f"[scaling] backfilled {added} record(s) from {args.backfill_baseline}")
    records = load_log(args.log)
    md = build_dashboard(records)
    os.makedirs(os.path.dirname(args.dashboard), exist_ok=True)
    with open(args.dashboard, "w") as f:
        f.write(md)
    print(f"[scaling] wrote dashboard {args.dashboard} ({len(records)} records)")


if __name__ == "__main__":
    main()
