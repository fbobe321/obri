# OBRI v0.1 — Clean-Room Reproducibility Verification Report

**Verifier:** OBRI v0.1 Reproducibility Verifier (independent clean-room pass)
**Date:** 2026-11-28
**Candidate:** `<clone>` @ branch `v0.1-staging` (commit `0b9c8e8`), a clean
delta over `github.com/fbobe321/obri`.
**Method:** Exported ONLY the shipped tree (`git archive v0.1-staging | tar -x`) to
`/tmp/obri_v01_cleanroom` — no `.git`, no uncommitted working state, no local infra. Built a
fresh virtualenv in `/tmp` and installed strictly from the repo's packaging. All numbers below
were produced in that throwaway environment on an ordinary CPU host (Python 3.12.3).

---

## TOP-LINE VERDICT

**An outside user/agent CAN reproduce the headline result without any private infrastructure.**

- The flagship reproducible demo installs from the shipped `pyproject.toml` and runs to a
  **PASS** with numbers **bit-identical** to the committed `results_demo.json`, using only
  `numpy` + `scipy` — no data download, no connectome, no GPU, no network, no private host.
- The evidence trace (claim → result doc → dataset manifest → public source) is **self-contained
  in the repo for the data/source hops**, with **one broken hop**: the cited commit hashes do
  **not** resolve in the shipped (squashed, 5-commit) history.
- Two **fixable stumbling blocks** were found — the README's secondary `pytest -q` quickstart
  **crashes** on a clean install, and one shipped VISUAL_PACK file leaks an absolute internal
  path. Neither blocks the demo.

---

## 1. Clean-room install — what actually worked

```bash
# (host note) python3-venv/ensurepip was unavailable on the test host, so `python -m venv`
# failed; `virtualenv` worked. This is a host-package issue, NOT a repo defect. The README's
# `python -m venv .venv` is correct on a normal host.
virtualenv /tmp/obri_v01_cleanroom/.venv
. /tmp/obri_v01_cleanroom/.venv/bin/activate
pip install -e ".[dev]"      # from the shipped pyproject.toml
```

**Result: SUCCESS.** Installed cleanly: `numpy-2.5.5, scipy-1.18.1, pyyaml-6.0.4,
pytest-9.2.0, psutil-7.2.2` (+ build deps). The only base runtime deps are `numpy>=1.24`,
`scipy>=1.10`, `pyyaml>=6.0`; dev extras add `pytest`, `psutil`. No pinned versions, no
network beyond PyPI, no compiled extensions. `requirements-track-b.txt` (NEURON) and
`requirements-track-d.txt` (torch/nibabel/h5py) are correctly **optional** and **not needed**
for the demo.

A deprecation warning (setuptools `license = {text=...}` table form, removed by 2027-02) is
emitted but harmless.

## 2. Demo reproduction — PASS (numbers bit-identical)

```bash
python experiments/EXP-REPRO-DEMO/run_demo.py      # fast config, seed 0, ~46 s
```

**RESULT: PASS** — reproduced the expected output≠internal dissociation. Reproduced vs.
committed `results_demo.json`:

| metric | committed | reproduced | match |
|---|---|---|---|
| T1 E1 output corr | 0.9476503640725045 | 0.9476503640725045 | identical |
| T1 E1 null corr | 0.0 | 0.0 | identical |
| T1 E2 functional corr | 0.8705908044509985 | 0.8705908044509985 | identical |
| T1 E3 W_corr | 0.6039445439672982 | 0.6039445439672982 | identical |
| T1 E3 tau_Ca rel_err | 0.6800670181444337 | 0.6800670181444337 | identical |
| T0 E1 output corr | 0.9953715478497284 | 0.9953715478497284 | identical |
| T0 E3 W_corr | 0.6421382660587972 | 0.6421382660587972 | identical |
| checks / result | all true / PASS | all true / PASS | identical |

Headline reproduced: held-out **output E1 ≈ 0.948** (null 0.000) while hidden-mechanism
**W_corr ≈ 0.604** → **output − internal gap ≈ 0.344**; the richer T0 measurement recovers
more of `W` (0.642), so the gap is a property of the measurement, not a broken fit. The
leakage guard passes. The script exits 0 and doubles as a regression check against explicit
thresholds (E1≥0.90, beats-null≥0.50, gap≥0.20).

Demo unit tests also pass:
```bash
python -m pytest experiments/EXP-REPRO-DEMO/test_repro_demo.py -q   # 4 passed
```

## 3. Evidence-trace test (agent-native provenance)

Traced one reviewed claim end-to-end using only shipped files. Chose
**`CLM-SYNPHYS-RECOVERY-RECON`** (reviewed, positive) from the claims registry
`experiments/data_acquisition/claims_to_register.json` (5 reviewed claims: 3 positive,
2 preserved negatives).

| hop | target | self-contained in repo? |
|---|---|---|
| claim → registry entry | `experiments/data_acquisition/claims_to_register.json` (statement, evidence_class, review_status, scope caveats) | YES |
| claim → result doc | `experiments/EXP-CIRCUIT-RECON/BENCHMARK_RESULT.md` (+ `DESIGN.md`, `frozen_manifest.json` committed) | YES — files present |
| result doc → commit | `commit_hash: c39e943` (and review commit `78f5cf1`) | **NO — unresolvable** |
| result doc → dataset manifest | Allen SynPhys → `data-manifests/allen_synphys.yaml` | YES (but by prose, see below) |
| manifest → public source | `https://allen-synphys.s3-us-west-2.amazonaws.com/synphys_r2.1_small.sqlite` + sha256 `7372499f…`; CC-BY; DOIs `10.1126/science.abj5861` (Campagnola 2022), `10.7554/eLife.37349` | YES |

**Conclusion: the trace is self-contained for the scientific/data hops, with two gaps:**

1. **Broken commit hop (the notable one).** The shipped branch is a **squashed 5-commit
   delta**, so every provenance commit hash the registry/scoreboard cites (`c39e943`,
   `78f5cf1`, `fab8b80`, `1187056`, `db5210f`, …) is from the internal `projectV` history and
   does **not** exist in the shipped repo — `git cat-file`/`git show` on them fails for an
   outside cloner. The claim→commit→diff audit path is therefore **dangling** in the public
   artifact. The claim→doc→manifest→public-source path is intact and sufficient to verify the
   data provenance; only the "pin the exact code revision" step is unverifiable.
2. **Prose, not path, linkage.** `BENCHMARK_RESULT.md` names "Allen SynPhys" /
   `synphys_r2.0_medium.sqlite` but does not hyperlink `data-manifests/allen_synphys.yaml`; the
   reader bridges it by name. Minor (there is also a cosmetic r2.0-vs-r2.1 version-string
   mismatch between the doc and the manifest). The claims registry itself is reachable from
   `docs/RELEASE_MANIFEST_v0.1.md` and `docs/VISUAL_PACK/BRIEFING.md`, but **not** from the
   stated entry-point path (`README.md` → `docs/SCOREBOARD.md`); a newcomer told to "start at
   the README" would not discover `claims_to_register.json` without grepping.

## 4. ORKB offline status

- **Readable/understandable offline: YES.** The schema (`orkb/schema.sql`), all ingestion/
  acceptance scripts, the service tools, and — most usefully — the **committed provenance-rich
  seed JSONs** (`orkb/seed/*.json`, e.g. `receptor_sign_pilot.json`,
  `*_primary_source.json`, `convergent_negative_scoped.json`) can be read and hand-queried
  offline. A human or agent can trace a claim through these seeds with no DB.
- **Runnable offline: NO.** Every executable ORKB path requires a **live PostgreSQL** on
  port 5440 via `psycopg2` (`orkb/demo.py`, `orkb/service/tools.py` / `trace_claim`,
  `test_trace_claim_provenance.py`). `psycopg2` is **not** in `pyproject`/requirements, there is
  **no SQLite/offline fallback**, and the only documented run target is the owner host
  (`orkb/README.md`: "Run (on .20)"; the provenance-trace test docstring: "on the LIVE .20
  corpus"). So the **agent-native trace via ORKB tooling cannot be executed by an outside
  user**; the equivalent manual trace via the committed JSON seeds + manifests **can**.
- **Documentation gap:** there is no "query ORKB offline / without the DB" story. The offline
  value (seed JSONs) exists but is not framed for a newcomer.

## 5. Private-infra independence

- **Demo + install path: fully independent — CONFIRMED.** `obri_rc/` (the demo's only project
  dependency) contains no filesystem paths, no network/socket/DB calls, no ``, no private
  hosts. The whole demo path is `numpy`+`scipy`+`pyyaml` from PyPI. No `.20`/`.22`/NAS/live-ORKB
  dependency anywhere in install or demo.
- **ORKB path: depends on owner infra (by design, documented).** References to host `.20`/`.22`
  appear in ORKB docstrings/READMEs as the owner-side DB host; this is outside the demo path and
  is disclosed. (Most `\.20`/`\.22` hits elsewhere are false positives inside DOIs like
  `10.1101/2024.09.22…`.)
- **One real leak to fix:** `docs/VISUAL_PACK/make_figures.py:22` and
  `docs/VISUAL_PACK/INDEX.md:6` hard-code the absolute internal interpreter path
  `python`. It is only a "Run with:" comment (not an import, not in
  the demo path), but it is a private absolute path that escaped the infra scrub, in a file the
  `RELEASE_MANIFEST` had marked "DEFER to Phase 2" yet which is present on the branch. Replace
  with `python` / a relative venv path before publishing.
- The `RELEASE_MANIFEST_v0.1.md` leak-gate (private LAN IPs, internal hostnames, non-standard
  Postgres port, home-dir/project-root absolute paths, NAS, owner email) reports 0 over the
  ADD/MODIFY set; the `make_figures.py` path above is a residual the gate did not cover.

## Newcomer stumbling blocks (prioritized)

1. **(Should fix) The README's own quickstart `pytest -q` CRASHES on a clean install.**
   README §Quickstart advertises `.venv/bin/python -m pytest -q` as the "fast suite (data tests
   skip)". It does **not** skip — it aborts with `INTERNALERROR` during **collection**. Root
   cause: ~22 files under `tests/` `exec_module()` an `experiments/*/exp_*.py` at import time,
   and several of those modules call bare `sys.exit(2)` when optional deps (`remfile`, `h5py`,
   `torch`, …) are missing (first offender: `tests/test_learn02.py` → `EXP-LEARN02/exp_learn02.py`).
   A `SystemExit` at import makes pytest abort the whole run (even `pytest --co` fails), so a
   fresh user who follows the README verbatim sees a crash, not a green suite. Fix: guard those
   imports with `pytest.importorskip` / `pytest.skip(..., allow_module_level=True)` instead of
   `sys.exit`. **Note:** this does not affect the demo — `EXP-REPRO-DEMO` and its test run clean
   in isolation; only the blanket `pytest -q` line is broken.
2. **(Minor)** `python -m venv` needs the host's `python3-venv` package; absent it, use
   `virtualenv`. Host issue, not a repo defect, but worth a README footnote.
3. **(Minor)** Claims registry (`claims_to_register.json`) is not linked from the README/
   SCOREBOARD entry path; the ORKB trace tooling needs a DB; cited commit hashes don't resolve
   in the shipped squashed history (see §3).

## Reproduction commands (copy-paste, verified)

```bash
git -C <repo> archive v0.1-staging | tar -x -C /tmp/obri_cr && cd /tmp/obri_cr
virtualenv .venv && . .venv/bin/activate      # or: python -m venv .venv (needs python3-venv)
pip install -e ".[dev]"
python experiments/EXP-REPRO-DEMO/run_demo.py                      # -> RESULT: PASS
python -m pytest experiments/EXP-REPRO-DEMO/test_repro_demo.py -q  # -> 4 passed
```

---

### Summary

| Check | Verdict |
|---|---|
| Fresh-env install from shipped packaging | PASS |
| Demo reproduces committed numbers | PASS (bit-identical) |
| Demo/install free of private infra | PASS |
| Evidence trace self-contained (data/source hops) | PASS |
| Evidence trace commit hop resolves in shipped repo | FAIL (squashed history) |
| ORKB understandable offline | PASS (seeds/code) |
| ORKB tooling runnable offline | FAIL (needs live Postgres; by design) |
| README `pytest -q` quickstart on clean install | FAIL (collection crash) |
| No private absolute-path leaks in shipped tree | FAIL (1: VISUAL_PACK/make_figures.py) |

**Bottom line: a newcomer CAN install, reproduce the flagship demo, and manually trace the
evidence to a public source with no private infrastructure. Before public release, fix the
`pytest -q` collection crash and the `...` path in VISUAL_PACK, and either ship the
provenance commit hashes in-history or stop citing unresolvable hashes.**
