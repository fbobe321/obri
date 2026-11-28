#!/usr/bin/env python3
"""Validate the ORKB read-only tools against the 30-question research benchmark.

Runs each question through the real tools (as the orkb_ro read-only role) and
checks: retrieval accuracy, citation correctness, the MODEL-PREDICTED-vs-MEASURED
distinction, contradiction preservation, dependency tracing, dataset limitations,
research-status (running carries no verdict), the token-budgeted context package,
and that the tools say 'insufficient evidence' instead of inventing a citation.

Read-only. Exits non-zero if any question fails. Prints a per-question line and a
category + overall pass-rate summary.
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tools  # noqa: E402

BENCH = os.path.join(HERE, "benchmark_30q.json")

TOOL_FN = {
    "search_research": lambda a: tools.search_research(**a),
    "get_evidence": lambda a: tools.get_evidence(**a),
    "trace_claim": lambda a: tools.trace_claim(**a),
    "find_contradictions": lambda a: tools.find_contradictions(**a),
    "find_datasets": lambda a: tools.find_datasets(**a),
    "get_research_status": lambda a: tools.get_research_status(**a),
    "get_research_context": lambda a: tools.get_research_context(**a),
}


def _ids_from_search(res):
    return [r.get("id") for r in res.get("results", [])]


def _claims_by_id(res):
    return {c["id"]: c for c in res.get("claims", [])}


def check(q, res):
    """Return (ok, list_of_failure_strings)."""
    exp = q["expect"]
    tool = q["tool"]
    fails = []

    # ---- generic ids / counts ----
    if "must_include_ids" in exp:
        if tool == "get_evidence":
            ids = list(_claims_by_id(res).keys())
        elif tool == "find_datasets":
            ids = [d.get("id") for d in res.get("datasets", [])]
        else:
            ids = _ids_from_search(res)
        for want in exp["must_include_ids"]:
            if want not in ids:
                fails.append(f"missing id {want} (got {ids[:8]})")
    if "min_count" in exp and res.get("count", 0) < exp["min_count"]:
        fails.append(f"count {res.get('count')} < min {exp['min_count']}")
    if "count" in exp and res.get("count", -1) != exp["count"]:
        fails.append(f"count {res.get('count')} != {exp['count']}")
    if "evidence_status" in exp and res.get("evidence_status") != exp["evidence_status"]:
        fails.append(f"evidence_status {res.get('evidence_status')} != {exp['evidence_status']}")

    # ---- citation correctness ----
    if exp.get("each_claim_has_source"):
        for c in res.get("claims", []):
            if not c.get("source_refs"):
                fails.append(f"claim {c['id']} has no source_refs")
    if "citation_substr_for" in exp:
        cmap = _claims_by_id(res)
        for cid, substr in exp["citation_substr_for"].items():
            c = cmap.get(cid)
            if not c:
                fails.append(f"claim {cid} not returned")
                continue
            blob = " ".join((s.get("path") or "") + " " + (s.get("locator") or "")
                            for s in c.get("source_refs", []))
            if substr not in blob:
                fails.append(f"citation for {cid} lacks '{substr}'")

    # ---- provenance distinction ----
    cmap = _claims_by_id(res)
    for key, field in (("provenance_type_for", "provenance_type"),
                       ("is_model_prediction_for", "is_model_prediction"),
                       ("is_unreviewed_obri_prediction_for", "is_unreviewed_obri_prediction"),
                       ("polarity_for", "polarity")):
        if key in exp:
            for cid, want in exp[key].items():
                c = cmap.get(cid)
                if not c:
                    fails.append(f"claim {cid} not returned for {key}")
                elif c.get(field) != want:
                    fails.append(f"{cid}.{field}={c.get(field)} != {want}")

    # ---- trace ----
    if tool == "trace_claim":
        if "found" in exp and res.get("found") != exp["found"]:
            fails.append(f"found={res.get('found')} != {exp['found']}")
        if exp.get("reaches_measured_source") and not res.get("reaches_measured_source"):
            fails.append("did not reach a measured source")
        if "measured_endpoint_includes" in exp:
            eps = [e.get("id") for e in res.get("measured_endpoints", [])]
            if exp["measured_endpoint_includes"] not in eps:
                fails.append(f"measured endpoints {eps} lack {exp['measured_endpoint_includes']}")
        if "trace_includes_to_id" in exp:
            tos = [s["to"]["id"] for s in res.get("trace", [])]
            if exp["trace_includes_to_id"] not in tos:
                fails.append(f"trace {tos} lacks {exp['trace_includes_to_id']}")
        if exp.get("has_inherited_assumption") and not res.get("inherited_assumptions"):
            fails.append("no inherited-assumption step found")

    # ---- contradictions ----
    if "must_include_pair" in exp:
        want = set(exp["must_include_pair"])
        found = False
        for con in res.get("contradictions", []):
            pair = {con["from"].get("id"), con["to"].get("id")}
            if want.issubset(pair):
                found = True
                break
        if not found:
            got = [{c["from"].get("id"), c["to"].get("id")} for c in res.get("contradictions", [])]
            fails.append(f"contradiction pair {want} not found (got {got})")

    # ---- datasets ----
    if exp.get("each_has_limitations"):
        for d in res.get("datasets", []):
            if "measurement_limitations" not in d:
                fails.append(f"dataset {d.get('id')} missing measurement_limitations")

    # ---- status ----
    if "reviewed_experiment_includes" in exp:
        rev = [r.get("id") for r in res.get("reviewed_conclusions", [])]
        if exp["reviewed_experiment_includes"] not in rev:
            fails.append(f"reviewed {rev} lacks {exp['reviewed_experiment_includes']}")
    if "running_includes" in exp:
        run = [r.get("id") for r in res.get("running_no_verdict", [])]
        if exp["running_includes"] not in run:
            fails.append(f"running {run} lacks {exp['running_includes']}")
    if "not_running_includes" in exp:
        run = [r.get("id") for r in res.get("running_no_verdict", [])]
        if exp["not_running_includes"] in run:
            fails.append(f"{exp['not_running_includes']} wrongly reported running (should be settled)")
    if exp.get("running_carry_no_verdict"):
        for r in res.get("running_no_verdict", []):
            if r.get("verdict") is not None:
                fails.append(f"running exp {r.get('id')} carries a verdict")

    # ---- context package ----
    if tool == "get_research_context":
        budget = res.get("token_budget", 0)
        used = res.get("approx_tokens_used", 0)
        if "within_budget_factor" in exp and used > budget * exp["within_budget_factor"]:
            fails.append(f"used {used} tokens > budget {budget} x {exp['within_budget_factor']}")
        if "nonempty_sections_min" in exp:
            ne = sum(1 for v in res.get("sections", {}).values() if v)
            if ne < exp["nonempty_sections_min"]:
                fails.append(f"only {ne} nonempty sections < {exp['nonempty_sections_min']}")
        if exp.get("has_contradictions") and not res.get("sections", {}).get("contradictions"):
            fails.append("context package has no contradictions section content")

    return (not fails), fails


def main():
    with open(BENCH) as f:
        bench = json.load(f)
    questions = bench["questions"]
    npass = 0
    cat_tot = {}
    cat_pass = {}
    failures = []
    for q in questions:
        cat = q["category"]
        cat_tot[cat] = cat_tot.get(cat, 0) + 1
        try:
            res = TOOL_FN[q["tool"]](q["args"])
            ok, fails = check(q, res)
        except Exception as e:  # noqa: BLE001
            ok, fails = False, [f"EXCEPTION: {e!r}"]
        if ok:
            npass += 1
            cat_pass[cat] = cat_pass.get(cat, 0) + 1
            print(f"PASS {q['id']:4s} [{cat:22s}] {q['tool']}")
        else:
            failures.append((q["id"], cat, fails))
            print(f"FAIL {q['id']:4s} [{cat:22s}] {q['tool']}: {'; '.join(fails)}")

    total = len(questions)
    print("\n" + "=" * 70)
    print(f"ORKB benchmark: {npass}/{total} passed ({100.0*npass/total:.1f}%)")
    print("by category:")
    for cat in sorted(cat_tot):
        print(f"  {cat:24s} {cat_pass.get(cat,0)}/{cat_tot[cat]}")
    if failures:
        print("\nFAILURES:")
        for qid, cat, fails in failures:
            print(f"  {qid} [{cat}]: {'; '.join(fails)}")
    print("=" * 70)
    return 0 if npass == total else 1


if __name__ == "__main__":
    sys.exit(main())
