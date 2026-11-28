"""SHD dataset acquisition, verification, deterministic binning, caching, splits.

DATA DISCIPLINE (OBRI, non-negotiable):
  - SHD downloads live in .research_data/shd/ (gitignored). NEVER committed.
  - Integrity verified against md5sums.txt.
  - The official TEST set is used ONLY for final reported numbers, never for tuning.
    A VALIDATION split is carved from TRAIN (stratified, fixed seed).

SHD HDF5 layout (per split file shd_{train,test}.h5):
  spikes/times : (N,) object array; entry i = float spike times (seconds) of sample i
  spikes/units : (N,) object array; entry i = int channel indices (0..699) of sample i
  labels       : (N,) uint16 in 0..19 (spoken digits 0-9, English + German)

License / citation: Cramer, Stoeckel, Baumbach, Billaudelle, Schmitt, Schemmel,
Zenke (2020) "The Heidelberg Spiking Data Sets", IEEE TNNLS,
10.1109/TNNLS.2020.3044364. CC BY 4.0.
"""
import os
import gzip
import json
import hashlib
import shutil
import time
import urllib.request

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA_DIR = os.path.join(ROOT, ".research_data", "shd")
CACHE_DIR = os.path.join(DATA_DIR, "cache")

BASE_URL = "https://zenkelab.org/datasets/shd/"
FILES = {"train": "shd_train.h5.gz", "test": "shd_test.h5.gz"}
MD5SUMS = "md5sums.txt"

N_INPUT_CHANNELS = 700          # SHD cochlea model channels
N_CLASSES = 20                  # digits 0-9 in English + German

# Default binning: T=100 steps of 10 ms over a 1.0 s window (10 ms bins).
DEFAULT_T = 100
DEFAULT_MAX_TIME = 1.0          # seconds; spikes at/after this are clipped into last bin window


# ------------------------------------------------------------------ integrity
def _md5(path, chunk=1 << 20):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def _read_md5sums(path):
    out = {}
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            digest, name = line.split()[:2]
            out[name] = digest
    return out


def download_and_verify(force=False, log=print):
    """Download train+test .h5.gz + md5sums, verify md5, gunzip to .h5. Idempotent.

    Returns a provenance dict (urls, md5, sizes, counts stub). NEVER commits data.
    """
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(CACHE_DIR, exist_ok=True)
    prov = {"base_url": BASE_URL, "files": {}, "downloaded_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}

    md5_path = os.path.join(DATA_DIR, MD5SUMS)
    if force or not os.path.exists(md5_path):
        urllib.request.urlretrieve(BASE_URL + MD5SUMS, md5_path)
    sums = _read_md5sums(md5_path)

    for split, gz in FILES.items():
        gz_path = os.path.join(DATA_DIR, gz)
        h5_path = gz_path[:-3]  # strip .gz
        url = BASE_URL + gz
        if force or not os.path.exists(gz_path):
            log(f"[shd] downloading {url}")
            urllib.request.urlretrieve(url, gz_path)
        got = _md5(gz_path)
        want = sums.get(gz)
        if want is None:
            raise RuntimeError(f"{gz} missing from {MD5SUMS}")
        if got != want:
            raise RuntimeError(f"md5 mismatch for {gz}: got {got} want {want}")
        if force or not os.path.exists(h5_path):
            log(f"[shd] gunzip {gz} -> {os.path.basename(h5_path)}")
            with gzip.open(gz_path, "rb") as fi, open(h5_path, "wb") as fo:
                shutil.copyfileobj(fi, fo)
        prov["files"][split] = {
            "url": url,
            "gz_name": gz,
            "gz_md5": got,
            "gz_md5_verified": True,
            "gz_bytes": os.path.getsize(gz_path),
            "h5_name": os.path.basename(h5_path),
            "h5_bytes": os.path.getsize(h5_path),
        }
    return prov


def _h5_path(split):
    return os.path.join(DATA_DIR, FILES[split][:-3])


# ------------------------------------------------------------------ binning
def bin_sample(times, units, T=DEFAULT_T, n_channels=N_INPUT_CHANNELS,
               max_time=DEFAULT_MAX_TIME, binarize=True):
    """Bin one sample's ragged (times, units) into a dense (T, n_channels) array.

    Deterministic: bin index = floor(t / max_time * T), clipped to [0, T-1];
    channel index clipped to [0, n_channels-1]. binarize=True -> presence (0/1),
    else integer counts (uint8, saturating).
    """
    out = np.zeros((T, n_channels), dtype=np.uint8)
    times = np.asarray(times, dtype=np.float64)
    units = np.asarray(units, dtype=np.int64)
    if times.size == 0:
        return out
    tb = np.floor(times / max_time * T).astype(np.int64)
    np.clip(tb, 0, T - 1, out=tb)
    ch = np.clip(units, 0, n_channels - 1)
    if binarize:
        out[tb, ch] = 1
    else:
        np.add.at(out, (tb, ch), 1)  # counts (may saturate uint8; rare for 10 ms bins)
    return out


def _cache_key(split, T, n_channels, max_time, binarize):
    return f"{split}_T{T}_C{n_channels}_mt{max_time}_{'bin' if binarize else 'cnt'}"


def load_binned(split, T=DEFAULT_T, n_channels=N_INPUT_CHANNELS,
                max_time=DEFAULT_MAX_TIME, binarize=True, use_cache=True, log=print):
    """Load a split as dense (N, T, n_channels) uint8 + labels (N,) int64.

    Cached under .research_data/shd/cache/ (gitignored) keyed by binning params.
    """
    import h5py
    os.makedirs(CACHE_DIR, exist_ok=True)
    key = _cache_key(split, T, n_channels, max_time, binarize)
    xp = os.path.join(CACHE_DIR, key + "_X.npy")
    yp = os.path.join(CACHE_DIR, key + "_y.npy")
    if use_cache and os.path.exists(xp) and os.path.exists(yp):
        return np.load(xp), np.load(yp)

    path = _h5_path(split)
    if not os.path.exists(path):
        raise FileNotFoundError(f"{path} not found; run download_and_verify() first")
    with h5py.File(path, "r") as f:
        labels = np.asarray(f["labels"][:], dtype=np.int64)
        times = f["spikes"]["times"]
        units = f["spikes"]["units"]
        n = len(labels)
        X = np.zeros((n, T, n_channels), dtype=np.uint8)
        for i in range(n):
            X[i] = bin_sample(times[i], units[i], T, n_channels, max_time, binarize)
    if use_cache:
        np.save(xp, X)
        np.save(yp, labels)
    return X, labels


# ------------------------------------------------------------------ splits
def stratified_val_split(labels, val_frac=0.1, seed=0):
    """Deterministic stratified split of indices into (train_idx, val_idx).

    Per class, a fixed fraction goes to validation (seeded permutation).
    """
    labels = np.asarray(labels)
    rng = np.random.default_rng(seed)
    train_idx, val_idx = [], []
    for c in np.unique(labels):
        idx = np.where(labels == c)[0]
        idx = idx[rng.permutation(len(idx))]
        n_val = max(1, int(round(len(idx) * val_frac)))
        val_idx.append(idx[:n_val])
        train_idx.append(idx[n_val:])
    train_idx = np.sort(np.concatenate(train_idx))
    val_idx = np.sort(np.concatenate(val_idx))
    return train_idx, val_idx


def load_speakers(split):
    """Load the per-sample speaker id array for a split (SHD extra/speaker, uint16).

    SHD TRAIN carries 10 speakers {0,1,2,3,6,7,8,9,10,11}; TEST carries 12 {0..11}
    (speakers 4 & 5 are UNSEEN in train). Returned as int64 (N,). Read straight from
    the HDF5 (cheap scalar dataset); never cached as data, never committed.
    """
    import h5py
    path = _h5_path(split)
    if not os.path.exists(path):
        raise FileNotFoundError(f"{path} not found; run download_and_verify() first")
    with h5py.File(path, "r") as f:
        if "extra" not in f or "speaker" not in f["extra"]:
            raise KeyError(f"{path} has no extra/speaker metadata")
        return np.asarray(f["extra"]["speaker"][:], dtype=np.int64)


def speaker_disjoint_val_split(labels, speakers, n_val_speakers=2, seed=0,
                               n_classes=N_CLASSES, min_val_speakers=1,
                               max_val_speakers=4):
    """Hold out whole SPEAKERS for validation -> a speaker-DISJOINT train/val split.

    Unlike `stratified_val_split` (which draws val trials from the SAME speakers as
    train, and is therefore BLIND to SHD's held-out-speaker generalization gap), this
    partition puts ~`n_val_speakers` of the TRAIN speakers ENTIRELY in validation and
    the rest in the reduced-train partition. The reduced-train and val speaker SETS are
    disjoint, so val accuracy is a faithful in-distribution-of-TRAIN proxy for
    generalization to unseen speakers — WITHOUT ever touching the official TEST set.

    Deterministic (seeded speaker permutation). VERIFIES all `n_classes` classes appear
    in BOTH partitions; if a given holdout drops a class it rotates the held-out speaker
    window and, failing that, tries nearby holdout sizes. Raises if no class-complete
    speaker-disjoint split exists.

    Returns (train_idx, val_idx, info) where info records the chosen train/val speaker
    sets and the holdout size actually used.
    """
    labels = np.asarray(labels)
    speakers = np.asarray(speakers)
    uniq = np.unique(speakers)
    if len(uniq) < 2:
        raise ValueError("need >= 2 speakers for a speaker-disjoint split")
    rng = np.random.default_rng(seed)
    perm = uniq[rng.permutation(len(uniq))]
    n = len(perm)
    # try the requested holdout size first, then nearby sizes (bounded)
    sizes = []
    for k in [n_val_speakers, n_val_speakers + 1, n_val_speakers - 1,
              n_val_speakers + 2, n_val_speakers - 2]:
        if min_val_speakers <= k <= min(max_val_speakers, n - 1) and k not in sizes:
            sizes.append(k)
    for k in sizes:
        for start in range(n):                       # rotate the held-out window
            val_spk = {int(perm[(start + j) % n]) for j in range(k)}
            val_mask = np.isin(speakers, list(val_spk))
            tr_mask = ~val_mask
            if not val_mask.any() or not tr_mask.any():
                continue
            if (len(np.unique(labels[tr_mask])) == n_classes
                    and len(np.unique(labels[val_mask])) == n_classes):
                tr_idx = np.sort(np.where(tr_mask)[0])
                val_idx = np.sort(np.where(val_mask)[0])
                info = {
                    "val_speakers": sorted(val_spk),
                    "train_speakers": sorted(int(s) for s in uniq if int(s) not in val_spk),
                    "n_val_speakers": int(k),
                    "n_train_trials": int(len(tr_idx)),
                    "n_val_trials": int(len(val_idx)),
                    "all_classes_both_sides": True,
                    "seed": int(seed),
                }
                return tr_idx, val_idx, info
    raise RuntimeError(
        "no class-complete speaker-disjoint split found "
        f"(speakers={uniq.tolist()}, n_classes={n_classes})")


# ------------------------------------------------------------------ manifest
def dataset_summary(split, T=DEFAULT_T, max_time=DEFAULT_MAX_TIME, log=print):
    """Lightweight sanity stats directly from the HDF5 (not the cache)."""
    import h5py
    path = _h5_path(split)
    with h5py.File(path, "r") as f:
        labels = np.asarray(f["labels"][:], dtype=np.int64)
        times = f["spikes"]["times"]
        units = f["spikes"]["units"]
        n = len(labels)
        nsp = np.empty(n)
        dur = np.empty(n)
        umin, umax = 10**9, -1
        for i in range(n):
            t = np.asarray(times[i])
            nsp[i] = t.size
            dur[i] = float(t.max()) if t.size else 0.0
            u = np.asarray(units[i])
            if u.size:
                umin = min(umin, int(u.min()))
                umax = max(umax, int(u.max()))
    return {
        "split": split,
        "n_samples": int(n),
        "n_classes": int(len(np.unique(labels))),
        "label_min": int(labels.min()),
        "label_max": int(labels.max()),
        "label_counts": np.bincount(labels, minlength=N_CLASSES).tolist(),
        "mean_spikes_per_sample": float(nsp.mean()),
        "median_spikes_per_sample": float(np.median(nsp)),
        "min_spikes_per_sample": int(nsp.min()),
        "max_spikes_per_sample": int(nsp.max()),
        "mean_duration_s": float(dur.mean()),
        "p99_duration_s": float(np.percentile(dur, 99)),
        "max_duration_s": float(dur.max()),
        "unit_index_min": umin,
        "unit_index_max": umax,
    }


def write_manifest(path=None, with_summary=True, log=print):
    """Build + write the data manifest (urls/md5/sizes/counts). Returns the dict."""
    prov = download_and_verify(log=log)
    manifest = {
        "dataset": "Spiking Heidelberg Digits (SHD)",
        "citation": "Cramer, Stoeckel, Baumbach, Billaudelle, Schmitt, Schemmel, Zenke (2020), "
                    "'The Heidelberg Spiking Data Sets', IEEE TNNLS, 10.1109/TNNLS.2020.3044364.",
        "license": "CC BY 4.0",
        "source": BASE_URL,
        "n_input_channels": N_INPUT_CHANNELS,
        "n_classes": N_CLASSES,
        "local_dir_gitignored": ".research_data/shd/",
        "committed_to_git": False,
        "provenance": prov,
        "default_binning": {"T": DEFAULT_T, "max_time_s": DEFAULT_MAX_TIME, "binarize": True},
    }
    if with_summary:
        manifest["summary"] = {s: dataset_summary(s, log=log) for s in FILES}
        for s in FILES:
            manifest["provenance"]["files"][s]["n_samples"] = manifest["summary"][s]["n_samples"]
    if path is None:
        path = os.path.join(HERE, "shdbench_manifest.json")
    with open(path, "w") as f:
        json.dump(manifest, f, indent=2)
    return manifest


if __name__ == "__main__":
    m = write_manifest()
    print(json.dumps({"train": m["summary"]["train"], "test": m["summary"]["test"]}, indent=2))
