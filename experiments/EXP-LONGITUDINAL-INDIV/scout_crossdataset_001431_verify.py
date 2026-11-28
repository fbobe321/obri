import h5py, numpy as np
base='${OBRI_DATA_DIR}/dandi/001431/sub-sub1/'
# --- tuning.nwb: tracking table ---
t=h5py.File(base+'sub-sub1_ses-ses1_tuning.nwb','r')
att=t['acquisition/attendance/data'][:]          # (15 days, 1204 units) bool
tunedDG=t['acquisition/tuned_DG/data'][:]        # (15,1037) bool
print('attendance shape', att.shape, '(days x units)')
days_present=att.sum(0)                           # per unit, #days present
print('units present >=8 days:', int((days_present>=8).sum()),
      '| >=10:', int((days_present>=10).sum()),
      '| all 15:', int((days_present>=15).sum()))
print('tuned_DG shape', tunedDG.shape, 'mean per-day tuned frac', round(float(tunedDG.mean()),3))
# --- tsdg.nwb: graded spikes + decode ---
f=h5py.File(base+'sub-sub1_ses-ses1_tsdg.nwb','r')
mm=f['acquisition/myMatrix/data']                 # (N,4) neuron,day,condition,trial
sti=f['units/spike_times_index'][:]               # cumulative end offsets per row
st=f['units/spike_times']                         # all spike timestamps (bins)
N=mm.shape[0]
# load myMatrix in full (14.4M x 4 float -> ~460MB; sample instead)
mmv=mm[:]                                          # neuron,day,condition,trial
neuron=mmv[:,0].astype(int); day=mmv[:,1].astype(int)
cond=mmv[:,2].astype(int); trial=mmv[:,3].astype(int)
print('myMatrix neurons', neuron.min(),'-',neuron.max(),'| days',day.min(),'-',day.max(),
      '| cond', cond.min(),'-',cond.max(),'| trial',trial.min(),'-',trial.max())
# DG condition = 16 directions 0:22.5:337.5. The 'condition' col encodes direction index for DG file.
uc=np.unique(cond); print('distinct DG conditions:', len(uc), uc[:20])
# spike count per row = graded response
def nspk(i):
    s=0 if i==0 else sti[i-1]; e=sti[i]; return int(e-s)
# pick a well-tracked, DG-tuned neuron
dg_tuned_units=np.where(tunedDG.any(0))[0]+1       # 1-indexed unit ids tuned on some day
cand=[u for u in range(1,1205) if days_present[u-1]>=12]
print('example well-tracked units (>=12 days):', cand[:8])
U=cand[0]
for DAY in [day[neuron==U].min(), day[neuron==U].max()]:
    sel=np.where((neuron==U)&(day==DAY))[0]
    # mean spike count per condition (direction)
    counts={}
    for i in sel:
        counts.setdefault(cond[i],[]).append(nspk(i))
    curve={k:round(float(np.mean(v)),2) for k,v in sorted(counts.items())}
    vals=np.array(list(curve.values()))
    print(f'unit {U} day {DAY}: tuning curve over {len(curve)} conditions, '
          f'range[{vals.min()},{vals.max()}], mean {vals.mean():.2f} -> graded, non-degenerate={vals.std()>0}')
    print('   curve:', curve)
