#!/usr/bin/env python3
"""Data-triggered dispatch (GPU_QUEUE_POLICY.md / PRD C3). stdlib only.

Scans catalog.json for entries that are verified:true AND match an APPROVED FROZEN
contract (approved_contracts.json): dataset_prefix + required NWB structure keys. For
each new match it writes an INFRA spec into production/queued/ by instantiating the
contract's frozen spec_template -- filling ONLY {nwb_path} and {out_dir}. It NEVER
invents endpoints or alters a frozen template. Idempotent: emitted job_ids are tracked
in triggered.json so re-running emits nothing new.

Usage: data_trigger.py [--dry-run]
"""
import hashlib, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
CATALOG = os.path.join(HERE, "catalog.json")
CONTRACTS = os.path.join(HERE, "approved_contracts.json")
TRIGGERED = os.path.join(HERE, "triggered.json")
PROD_QUEUED = os.path.abspath(os.path.join(HERE, "..", "fleet_store", "production", "queued"))


def _matches(structure, c):
    top = set(structure.get("top", []))
    if not set(c.get("required_top_keys", [])).issubset(top):
        return False
    anyk = c.get("required_any_keys", [])
    if anyk and not (set(anyk) & top):
        return False
    mods = set(structure.get("processing_modules", []))
    if not set(c.get("required_processing_modules", [])).issubset(mods):
        return False
    return True


def main():
    dry = "--dry-run" in sys.argv
    cat = json.load(open(CATALOG)).get("acquired", {})
    conf = json.load(open(CONTRACTS))
    data_root = conf["data_root"]
    triggered = json.load(open(TRIGGERED)) if os.path.exists(TRIGGERED) else {}
    os.makedirs(PROD_QUEUED, exist_ok=True)
    emitted = 0
    for c in conf["contracts"]:
        tmpl = c["spec_template"]
        out_dir = tmpl["out_dir"]
        for key, e in sorted(cat.items()):
            if not key.startswith(c["dataset_prefix"]) or not e.get("verified"):
                continue
            if not _matches(e.get("structure", {}), c):
                continue
            job_id = f"{c['contract_id']}__" + hashlib.sha1(key.encode()).hexdigest()[:12]
            if job_id in triggered:
                continue
            nwb_path = os.path.join(data_root, key)
            spec = {
                "job_id": job_id,
                "workload_type": tmpl["workload_type"],
                "queue_class": tmpl["queue_class"],
                "cmd": [a.replace("{nwb_path}", nwb_path).replace("{out_dir}", out_dir)
                        for a in tmpl["cmd"]],
                "cwd": tmpl["cwd"],
                "max_seconds": tmpl["max_seconds"],
                "contract_id": c["contract_id"],
                "source_key": key,
                "source_sha256": e.get("sha256"),
            }
            if not dry:
                with open(os.path.join(PROD_QUEUED, job_id + ".json"), "w") as f:
                    json.dump(spec, f, indent=1)
                triggered[job_id] = {"key": key, "contract": c["contract_id"]}
            emitted += 1
    if not dry:
        with open(TRIGGERED, "w") as f:
            json.dump(triggered, f, indent=1)
    print(f"[data_trigger] contracts={len(conf['contracts'])} "
          f"new_specs_emitted={emitted} total_tracked={len(triggered)} dry_run={dry}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
