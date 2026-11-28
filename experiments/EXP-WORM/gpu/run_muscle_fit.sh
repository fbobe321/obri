#!/usr/bin/env bash
# EXP-WORM B-MUSCLE: bounded 3-stage GPU1 muscle-dynamics crawl fit.
# Two pronged like B-LOCO: (1) full-box seed0, (2) live-regime seed7. Stated termination:
# fixed budgets, no unbounded sweep. GPU1 ONLY (CUDA_VISIBLE_DEVICES=1); never touches GPU0.
set -u
cd "$(dirname "$0")"
PY=${ENV_PREFIX}/bin/python
export CUDA_VISIBLE_DEVICES=1
OUT=outputs
DUR=60
NA=40000
TOPK=64
BEACH=200

echo "== [full-box seed0] =="
$PY worm_muscle_fit.py --device cuda --duration $DUR --dt 0.01 --n-rec 150 \
    --chunk 8192 --n-stage-a $NA --topk $TOPK --b-each $BEACH --seed 0
for f in report all ensemble; do
  [ -f $OUT/musclefit_${f}.* ] && for g in $OUT/musclefit_${f}.*; do cp -f "$g" "${g/musclefit_/musclefit_fullbox_}"; done
done
cp -f $OUT/musclefit_report.json $OUT/musclefit_fullbox_report.json 2>/dev/null

echo "== [live-regime seed7] =="
$PY worm_muscle_fit.py --device cuda --duration $DUR --dt 0.01 --n-rec 150 \
    --live-regime --chunk 8192 --n-stage-a $NA --topk $TOPK --b-each $BEACH --seed 7
cp -f $OUT/musclefit_report.json $OUT/musclefit_live_report.json 2>/dev/null
cp -f $OUT/musclefit_all.npz $OUT/musclefit_live_all.npz 2>/dev/null
[ -f $OUT/musclefit_ensemble.npz ] && cp -f $OUT/musclefit_ensemble.npz $OUT/musclefit_live_ensemble.npz

echo "ALL_DONE exit=$?"
