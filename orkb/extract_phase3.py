#!/usr/bin/env python3
"""ORKB Phase-3 corpus EXTRACTOR (stage A — runs where the full corpus lives, e.g. .22).

Parses the OBRI research corpus into a single content-hashed manifest JSON (no DB touched here).
Stage B (`ingest_phase3.py`, runs on .20) loads the manifest idempotently into the live `orkb` DB.

Evidence discipline (owner, binding):
  - Claims come ONLY from structured sources: the SCOREBOARD table cells, declared research-note
    verdicts, and review verdicts. Prose is indexed as `document` rows, NOT turned into claims.
  - provenance_type / evidence_class / polarity are READ from the source cells/fields, never invented.
  - Running experiments carry NO verdict (status 'running'/'in-flight' -> verdict NULL, polarity
    inconclusive/unknown). Nothing preliminary is promoted to validated.

EXCLUDED (never ingested): the ~27k tool-agent JSON artifacts and all multi-TB NWB/EM bulk data.

Usage:  ORKB_CORPUS=. python3 extract_phase3.py  ->  orkb/phase3_manifest.json
"""
from __future__ import annotations
import hashlib, json, os, re, subprocess, sys
from pathlib import Path

CORPUS = Path(os.environ.get("ORKB_CORPUS", ".")).resolve()
HERE = Path(__file__).resolve().parent
OUT = Path(os.environ.get("ORKB_MANIFEST", HERE / "phase3_manifest.json"))
MEMDIR = Path(os.path.expanduser("~/.claude/projects/-data3/memory"))
EXCERPT = 4000  # chars of leading body kept for full-text recall (metadata+excerpt, not bulk)


def content_hash(obj) -> str:
    pre = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
    return "sha256:" + hashlib.sha256(pre).hexdigest()[:16]


def git_commit() -> str:
    try:
        return subprocess.check_output(["git", "-C", str(CORPUS), "rev-parse", "--short", "HEAD"],
                                       text=True).strip()
    except Exception:
        return "unknown"


COMMIT = git_commit()


def slug(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-")[:90]


# vendored / build / VCS dirs that `rglob('*.md')` would otherwise sweep in — NOT OBRI content.
EXCLUDE_SEGMENTS = ("/venv", "/venv310", "site-packages", "node_modules", "/.git/",
                    "/external/", "dist-info", "/build/", "/.tox/", "/__pycache__/")


def is_excluded(path: str) -> bool:
    return any(seg in path for seg in EXCLUDE_SEGMENTS)


def rel(p: Path) -> str:
    try:
        return str(p.relative_to(CORPUS))
    except ValueError:
        return str(p)


def first_h1(text: str) -> str | None:
    for line in text.splitlines():
        m = re.match(r"#\s+(.*)", line.strip())
        if m:
            return m.group(1).strip()
    return None


# --- evidence vocab mapping (reads source cells, maps to the closed enums) -------------------
EVC_ENUM = {"synthetic_validation", "held_out_biological_prediction",
            "cross_session_biological_generalization", "causal", "qualification"}


def map_evidence(raw: str | None):
    """(provenance_type, evidence_class) from a scoreboard/ note evidence token. Conservative."""
    if not raw:
        return "INFERRED", None
    t = raw.strip().lower()
    # scoreboard short codes + note long forms
    if "sv" == t or "synthetic" in t or "simulator" in t:
        return "MODEL-PREDICTED", "synthetic_validation"
    if "hobp" in t or "held_out_biological" in t or "held-out biolog" in t or "held-out caus" in t:
        return "MEASURED", "held_out_biological_prediction"
    if "causal" in t:
        return "MEASURED", "causal"
    if "cross_session" in t or "cross-session" in t:
        return "MEASURED", "cross_session_biological_generalization"
    if "mbv" in t or "mechanistic biological" in t:
        return "MEASURED", "causal"
    if "qualif" in t or "literature" in t or "prior" in t:
        return "LITERATURE-INTERPRETED", "qualification"
    if "failed" in t or "unresolved" in t or "unknown" in t:
        return "INFERRED", None
    return "INFERRED", None


def map_polarity(status: str | None) -> tuple[str, str | None]:
    """(polarity, experiment_verdict-or-None). Running/in-flight -> NO verdict (NULL)."""
    if not status:
        return "unknown", None
    s = status.strip().lower()
    if any(k in s for k in ("running", "in-flight", "in progress", "in-progress", "frozen", "pending run")):
        return "inconclusive", None  # verdict NULL — not drawn
    if "fail" in s or "falsif" in s or "no help" in s or "negative" in s or "no-go" in s:
        return "negative", "negative"
    if any(k in s for k in ("confirm", "demonstrat", "positive", "survive", "pass",
                             "stands", "result stand", "results stand", "holds", "valid-pos")):
        return "positive", "positive"
    if "mixed" in s or "partial" in s:
        return "mixed", "mixed"
    if "unresolved" in s or "null" in s or "inconclusive" in s or "stimulus-limited" in s:
        return "inconclusive", "inconclusive"
    return "unknown", None


def clean_cell(c: str) -> str:
    return re.sub(r"\*\*|`", "", c).strip()


# ---------------------------------------------------------------------------
# 1) SCOREBOARD table -> claims (one per experiment row; cells read verbatim)
# ---------------------------------------------------------------------------
def extract_scoreboard():
    p = CORPUS / "docs/SCOREBOARD.md"
    claims = []
    if not p.exists():
        return claims
    # SCOREBOARD has two table layouts, both `| exp | ... | evidence | status |`:
    #   9-col: exp|hypothesis|reference|modality|E1|E2|E3|evidence|status
    #   6-col: exp|question|reference|result|evidence|status   (the bulk of the board)
    # Layout-agnostic: exp=cells[0], desc=cells[1], evidence=cells[-2], status=cells[-1],
    # result = the columns in between. Header/separator rows skipped.
    rows = [l for l in p.read_text().splitlines() if l.lstrip().startswith("|")]
    seen_ids = set()
    for line in rows:
        cells = [clean_cell(c) for c in line.strip().strip("|").split("|")]
        if len(cells) < 6:
            continue
        exp, hyp = cells[0], cells[1]
        evidence, status = cells[-2], cells[-1]
        result_cells = cells[2:-2]
        if exp.lower() in ("exp", "") or set(exp) <= set("-: ") or hyp.lower() in ("hypothesis", "question"):
            continue  # header / separator
        cid = "CLM-SB-" + slug(exp)
        if cid in seen_ids:  # a board id can recur across sub-tables; keep the first
            continue
        seen_ids.add(cid)
        prov, evc = map_evidence(evidence)
        polarity, _verdict = map_polarity(status)
        result_bits = " · ".join(x for x in result_cells if x and x not in ("—", "n/a", "-", "--", ""))
        statement = f"[{exp}] {hyp} → {result_bits} (evidence={evidence}; status={status})"
        rec = {
            "exp": exp, "hypothesis": hyp, "result": result_bits,
            "evidence_raw": evidence, "status_raw": status,
            "provenance_type": prov, "evidence_class": evc, "polarity": polarity,
            "statement": statement[:2000],
        }
        claims.append({
            "id": cid,
            "statement": rec["statement"],
            "maybe_experiment_id": exp if exp.startswith("EXP-") else None,
            "provenance_type": prov, "evidence_class": evc, "polarity": polarity,
            "maturity": "preliminary", "review_status": "not_reviewed",
            "source": {"path": "docs/SCOREBOARD.md", "locator": f"row:{exp}", "commit": COMMIT},
            "content_hash": content_hash(rec),
        })
    return claims


# ---------------------------------------------------------------------------
# 2) PROSE corpus -> document rows (full-text metadata + excerpt; NOT claims)
# ---------------------------------------------------------------------------
def _exp_from_path(p: Path) -> str | None:
    for part in p.parts:
        if part.startswith("EXP-"):
            return part.replace("_REVIEW", "")
    # fallback: filename prefix before _REVIEW/_RESULTS/... -> candidate EXP-<PREFIX>
    # (loader resolves against existing experiments; unmatched -> NULL)
    stem = p.stem
    m = re.match(r"([A-Z0-9]+(?:[0-9][A-Za-z]?)?)[_-](REVIEW|RESULTS?|RESULT|QUAL|ACCESS|PREREG|DESIGN)",
                 stem, re.I)
    if m:
        return "EXP-" + m.group(1).upper()
    return None


def _doc_record(p: Path, doc_type: str, source_dataset: str, title=None, summary=None):
    try:
        text = p.read_text(errors="replace")
    except Exception:
        return None
    title = title or first_h1(text) or p.stem
    summary = summary if summary is not None else text[:EXCERPT]
    base = {"path": rel(p), "doc_type": doc_type, "title": title, "summary": summary}
    return {
        "id": "DOC-" + slug(rel(p)),
        "path": rel(p),
        "title": title[:500],
        "doc_type": doc_type,
        "experiment_id": _exp_from_path(p),
        "summary_text": (title + "\n" + summary)[:EXCERPT],
        "source_dataset": source_dataset,
        "commit_hash": COMMIT,
        "content_hash": content_hash(base),
    }


def extract_documents():
    docs = []
    seen = set()

    def add(p: Path, doc_type, source_dataset, title=None, summary=None):
        rp = rel(p)
        if rp in seen:
            return
        r = _doc_record(p, doc_type, source_dataset, title, summary)
        if r:
            docs.append(r)
            seen.add(rp)

    # research notes
    for p in sorted((CORPUS / "docs/research").glob("*.md")):
        if "REVIEW" in p.name:
            continue
        add(p, "research_note", "docs/research")
    # decision docs (top-level docs that are decisions / logs / top PRDs)
    for p in sorted((CORPUS / "docs").glob("*.md")):
        name = p.name.upper()
        if "DECISION" in name or "DECISION_LOG" in name or name.startswith("PRD") or "SCOREBOARD" in name:
            add(p, "decision" if "DECISION" in name else "research_note", "docs")
    # dataset-inspection docs
    dsdir = CORPUS / "experiments/EXP-WORM/datasets"
    for p in sorted(dsdir.glob("*.md")):
        add(p, "dataset_inspection", "EXP-WORM/datasets")
    # experiment-dir notes (exclude reviews — handled separately — and vendored/build dirs)
    for p in sorted((CORPUS / "experiments").rglob("*.md")):
        if "REVIEW" in p.name or is_excluded(rel(p)):
            continue
        add(p, "experiment_note", "experiments")
    # agent memories
    if MEMDIR.exists():
        for p in sorted(MEMDIR.glob("*.md")):
            text = p.read_text(errors="replace")
            m = re.search(r'^description:\s*"?(.*?)"?\s*$', text, re.M)
            nm = re.search(r"^name:\s*(.*)$", text, re.M)
            add(p, "memory", "agent_memory",
                title=(nm.group(1).strip() if nm else p.stem),
                summary=(m.group(1).strip() if m else text[:EXCERPT]))
    return docs


# ---------------------------------------------------------------------------
# 3) REVIEWS -> review rows (verdict parsed from '## VERDICT:' / central-claim)
# ---------------------------------------------------------------------------
REVIEWER_RE = re.compile(r"\*\*Reviewer role:\*\*\s*(.+)", re.I)
# verdict markers tried in order; first hit wins (faithful to the reviewer's own wording)
VERDICT_PATTERNS = [
    re.compile(r"^#{1,6}\s*(?:TOP-LINE\s+|SCOPE\s+|FINAL\s+)?VERDICT\s*[:\-]\s*(.+)$", re.M | re.I),
    re.compile(r"\*\*(?:TOP-LINE\s+|SCOPE\s+|FINAL\s+)?VERDICT:?\*\*\s*[:\-]?\s*(.+)", re.I),
    re.compile(r"\*\*(?:TOP-LINE\s+|SCOPE\s+|FINAL\s+)?VERDICT:\s*(.+?)\*\*", re.I),
    re.compile(r"^#{1,6}\s*Bottom line\s*\n+\s*(.+)$", re.M | re.I),
]


def parse_verdict(text: str):
    for rx in VERDICT_PATTERNS:
        m = rx.search(text)
        if m:
            v = re.sub(r"\*\*|`", "", m.group(1)).strip()
            if v:
                return v[:300]
    return None


def extract_reviews():
    reviews = []
    review_files = sorted(set((CORPUS / "experiments").rglob("*REVIEW*.md")) |
                          set((CORPUS / "docs").rglob("*REVIEW*.md")))
    for p in review_files:
        text = p.read_text(errors="replace")
        verdict = parse_verdict(text)
        rm = REVIEWER_RE.search(text)
        reviewer = (re.split(r"[.·]", rm.group(1))[0].strip()[:200]) if rm else "independent review"
        exp = _exp_from_path(p) or _exp_from_path(p.parent)
        base = {"path": rel(p), "verdict": verdict, "reviewer": reviewer}
        reviews.append({
            "id": "REV-" + slug(rel(p)),
            "experiment_id": exp,
            "verdict": verdict or "(verdict not parsed — see artifact)",
            "reviewer": reviewer,
            "artifact_path": rel(p),
            "content_hash": content_hash(base),
            "commit": COMMIT,
        })
    return reviews


# ---------------------------------------------------------------------------
# 4) result_*.json -> measurements (+ experiment source_ref). Conservative.
# ---------------------------------------------------------------------------
def _flat_metrics(obj, prefix=""):
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                out.append((f"{prefix}{k}", float(v)))
            elif isinstance(v, dict) and prefix.count(".") < 2:
                out.extend(_flat_metrics(v, f"{prefix}{k}."))
    return out


def extract_measurements():
    meas = []
    files = list((CORPUS / "experiments").rglob("result_*.json")) + \
            list((CORPUS / "benchmark").glob("result_*.json"))
    for p in sorted(set(files)):
        if is_excluded(rel(p)):
            continue
        try:
            d = json.load(open(p))
        except Exception:
            continue
        if not isinstance(d, dict):
            continue
        exp = d.get("experiment") or _exp_from_path(p)
        # prefer a declared scores/primary_metric block; cap to avoid bulk
        src = {}
        for key in ("scores", "primary_metric", "headline", "decisive_comparisons"):
            if isinstance(d.get(key), dict):
                src.update({f"{key}.{k}": v for k, v in d[key].items()})
        metrics = _flat_metrics(src)[:12] or _flat_metrics(d)[:8]
        for name, val in metrics:
            base = {"exp": exp, "metric": name, "value": val, "path": rel(p)}
            meas.append({"experiment_id": exp, "metric_name": name[:200], "value": val,
                         "baseline": None, "source_path": rel(p), "commit": COMMIT,
                         "content_hash": content_hash(base)})
        # always record the result file as provenance on its experiment
        meas.append({"experiment_id": exp, "metric_name": "__source_file__", "value": None,
                     "baseline": str(d.get("verdict"))[:200] if d.get("verdict") else None,
                     "source_path": rel(p), "commit": COMMIT,
                     "content_hash": content_hash({"srcfile": rel(p)})})
    return meas


# ---------------------------------------------------------------------------
# 5) experiment stubs for every on-disk EXP-* dir (registry rows win on conflict)
# ---------------------------------------------------------------------------
def extract_experiment_stubs():
    stubs = []
    for d in sorted((CORPUS / "experiments").glob("EXP-*")):
        if not d.is_dir():
            continue
        eid = d.name.replace("_REVIEW", "")
        # title from a README / main md H1 if present
        title = None
        for cand in list(d.glob("README*.md")) + sorted(d.glob("*.md"))[:1]:
            title = first_h1(cand.read_text(errors="replace"))
            if title:
                break
        base = {"id": eid, "title": title or eid}
        stubs.append({"id": eid, "title": (title or eid)[:500], "status": "on_disk",
                      "source_dataset": "ON_DISK", "source_path": rel(d),
                      "commit": COMMIT, "content_hash": content_hash(base)})
    # dedup by id (a dir and its _REVIEW map to the same eid)
    uniq = {}
    for s in stubs:
        uniq.setdefault(s["id"], s)
    return list(uniq.values())


def main():
    manifest = {
        "generated_at": __import__("datetime").datetime.utcnow().isoformat() + "Z",
        "corpus_root": str(CORPUS),
        "corpus_commit": COMMIT,
        "excluded": "27k tool-agent JSON artifacts + multi-TB NWB/EM bulk data (metadata+claims only)",
        "experiment_stubs": extract_experiment_stubs(),
        "scoreboard_claims": extract_scoreboard(),
        "documents": extract_documents(),
        "reviews": extract_reviews(),
        "measurements": extract_measurements(),
    }
    OUT.write_text(json.dumps(manifest, indent=1))
    summ = {k: (len(v) if isinstance(v, list) else v) for k, v in manifest.items()}
    print("EXTRACT OK ->", OUT)
    print(json.dumps(summ, indent=2))


if __name__ == "__main__":
    main()
