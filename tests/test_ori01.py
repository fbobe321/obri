"""Tests for the ORI01 bounded qualification pilot (ori/ package).

Asserts the integrity the PRD requires:
  * registries are valid JSONL and parse
  * every experiment record carries a valid evidence_class from the allowed set
  * no literature record has fabricated metadata (verified => source_api +
    retrieval timestamp + content_hash; unverified => explicitly flagged, no
    invented title/authors)
  * the benchmark eval set's ground-truth ids all exist in the registries
  * retrieval returns the ground-truth record for at least the duplicate-
    detection cases

Run:  .venv/bin/python -m pytest tests/test_ori01.py -q
"""

import json
import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REG = os.path.join(ROOT, "ori", "registry")
BENCH = os.path.join(ROOT, "ori", "benchmark")

from ori.provenance import EVIDENCE_CLASSES, VERDICTS, content_hash  # noqa: E402


def _load_jsonl(path):
    assert os.path.exists(path), f"missing registry file: {path}"
    records = []
    with open(path) as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as e:
                pytest.fail(f"{path}:{i} is not valid JSON: {e}")
    assert records, f"{path} is empty"
    return records


@pytest.fixture(scope="module")
def experiments():
    return _load_jsonl(os.path.join(REG, "experiments.jsonl"))


@pytest.fixture(scope="module")
def findings():
    return _load_jsonl(os.path.join(REG, "findings.jsonl"))


@pytest.fixture(scope="module")
def literature():
    return _load_jsonl(os.path.join(REG, "literature.jsonl"))


# ---------------------------------------------------------------- registries
def test_experiments_parse_and_have_required_fields(experiments):
    required = {"id", "title", "question", "datasets", "method_summary",
                "primary_metric", "evidence_class", "verdict", "key_limitation",
                "source_paths", "content_hash"}
    ids = set()
    for r in experiments:
        assert required <= set(r), f"{r.get('id')} missing {required - set(r)}"
        assert r["id"] not in ids, f"duplicate experiment id {r['id']}"
        ids.add(r["id"])


def test_every_experiment_has_valid_evidence_class(experiments):
    for r in experiments:
        assert r["evidence_class"] in EVIDENCE_CLASSES, \
            f"{r['id']} has invalid evidence_class {r['evidence_class']!r}"
        assert r["verdict"] in VERDICTS, \
            f"{r['id']} has invalid verdict {r['verdict']!r}"


def test_experiment_source_paths_exist(experiments):
    for r in experiments:
        assert r["source_paths"], f"{r['id']} has no source_paths"
        for p in r["source_paths"]:
            assert os.path.exists(os.path.join(ROOT, p)), \
                f"{r['id']} cites non-existent source path {p}"


def test_experiment_content_hash_matches(experiments):
    # content_hash must be reproducible from the record (no silent drift)
    for r in experiments:
        recomputed = content_hash({k: r[k] for k in r if k != "content_hash"})
        assert recomputed == r["content_hash"], \
            f"{r['id']} content_hash drift: {r['content_hash']} != {recomputed}"


def test_findings_link_to_existing_experiments(experiments, findings):
    exp_ids = {r["id"] for r in experiments}
    for f in findings:
        assert f["evidence_class"] in EVIDENCE_CLASSES, f["id"]
        assert f["polarity"] in VERDICTS, f["id"]
        assert f["experiment_id"] in exp_ids, \
            f"finding {f['id']} links to unknown experiment {f['experiment_id']}"


def test_negative_results_are_preserved(findings):
    # the pilot must keep informative negatives as first-class entries
    polarities = {f["polarity"] for f in findings}
    assert "negative" in polarities, "no negative findings preserved"
    # the C. elegans falsified-twin negative must be present (named in the PRD)
    ids = {f["id"] for f in findings}
    assert "F-CELEGANS01-FALSIFIED" in ids


# --------------------------------------------------------------- literature
def test_literature_no_fabricated_metadata(literature):
    for r in literature:
        assert r["status"] in ("verified", "unverified"), r.get("id")
        if r["status"] == "verified":
            # verified records MUST carry real provenance
            assert r.get("source_api"), f"{r['id']} verified but no source_api"
            assert r.get("retrieved_at"), f"{r['id']} verified but no timestamp"
            assert r.get("content_hash"), f"{r['id']} verified but no content_hash"
            assert r.get("title"), f"{r['id']} verified but no title"
        else:
            # unverified records MUST be explicitly flagged and carry NO invented
            # bibliographic metadata
            assert r.get("title") in (None, ""), \
                f"{r['id']} is unverified but has a title (possible fabrication)"
            assert not r.get("authors"), f"{r['id']} unverified but has authors"
            assert r.get("content_hash") is None, \
                f"{r['id']} unverified but has a content_hash"
            assert "note" in r, f"{r['id']} unverified but not annotated"


def test_literature_records_cite_obri_files(literature):
    # every external ref must be traceable to an OBRI file that uses it
    for r in literature:
        assert r.get("citing_files"), f"{r['id']} has no citing OBRI files"


def test_literature_verified_content_hash_matches(literature):
    for r in literature:
        if r["status"] != "verified":
            continue
        norm = {"title": r["title"], "authors": r["authors"], "year": r["year"],
                "venue": r["venue"], "metadata_type": r["metadata_type"],
                "license": r["license"] or None}
        assert content_hash(norm) == r["content_hash"], \
            f"{r['id']} literature content_hash drift"


# ---------------------------------------------------------------- benchmark
@pytest.fixture(scope="module")
def eval_set():
    return json.load(open(os.path.join(BENCH, "eval_set.json")))


def test_eval_ground_truth_ids_exist(experiments, findings, eval_set):
    known = {r["id"] for r in experiments} | {r["id"] for r in findings}
    for q in eval_set["questions"]:
        assert q["ground_truth"], f"{q['qid']} has empty ground_truth"
        for gid in q["ground_truth"]:
            assert gid in known, \
                f"{q['qid']} ground-truth id {gid} not in any registry"


def test_retrieval_surfaces_prior_work_for_duplicate_cases(eval_set):
    # the load-bearing capability: a proposed experiment matching prior OBRI work
    # must surface that prior work. Require a ground-truth hit in the top-5 for
    # EVERY duplicate_detection question (both retrievers).
    from ori.benchmark.retrieval import (BM25Retriever, TfidfRetriever,
                                         load_corpus, rank)
    ids, docs, _ = load_corpus()
    retrievers = {"bm25": BM25Retriever(docs), "tfidf": TfidfRetriever(docs)}
    dup = [q for q in eval_set["questions"] if q["type"] == "duplicate_detection"]
    assert dup, "no duplicate_detection questions in eval set"
    for name, r in retrievers.items():
        for q in dup:
            top5 = {rid for rid, _ in rank(r, q["question"], ids, k=5)}
            assert set(q["ground_truth"]) & top5, \
                f"{name} failed to surface prior work for {q['qid']} in top-5"
