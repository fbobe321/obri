"""Generative neural-dynamics + brain-reconstruction (OBRI PRD v1.7).

A biologically inspired, recurrent, *stateful* neural system whose own dynamics
generate activity, which a hemodynamic observation model turns into predicted fMRI.
fMRI is used to CONSTRAIN and VALIDATE the simulator, never injected as the output
during held-out prediction.

Modules:
  hemodynamics : neural activity -> BOLD (canonical HRF + Balloon-Windkessel) [EXP-GN03]
  neural_mass  : Wilson-Cowan E/I regional populations (model M1)
  spiking      : recurrent spiking populations on circuits.Network (model M2)
  observation  : map population activity -> ROI/voxel predicted response
"""
