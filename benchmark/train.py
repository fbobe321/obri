"""Bounded BPTT training for the SHD SNN baseline (CPU-only, pure torch).

Guardrails (PRD): cap epochs, early-stop on the validation split, cap wall-clock,
and checkpoint model+optimizer+RNG so a killed run resumes. The official TEST set
is touched ONLY for the final reported number, never for tuning/early-stopping.
"""
import os
import time
import json

import numpy as np
import torch
import torch.nn as nn

from .snn_model import build_model, count_params, SurrGradSpike
from .metrics import accuracy, wilson_ci
from .augment import augment_batch


def set_determinism(seed):
    torch.manual_seed(seed)
    np.random.seed(seed)
    torch.use_deterministic_algorithms(False)  # CPU matmul is deterministic enough here


def iterate_minibatches(X, y, batch, seed, shuffle=True):
    n = len(y)
    idx = np.arange(n)
    if shuffle:
        np.random.default_rng(seed).shuffle(idx)
    for s in range(0, n, batch):
        j = idx[s:s + batch]
        yield j


def _to_tensor(Xu8):
    """uint8 (N,T,C) -> float32 tensor (binary spikes)."""
    return torch.from_numpy(np.ascontiguousarray(Xu8)).float()


@torch.no_grad()
def evaluate(model, X, y, batch=256, device="cpu"):
    model.eval()
    n = len(y)
    correct = 0
    rates = []
    for s in range(0, n, batch):
        xb = _to_tensor(X[s:s + batch]).to(device)      # device="cpu" (default) -> no-op move
        logits = model(xb)
        correct += int((logits.argmax(1).cpu().numpy() == y[s:s + batch]).sum())
        rates.append(getattr(model, "last_spike_rate", float("nan")))
    return correct / n, float(np.nanmean(rates))


def save_checkpoint(path, model, opt, epoch, best, rng_state, history):
    torch.save({
        "model": model.state_dict(),
        "opt": opt.state_dict(),
        "epoch": epoch,
        "best": best,
        "torch_rng": torch.get_rng_state(),
        "numpy_rng": rng_state,
        "history": history,
    }, path)


def load_checkpoint(path, model, opt):
    ck = torch.load(path, weights_only=False)
    model.load_state_dict(ck["model"])
    opt.load_state_dict(ck["opt"])
    torch.set_rng_state(ck["torch_rng"])
    return ck


def train_one(Xtr, ytr, Xval, yval, arch="recurrent", n_hidden=128, seed=0,
              epochs=60, batch=256, lr=2e-3, patience=8, max_minutes=40.0,
              ckpt_dir=None, readout_reduce="max", n_threads=4, log=print,
              augment=None, surr_scale=None, ckpt_tag=None,
              mechanism=None, mechanism_rec=None, plasticity=None, homeostasis=None,
              n_out=20, device="cpu"):
    """Train one model with early stopping + wall-clock cap + checkpoint/resume.

    `augment` (AugmentConfig | None) is applied to TRAIN minibatches ONLY — never to
    the validation/test path (evaluate() takes no augment arg). It is a strict no-op
    when None/disabled. `surr_scale`, if given, sets the surrogate-gradient steepness
    (SurrGradSpike.scale, a module global) for this run. `ckpt_tag` disambiguates the
    checkpoint filename so distinct configs sharing (arch,hidden,seed) never collide.

    If `Xval is None` (or empty), there is NO validation monitor: the model trains the
    full `epochs` budget (no early stopping), the FINAL-epoch weights are kept, and
    `best_val_acc` is None. This is the standard "refit on all training data for a
    frozen epoch budget" recipe used for the final model after selection on a held-out
    val. The official TEST set is never passed here as a monitor.

    Returns a result dict (best val acc, history, timing, params, spike rate).
    """
    has_val = Xval is not None and yval is not None and len(yval) > 0
    torch.set_num_threads(int(n_threads))
    set_determinism(seed)
    if surr_scale is not None:
        SurrGradSpike.scale = float(surr_scale)
    # `mechanism`/`mechanism_rec` default to None -> build_model installs IdentityMechanism
    # (B0, bit-exact no-op). Pass a ProbabilisticRelease (etc.) to enable a presyn seam.
    model = build_model(arch=arch, n_hidden=n_hidden, n_out=n_out, seed=seed,
                        readout_reduce=readout_reduce, mechanism=mechanism,
                        mechanism_rec=mechanism_rec, plasticity=plasticity,
                        homeostasis=homeostasis)
    # device="cpu" (default) -> .to("cpu") is a no-op on the freshly-built CPU model, so CPU
    # runs are bit-identical. "cuda" moves the trainable weights onto the GPU; all internal
    # state tensors follow x.device in the forward pass (see snn_model/mechanisms).
    model = model.to(device)
    opt = torch.optim.Adam(model.parameters(), lr=lr, betas=(0.9, 0.999))
    loss_fn = nn.CrossEntropyLoss()

    history = []
    best = {"val_acc": -1.0, "epoch": -1, "state": None}
    start_epoch = 0
    tag = f"_{ckpt_tag}" if ckpt_tag else ""
    ckpt_path = os.path.join(ckpt_dir, f"ckpt_{arch}_h{n_hidden}_s{seed}{tag}.pt") if ckpt_dir else None
    if ckpt_path and os.path.exists(ckpt_path):
        ck = load_checkpoint(ckpt_path, model, opt)
        start_epoch = ck["epoch"] + 1
        best = ck["best"]
        history = ck["history"]
        log(f"[resume] {arch} seed{seed} from epoch {start_epoch}, best val {best['val_acc']:.4f}")

    t0 = time.time()
    stopped = "completed_epochs"
    for epoch in range(start_epoch, epochs):
        model.train()
        ep_loss = 0.0
        nb = 0
        for j in iterate_minibatches(Xtr, ytr, batch, seed=seed * 1000 + epoch):
            xb = _to_tensor(Xtr[j])
            if augment is not None:
                # per-batch deterministic generator; TRAIN batches only. Augmentation runs on
                # CPU (CPU generator -> device-independent stream), then the batch moves to device.
                g = torch.Generator().manual_seed(seed * 100003 + epoch * 101 + nb)
                xb = augment_batch(xb, augment, g)
            xb = xb.to(device)                             # device="cpu" default -> no-op move
            yb = torch.from_numpy(ytr[j]).long().to(device)
            opt.zero_grad()
            logits = model(xb)
            loss = loss_fn(logits, yb)
            loss.backward()
            opt.step()
            ep_loss += float(loss.detach())
            nb += 1
        if has_val:
            val_acc, val_rate = evaluate(model, Xval, yval, batch=batch, device=device)
        else:
            val_acc, val_rate = None, float("nan")
        elapsed = (time.time() - t0) / 60.0
        history.append({"epoch": epoch, "train_loss": ep_loss / max(nb, 1),
                        "val_acc": val_acc, "val_spike_rate": val_rate,
                        "elapsed_min": round(elapsed, 2)})
        _va = f"{val_acc:.4f}" if val_acc is not None else "n/a(no-val-refit)"
        log(f"[{arch} s{seed}] epoch {epoch:02d} loss {ep_loss/max(nb,1):.3f} "
            f"val_acc {_va} rate {val_rate:.3f} ({elapsed:.1f} min)")
        if has_val and val_acc > best["val_acc"]:
            best = {"val_acc": val_acc, "epoch": epoch,
                    "state": {k: v.clone() for k, v in model.state_dict().items()}}
        if ckpt_path:
            save_checkpoint(ckpt_path, model, opt, epoch, best, np.random.get_state(), history)
        # early stopping on validation (only when a val monitor exists)
        if has_val and epoch - best["epoch"] >= patience:
            stopped = f"early_stop_patience_{patience}"
            break
        # wall-clock cap
        if elapsed >= max_minutes:
            stopped = f"walltime_cap_{max_minutes}min"
            break

    # restore best-val weights (when selected on a val monitor); else keep FINAL-epoch
    if best["state"] is not None:
        model.load_state_dict(best["state"])
    best_val_acc = best["val_acc"] if best["state"] is not None else None
    train_minutes = (time.time() - t0) / 60.0
    return {
        "arch": arch,
        "seed": seed,
        "n_hidden": n_hidden,
        "n_params": count_params(model),
        "best_val_acc": best_val_acc,
        "best_epoch": best["epoch"],
        "epochs_run": len(history),
        "stopped_reason": stopped,
        "train_minutes": round(train_minutes, 2),
        "history": history,
        "_model": model,  # caller may evaluate on TEST (final only); not serialized
    }
