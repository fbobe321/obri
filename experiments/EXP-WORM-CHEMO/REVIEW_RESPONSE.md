# EXP-WORM-CHEMO — independent design review + response (2026-11-26)

**Independent adversarial review verdict: CHANGES-REQUIRED** (no fatal/false-positive flaw; the matched-random degree-preserving null correctly guards the main false-positive path — a 2-param connectome beating the 24×165-param sensory regression by lower variance rather than structure). Blocking issues were about interpretability of a positive and soundness of "beyond first-hop." All applied (design rev2):

| # | Reviewer point | Resolution |
|---|---|---|
| 1 (key) | Raw per-(animal,stim) Spearman is dominated by the shared stimulus-tuning profile; stimuli×neurons aren't independent; 13 animals underpowered | Added **stimulus-mean-residualized, per-animal co-primary** metric (isolates the connectome's unique contribution); CI unit = **animal-level bootstrap**; "beyond sensory drive" GO requires the residualized metric, not raw. |
| 2 | GO averaged males (herm connectome mismatch) despite "male arm exploratory" | **Herm-only is PRIMARY** (test n=7); α/w_gj fit on herm-train only; male arm secondary/exploratory, reported separately, never pooled. |
| 3 | First-hop set amphid-only; OP50→NSM and other direct sensors scored downstream | Added **NSM** to first-hop (26); pre-registered **sensitivity analysis** on `downstream_core` (163→141, dropping 22 non-chemo gas/mechano/thermo sensory). Positive must survive it. |
| 4 | Leakage design-clean but UNENFORCED (no fit script yet); panel defined over all animals incl. test | GO gate now includes **independent review of the fit/eval script**; scored panel redefined on **train union only**. |
| minor | Make the rank-1/global-mode null explicit | Added **rank-1/global-mode null** to the baseline suite. |

**Honesty: PASS** (reviewer) — invariants strong; bounded-negative genuinely pre-registered → B1; the "beyond sensory drive" claim is only honest once #1 + #3 are in place (now applied).

**Position:** design rev2 frozen. **Still GATED** — the fit/eval script must be written and independently reviewed (#4) before any run. That script (train-only stim-mean, train-only α/w_gj, train-only sensory regression, residualized + raw metrics, animal bootstrap, all 5 baselines, sensitivity pass) is the next CPU pull; its review is the final gate before the minutes-scale fit on the fleet.
