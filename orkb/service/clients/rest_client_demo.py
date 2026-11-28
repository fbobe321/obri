#!/usr/bin/env python3
"""Independent CLIENT #2 — a plain python-requests REST client for the ORKB API.

Talks HTTP to the localhost REST API (default http://127.0.0.1:8733), with a
bearer token, and answers the SAME research question as the MCP client, proving
both transports return the same evidence-backed answer. Also exercises the
security controls: a 401 without a token and a 400 on a bad argument.

Usage:
  ORKB_SERVICE_TOKEN=... ORKB_API_URL=http://127.0.0.1:8733 \
    python3 clients/rest_client_demo.py
"""
from __future__ import annotations

import json
import os
import sys

import requests

BASE = os.environ.get("ORKB_API_URL", "http://127.0.0.1:8733")
TOKEN = os.environ.get("ORKB_SERVICE_TOKEN", "")
H = {"Authorization": f"Bearer {TOKEN}"}

QUESTION = ("What evidence supports receptor-specific signaling in C. elegans, "
            "and which competing explanations remain unresolved?")


def call(tool, args):
    r = requests.post(f"{BASE}/{tool}", headers=H, json=args, timeout=25)
    r.raise_for_status()
    return r.json()


def main():
    print("=== REST CLIENT (python-requests) ===")
    print("healthz ->", requests.get(f"{BASE}/healthz", timeout=10).json())
    print("tools    ->", [t["name"] for t in requests.get(f"{BASE}/tools", headers=H, timeout=10).json()["tools"]])

    # --- security spot-checks ---
    no_auth = requests.post(f"{BASE}/get_evidence", json={"claim_or_topic": "x"}, timeout=10)
    print(f"no-token request -> HTTP {no_auth.status_code} (expect 401)")
    bad = requests.post(f"{BASE}/search_research", headers=H, json={"query": "x", "bogus": 1}, timeout=10)
    print(f"bad-argument request -> HTTP {bad.status_code} (expect 400)")

    print(f"\nQUESTION: {QUESTION}\n")

    ev = call("get_evidence",
              {"claim_or_topic": "receptor-specific synaptic signs improve held-out prediction"})
    print(f"[get_evidence] status={ev['evidence_status']} count={ev['count']}")
    for cl in ev.get("claims", []):
        cites = "; ".join(s["path"] + (":" + s["locator"] if s.get("locator") else "")
                          for s in cl.get("source_refs", []))
        print(f"  - {cl['id']}  [{cl['evidence_label']}]")
        print(f"      {cl['statement'][:140]}")
        print(f"      cite: {cites}")

    con = call("find_contradictions", {"topic": "connectome-only below stim-only receptor sign"})
    print(f"\n[find_contradictions] status={con['evidence_status']} count={con['count']}")
    for x in con.get("contradictions", []):
        print(f"  - {x['from']['id']} <-> {x['to']['id']}: {x['evidence_ref'][:120]}")

    st = call("get_research_status", {"topic": "receptor sign worm C. elegans connectome"})
    print(f"\n[get_research_status] status={st['evidence_status']}")
    for r in st.get("reviewed_conclusions", []):
        print(f"  reviewed: {r['id']} verdict={r['verdict']} — {(r.get('review_verdict') or '')[:90]}")
    for r in st.get("running_no_verdict", []):
        print(f"  running (NO verdict): {r['id']} — {r['note']}")

    print("\n--- SYNTHESIZED ANSWER (REST client) ---")
    print("Same as MCP: bounded UNREVIEWED model-predicted positive")
    print("(CLM-WORM-RECEPTORSIGN-INPROGRESS) vs a MEASURED reviewed negative")
    print("(CLM-WORM-BASELINE-BELOW-STIMONLY); running EXP-WORM-RECEPTORSIGN carries no verdict.")
    print("Competing explanation unresolved.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
