# FIG 1 — Project map / research funnel

**What it shows:** the whole program on one page. The mission sits at the top; five
research branches hang off it; each leaf is color-coded by its *reviewed* outcome.
Grounded in the committed record of 2026-11-28 (`RECON_SCOREBOARD.md`,
`MORNING_REPORT_2026-11-28.md`, `claims_to_register.json`).

**One takeaway:** reconstruction *works where a specimen's measured functional
parameters are in hand* (SynPhys efficacy; R2 tracked tuning geometry) and *fails
where only anatomy / type priors / intrinsic biophysics are available* (worm
count-connectome, CPG wiring, individual biophysics). Identity lives in the
functional geometry, not the intrinsic excitability.

> Renders inline in GitHub and VS Code (Markdown Preview Mermaid support).

```mermaid
flowchart TD
    M["<b>MISSION</b><br/>Faithfully reconstruct real neural systems"]:::mission

    M --> WORM["<b>Worm</b><br/>structure &rarr; function"]:::hdr
    M --> SYN["<b>SynPhys</b><br/>measured physiology"]:::hdr
    M --> INDIV["<b>Individual specificity</b><br/>(R2)"]:::hdr
    M --> BIO["<b>Single-neuron</b><br/>biophysics"]:::hdr
    M --> CPG["<b>CPG connectome</b><br/>(B3)"]:::hdr

    WORM --> W1["Count-connectome<br/>wiring &asymp; random on function<br/><b>NEGATIVE</b>"]:::red
    WORM --> W2["Per-edge measured efficacy<br/>#1 lever &middot; no open archive<br/><b>HELD / owner-gated</b>"]:::gray

    SYN --> S1["Measured STP recovery (R4a / B2)<br/>withheld regime reconstructed<br/><b>BOUNDED POSITIVE</b>"]:::green

    INDIV --> R2a["HD tuning fingerprint re-ID (R2)<br/>5 subjects &middot; DANDI:001676<br/><b>CONFIRMED (within-dataset)</b>"]:::green
    R2a --> R2b["Scope: identity PERSISTENCE,<br/>first-in-series &middot; 1 dataset/region/modality<br/><b>BOUNDED</b>"]:::yellow
    R2a --> R2c["Cross-dataset R2 &middot; DANDI:001431 &middot; TESTED<br/>ephys / V1 / orientation &middot; identity rate-carried<br/>shape-beyond-rate fails floor (~1.6-2.0&times;)<br/><b>NOT GENERAL (rate-carried)</b>"]:::red

    BIO --> B1b["Model-class all-active vs AdEx (B1b / R1)<br/>reconstructs cell TYPE / dynamics<br/><b>CONFIRMED</b>"]:::green
    B1b --> B2["Protocol-specific<br/>B2 does-not-generalize cross-protocol<br/><b>BOUNDED</b>"]:::yellow
    BIO --> B1["Individual biophysics (B1 / B1c)<br/>own-fit ties within-type donor once matched<br/><b>NEGATIVE (both model levels)</b>"]:::red

    CPG --> C1["Textbook wiring vs shuffled-connectome null<br/>fails the null (47% tie/beat)<br/><b>NEGATIVE (within-readout)</b>"]:::red

    classDef mission fill:#1a1a19,color:#ffffff,stroke:#000000,stroke-width:2px;
    classDef hdr fill:#eef4fb,color:#0b0b0b,stroke:#2a78d6,stroke-width:1.5px;
    classDef green fill:#0ca30c,color:#ffffff,stroke:#097a09,stroke-width:1px;
    classDef yellow fill:#fab219,color:#0b0b0b,stroke:#c98500,stroke-width:1px;
    classDef red fill:#d03b3b,color:#ffffff,stroke:#a12d2d,stroke-width:1px;
    classDef gray fill:#9a9992,color:#ffffff,stroke:#6f6e68,stroke-width:1px;
```

### Legend (color = reviewed outcome)

| Color | Meaning | Nodes |
|---|---|---|
| 🟩 **GREEN** | confirmed positive (reviewed) | R2 individual-specificity (within-dataset); B2/R4a SynPhys recovery; B1b model-class |
| 🟨 **YELLOW** | bounded / partial | B1b protocol-specific (B2); R2 first-in-series scope |
| 🟥 **RED** | negative / no-go (preserved) | B1 / B1c individual biophysics; B3 CPG connectome; worm count-connectome; cross-dataset R2 (001431) = NOT general / rate-carried |
| ⬜ **GRAY** | held / future | worm per-edge efficacy; *C. elegans* longitudinal |

**Honesty guardrails:** R2 = identity **persistence** (a necessary condition), within
one dataset (001676) **only** — **not** reconstruction, identity, or consciousness. The
**cross-dataset generality test (001431, ephys/V1) was run and did NOT confirm**: cross-day
identity is mainly **rate-carried**, shape-beyond-rate fails the floor — recorded as a
**preserved negative**, blanket "general" is not supported. B1b is **model-class** and
**protocol-specific**. Negatives are kept as negatives, not deleted.
