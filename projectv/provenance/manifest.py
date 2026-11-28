"""Artifact provenance manifest.

Implements the PRD's traceability principle (2.2) and FR-01 / FR-18:

    "Record SHA-256 checksums where available, source DOI/URL, dataset version,
     transformations, and local paths for every artifact."

A :class:`Manifest` is a list of :class:`Artifact` records serialised to YAML.
The acquisition plan in ``data-manifests/acquisition_plan.yaml`` is itself a
manifest, loadable with :meth:`Manifest.load`.
"""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Any

try:
    import yaml  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise ImportError("Project V requires PyYAML (`pip install pyyaml`)") from exc


_CHUNK = 1 << 20  # 1 MiB


def sha256_file(path: str) -> str:
    """Streaming SHA-256 of a file (handles multi-GB connectome tables)."""
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(_CHUNK), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@dataclass
class Artifact:
    """One tracked dataset / code / paper asset."""

    name: str
    kind: str = "dataset"              # dataset | code | paper | derived
    source: str = ""                   # DOI or URL
    version: str = ""
    size_bytes: int | None = None
    sha256: str = ""
    local_path: str = ""
    disposition: str = ""              # e.g. "clone first", "remote ROI only"
    transformations: list[str] = field(default_factory=list)
    notes: str = ""
    recorded_at: str = ""

    def verify(self, base_dir: str = "") -> bool:
        """Return True if the on-disk file matches the recorded SHA-256.

        Raises FileNotFoundError if the artifact claims a local_path that is
        absent. Returns True (vacuously) when no checksum was recorded, since
        many petascale assets are accessed remotely and never fully downloaded.
        """
        if not self.local_path:
            return True
        path = os.path.join(base_dir, self.local_path) if base_dir else self.local_path
        if not os.path.exists(path):
            raise FileNotFoundError(f"artifact {self.name!r} missing at {path}")
        if not self.sha256:
            return True
        return sha256_file(path) == self.sha256

    def fill_from_disk(self, base_dir: str = "") -> "Artifact":
        """Populate size_bytes + sha256 from the local file, stamping the time."""
        if not self.local_path:
            raise ValueError(f"artifact {self.name!r} has no local_path to hash")
        path = os.path.join(base_dir, self.local_path) if base_dir else self.local_path
        self.size_bytes = os.path.getsize(path)
        self.sha256 = sha256_file(path)
        self.recorded_at = datetime.now(timezone.utc).isoformat()
        return self

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Manifest:
    """An ordered collection of artifacts with YAML persistence."""

    artifacts: list[Artifact] = field(default_factory=list)
    description: str = ""

    def add(self, artifact: Artifact) -> Artifact:
        if any(a.name == artifact.name for a in self.artifacts):
            raise ValueError(f"duplicate artifact name {artifact.name!r}")
        self.artifacts.append(artifact)
        return artifact

    def get(self, name: str) -> Artifact:
        for a in self.artifacts:
            if a.name == name:
                return a
        raise KeyError(name)

    def verify_all(self, base_dir: str = "") -> dict[str, bool]:
        """Verify every artifact that has a local_path; skip remote-only assets."""
        result: dict[str, bool] = {}
        for a in self.artifacts:
            if not a.local_path:
                continue
            try:
                result[a.name] = a.verify(base_dir)
            except FileNotFoundError:
                result[a.name] = False
        return result

    def to_dict(self) -> dict[str, Any]:
        return {
            "description": self.description,
            "artifacts": [a.as_dict() for a in self.artifacts],
        }

    def save(self, path: str) -> None:
        with open(path, "w") as fh:
            yaml.safe_dump(self.to_dict(), fh, sort_keys=False)

    @classmethod
    def load(cls, path: str) -> "Manifest":
        with open(path) as fh:
            data = yaml.safe_load(fh) or {}
        arts = [Artifact(**rec) for rec in data.get("artifacts", [])]
        return cls(artifacts=arts, description=data.get("description", ""))
