"""Connectome import/export and source-format adapters (FR-01).

The real connectome releases (FlyWire FAFB v783, Janelia MaleCNS) ship as large
CSV/feather tables with their own column names. We do not vendor those files;
instead we provide a thin, inspectable *edge-schema adapter* that maps a
source table's columns onto Project V's :class:`Synapse` fields, plus a simple
native CSV format for small graphs and fixtures.

The adapter is deliberately column-name driven so that when the real tables are
downloaded (see ``data-manifests/acquisition_plan.yaml``) only the column map
changes, not the loader.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass

from projectv.connectome.graph import Connectome, Neuron, Synapse


@dataclass
class EdgeSchema:
    """Maps source CSV column names to Project V synapse fields."""

    pre: str = "pre"
    post: str = "post"
    weight: str | None = "weight"
    count: str | None = None
    sign: str | None = None
    nt_probability: str | None = None
    confidence: str | None = None


# Known public-release column conventions. Kept here as documentation + a
# starting point; verify against the actual downloaded release before trusting.
FLYWIRE_V783 = EdgeSchema(pre="pre_root_id", post="post_root_id", count="syn_count")
MALECNS_V1 = EdgeSchema(pre="bodyId_pre", post="bodyId_post", weight="weight")


def load_edge_csv(
    path: str,
    schema: EdgeSchema = EdgeSchema(),
    *,
    name: str = "imported",
    version: str = "0",
    max_rows: int | None = None,
) -> Connectome:
    """Load a connectome from a CSV edge list using ``schema`` for column names.

    Neurons are created lazily from the ids seen in edges. Weight defaults to
    the synapse count when no weight column is present.
    """
    c = Connectome(name=name, version=version)

    def ensure(nid: int) -> None:
        if nid not in c:
            c.add_neuron(Neuron(id=nid))

    with open(path, newline="") as fh:
        reader = csv.DictReader(fh)
        for i, row in enumerate(reader):
            if max_rows is not None and i >= max_rows:
                break
            pre = int(row[schema.pre])
            post = int(row[schema.post])
            ensure(pre)
            ensure(post)
            count = int(float(row[schema.count])) if schema.count else 1
            if schema.weight and row.get(schema.weight):
                weight = float(row[schema.weight])
            else:
                weight = float(count)
            syn = Synapse(
                pre=pre,
                post=post,
                weight=weight,
                count=count,
                sign=int(row[schema.sign]) if schema.sign and row.get(schema.sign) else 0,
                nt_probability=float(row[schema.nt_probability])
                if schema.nt_probability and row.get(schema.nt_probability)
                else 1.0,
                confidence=float(row[schema.confidence])
                if schema.confidence and row.get(schema.confidence)
                else 1.0,
            )
            c.add_synapse(syn)
    c.metadata["import"] = {"path": path, "schema": schema.__dict__}
    return c


def save_edge_csv(connectome: Connectome, path: str) -> None:
    """Write a connectome to Project V's native CSV edge format."""
    with open(path, "w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["pre", "post", "weight", "count", "sign",
                         "nt_probability", "confidence"])
        for s in connectome.synapses:
            writer.writerow([s.pre, s.post, s.weight, s.count, s.sign,
                             s.nt_probability, s.confidence])
