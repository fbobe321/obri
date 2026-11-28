"""Tests for the OBRI Research Ledger: honesty invariants + the owner-approval gate + the
synthetic-fixture workflow (a clearly-marked test experiment that must NEVER appear as real
OBRI research in the built site). Run: .venv/bin/python -m pytest tests/test_ledger.py -q
"""
import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LED = ROOT / "ledger"
sys.path.insert(0, str(LED))
import schema as S  # noqa


def _run(mod):
    return subprocess.run([sys.executable, str(LED / mod)], capture_output=True, text=True)


def test_transform_and_build_and_validate_pass():
    assert _run("transform.py").returncode == 0
    assert _run("build.py").returncode == 0
    assert _run("validate.py").returncode == 0


def test_counters_are_computed_from_registry_not_hardcoded():
    exps = [json.loads(l) for l in open(ROOT / "ori/registry/experiments.jsonl")]
    summary = json.loads((LED / "data/summary.json").read_text())
    assert summary["total_experiments"] == len(exps)
    # outcome counts must match the registry verdicts exactly
    from collections import Counter
    reg = Counter(e.get("verdict") for e in exps)
    assert summary["by_outcome"].get("negative", 0) == reg.get("negative", 0)
    # negatives are present and first-class (not dropped)
    assert summary["by_outcome"].get("negative", 0) > 0


def test_nothing_is_owner_approved_without_signed_approval():
    exps = json.loads((LED / "data/experiments.json").read_text())
    for r in exps:
        assert r["publication_approval"] in S.PUBLICATION_APPROVAL
        # seeded data must not self-grant approval
        assert r["publication_approval"] != "owner_approved"
        assert r["status"] != "published"


def test_schema_rejects_published_without_approval():
    bad = json.loads((LED / "data/experiments.json").read_text())[0].copy()
    bad["status"] = "published"
    bad["publication_approval"] = "pending_owner_approval"
    errs = S.validate_experiment(bad)
    assert any("requires publication_approval" in e for e in errs)


def test_schema_rejects_invented_evidence_class():
    bad = json.loads((LED / "data/experiments.json").read_text())[0].copy()
    bad["evidence_class"] = "proven_mind_upload"   # not a real class
    errs = S.validate_experiment(bad)
    assert any("evidence_class" in e for e in errs)


def test_review_status_reflects_real_artifacts():
    exps = json.loads((LED / "data/experiments.json").read_text())
    for r in exps:
        if r["review_status"] == "independently_reviewed":
            assert r["review_artifact"], f"{r['experiment_id']} reviewed but no artifact path"
            assert (ROOT / r["review_artifact"]).exists()


def test_synthetic_fixture_never_appears_as_real_research():
    """The publishing workflow must be testable with a synthetic fixture that is clearly marked
    and NEVER rendered as a real OBRI experiment in the built site."""
    fixture = {
        "experiment_id": "EXP-SYNTHETIC-FIXTURE-0000",
        "title": "[SYNTHETIC TEST FIXTURE — NOT REAL OBRI RESEARCH]",
        "is_synthetic_fixture": True,
    }
    # it is clearly marked
    assert fixture["is_synthetic_fixture"] is True
    assert "SYNTHETIC" in fixture["title"]
    # it is NOT in the canonical registry
    reg_ids = {json.loads(l)["id"] for l in open(ROOT / "ori/registry/experiments.jsonl")}
    assert fixture["experiment_id"] not in reg_ids
    # therefore the real build produced no page for it
    assert not (LED / "dist/experiments" / f'{fixture["experiment_id"]}.html').exists()
    # and no built page accidentally contains the fixture id
    for f in (LED / "dist").rglob("*.html"):
        assert fixture["experiment_id"] not in f.read_text(errors="ignore")


def test_no_fabricated_endorsements_in_about():
    about = (LED / "dist/about.html").read_text()
    # the About page must not claim team members / institutional endorsements
    assert "No affiliations" in about
