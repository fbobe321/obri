#!/bin/bash
# SECONDARY A donor all-active builds (<=4-way). Each donor model is driven on its
# same-cre-line primary non-Htr3a targets' ramps. Pvalb donors -> 321707905;
# Nr5a1 donors -> the 5 Nr5a1 primary cells.
PY=experiments/EXP-MAMM-NEURON01/external/venv310/bin/python
R=experiments/EXP-CIRCUIT-RECON/b2gen_ramp_runner.py
L=experiments/EXP-CIRCUIT-RECON/logs_ramp
NR5A1_TARGETS="386049446,386970660,422738880,476457450,483020137"
PVALB_TARGET="321707905"
run_donor(){ d=$1; t=$2; nice -n 10 $PY $R donor $d $t > $L/donor_$d.log 2>&1; echo "EXIT donor $d rc=$?"; }
export -f run_donor; export PY R L
# jobs: "donor_cid targets"
cat <<EOF | xargs -P 4 -I{} bash -c 'set -- {}; run_donor $1 $2'
333604946 $PVALB_TARGET
341442651 $PVALB_TARGET
396608557 $PVALB_TARGET
471077857 $PVALB_TARGET
318808427 $NR5A1_TARGETS
321906005 $NR5A1_TARGETS
382982932 $NR5A1_TARGETS
EOF
echo "ALL DONORS DONE"
