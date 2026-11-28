#!/usr/bin/env bash
# MICrONS minnie65 structural synapse-size pilot — exact token-free probes (2026-11-27)
# CPU+network only. No auth, no bulk download. Reproduces access verdicts + the ~4 MB size sample.
set -euo pipefail
BOSS="https://bossdb-open-data.s3.amazonaws.com/iarpa_microns/minnie/minnie65/synapse_graph"

# 1) CAVE info API reachable, but datastack/materialize are AUTH-GATED (redirect to Google sign-in = free token needed)
curl -sL "https://global.daf-apis.com/info/api/versions"                                  # -> [2]  (HTTP 200, public)
curl -s -o /dev/null -w "materialize versions HTTP %{http_code}\n" \
  "https://minnie.microns-daf.com/materialize/api/v2/datastack/minnie65_public/versions"   # -> 302 (auth)

# 2) Token-free synapse table on BossDB open-data S3 (anonymous, Accept-Ranges: bytes)
curl -sIL "$BOSS/synapses_pni_2.csv" | grep -iE "content-length|accept-ranges"             # -> 51,020,159,848 bytes, ranges OK
curl -sL  "$BOSS/cave_exports/v1300/synapses_pni_2_v1_filtered_view_header.csv"             # -> column schema

# 3) Bounded ~4.2 MB byte-range sample (NOT a bulk download) -> ~27.8k real synapse rows
curl -s -r 0-4200000 "$BOSS/synapses_pni_2.csv" -o /tmp/microns_syn_head.csv
# v117 synapses_pni_2.csv layout (16 cols), last col = size (cleft voxel count):
#   id, valid, pre_x,pre_y,pre_z, pre_supervoxel, pre_pt_root_id,
#   post_x,post_y,post_z, post_supervoxel, post_pt_root_id, ctr_x,ctr_y,ctr_z, size
