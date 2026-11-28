"""SHDBENCH01 — Biological SNN Performance & Utility Benchmark (Phase A foundation).

A pure-torch, CPU-only, surrogate-gradient SNN benchmark on the Spiking Heidelberg
Digits (SHD) dataset. Phase A delivers:
  - a verified SHD loader with deterministic binning + gitignored cache,
  - a canonical recurrent-LIF baseline (B0) and a feedforward control,
  - a modular mechanism interface so biological mechanisms (B1 probabilistic
    release, B2 STP, B3 long-term plasticity, B4 homeostasis, B5 combined) can be
    toggled/swapped WITHOUT rewriting the benchmark,
  - metrics + a data manifest.

Phase B/C (the B1-B5 mechanism campaign) is NOT implemented here; it is gated on
owner review of the Benchmark Foundation Report.

Engineering-utility benchmark ONLY. No biological-fidelity claim is made here;
in-silico != biological.

Data: Spiking Heidelberg Digits (SHD), Cramer et al. 2020, IEEE TNNLS
10.1109/TNNLS.2020.3044364, CC BY 4.0. Datasets are downloaded to
.research_data/shd/ (gitignored) and NEVER committed.
"""
__all__ = ["shd_data", "snn_model", "mechanisms", "metrics"]
