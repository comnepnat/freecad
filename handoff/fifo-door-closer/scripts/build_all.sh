#!/usr/bin/env bash
# Dựng lại 4 hình: bash build_all.sh  (cần python3, node + playwright)
set -e
cd "$(dirname "$0")"
mkdir -p ../images
for pair in "make_roller_vs_slide:fifo_minh_hoa" "make_push_lane:lan_day_inox" "make_p80_options:lan_p80_3_phuong_an" "make_multilane_rack:gia_inox_nhieu_lan"; do
  s=${pair%%:*}; o=${pair##*:}
  python3 $s.py /tmp/$o.svg
  node render.js /tmp/$o.svg ../images/$o.png 2
done
