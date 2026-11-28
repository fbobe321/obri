"""SSC (Spiking Speech Commands) acquisition, verification, binning, caching, subsets.

TRANSFER target for EXP-SHDBENCH01 (B4 firing-rate homeostasis): does the B4
fixed-budget accuracy win + SynOps reduction measured on SHD transfer to ANOTHER
temporal benchmark? SSC is the natural choice — same Zenke-lab HDF5 family and
loader pattern as SHD (same 700-channel cochlea model, ragged spikes/times+units,
uint16 labels), so it reuses `shd_data.bin_sample` bit-for-bit. It is HARDER than
SHD: 35 classes (Google Speech Commands recast), ~75k train samples, and native
SPEAKER-DISJOINT train/valid/test splits.

KEY DIFFERENCES vs SHD (why this is a separate loader, not a flag on shd_data):
  * 35 classes (SHD: 20); ~75k train / ~10k valid / ~20k test (SHD: ~8k / ~2k).
  * SSC ships THREE native splits (train/valid/test). All three are speaker-DISJOINT
    (verified: 0 shared speakers across any pair), so the native VALID is a faithful
    unseen-speaker selection set — no need to CARVE a speaker-disjoint val from train
    as SHD required. The official TEST set is touched ONLY for the final number.
  * `extra/speaker` is an 8-char string hash (|S8), NOT a uint16 speaker id as in SHD.
  * CPU-RAM CRITICAL: the full train binned dense (75466, T=100, 700) uint8 ~= 5.0 GB.
    So binning is SUBSET-FIRST: `load_binned(split, subset_idx=...)` bins ONLY the
    selected trials. A stratified subset keeps the task CPU-bounded (document the size).

DATA DISCIPLINE (OBRI, non-negotiable):
  - SSC downloads live in .research_data/ssc/ (gitignored). NEVER committed.
  - Integrity verified against md5sums.txt (train/valid/test .h5.gz).
  - The official TEST set is used ONLY for final reported numbers, never for tuning.
    Regime/hyperparameter selection uses the native VALID split (speaker-disjoint).

SSC HDF5 layout (per split file ssc_{train,valid,test}.h5):
  spikes/times : (N,) object array; entry i = float spike times (seconds) of sample i
  spikes/units : (N,) object array; entry i = int channel indices (0..699) of sample i
  labels       : (N,) uint16 in 0..34 (35 spoken-word classes)
  extra/keys   : (35,) |S8 class-name strings; extra/speaker : (N,) |S8 speaker hashes

License / citation: Cramer, Stoeckel, Baumbach, Billaudelle, Schmitt, Schemmel,
Zenke (2020) "The Heidelberg Spiking Data Sets", IEEE TNNLS,
10.1109/TNNLS.2020.3044364. CC BY 4.0. SSC derives from Warden (2018) Speech
Commands (CC BY 4.0).

Engineering-utility benchmark only. No biological-fidelity claim; in-silico != biological.
"""
import os
import gzip
import json
import hashlib
import shutil
import time
import urllib.request

import numpy as np

from .shd_data import bin_sample, DEFAULT_T, DEFAULT_MAX_TIME  # identical binning as SHD

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA_DIR = os.path.join(ROOT, ".research_data", "ssc")
CACHE_DIR = os.path.join(DATA_DIR, "cache")

BASE_URL = "https://zenkelab.org/datasets/ssc/"
FILES = {"train": "ssc_train.h5.gz", "valid": "ssc_valid.h5.gz", "test": "ssc_test.h5.gz"}
MD5SUMS = "md5sums.txt"

N_INPUT_CHANNELS = 700          # SSC cochlea model channels (same as SHD)
N_CLASSES = 35                  # 35 spoken-word classes (Google Speech Commands recast)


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
    """Download train+valid+test .h5.gz + md5sums, verify md5, gunzip to .h5. Idempotent.

    Returns a provenance dict (urls, md5, sizes). NEVER commits data (.research_data/ssc).
    """
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(CACHE_DIR, exist_ok=True)
    prov = {"base_url": BASE_URL, "files": {},
            "downloaded_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}

    md5_path = os.path.join(DATA_DIR, MD5SUMS)
    if force or not os.path.exists(md5_path):
        urllib.request.urlretrieve(BASE_URL + MD5SUMS, md5_path)
    sums = _read_md5sums(md5_path)

    for split, gz in FILES.items():
        gz_path = os.path.join(DATA_DIR, gz)
        h5_path = gz_path[:-3]  # strip .gz
        url = BASE_URL + gz
        if force or not os.path.exists(gz_path):
            log(f"[ssc] downloading {url}")
            urllib.request.urlretrieve(url, gz_path)
        got = _md5(gz_path)
        want = sums.get(gz)
        if want is None:
            raise RuntimeError(f"{gz} missing from {MD5SUMS}")
        if got != want:
            raise RuntimeError(f"md5 mismatch for {gz}: got {got} want {want}")
        if force or not os.path.exists(h5_path):
            log(f"[ssc] gunzip {gz} -> {os.path.basename(h5_path)}")
            with gzip.open(gz_path, "rb") as fi, open(h5_path, "wb") as fo:
                shutil.copyfileobj(fi, fo)
        prov["files"][split] = {
            "url": url, "gz_name": gz, "gz_md5": got, "gz_md5_verified": True,
            "gz_bytes": os.path.getsize(gz_path),
            "h5_name": os.path.basename(h5_path), "h5_bytes": os.path.getsize(h5_path),
        }
    return prov


def _h5_path(split):
    return os.path.join(DATA_DIR, FILES[split][:-3])


# ------------------------------------------------------------------ subsets
def stratified_subset(labels, n_per_class, seed=0, n_classes=N_CLASSES):
    """Deterministic balanced subset: up to `n_per_class` trial indices per class.

    Seeded permutation per class, then the first `n_per_class` (or all, if fewer).
    Returned sorted. CPU-RAM control: binning only these trials keeps the dense
    tensor small (e.g. 300/class * 35 = 10500 trials -> ~0.7 GB at T=100, C=700).
    """
    labels = np.asarray(labels)
    rng = np.random.default_rng(seed)
    idx = []
    for c in np.unique(labels):
        ci = np.where(labels == c)[0]
        ci = ci[rng.permutation(len(ci))]
        idx.append(ci[:n_per_class])
    return np.sort(np.concatenate(idx))


def _subset_sig(subset_idx):
    """Short stable signature of a subset index array for cache keying (or 'full')."""
    if subset_idx is None:
        return "full"
    a = np.ascontiguousarray(np.asarray(subset_idx, dtype=np.int64))
    h = hashlib.md5(a.tobytes()).hexdigest()[:12]
    return f"n{a.size}_{h}"


# ------------------------------------------------------------------ binning / loading
def _cache_key(split, T, n_channels, max_time, binarize, subset_idx):
    b = "bin" if binarize else "cnt"
    return f"{split}_T{T}_C{n_channels}_mt{max_time}_{b}_{_subset_sig(subset_idx)}"


def load_binned(split, T=DEFAULT_T, n_channels=N_INPUT_CHANNELS, max_time=DEFAULT_MAX_TIME,
                binarize=True, subset_idx=None, use_cache=True, log=print):
    """Load a split (optionally a SUBSET) as dense (N, T, n_channels) uint8 + labels (N,).

    `subset_idx` (array of trial indices into the split) bins ONLY those trials — the
    CPU-RAM control for SSC's large splits. None bins the WHOLE split (WARNING: full
    train ~= 5 GB dense; callers should pass a stratified subset for train). Cached
    under .research_data/ssc/cache/ (gitignored), keyed by binning params + subset
    signature so distinct subsets never collide and determinism is reproducible.
    """
    import h5py
    os.makedirs(CACHE_DIR, exist_ok=True)
    key = _cache_key(split, T, n_channels, max_time, binarize, subset_idx)
    xp = os.path.join(CACHE_DIR, key + "_X.npy")
    yp = os.path.join(CACHE_DIR, key + "_y.npy")
    if use_cache and os.path.exists(xp) and os.path.exists(yp):
        return np.load(xp), np.load(yp)

    path = _h5_path(split)
    if not os.path.exists(path):
        raise FileNotFoundError(f"{path} not found; run download_and_verify() first")
    with h5py.File(path, "r") as f:
        all_labels = np.asarray(f["labels"][:], dtype=np.int64)
        times = f["spikes"]["times"]
        units = f["spikes"]["units"]
        if subset_idx is None:
            sel = np.arange(len(all_labels))
        else:
            sel = np.sort(np.asarray(subset_idx, dtype=np.int64))
        labels = all_labels[sel]
        n = len(sel)
        if n * T * n_channels > 8 * (1 << 30):
            log(f"[ssc][WARN] binning {n} trials dense ~= {n*T*n_channels/(1<<30):.1f} GB; "
                f"pass a smaller subset_idx for a CPU-bounded run")
        X = np.zeros((n, T, n_channels), dtype=np.uint8)
        for k, i in enumerate(sel):
            X[k] = bin_sample(times[int(i)], units[int(i)], T, n_channels, max_time, binarize)
    if use_cache:
        np.save(xp, X)
        np.save(yp, labels)
    return X, labels


def load_speakers(split):
    """Per-sample speaker id for a split, decoded to str (SSC extra/speaker is |S8).

    SSC train/valid/test are speaker-DISJOINT by construction, so speakers are used
    only for reporting / optional within-split speaker-disjoint sub-splits. Never
    cached as data, never committed.
    """
    import h5py
    path = _h5_path(split)
    if not os.path.exists(path):
        raise FileNotFoundError(f"{path} not found; run download_and_verify() first")
    with h5py.File(path, "r") as f:
        if "extra" not in f or "speaker" not in f["extra"]:
            raise KeyError(f"{path} has no extra/speaker metadata")
        raw = np.asarray(f["extra"]["speaker"][:])
    return np.array([s.decode() if isinstance(s, (bytes, bytearray)) else str(s) for s in raw])


def class_names():
    """The 35 SSC class-name strings (extra/keys), decoded, indexed by label 0..34."""
    import h5py
    path = _h5_path("train")
    with h5py.File(path, "r") as f:
        raw = np.asarray(f["extra"]["keys"][:])
    return [s.decode() if isinstance(s, (bytes, bytearray)) else str(s) for s in raw]


# ------------------------------------------------------------------ manifest / summary
def dataset_summary(split, log=print):
    """Lightweight sanity stats directly from the HDF5 (not the cache)."""
    import h5py
    path = _h5_path(split)
    with h5py.File(path, "r") as f:
        labels = np.asarray(f["labels"][:], dtype=np.int64)
        times = f["spikes"]["times"]
        n = len(labels)
        spk = load_speakers(split)
    return {
        "split": split,
        "n_samples": int(n),
        "n_classes": int(len(np.unique(labels))),
        "n_speakers": int(len(np.unique(spk))),
        "label_min": int(labels.min()),
        "label_max": int(labels.max()),
        "label_counts": np.bincount(labels, minlength=N_CLASSES).tolist(),
    }


def write_manifest(path=None, with_summary=True, log=print):
    """Build + write the SSC data manifest (urls/md5/sizes/counts). Returns the dict."""
    prov = download_and_verify(log=log)
    manifest = {
        "dataset": "Spiking Speech Commands (SSC)",
        "citation": "Cramer, Stoeckel, Baumbach, Billaudelle, Schmitt, Schemmel, Zenke (2020), "
                    "'The Heidelberg Spiking Data Sets', IEEE TNNLS, 10.1109/TNNLS.2020.3044364. "
                    "SSC derives from Warden (2018), 'Speech Commands'.",
        "license": "CC BY 4.0",
        "source": BASE_URL,
        "n_input_channels": N_INPUT_CHANNELS,
        "n_classes": N_CLASSES,
        "native_splits_speaker_disjoint": True,
        "local_dir_gitignored": ".research_data/ssc/",
        "committed_to_git": False,
        "provenance": prov,
        "default_binning": {"T": DEFAULT_T, "max_time_s": DEFAULT_MAX_TIME, "binarize": True},
        "cpu_ram_note": "Full train binned dense (75466, T, 700) ~= 5 GB; bin a stratified "
                        "subset via stratified_subset()/load_binned(subset_idx=...).",
    }
    if with_summary:
        manifest["summary"] = {s: dataset_summary(s, log=log) for s in FILES}
        for s in FILES:
            manifest["provenance"]["files"][s]["n_samples"] = manifest["summary"][s]["n_samples"]
            manifest["provenance"]["files"][s]["n_speakers"] = manifest["summary"][s]["n_speakers"]
    if path is None:
        path = os.path.join(HERE, "sscbench_manifest.json")
    with open(path, "w") as f:
        json.dump(manifest, f, indent=2)
    return manifest


if __name__ == "__main__":
    m = write_manifest()
    print(json.dumps(m["summary"], indent=2))
