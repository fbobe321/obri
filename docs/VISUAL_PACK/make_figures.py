#!/usr/bin/env python
"""
OBRI / Project V — VISUAL PACK figure generator (data figures -> PNG).

Renders FIG2 (what we learned), FIG3 (dataset landscape matrix),
FIG4 (campaign arc / timeline), FIG5 (where identity lives), FIG6 (frontier).
FIG1 (project map) is a Mermaid diagram shipped as FIG1_project_map.md.

Everything here is grounded in the committed record as of 2026-11-28:
  docs/MORNING_REPORT_2026-11-28.md, docs/RECON_SCOREBOARD.md,
  docs/DATA_SUFFICIENCY_MATRIX_2026-11-28.md, docs/ORKB_SYNC_2026-11-28.md,
  experiments/data_acquisition/{claims,datasets}_to_register.json,
  experiments/research_queue.json.

Honesty guardrails baked into labels:
  R2 = identity PERSISTENCE (a necessary condition), within-dataset ONLY,
       NOT reconstruction / identity / consciousness.
  Cross-dataset R2 (DANDI:001431, ephys/V1) = TESTED -> NOT confirmed general:
       cross-day identity is mainly RATE-carried; shape-beyond-rate fails the
       floor (residual ~1.6-2.0x). PARTIAL / rate-carried, preserved negative.
  B1b model-class = protocol-specific. Negatives preserved as negatives.
Run with: python make_figures.py
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
from matplotlib.colors import LinearSegmentedColormap
import matplotlib.font_manager as fm
import numpy as np
import os

# ----- status palette (from the dataviz skill; color always paired with a text tag) -----
GREEN  = "#0ca30c"   # good / confirmed positive
YELLOW = "#fab219"   # warning / bounded-partial
SERIOUS= "#ec835a"   # serious
RED    = "#d03b3b"   # critical / negative
GRAY   = "#9a9992"   # neutral / held-future
INK    = "#0b0b0b"
SECOND = "#52514e"
MUTED  = "#898781"
SURFACE= "#fcfcfb"
GRID   = "#e1e0d9"
BLUE   = "#2a78d6"
HERE   = os.path.dirname(os.path.abspath(__file__))

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "figure.facecolor": SURFACE,
    "savefig.facecolor": SURFACE,
    "axes.edgecolor": MUTED,
})

def save(fig, name):
    path = os.path.join(HERE, name)
    fig.savefig(path, dpi=150, bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)
    print("wrote", path)


# =====================================================================
# FIG 2 — "What have we learned?"  two columns
# =====================================================================
def fig2():
    fig = plt.figure(figsize=(14, 8.2))
    ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off"); ax.set_xlim(0, 100); ax.set_ylim(0, 100)

    ax.text(50, 97, "What have we learned?",
            ha="center", va="top", fontsize=21, fontweight="bold", color=INK)
    ax.text(50, 92.5, "Grounded in the committed record, 2026-11-28. Every row carries an independent-review status.",
            ha="center", va="top", fontsize=10.5, color=SECOND)

    # column headers
    ax.add_patch(FancyBboxPatch((3, 84), 45, 5, boxstyle="round,pad=0.2,rounding_size=0.6",
                 fc=GREEN, ec="none"))
    ax.text(25.5, 86.5, "WHAT APPEARS TRUE  (held-out, reviewed)",
            ha="center", va="center", fontsize=12.5, fontweight="bold", color="white")
    ax.add_patch(FancyBboxPatch((52, 84), 45, 5, boxstyle="round,pad=0.2,rounding_size=0.6",
                 fc=SECOND, ec="none"))
    ax.text(74.5, 86.5, "NOT YET SHOWN  (open / negative / missing)",
            ha="center", va="center", fontsize=12.5, fontweight="bold", color="white")

    left = [
        ("CONFIRMED", GREEN,
         "Stable functional fingerprints exist.",
         "Head-direction tuning re-identifies the SAME tracked cells across\nweeks (R2, 5 subjects, DANDI:001676). Within-dataset = PERSISTENCE."),
        ("MEASURED", BLUE,
         "Cell TYPE explains ~2/3 of ephys variance.",
         "Only a fraction of a neuron's signature is individual; the rest is\nits type (molectype, Scala Patch-seq). Converges with the negatives."),
        ("CONTROLLED", BLUE,
         "Trial / state noise isn't the residual.",
         "The operating-point-matched control (B1c) shows the leftover\nindividual structure isn't just noise — it is excitability + type."),
        ("CONFIRMED", GREEN,
         "A richer model class reconstructs cell TYPE.",
         "All-active vs reduced AdEx on held-out spike timing (R1).\nModel-CLASS, individual-specificity 0%, PROTOCOL-SPECIFIC (B2)."),
        ("BOUNDED +", GREEN,
         "Measured efficacy enables reconstruction.",
         "Where measured synaptic strength is in hand, a withheld regime is\nreconstructable (R4a, Allen SynPhys). Aggregate-level, scoped."),
    ]
    right = [
        ("NOT TESTED", GRAY,
         "Reconstruction of an individual mind / identity.",
         "No identity, selfhood, memory-content or ‘consciousness’ claim is made\nor implied anywhere. This is a bounded scientific program."),
        ("NEGATIVE", RED,
         "Identity from intrinsic biophysics.",
         "A neuron's own biophysical fit does NOT beat a within-type donor once\nthe operating point is matched — negative at BOTH model levels (B1, B1c)."),
        ("MISSING DATA", GRAY,
         "Same-animal measured per-edge efficacy in the worm.",
         "No open archive supplies it; count-connectome ≈ random on function.\n#1 binding-gap lever — owner-gated collaboration only."),
        ("NOT ESTABLISHED", RED,
         "Cross-dataset generality — TESTED, not established.",
         "On a different modality (ephys / visual cortex / orientation, DANDI:001431)\ncross-day identity is mainly RATE-carried; shape-beyond-rate FAILS the floor\n(residual ~1.6–2.0×). R2 stays confirmed WITHIN-dataset (001676) only."),
        ("NEGATIVE", RED,
         "A shared connectome alone sets circuit dynamics.",
         "The textbook CPG wiring fails the shuffled-connectome null (B3);\nworm count-connectome likewise. Wiring diagram is not sufficient."),
    ]

    def block(x, items):
        y = 80.0
        row_h = 14.6
        for tag, col, head, body in items:
            # tag chip
            ax.add_patch(FancyBboxPatch((x, y - 2.6), 15, 3.3,
                         boxstyle="round,pad=0.15,rounding_size=0.5", fc=col, ec="none"))
            tc = "white" if col in (GREEN, RED, SECOND, BLUE, GRAY) else INK
            ax.text(x + 7.5, y - 0.95, tag, ha="center", va="center",
                    fontsize=9, fontweight="bold", color=tc)
            # headline + body
            ax.text(x + 17, y + 0.1, head, ha="left", va="center",
                    fontsize=11.5, fontweight="bold", color=INK)
            ax.text(x + 17, y - 4.4, body, ha="left", va="top",
                    fontsize=9.3, color=SECOND, linespacing=1.25)
            # hairline separator
            ax.plot([x, x + 43], [y - 8.9, y - 8.9], color=GRID, lw=0.8)
            y -= row_h

    block(4, left)
    block(53, right)

    ax.text(50, 1.5,
            "R2 = necessary condition for individual reconstruction, NOT reconstruction/identity/consciousness.  "
            "B1b = model-class & protocol-specific.  Negatives are preserved as negatives.",
            ha="center", va="bottom", fontsize=8.6, color=MUTED, style="italic")
    save(fig, "FIG2_what_learned.png")


# =====================================================================
# FIG 3 — Dataset landscape matrix (heatmap)
# =====================================================================
def fig3():
    rows = [
        "DANDI:001676  (HD 1P calcium — R2 substrate)",
        "DANDI:001868  (ICMS chronic 2P)",
        "DANDI:001431  (visual-cortex ephys, 15-day)",
        "DANDI:001075  (worm optogenetic stim-atlas)",
        "DANDI:000981  (worm chemosensory)",
        "DANDI:001188  (graded, no in-file tracking)",
        "DANDI:000718  (no in-file tracking)",
        "DANDI:000008  (Scala Patch-seq, mouse)",
        "DANDI:000294  (multimodalfit, rat)",
        "Allen SynPhys  (measured synaptic efficacy)",
        "MICrONS  (EM structural synapse graph)",
    ]
    cols = ["longitudinal", "same-animal /\ntracked cells", "graded\nresponses",
            "causal\nperturbation", "tuning\nvariable", "behavior\nlinked",
            "open /\ndownloadable", "already\nacquired", "high\npriority"]
    # 0 = no, 0.5 = partial, 1 = yes
    M = np.array([
        [1,   1,   1,   0,   1,   1,   1,   1,   1  ],  # 001676
        [1,   1,   0.5, 1,   0.5, 1,   1,   1,   0.5],  # 001868
        [1,   1,   1,   0,   1,   0,   1,   1,   0.5],  # 001431 (cross-dataset R2 TESTED -> not general)
        [0,   0.5, 1,   1,   0,   0,   0.5, 0.5, 1  ],  # 001075
        [0,   0.5, 1,   0.5, 0,   0,   1,   1,   0.5],  # 000981
        [0,   0,   1,   0,   0,   0,   1,   0,   0  ],  # 001188
        [0,   0,   0,   0,   0,   0,   1,   0,   0  ],  # 000718
        [0,   0.5, 1,   0.5, 0,   0,   1,   1,   0.5],  # 000008
        [0,   1,   1,   0.5, 0,   0,   1,   0.5, 0.5],  # 000294
        [0,   0.5, 1,   1,   0,   0,   1,   1,   1  ],  # SynPhys
        [0,   0.5, 0,   0,   0,   0,   0.5, 0.5, 0.5],  # MICrONS
    ])
    cmap = LinearSegmentedColormap.from_list("blues", ["#eef4fb", "#9ec5f4", "#184f95"])

    fig, ax = plt.subplots(figsize=(13.2, 8.8))
    fig.subplots_adjust(top=0.80, left=0.30, right=0.97, bottom=0.10)
    ax.imshow(M, cmap=cmap, vmin=0, vmax=1, aspect="auto")

    ax.set_xticks(range(len(cols))); ax.set_xticklabels(cols, fontsize=9.5, color=INK)
    ax.set_yticks(range(len(rows))); ax.set_yticklabels(rows, fontsize=9.6, color=INK)
    ax.xaxis.set_ticks_position("top"); ax.xaxis.set_label_position("top")
    ax.tick_params(length=0)
    for s in ax.spines.values(): s.set_visible(False)

    # gridlines (2px surface gap feel)
    for x in range(len(cols) + 1): ax.axvline(x - 0.5, color=SURFACE, lw=2.5)
    for y in range(len(rows) + 1): ax.axhline(y - 0.5, color=SURFACE, lw=2.5)

    # cell glyphs: color never alone -> ✓ / ~ / blank
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            v = M[i, j]
            if v == 1:
                ax.text(j, i, "✓", ha="center", va="center", color="white",
                        fontsize=13, fontweight="bold")
            elif v == 0.5:
                ax.text(j, i, "~", ha="center", va="center", color=INK,
                        fontsize=13, fontweight="bold")
            # v==0 -> leave blank so the GAP is visually obvious

    fig.suptitle("Dataset landscape — what each source can and cannot supply",
                 fontsize=17, fontweight="bold", color=INK, x=0.02, y=0.975, ha="left")
    fig.text(0.02, 0.915,
             "✓ = yes   ~ = partial   blank = gap.   Blank cells show where no open dataset supplies the measurement.",
             fontsize=9.6, color=SECOND)
    fig.text(0.02, 0.035,
             "The two sparsest columns — longitudinal same-animal tracking and causal perturbation — are the measurement walls. "
             "001676 carries the confirmed (within-dataset) R2 line; 001431 was the cross-dataset R2 test — TESTED, did NOT generalize "
             "(rate-carried). SynPhys carries the measured-efficacy line; the worm per-edge efficacy gap is unfilled.",
             fontsize=9.0, color=MUTED, style="italic")
    save(fig, "FIG3_dataset_matrix.png")


# =====================================================================
# FIG 4 — Campaign arc / timeline
# =====================================================================
def fig4():
    # (label, sublabel, outcome color, tag)
    miles = [
        ("Worm count-\nconnectome", "wiring ≈ random on function", RED, "NEGATIVE"),
        ("Receptor-sign", "no-go over connectome", RED, "NO-GO"),
        ("SynPhys measured\nefficacy (R4a)", "withheld regime recovered", GREEN, "BOUNDED +"),
        ("Reliability-\nceiling lesson", "match the operating point", GRAY, "LESSON"),
        ("B1 individual\ntiming", "collapses when matched", RED, "NEGATIVE"),
        ("B1b model-class\n(R1)", "richer class wins TYPE", YELLOW, "CONFIRMED\n(bounded)"),
        ("B1c all-active\nindividual", "richer class, still type", RED, "NEGATIVE"),
        ("R2 individual-\nspecificity", "5-subject within-dataset", GREEN, "CONFIRMED\n(1 dataset)"),
        ("Cross-dataset\nR2 (001431)", "rate-carried, not general", RED, "TESTED\nNOT confirmed"),
    ]
    n = len(miles)
    fig, ax = plt.subplots(figsize=(15, 7.4))
    ax.axis("off"); ax.set_xlim(0, n + 1); ax.set_ylim(0, 10)

    xs = np.arange(1, n + 1)
    ax.plot([0.6, n + 0.4], [5, 5], color=GRID, lw=3, zorder=1)

    for k, (x, (lab, sub, col, tag)) in enumerate(zip(xs, miles)):
        up = (k % 2 == 0)
        y_card = 7.4 if up else 2.6
        # connector + node
        ax.plot([x, x], [5, y_card + (-0.75 if up else 0.75)], color=MUTED, lw=1.1, zorder=1)
        ax.scatter([x], [5], s=230, color=col, edgecolor="white", linewidth=1.8, zorder=3)
        ax.text(x, 5, str(k + 1), ha="center", va="center", color="white",
                fontsize=9.5, fontweight="bold", zorder=4)
        # card
        cy = y_card - (0.75 if up else 0.75)
        ax.add_patch(FancyBboxPatch((x - 0.47, cy - 0.75), 0.94, 1.5,
                     boxstyle="round,pad=0.05,rounding_size=0.08",
                     fc="white", ec=col, lw=1.6, zorder=2))
        ax.text(x, cy + 0.42, lab, ha="center", va="center", fontsize=8.6,
                fontweight="bold", color=INK, zorder=3)
        ax.text(x, cy - 0.16, sub, ha="center", va="center", fontsize=6.9,
                color=SECOND, zorder=3)
        ax.text(x, cy - 0.58, tag, ha="center", va="center", fontsize=6.6,
                color=col, fontweight="bold", zorder=3)

    ax.text((n + 1) / 2, 9.55, "The campaign arc — how the evidence moved",
            ha="center", va="center", fontsize=18, fontweight="bold", color=INK)
    ax.text((n + 1) / 2, 8.95,
            "Read left to right. Node color = outcome (green positive, yellow bounded, red negative, gray lesson).",
            ha="center", va="center", fontsize=10, color=SECOND)

    # the three-phase storyline band
    band_y = 0.55
    phases = [
        (0.6, 3.5, "“connectome maybe enough”", SERIOUS),
        (3.5, 7.5, "→ not enough (negatives)", RED),
        (7.5, n + 0.4, "→ identity may live in stable\nfunctional geometry", GREEN),
    ]
    for x0, x1, txt, col in phases:
        ax.add_patch(Rectangle((x0, band_y), x1 - x0, 0.5, fc=col, ec="none", alpha=0.85))
        ax.text((x0 + x1) / 2, band_y + 0.25, txt, ha="center", va="center",
                fontsize=8.8, color="white", fontweight="bold", linespacing=1.0)
    save(fig, "FIG4_timeline.png")


# =====================================================================
# FIG 5 — Where identity seems to live (3 stacked layers)
# =====================================================================
def fig5():
    fig, ax = plt.subplots(figsize=(12.6, 8))
    ax.axis("off"); ax.set_xlim(0, 100); ax.set_ylim(0, 100)

    ax.text(50, 96, "Where does individual identity seem to live?",
            ha="center", va="top", fontsize=19, fontweight="bold", color=INK)
    ax.text(50, 91,
            "A bounded SCIENTIFIC conclusion about where an individual-specific signal is / is not found — not a philosophical claim.",
            ha="center", va="top", fontsize=10.2, color=SECOND)

    layers = [
        # (y0, fc, ec, title, strength, chip, chipcol, body)
        (62, "#eef4fb", BLUE, "FUNCTIONAL TUNING GEOMETRY",
         "STRONG, persistent individual signal", GREEN, "CONFIRMED (R2)",
         "Head-direction tuning fingerprints re-identify the SAME tracked cells across weeks,\n"
         "above a frozen shuffle-controlled floor (5 subjects, DANDI:001676). Within-dataset ONLY.\n"
         "Scope: identity PERSISTENCE, a necessary condition — NOT reconstruction. Cross-dataset\n"
         "test (001431, ephys / V1): identity mostly RATE-carried; shape-beyond-rate NOT confirmed."),
        (35, "#fdeeee", RED, "INTRINSIC BIOPHYSICS",
         "WEAK individual signal", RED, "NEGATIVE (B1 / B1c)",
         "A neuron's own biophysical fit does not beat a within-type donor at its own held-out spike\n"
         "timing once the operating point is matched — negative at BOTH the reduced-AdEx and the\n"
         "richer all-active model levels. Individual ephys = excitability + cell TYPE."),
        (8, "#f4f4f2", GRAY, "MIND / IDENTITY / CONSCIOUSNESS",
         "Out of scope for this program", GRAY, "NOT TESTED",
         "No claim about selfhood, memory-content, subjective experience or ‘uploading’ is made or\n"
         "implied anywhere. The program measures signals, not minds."),
    ]
    for y0, fc, ec, title, strength, chipcol, chip, body in layers:
        ax.add_patch(FancyBboxPatch((8, y0), 84, 24,
                     boxstyle="round,pad=0.3,rounding_size=1.2", fc=fc, ec=ec, lw=2))
        ax.text(12, y0 + 19.5, title, ha="left", va="center",
                fontsize=13, fontweight="bold", color=INK)
        ax.text(12, y0 + 15, strength, ha="left", va="center",
                fontsize=10.3, fontweight="bold", color=chipcol if chipcol != GRAY else SECOND)
        # status chip top-right (short text, sized to fit)
        ax.add_patch(FancyBboxPatch((63.5, y0 + 17.8), 25, 4,
                     boxstyle="round,pad=0.15,rounding_size=0.6", fc=chipcol, ec="none"))
        ax.text(76, y0 + 19.8, chip, ha="center", va="center",
                fontsize=9.4, fontweight="bold", color="white")
        ax.text(12, y0 + 11, body, ha="left", va="top", fontsize=8.9,
                color=SECOND, linespacing=1.32)

    ax.annotate("", xy=(5, 86), xytext=(5, 10),
                arrowprops=dict(arrowstyle="-|>", color=MUTED, lw=1.6))
    ax.text(3.2, 48, "from mechanism  →  toward meaning",
            rotation=90, ha="center", va="center", fontsize=9, color=MUTED, style="italic")
    save(fig, "FIG5_identity_layers.png")


# =====================================================================
# FIG 6 — Frontier / next-decision (4-box)
# =====================================================================
def fig6():
    fig, ax = plt.subplots(figsize=(13, 8.6))
    ax.axis("off"); ax.set_xlim(0, 100); ax.set_ylim(0, 100)
    ax.text(50, 97, "The frontier — what comes next, and what gates it",
            ha="center", va="top", fontsize=18.5, fontweight="bold", color=INK)
    ax.text(50, 92.3,
            "Four buckets by what unblocks them. Grounded in the research queue + data-sufficiency matrix (2026-11-28).",
            ha="center", va="top", fontsize=10, color=SECOND)

    boxes = [
        (4,  48, GREEN,  "NOW FEASIBLE", "ready to run with what we hold", [
            "Harden within-dataset R2 (001676): stronger",
            "   controls + uncertainty on the SAME substrate",
            "ORKB staging: 5 reviewed claims + 14 datasets",
            "   ready to UPSERT (register_orkb.py on .20)",
            "Continuous open-data acquisition (network-bound)",
        ]),
        (52, 48, YELLOW, "FEASIBLE WITH MORE COMPUTE", "no new data, just CPU", [
            "Per-cell parameter-identifiability leg",
            "   ≈ 300–400 CPU-hr of NEURON sample-gen",
            "CPU-bound, NOT GPU-bound (idle GPUs would",
            "   not advance it) — behind pre-registered gates",
        ]),
        (4,  6, RED,    "BLOCKED BY MISSING DATA", "no open archive supplies it", [
            "Worm per-edge measured synaptic efficacy",
            "   (#1 binding-gap lever; count-connectome",
            "   ≈ random on function)",
            "C. elegans single-cell longitudinal tracking",
            "   (mammalian longitudinal now in hand; worm not)",
        ]),
        (52, 6, GRAY,   "OWNER-GATED", "needs an explicit owner decision", [
            "Outreach / collaboration (worm efficacy,",
            "   richer-readout STG — Marder lab)",
            ".20 ORKB upsert on the local network",
            "Publication / external communication",
            "   (default: none without approval)",
        ]),
    ]
    for x0, y0, col, title, sub, items in boxes:
        ax.add_patch(FancyBboxPatch((x0, y0), 44, 40,
                     boxstyle="round,pad=0.4,rounding_size=1.4", fc="white", ec=col, lw=2.4))
        ax.add_patch(FancyBboxPatch((x0, y0 + 33), 44, 7,
                     boxstyle="round,pad=0.4,rounding_size=1.4", fc=col, ec="none"))
        ax.add_patch(Rectangle((x0, y0 + 33), 44, 3, fc=col, ec="none"))  # square off bottom of header
        tc = "white" if col in (GREEN, RED, GRAY) else INK
        ax.text(x0 + 2.5, y0 + 36.2, title, ha="left", va="center",
                fontsize=12.5, fontweight="bold", color=tc)
        ax.text(x0 + 2.5, y0 + 31, sub, ha="left", va="center",
                fontsize=8.8, color=SECOND, style="italic")
        y = y0 + 27
        for it in items:
            lead = it.startswith("   ")
            ax.text(x0 + 2.8, y, ("" if lead else "• ") + it.strip(),
                    ha="left", va="top", fontsize=9.1, color=INK if not lead else SECOND,
                    linespacing=1.2)
            y -= 3.4

    # tested-and-did-not-generalize banner (moved OUT of "feasible now")
    ax.add_patch(FancyBboxPatch((4, 0.0), 92, 4.6,
                 boxstyle="round,pad=0.3,rounding_size=1.0", fc="#fdeeee", ec=RED, lw=1.6))
    ax.text(50, 3.1,
            "TESTED — did NOT generalize:  cross-dataset R2 on DANDI:001431 (ephys / V1 / orientation)",
            ha="center", va="center", fontsize=9.2, fontweight="bold", color=RED)
    ax.text(50, 1.2,
            "cross-day identity is RATE-carried; shape-beyond-rate fails the floor. Preserved negative; "
            "R2 stays within-dataset confirmed (001676).",
            ha="center", va="center", fontsize=8.6, color=SECOND)
    save(fig, "FIG6_frontier.png")


if __name__ == "__main__":
    fig2(); fig3(); fig4(); fig5(); fig6()
    print("ALL FIGURES DONE")
