#!/usr/bin/env bash
# EXP-ANAT00 — prove TOKEN-FREE anonymous access to MICrONS static tables on BossDB open-data S3.
# Bounded: HEAD/range probes + the tiny (14 KB) coregistration release sample only. No bulk download.
set -euo pipefail
S3=https://bossdb-open-data.s3.amazonaws.com/iarpa_microns/minnie
for u in \
  "$S3/functional_coregistration/func_unit_em_match_release.csv" \
  "$S3/proofreading_status/proofreading_status_public_release.csv" \
  "$S3/minnie65/nucleus_neuron_classification/nucleus_neuron_svm.csv" \
  "$S3/minnie65/nucleus_detection/nucleus_detection_v0.csv" \
  "$S3/minnie65/synapse_graph/synapses_pni_2.csv" ; do
  sz=$(curl -sI --max-time 40 "$u" | awk 'tolower($1)=="content-length:"{gsub("\r","",$2);print $2}')
  echo "bytes=${sz:-NA}  ${u##*/}"
done
# Whole coregistration release sample is tiny; fetch head only for proof.
curl -s --max-time 40 -r 0-400 "$S3/functional_coregistration/func_unit_em_match_release.csv"
