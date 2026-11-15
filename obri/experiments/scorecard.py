"""Evaluation scorecard (PRD 11).

Organises metrics into the five PRD categories and renders a Markdown/JSON
report. The scorecard does not compute metrics itself — experiments record
numbers into it — but it knows which categories exist and flags empty ones so a
report makes clear what evidence is *missing*, not just what is present.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field

# The five categories and their PRD-listed measurements (section 11).
SCORECARD_CATEGORIES: dict[str, list[str]] = {
    "scientific": [
        "replication_accuracy", "neural_response_agreement",
        "lesion_response_correspondence", "held_out_behavior",
        "uncertainty_calibration",
    ],
    "engineering": [
        "graph_load_time_s", "wall_clock_per_bio_second_s", "vram_mib",
        "ram_gb", "disk_gb", "reproducibility_hash_match",
    ],
    "embodiment": [
        "sensory_response_latency_s", "body_stability", "task_completion",
        "trajectory_fidelity", "motor_diversity", "closed_loop_robustness",
    ],
    "learning_ai": [
        "sample_efficiency", "catastrophic_forgetting", "generalization",
        "advantage_over_random_baseline", "advantage_over_ablated_baseline",
    ],
    "human_reconstruction": [
        "identified_vs_imputed_edges", "edge_uncertainty", "patch_coverage",
        "reconstruction_rejection_ability",
    ],
    # PRD v1.3 §6 — biological-fidelity dimensions (fidelity before performance).
    "electrical_fidelity": [
        "voltage_trace_rmse", "spike_count_error", "adaptation",
        "spike_timing_vs_ceiling", "response_to_new_stimuli",
    ],
    "chemical_fidelity": [
        "release_dynamics", "receptor_response", "voltage_dependence",
        "neuromodulation",
    ],
    "synaptic_fidelity": [
        "psp_amplitude", "psp_kinetics", "recovery", "short_term_plasticity",
    ],
    "learning_fidelity": [
        "acquisition_rate", "experience_dependent_change", "stdp_curve",
    ],
    "memory_fidelity": [
        "retention", "recall", "forgetting", "interference",
    ],
    "structural_fidelity": [
        "morphology", "topology", "remodeling",
    ],
    "functional_fidelity": [
        "response_to_unfamiliar_conditions", "generalization",
    ],
    "state_fidelity": [
        "checkpoint_continuation", "reproducible_internal_state",
    ],
}


# What a metric was validated AGAINST. The central honesty distinction of the
# project (PRD 2.1, 3.1): agreement with another *simulation* is NOT agreement
# with a living organism. Ordered from weakest to strongest biological evidence.
VALIDATION_TARGETS = (
    "none",                    # no external comparison (e.g. internal consistency)
    "unvalidated_assumption",  # a value asserted from literature/choice, not checked here
    "inferred_equivalence",    # inferred to match biology from data, not directly measured
    "reference_simulation",    # agreement with another model's output (sim-vs-sim)
    "held_out_simulation",     # agreement on strictly held-out simulated data
    "biological_behavior",     # agreement with a living organism's observed behavior
    "biological_recording",    # agreement with recorded neural activity of a living organism
)

# The four evidence qualities PRD v1.3 §6 requires every result to distinguish.
EVIDENCE_QUALITY = {
    "measured_biological": {"biological_behavior", "biological_recording"},
    "simulator_agreement": {"reference_simulation", "held_out_simulation"},
    "inferred_equivalence": {"inferred_equivalence"},
    "unvalidated_assumption": {"unvalidated_assumption", "none"},
}

# Validation targets that constitute agreement with a LIVING organism, not a model.
BIOLOGICAL_TARGETS = frozenset({"biological_behavior", "biological_recording"})


@dataclass
class Scorecard:
    """A category -> {metric: value} report with uncertainty-aware rendering.

    Scientific metrics should declare ``validated_against`` (one of
    :data:`VALIDATION_TARGETS`). The renderer makes the reproduction-vs-biology
    distinction loud: a brilliant correlation against a *reference simulation*
    is reported as exactly that, and the report states plainly when NO metric
    has been validated against a living organism.
    """

    title: str = "Project V scorecard"
    values: dict[str, dict] = field(default_factory=dict)

    def record(self, category: str, metric: str, value, *, note: str = "",
               validated_against: str | None = None) -> None:
        if category not in SCORECARD_CATEGORIES:
            raise KeyError(
                f"unknown category {category!r}; valid: {list(SCORECARD_CATEGORIES)}")
        if validated_against is not None and validated_against not in VALIDATION_TARGETS:
            raise ValueError(
                f"validated_against={validated_against!r} must be one of "
                f"{VALIDATION_TARGETS}")
        rec: dict = {"value": value}
        if note:
            rec["note"] = note
        if validated_against is not None:
            rec["validated_against"] = validated_against
        # store a bare value only when there is nothing else to say
        self.values.setdefault(category, {})[metric] = (
            rec if (note or validated_against is not None) else value
        )

    def coverage(self) -> dict[str, str]:
        """How many expected metrics each category has, e.g. '3/6'."""
        out = {}
        for cat, expected in SCORECARD_CATEGORIES.items():
            have = len(self.values.get(cat, {}))
            out[cat] = f"{have}/{len(expected)}"
        return out

    def biological_agreement_measured(self) -> bool:
        """True iff ANY recorded metric was validated against a living organism."""
        for metrics in self.values.values():
            for v in metrics.values():
                if isinstance(v, dict) and v.get("validated_against") in BIOLOGICAL_TARGETS:
                    return True
        return False

    def validation_banner(self) -> str:
        """A one-line, unmissable statement of the biological-evidence status."""
        if self.biological_agreement_measured():
            return ("✅ Biological validation: at least one metric is validated "
                    "against a living organism.")
        return ("⚠️  NO metric here is validated against a living organism. "
                "Agreement figures below measure reproduction of a *reference "
                "simulation*, NOT fidelity to real biological activity.")

    def _fmt(self, v) -> str:
        if not isinstance(v, dict):
            return str(v)
        s = str(v["value"])
        if v.get("validated_against"):
            tag = v["validated_against"]
            marker = "🧬" if tag in BIOLOGICAL_TARGETS else "🖥"
            s += f"  [{marker} vs {tag}]"
        if v.get("note"):
            s += f"  _{v['note']}_"
        return s

    def to_markdown(self) -> str:
        lines = [f"# {self.title}", "", f"> {self.validation_banner()}", ""]
        cov = self.coverage()
        for cat, expected in SCORECARD_CATEGORIES.items():
            lines.append(f"## {cat.replace('_', ' ').title()}  ({cov[cat]})")
            recorded = self.values.get(cat, {})
            for metric in expected:
                if metric in recorded:
                    lines.append(f"- **{metric}**: {self._fmt(recorded[metric])}")
                else:
                    lines.append(f"- {metric}: _not measured_")
            # surface any extra metrics not in the canonical list
            for metric, v in recorded.items():
                if metric not in expected:
                    lines.append(f"- **{metric}** (extra): {self._fmt(v)}")
            lines.append("")
        return "\n".join(lines)

    def to_json(self) -> str:
        return json.dumps({
            "title": self.title,
            "coverage": self.coverage(),
            "biological_agreement_measured": self.biological_agreement_measured(),
            "validation_banner": self.validation_banner(),
            "values": self.values,
        }, indent=2, default=str)

    def save(self, path: str) -> None:
        if path.endswith(".json"):
            with open(path, "w") as fh:
                fh.write(self.to_json())
        else:
            with open(path, "w") as fh:
                fh.write(self.to_markdown())
