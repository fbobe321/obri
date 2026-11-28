#!/usr/bin/env python
"""EXP-CIRCUIT-RECON extraction: recover per-connection per-condition per-pulse
QC-passing amplitudes from the HELD Allen SynPhys medium DB.

Join path (verified):
  pulse_response(pair_id) -> pulse_response_strength(pos/neg_amp)
                          -> stim_pulse(pulse_number) [via stim_pulse_id]
  stim_pulse.recording_id -> patch_clamp_recording.recording_id -> multi_patch_probe
                             (induction_frequency, recovery_delay)   [presynaptic stim]

Sign: ex -> pos_amp + ex_qc_pass ; in -> neg_amp + in_qc_pass.
Nominal binning: freq in {10,20,50,100,200}; recovery_delay -> nearest of
  {0.125,0.25,0.5,1,2,4}. Keep pulse_number 0..11 (8 induction + 4 recovery).

Writes a pickle cache (NOT committed) under ${OBRI_DATA_DIR}/synphys/cache_circuit_recon/.
"""
import sqlite3, pickle, time, os, sys
import numpy as np

DB = "${OBRI_DATA_DIR}/synphys/synphys_r2.0_medium.sqlite"
CACHE = "${OBRI_DATA_DIR}/synphys/cache_circuit_recon/extract_v1.pkl"

STD_FREQS = [10.0, 20.0, 50.0, 100.0, 200.0]
REC_NOMINAL = np.array([0.125, 0.25, 0.5, 1.0, 2.0, 4.0])
MAX_PULSE = 11  # 0..11

def nom_rec(d):
    if d is None:
        return None
    i = int(np.argmin(np.abs(REC_NOMINAL - d)))
    # tolerate jitter; reject off-nominal (>25% rel error)
    if abs(REC_NOMINAL[i] - d) / REC_NOMINAL[i] > 0.25:
        return None
    return float(REC_NOMINAL[i])

def main():
    c = sqlite3.connect(DB)
    syn = c.execute("""
        SELECT s.id, s.pair_id, s.synapse_type, p.experiment_id,
               cpre.cre_type, cpre.cell_class, cpost.cre_type, cpost.cell_class
        FROM synapse s
        JOIN pair p ON p.id = s.pair_id
        LEFT JOIN cell cpre  ON cpre.id  = p.pre_cell_id
        LEFT JOIN cell cpost ON cpost.id = p.post_cell_id
    """).fetchall()
    print(f"{len(syn)} synapses", flush=True)

    conns = {}
    t0 = time.time()
    for i, (sid, pair_id, stype, exp_id, pre_cre, pre_cls, post_cre, post_cls) in enumerate(syn):
        amp_col = "prs.pos_amp" if stype == "ex" else "prs.neg_amp"
        qc_col = "pr.ex_qc_pass" if stype == "ex" else "pr.in_qc_pass"
        q = f"""
          SELECT mpp.induction_frequency, mpp.recovery_delay, sp.pulse_number, {amp_col}
          FROM pulse_response pr
          JOIN pulse_response_strength prs ON prs.pulse_response_id = pr.id
          JOIN stim_pulse sp ON sp.id = pr.stim_pulse_id
          JOIN patch_clamp_recording pcr ON pcr.recording_id = sp.recording_id
          JOIN multi_patch_probe mpp ON mpp.patch_clamp_recording_id = pcr.id
          WHERE pr.pair_id = ? AND {qc_col} = 1 AND sp.pulse_number <= {MAX_PULSE}
                AND {amp_col} IS NOT NULL
        """
        rows = c.execute(q, (pair_id,)).fetchall()
        if not rows:
            continue
        # cond -> pulse_number -> list of signed amps
        cond = {}
        for f, d, pn, amp in rows:
            if f not in STD_FREQS:
                continue
            rn = nom_rec(d)
            if rn is None:
                continue
            key = (f, rn)
            cond.setdefault(key, {}).setdefault(int(pn), []).append(amp)
        if not cond:
            continue
        # convert to arrays; sign-normalize to positive magnitude (in -> flip)
        sgn = 1.0 if stype == "ex" else -1.0
        cond2 = {}
        for key, pulses in cond.items():
            cond2[key] = {pn: sgn * np.asarray(v, float) for pn, v in pulses.items()}
        conns[pair_id] = dict(
            synapse_id=sid, synapse_type=stype, experiment_id=exp_id,
            pre_cre=pre_cre, pre_cls=pre_cls, post_cre=post_cre, post_cls=post_cls,
            cond=cond2,
        )
        if (i + 1) % 500 == 0:
            print(f"  {i+1}/{len(syn)} pairs, {len(conns)} with data, {time.time()-t0:.0f}s", flush=True)

    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    with open(CACHE, "wb") as fh:
        pickle.dump(conns, fh)
    print(f"wrote {CACHE}: {len(conns)} connections, {time.time()-t0:.0f}s", flush=True)

if __name__ == "__main__":
    main()
