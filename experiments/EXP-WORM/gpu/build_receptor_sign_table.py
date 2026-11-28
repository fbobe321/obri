"""EXP-WORM / ADD-MEASURED-PROPERTY — build the FROZEN per-edge receptor-expression-derived
(INFERRED) postsynaptic synaptic-sign table for candidate (b).

WHAT THIS BUILDS
----------------
For every chemical edge i->j in the committed Cook-2019 hermaphrodite connectome (the SAME
neuron ordering and edge set `worm_infer.load_data()` uses, read from the already-exported
`outputs/cook_herm.npz`), a per-edge sign s_ij in {+1, -1} assigned from the POSTSYNAPTIC
receptor:

    presynaptic NT (Hobert/Fenyves NT atlas)  x  postsynaptic receptor subunit expression
    (CeNGEN, Taylor 2021)  -->  the Fenyves et al. 2020 pharmacology rule (NT + R)

        glutamate -> GluCl / AVR (glc-*, avr-14/15)      = inhibitory
        glutamate -> cation receptor (glr-*, nmr-*)      = excitatory
        ACh       -> nAChR (acr-*, unc-*, ...)           = excitatory
        ACh       -> ACh-gated Cl (acc-*, lgc-47/48/49)  = inhibitory
        GABA      -> cation (exp-1, lgc-35)              = excitatory
        GABA      -> GABA-A Cl (unc-49, gab-1, ...)       = inhibitory

This is the published Fenyves "NT+R" method, implemented in `wormneuroatlas.NeuroAtlas.
get_chemical_synapse_sign()` (receptor gene lists from `wormneuroatlas.SynapseSign`, which
loads Fenyves 2020 supplementary table S3; per-class receptor expression from
`wormneuroatlas.Cengen`, Taylor 2021 GEO GSE136049).

COVERAGE / FALLBACK (M superset of B, required by the design)
-------------------------------------------------------------
An edge is COVERED iff the NT+R rule yields a CONFIDENT, NON-CONFLICTING sign: the
presynaptic neuron produces a fast transmitter (Glu/ACh/GABA), the postsynaptic neuron
expresses matching ionotropic receptors, and those receptors are not of opposing polarity
(no single-NT +/- conflict and no cross-NT +/- conflict). Everything else (presyn NT
unassigned/monoaminergic, no matching receptor, or conflicting receptors) is UNCOVERED and
FALLS BACK to B's presynaptic default sign (-1 if presyn is GABAergic, +1 otherwise). The
fallback guarantees M can only ADD postsynaptic information, never remove B's -> M superset B.

LEAKAGE SAFETY (binding)
------------------------
The table is derived PURELY from CeNGEN expression + the Fenyves NT atlas + the Fenyves rule
+ the anatomical Cook connectome. It reads ZERO functional / held data. The DANDI:001075
(Randi/Leifer) functional atlas is never touched; as a hard guard this module installs an
`h5py.File` wrapper that RAISES if anything attempts to open `funatlas.h5` (the Randi signal-
propagation atlas shipped inside wormneuroatlas), and the NeuroAtlas signal-propagation loader
is monkeypatched to a no-op so it is never loaded. Only `cengen.h5` (expression) is read.

OUTPUT (committable DERIVED artifacts; NOT raw data)
----------------------------------------------------
  receptor_sign_table.npz           per-edge frozen sign table (see schema below)
  receptor_sign_table.provenance.json   provenance + DANDI-independence log + counts

Run:  python build_receptor_sign_table.py   (CPU only; ~seconds)
"""
import json
import os
import sys
from datetime import datetime, timezone

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CONNECTOME_NPZ = os.path.join(HERE, "outputs", "cook_herm.npz")
OUT_NPZ = os.path.join(HERE, "receptor_sign_table.npz")
OUT_PROV = os.path.join(HERE, "receptor_sign_table.provenance.json")

# CeNGEN confidence threshold for receptor-presence calls. 4 = "stringent" (the
# wormneuroatlas default): fewest, highest-confidence gene calls, hence the fewest ambiguous
# opposing-receptor conflicts and the most *confident* per-edge sign assignments. Documented,
# frozen hyperparameter; the build report lists coverage/flip-fraction sensitivity across
# thresholds 1-4.
CENGEN_THRESHOLD = 4


def _install_leakage_guard():
    """Block any attempt to open the Randi functional atlas (funatlas.h5). Allows cengen.h5."""
    import h5py
    _orig = h5py.File

    def guarded(name, *a, **k):
        if "funatlas" in str(name):
            raise RuntimeError(
                "LEAKAGE GUARD TRIPPED: attempted to open funatlas.h5 (the Randi/Leifer "
                "signal-propagation / functional atlas). The receptor sign table must be "
                "derived with ZERO functional/held-data access.")
        return _orig(name, *a, **k)

    h5py.File = guarded
    return _orig


def _load_atlas():
    """Instantiate wormneuroatlas.NeuroAtlas WITHOUT loading the functional atlas or making
    network calls. Returns (na, na_names, na_idx)."""
    import wormneuroatlas as wa
    # Never load the signal-propagation (funatlas) data.
    wa.NeuroAtlas.load_signal_propagation_atlas = lambda self: None
    # WormBase.__init__ does an online version check; we only need local gene-name lookups.
    wa.WormBase.assert_db_version_consistency = lambda self: None
    na = wa.NeuroAtlas(merge_bilateral=False, merge_dorsoventral=False,
                       merge_numbered=False, verbose=False)
    na_names = [str(n) for n in na.neuron_ids]
    na_idx = {n: i for i, n in enumerate(na_names)}
    return na, na_names, na_idx


def _cook_to_atlas_name(nm):
    """Map a Cook connectome neuron name to the wormneuroatlas neuron id.
    AWC uses ON/OFF in the atlas (Fenyves convention: AWCL=AWC^OFF, AWCR=AWC^ON);
    CAN neurons are absent from the atlas (and have essentially no chemical synapses)."""
    if nm == "AWCL":
        return "AWCOFF"
    if nm == "AWCR":
        return "AWCON"
    return nm


def _collapse_sign(sign_kij, q_na, p_na):
    """Collapse the per-NT potential-synapse sign cube into a single confident sign for the
    edge pre=p_na -> post=q_na. sign_kij[k, post, pre] in {+1, -1, 0(=single-NT conflict),
    nan(=no prediction)}.

    Returns +1.0 / -1.0 for a confident non-conflicting prediction, or None for
    uncovered (no prediction, single-NT opposing-receptor conflict, or cross-NT conflict)."""
    v = sign_kij[:, q_na, p_na]
    present = ~np.isnan(v)
    if not present.any():
        return None
    vals = v[present]
    has_pos = bool(np.any(vals == 1))
    has_neg = bool(np.any(vals == -1))
    has_zero = bool(np.any(vals == 0))
    if has_zero or (has_pos and has_neg):
        return None  # conflicting -> uncovered -> fall back to B
    if has_pos:
        return 1.0
    if has_neg:
        return -1.0
    return None


def build(threshold=CENGEN_THRESHOLD, verbose=True):
    if not os.path.exists(CONNECTOME_NPZ):
        raise SystemExit(f"missing exported connectome {CONNECTOME_NPZ}; run export_connectome.py")

    _orig_h5 = _install_leakage_guard()
    build_ts = datetime.now(timezone.utc).isoformat()

    # ---- anatomical connectome (the exact Cook edge set + ordering worm_infer uses) ----
    z = np.load(CONNECTOME_NPZ, allow_pickle=True)
    names = [str(n) for n in z["names"]]
    chem = z["chem"].astype(np.float32)
    signB = z["sign"].astype(np.float32)           # per-neuron presynaptic default: -1 GABA / +1
    N = len(names)
    pre_i, post_j = np.nonzero(chem)                 # chemical edge list (pre, post)
    n_edge = len(pre_i)

    # ---- receptor-derived potential-synapse sign (CeNGEN x NT x Fenyves rule) ----
    na, na_names, na_idx = _load_atlas()
    cengen_meta = na.cengen.get_metadata()
    nt_order = list(na.synapsesign.get_neurotransmitters())
    sign_kij = na.get_chemical_synapse_sign(gene_exp_kwargs={"th": threshold})  # (3, post, pre)

    # receptor gene lists (for provenance)
    receptor_genes = {}
    for nt in nt_order:
        receptor_genes[nt] = {
            "excitatory": [str(g) for g in na.synapsesign.get_receptors_for(nt, "pos")],
            "inhibitory": [str(g) for g in na.synapsesign.get_receptors_for(nt, "neg")],
        }

    # ---- per-edge assignment ----
    sign_edge = np.empty(n_edge, dtype=np.int8)       # final s_ij in {+1,-1}
    covered = np.zeros(n_edge, dtype=bool)            # receptor-derived (vs fallback)
    flip = np.zeros(n_edge, dtype=bool)              # differs from B's presyn default
    chem_count = np.empty(n_edge, dtype=np.int32)      # synapse count (for degree strata)
    unmapped_pre = unmapped_post = 0

    for e in range(n_edge):
        p, q = int(pre_i[e]), int(post_j[e])
        chem_count[e] = int(round(float(chem[p, q])))
        default = -1 if signB[p] < 0 else 1
        pna = na_idx.get(_cook_to_atlas_name(names[p]))
        qna = na_idx.get(_cook_to_atlas_name(names[q]))
        s = None
        if pna is None:
            unmapped_pre += 1
        elif qna is None:
            unmapped_post += 1
        else:
            s = _collapse_sign(sign_kij, qna, pna)
        if s is None:
            sign_edge[e] = default
            covered[e] = False
        else:
            sign_edge[e] = int(s)
            covered[e] = True
            if int(s) != default:
                flip[e] = True

    n_cov = int(covered.sum())
    n_flip = int(flip.sum())
    n_fallback = n_edge - n_cov
    cov_pos = int(((sign_edge == 1) & covered).sum())
    cov_neg = int(((sign_edge == -1) & covered).sum())
    flip_nonGABA_to_inh = int((flip & (signB[pre_i] > 0)).sum())
    flip_GABA_to_exc = int((flip & (signB[pre_i] < 0)).sum())

    # restore h5py (leave the process clean)
    import h5py
    h5py.File = _orig_h5

    counts = dict(
        n_neurons=N,
        n_chem_edges=n_edge,
        n_covered=n_cov,
        n_fallback=n_fallback,
        coverage_frac=n_cov / n_edge,
        n_flips=n_flip,
        flip_fraction=n_flip / n_edge,
        covered_excitatory=cov_pos,
        covered_inhibitory=cov_neg,
        flip_nonGABA_presyn_to_inhibitory=flip_nonGABA_to_inh,
        flip_GABA_presyn_to_excitatory=flip_GABA_to_exc,
        B_presyn_default_inhibitory_edges=int((signB[pre_i] < 0).sum()),
        cook_neurons_absent_from_atlas=sorted(set(names) - set(na_names)),
        edges_with_unmapped_pre=unmapped_pre,
        edges_with_unmapped_post=unmapped_post,
    )

    provenance = dict(
        schema="obri.exp-worm.receptor-sign-table/1",
        experiment="EXP-WORM/ADD-MEASURED-PROPERTY candidate (b)",
        honesty_label="receptor-expression-derived [INFERRED] postsynaptic synaptic sign; "
                      "NOT per-edge measured. Independent modality (scRNA-seq) and datasets "
                      "(CeNGEN + Fenyves NT atlas + Fenyves rule), distinct from the "
                      "DANDI:001075 functional recordings.",
        build_timestamp_utc=build_ts,
        cengen_threshold=threshold,
        cengen_threshold_note="4 = stringent (wormneuroatlas default); highest-confidence "
                              "receptor calls, fewest opposing-receptor conflicts.",
        rule="Fenyves et al. 2020 NT+R: postsynaptic ionotropic receptor polarity x "
             "presynaptic NT identity. Covered = confident non-conflicting prediction; "
             "uncovered (no prediction / opposing-receptor conflict) -> B presyn default "
             "(M superset B).",
        nt_order=nt_order,
        receptor_genes=receptor_genes,
        sources=dict(
            connectome=dict(
                name="Cook et al. 2019 hermaphrodite connectome",
                via="cect ConnectomeToolbox Cook2019HermReader (EXP-CELEGANS01 loader)",
                exported_artifact="experiments/EXP-WORM/gpu/outputs/cook_herm.npz",
                n_chem_edges=n_edge, n_neurons=N),
            cengen=dict(
                name="CeNGEN single-cell RNA-seq receptor expression",
                citation="Taylor et al. 2021, Cell, doi:10.1016/j.cell.2021.06.023",
                accession="GEO GSE136049 / cengen.org",
                version=cengen_meta.get("version"),
                description=cengen_meta.get("description"),
                delivered_via="wormneuroatlas.Cengen (cengen.h5, cengen_021821_*)"),
            nt_atlas=dict(
                name="presynaptic neurotransmitter identity",
                citation="Fenyves et al. 2020, PLoS Comput Biol, "
                         "doi:10.1371/journal.pcbi.1007974 (PMID 33347479); NT assignments "
                         "consistent with the Hobert-lab complete NT atlas (Wang/Hobert "
                         "et al. 2024, eLife, doi:10.7554/eLife.95402)",
                delivered_via="wormneuroatlas.SynapseSign (journal.pcbi.1007974.s003.xlsx, "
                              "sheet '1. NT expr')"),
            rule=dict(
                name="Fenyves 2020 NT+R synaptic-sign rule",
                citation="Fenyves et al. 2020, doi:10.1371/journal.pcbi.1007974",
                delivered_via="wormneuroatlas.NeuroAtlas.get_chemical_synapse_sign + "
                              "SynapseSign receptor gene table (sheet '2. Receptor gene table')"),
        ),
        dandi_independence=dict(
            statement="This table was built with ZERO access to the DANDI:001075 (Randi/"
                      "Leifer) functional recordings or any held responses. It is a function "
                      "only of CeNGEN expression, the Fenyves NT atlas, the Fenyves rule, and "
                      "the anatomical Cook connectome.",
            functional_atlas_touched=False,
            guard="h5py.File wrapper raises on any funatlas.h5 open; "
                  "NeuroAtlas.load_signal_propagation_atlas monkeypatched to no-op.",
            held_responses_read=False,
        ),
        counts=counts,
        outputs=dict(table="receptor_sign_table.npz", provenance="receptor_sign_table.provenance.json"),
    )

    # ---- write frozen table (committable derived artifact) ----
    np.savez_compressed(
        OUT_NPZ,
        schema=np.array("obri.exp-worm.receptor-sign-table/1"),
        names=np.array(names),
        signB=signB.astype(np.int8),                 # per-neuron presynaptic default
        pre=pre_i.astype(np.int16),
        post=post_j.astype(np.int16),
        sign=sign_edge,                              # per-edge receptor/fallback sign in {+1,-1}
        covered=covered,
        flip=flip,
        chem_count=chem_count,
        cengen_threshold=np.array(threshold),
        build_timestamp_utc=np.array(build_ts),
    )
    with open(OUT_PROV, "w") as f:
        json.dump(provenance, f, indent=2)

    if verbose:
        print(f"[build] N={N} chem_edges={n_edge}")
        print(f"[build] covered(receptor-derived)={n_cov} ({100*n_cov/n_edge:.1f}%)  "
              f"fallback={n_fallback} ({100*n_fallback/n_edge:.1f}%)")
        print(f"[build] FLIP count={n_flip}  FLIP FRACTION={n_flip/n_edge:.4f} "
              f"({100*n_flip/n_edge:.2f}%)  [nonGABA->inh={flip_nonGABA_to_inh}, "
              f"GABA->exc={flip_GABA_to_exc}]")
        print(f"[build] wrote {OUT_NPZ}")
        print(f"[build] wrote {OUT_PROV}")
    return provenance


def sensitivity_scan():
    """Coverage + flip fraction across CeNGEN thresholds 1-4 (for the build report)."""
    _install_leakage_guard()
    z = np.load(CONNECTOME_NPZ, allow_pickle=True)
    names = [str(n) for n in z["names"]]
    chem = z["chem"].astype(np.float32)
    signB = z["sign"].astype(np.float32)
    pre_i, post_j = np.nonzero(chem)
    n_edge = len(pre_i)
    na, na_names, na_idx = _load_atlas()
    rows = []
    for th in (1, 2, 3, 4):
        sign_kij = na.get_chemical_synapse_sign(gene_exp_kwargs={"th": th})
        cov = fl = 0
        for e in range(n_edge):
            p, q = int(pre_i[e]), int(post_j[e])
            pna = na_idx.get(_cook_to_atlas_name(names[p]))
            qna = na_idx.get(_cook_to_atlas_name(names[q]))
            s = _collapse_sign(sign_kij, qna, pna) if (pna is not None and qna is not None) else None
            if s is not None:
                cov += 1
                default = -1 if signB[p] < 0 else 1
                if int(s) != default:
                    fl += 1
        rows.append(dict(threshold=th, covered=cov, coverage_frac=cov / n_edge,
                         flips=fl, flip_fraction=fl / n_edge))
        print(f"  th={th}  covered={cov:4d} ({100*cov/n_edge:4.1f}%)  "
              f"flips={fl:4d}  flip_fraction={fl/n_edge:.4f}")
    return rows


if __name__ == "__main__":
    if "--sensitivity" in sys.argv:
        sensitivity_scan()
    else:
        build()
