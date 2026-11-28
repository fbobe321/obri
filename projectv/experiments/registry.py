"""Experiment registry (FR-08, FR-11, FR-12).

Every run is a first-class, append-only record on disk:

    results/runs/<run_id>/
        run.json       # config, metrics, hardware, status, timing
        <artifacts...>  # traces, figures, checkpoints saved by the experiment

The registry is intentionally filesystem + JSON (no database) so runs are
inspectable with ``cat`` and survive the ephemeral container if committed. The
PRD requires failures to be first-class results (13.6): a run that raises is
recorded with status="failed" and its traceback, not discarded.
"""

from __future__ import annotations

import json
import os
import time
import traceback
import uuid
from contextlib import contextmanager
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Any, Iterator

from projectv.experiments.hardware import capture_hardware


def _utc() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class ExperimentRun:
    run_id: str
    experiment_id: str               # e.g. "V-001"
    title: str = ""
    seed: int = 0
    params: dict = field(default_factory=dict)
    metrics: dict = field(default_factory=dict)
    artifacts: list[str] = field(default_factory=list)
    hardware: dict = field(default_factory=dict)
    status: str = "running"          # running | completed | failed
    error: str = ""
    started_at: str = ""
    finished_at: str = ""
    wall_seconds: float | None = None

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


class ExperimentRegistry:
    def __init__(self, root: str = "results"):
        self.root = root
        self.runs_dir = os.path.join(root, "runs")
        os.makedirs(self.runs_dir, exist_ok=True)

    # -- run lifecycle ------------------------------------------------------
    def _run_dir(self, run_id: str) -> str:
        return os.path.join(self.runs_dir, run_id)

    def start_run(self, experiment_id: str, *, title: str = "", seed: int = 0,
                  params: dict | None = None) -> ExperimentRun:
        run_id = f"{experiment_id}_{datetime.now().strftime('%Y%m%d-%H%M%S')}_{uuid.uuid4().hex[:6]}"
        run = ExperimentRun(
            run_id=run_id, experiment_id=experiment_id, title=title, seed=seed,
            params=params or {}, hardware=capture_hardware(self.root).as_dict(),
            status="running", started_at=_utc(),
        )
        os.makedirs(self._run_dir(run_id), exist_ok=True)
        self._write(run)
        return run

    def log_metric(self, run: ExperimentRun, key: str, value: Any) -> None:
        run.metrics[key] = value
        self._write(run)

    def log_metrics(self, run: ExperimentRun, metrics: dict) -> None:
        run.metrics.update(metrics)
        self._write(run)

    def add_artifact(self, run: ExperimentRun, filename: str) -> str:
        """Return an absolute path inside the run dir for the caller to write to."""
        path = os.path.join(self._run_dir(run.run_id), filename)
        if filename not in run.artifacts:
            run.artifacts.append(filename)
        self._write(run)
        return path

    def finish_run(self, run: ExperimentRun, status: str = "completed") -> None:
        run.status = status
        run.finished_at = _utc()
        if run.started_at:
            start = datetime.fromisoformat(run.started_at)
            run.wall_seconds = round(
                (datetime.fromisoformat(run.finished_at) - start).total_seconds(), 4)
        self._write(run)

    @contextmanager
    def run(self, experiment_id: str, *, title: str = "", seed: int = 0,
            params: dict | None = None) -> Iterator[ExperimentRun]:
        """Context manager that records failures as first-class results (13.6)."""
        run = self.start_run(experiment_id, title=title, seed=seed, params=params)
        t0 = time.perf_counter()
        try:
            yield run
        except Exception:
            run.error = traceback.format_exc()
            run.metrics["wall_seconds_at_failure"] = round(time.perf_counter() - t0, 4)
            self.finish_run(run, status="failed")
            raise
        else:
            self.finish_run(run, status="completed")

    # -- persistence / query -----------------------------------------------
    def _write(self, run: ExperimentRun) -> None:
        with open(os.path.join(self._run_dir(run.run_id), "run.json"), "w") as fh:
            json.dump(run.as_dict(), fh, indent=2, default=str)

    def load(self, run_id: str) -> ExperimentRun:
        with open(os.path.join(self._run_dir(run_id), "run.json")) as fh:
            return ExperimentRun(**json.load(fh))

    def list_runs(self, experiment_id: str | None = None) -> list[ExperimentRun]:
        runs: list[ExperimentRun] = []
        if not os.path.isdir(self.runs_dir):
            return runs
        for rid in sorted(os.listdir(self.runs_dir)):
            path = os.path.join(self.runs_dir, rid, "run.json")
            if not os.path.exists(path):
                continue
            try:
                with open(path) as fh:
                    run = ExperimentRun(**json.load(fh))
            except (json.JSONDecodeError, TypeError):
                continue
            if experiment_id is None or run.experiment_id == experiment_id:
                runs.append(run)
        return runs
