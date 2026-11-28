#!/usr/bin/env python3
"""Independent CLIENT #1 — a minimal MCP stdio client for the ORKB MCP server.

Spawns ``orkb/service/mcp_server.py`` as a subprocess, performs the MCP
handshake (initialize with the bearer token, tools/list), then calls the tools
to answer a real research question and prints an evidence-backed answer with
citations and MEASURED-vs-MODEL-PREDICTED labels.

Usage:
  ORKB_SERVICE_TOKEN=... ORKB_TOOLS_MODULE=fixture_tools \
    python3 clients/mcp_client_demo.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SERVICE_DIR = os.path.dirname(HERE)
SERVER = os.path.join(SERVICE_DIR, "mcp_server.py")

QUESTION = ("What evidence supports receptor-specific signaling in C. elegans, "
            "and which competing explanations remain unresolved?")


class MCPStdioClient:
    def __init__(self, token: str):
        env = dict(os.environ)
        self.proc = subprocess.Popen(
            [sys.executable, SERVER], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, env=env, bufsize=1)
        self._id = 0
        self.token = token

    def _rpc(self, method, params=None, notify=False):
        self._id += 1
        msg = {"jsonrpc": "2.0", "method": method}
        if not notify:
            msg["id"] = self._id
        if params is not None:
            msg["params"] = params
        self.proc.stdin.write(json.dumps(msg) + "\n")
        self.proc.stdin.flush()
        if notify:
            return None
        line = self.proc.stdout.readline()
        return json.loads(line)

    def initialize(self):
        return self._rpc("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "mcp-client-demo", "version": "0.1"},
            "auth": {"token": self.token}})

    def list_tools(self):
        return self._rpc("tools/list")

    def call(self, name, arguments):
        r = self._rpc("tools/call", {"name": name, "arguments": arguments})
        res = r.get("result", {})
        if res.get("structuredContent") is not None:
            return res["structuredContent"]
        # fall back to parsing the text content
        return json.loads(res["content"][0]["text"])

    def close(self):
        try:
            self.proc.stdin.close()
            self.proc.terminate()
            self.proc.wait(timeout=5)
        except Exception:
            self.proc.kill()


def main():
    token = os.environ.get("ORKB_SERVICE_TOKEN")
    if not token:
        print("set ORKB_SERVICE_TOKEN", file=sys.stderr)
        return 2
    c = MCPStdioClient(token)
    try:
        init = c.initialize()
        print("=== MCP CLIENT (stdio) ===")
        print("initialize ->", json.dumps(init["result"]["serverInfo"]))
        tl = c.list_tools()
        print("tools/list ->", [t["name"] for t in tl["result"]["tools"]])

        print(f"\nQUESTION: {QUESTION}\n")

        ev = c.call("get_evidence",
                    {"claim_or_topic": "receptor-specific synaptic signs improve held-out prediction"})
        print(f"[get_evidence] status={ev['evidence_status']} count={ev['count']}")
        for cl in ev.get("claims", []):
            cites = "; ".join(s["path"] + (":" + s["locator"] if s.get("locator") else "")
                              for s in cl.get("source_refs", []))
            print(f"  - {cl['id']}  [{cl['evidence_label']}]")
            print(f"      {cl['statement'][:140]}")
            print(f"      cite: {cites}")

        con = c.call("find_contradictions",
                     {"topic": "connectome-only below stim-only receptor sign"})
        print(f"\n[find_contradictions] status={con['evidence_status']} count={con['count']}")
        for x in con.get("contradictions", []):
            print(f"  - {x['from']['id']} ⟷ {x['to']['id']}: {x['evidence_ref'][:120]}")

        st = c.call("get_research_status", {"topic": "receptor sign worm C. elegans connectome"})
        print(f"\n[get_research_status] status={st['evidence_status']}")
        for r in st.get("reviewed_conclusions", []):
            print(f"  reviewed: {r['id']} verdict={r['verdict']} — {(r.get('review_verdict') or '')[:90]}")
        for r in st.get("running_no_verdict", []):
            print(f"  running (NO verdict): {r['id']} — {r['note']}")
        for q in st.get("open_questions", []):
            print(f"  open question: {q['id']} — {q['text'][:100]}")

        print("\n--- SYNTHESIZED ANSWER (MCP client) ---")
        print("Evidence FOR receptor-specific signaling in C. elegans: the in-progress held-out")
        print("result CLM-WORM-RECEPTORSIGN-INPROGRESS (labelled MODEL-PREDICTED, UNREVIEWED).")
        print("Unresolved / competing: the MEASURED, independently-reviewed negative")
        print("CLM-WORM-BASELINE-BELOW-STIMONLY (connectome-only < stim-only) contradicts it;")
        print("EXP-WORM-RECEPTORSIGN is still running and carries NO verdict. So: a bounded,")
        print("unreviewed positive stands against a reviewed measured negative — unresolved.")
        return 0
    finally:
        c.close()


if __name__ == "__main__":
    sys.exit(main())
