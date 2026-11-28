#!/usr/bin/env python3
"""
FISH00 bounded access probe (data_characterization; NO bulk download, NO modeling).

Reproduces the qualification evidence for docs/research/FISH00_QUAL.md:
  1. Zenodo record 19231045 file list + licenses.
  2. OPEN proof: HTTP 206 range reads of each Zenodo file (magic bytes only).
  3. OPEN connectivity proof: parse the ZIP64 central directory of
     traced_axons_neurons.zip (NO full download) and range-extract ONE
     presynapse CSV to show synaptic-partner connectivity is open.

Does NOT touch the CAVE/Zetta private stack (auth-gated; not bypassed).
Run: .venv/bin/python experiments/EXP-FISH00/fish_access_probe.py
"""
import json, struct, zlib, urllib.request

REC = "https://zenodo.org/api/records/19231045"


def rng(url, a, b):
    req = urllib.request.Request(url, headers={"Range": f"bytes={a}-{b}"})
    r = urllib.request.urlopen(req, timeout=120)
    return r.read(), r.status


def main():
    rec = json.load(urllib.request.urlopen(REC + "", timeout=60))
    files = {f["key"]: f for f in rec["files"]}
    print("record:", rec["metadata"]["title"])
    print("license:", rec["metadata"]["license"])
    for k, f in files.items():
        print(f"  {f['size']:>12d}  {k}")

    # OPEN magic-byte proofs
    checks = {
        "clem_zfish1_functional_data.h5": b"\x89HDF",
        "ANTs_dfield_inverse.nii.gz": b"\x1f\x8b",
        "traced_axons_neurons.zip": b"PK\x03\x04",
    }
    for k, magic in checks.items():
        url = files[k]["links"]["self"]
        data, status = rng(url, 0, 15)
        print(f"OPEN? {k}: HTTP {status} magic_ok={data.startswith(magic)}")

    # OPEN connectivity proof: ZIP64 central directory + one synapse CSV
    zurl = files["traced_axons_neurons.zip"]["links"]["self"]
    size = files["traced_axons_neurons.zip"]["size"]
    tail, _ = rng(zurl, size - 65557, size - 1)
    z64 = tail.rfind(b"PK\x06\x06")
    cd_size = struct.unpack("<Q", tail[z64 + 40:z64 + 48])[0]
    cd_off = struct.unpack("<Q", tail[z64 + 48:z64 + 56])[0]
    cd, _ = rng(zurl, cd_off, cd_off + cd_size - 1)

    entries, i = [], 0
    while i < len(cd) - 4 and cd[i:i + 4] == b"PK\x01\x02":
        comp = struct.unpack("<H", cd[i + 10:i + 12])[0]
        csize = struct.unpack("<I", cd[i + 20:i + 24])[0]
        nlen = struct.unpack("<H", cd[i + 28:i + 30])[0]
        elen = struct.unpack("<H", cd[i + 30:i + 32])[0]
        clen = struct.unpack("<H", cd[i + 32:i + 34])[0]
        lho = struct.unpack("<I", cd[i + 42:i + 46])[0]
        name = cd[i + 46:i + 46 + nlen].decode("utf-8", "replace")
        extra = cd[i + 46 + nlen:i + 46 + nlen + elen]
        if lho == 0xFFFFFFFF or csize == 0xFFFFFFFF:
            j = 0
            while j < len(extra) - 4:
                hid, dsz = struct.unpack("<HH", extra[j:j + 4])
                val, k = extra[j + 4:j + 4 + dsz], 0
                if hid == 1:
                    # usize(8) then csize(8) then lho(8), present only if 0xFFFFFFFF
                    if struct.unpack("<I", cd[i + 24:i + 28])[0] == 0xFFFFFFFF:
                        k += 8
                    if csize == 0xFFFFFFFF:
                        csize = struct.unpack("<Q", val[k:k + 8])[0]; k += 8
                    if lho == 0xFFFFFFFF:
                        lho = struct.unpack("<Q", val[k:k + 8])[0]; k += 8
                j += 4 + dsz
        entries.append((name, comp, csize, lho))
        i += 46 + nlen + elen + clen

    real = [e for e in entries if not e[0].startswith("__MACOSX") and not e[0].endswith("/")]
    pres = [e for e in real if e[0].endswith("presynapses_mapped.csv") and e[2] > 40]
    post = [e for e in real if e[0].endswith("postsynapses_mapped.csv")]
    swc = [e for e in real if e[0].endswith("_mapped.swc")]
    print(f"zip members: real={len(real)} presyn={len(pres)} postsyn={len(post)} swc={len(swc)}")

    name, comp, csize, lho = sorted(pres, key=lambda e: e[2])[0]
    lh, _ = rng(zurl, lho, lho + 29)
    lnlen = struct.unpack("<H", lh[26:28])[0]
    lelen = struct.unpack("<H", lh[28:30])[0]
    off = lho + 30 + lnlen + lelen
    blob, _ = rng(zurl, off, off + csize - 1)
    raw = zlib.decompress(blob, -15) if comp == 8 else blob
    print("OPEN connectivity sample:", name)
    print("  (partner_root_id x y z size):", raw.decode("utf-8", "replace").split("\n")[0])


if __name__ == "__main__":
    main()
