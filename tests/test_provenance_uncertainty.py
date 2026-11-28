import pytest

from projectv.provenance import Artifact, Manifest, sha256_bytes
from projectv.uncertainty import Provenance, UncertaintyLedger
from projectv.uncertainty.ledger import ProvenanceError


# -- provenance manifest ----------------------------------------------------
def test_artifact_fill_and_verify(tmp_path):
    f = tmp_path / "data.bin"
    f.write_bytes(b"connectome-bytes")
    art = Artifact(name="x", local_path=str(f))
    art.fill_from_disk()
    assert art.sha256 == sha256_bytes(b"connectome-bytes")
    assert art.size_bytes == len(b"connectome-bytes")
    assert art.verify() is True
    # tamper
    f.write_bytes(b"tampered")
    assert art.verify() is False


def test_manifest_roundtrip(tmp_path):
    m = Manifest(description="test")
    m.add(Artifact(name="a", source="doi:1", disposition="clone first"))
    m.add(Artifact(name="b", size_bytes=1000))
    path = tmp_path / "man.yaml"
    m.save(str(path))
    loaded = Manifest.load(str(path))
    assert {a.name for a in loaded.artifacts} == {"a", "b"}
    assert loaded.get("a").disposition == "clone first"


def test_manifest_rejects_duplicate():
    m = Manifest()
    m.add(Artifact(name="a"))
    with pytest.raises(ValueError):
        m.add(Artifact(name="a"))


def test_remote_only_artifact_verifies_vacuously():
    art = Artifact(name="h01", disposition="remote ROI only")  # no local_path
    assert art.verify() is True


def test_real_acquisition_plan_loads():
    import os
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    m = Manifest.load(os.path.join(root, "data-manifests", "acquisition_plan.yaml"))
    names = {a.name for a in m.artifacts}
    assert "flywire_fafb_v783" in names
    assert m.get("h01_human_cortex").disposition == "remote ROI only"


# -- uncertainty ledger -----------------------------------------------------
def test_cannot_label_unsourced_synapse_as_measured():
    led = UncertaintyLedger()
    with pytest.raises(ProvenanceError):
        led.assert_("edge_1_2.synapse", True, Provenance.MEASURED)  # no source


def test_sourced_measured_synapse_ok():
    led = UncertaintyLedger()
    attr = led.assert_("edge_1_2.synapse", True, Provenance.MEASURED,
                       source="FlyWire v783 annotation")
    assert attr.provenance is Provenance.MEASURED


def test_inferred_synapse_allowed_without_source_but_flagged():
    led = UncertaintyLedger()
    led.assert_("edge_3_4.synapse", 0.7, Provenance.INFERRED, note="AI-completed")
    assert led.observed_fraction() == 0.0  # nothing measured


def test_promote_requires_increase_and_source():
    led = UncertaintyLedger()
    led.assert_("weight_x", 1.0, Provenance.SIMULATED)
    with pytest.raises(ProvenanceError):
        led.promote("weight_x", Provenance.SIMULATED, source="s")  # not an increase
    led.promote("weight_x", Provenance.INFERRED, source="model-v2")
    assert led.latest("weight_x").provenance is Provenance.INFERRED


def test_summary_counts_strongest_level():
    led = UncertaintyLedger()
    led.assert_("a", 1, Provenance.HYPOTHETICAL)
    led.assert_("a", 1, Provenance.SIMULATED)   # upgraded knowledge of same attr
    led.assert_("b", 2, Provenance.MEASURED, source="paper")
    summary = led.summary()
    assert summary["simulated"] == 1
    assert summary["measured"] == 1
    assert summary["hypothetical"] == 0
