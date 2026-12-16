#!/usr/bin/env bash
# Build nannou_render (nannou 0.20 on Bevy) and render it with no screen: Xvfb + Mesa lavapipe
# (software Vulkan) when there is no DISPLAY. Renders seed 7 twice and seed 8 once, then
# check_nannou.py checks the pictures. Usage: run_nannou.sh [gallery_png]
# The first build compiles ~450 crates (Bevy); the target dir is kept in
# ${NANNOU_TARGET:-~/.cache/creative-coding-skills/nannou-target} so later runs take seconds.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
out="${1:-}"
export CARGO_TARGET_DIR="${NANNOU_TARGET:-$HOME/.cache/creative-coding-skills/nannou-target}"
mkdir -p "$CARGO_TARGET_DIR"
(cd "$here" && cargo build --locked --quiet)
bin="$CARGO_TARGET_DIR/debug/nannou_render"
run=()
if [ -z "${DISPLAY:-}" ]; then
  command -v xvfb-run >/dev/null || { echo "no DISPLAY and no xvfb-run"; exit 5; }
  run=(xvfb-run -a -s "-screen 0 1024x768x24")
  lvp=/usr/share/vulkan/icd.d/lvp_icd.json
  [ -f "$lvp" ] && export VK_ICD_FILENAMES="${VK_ICD_FILENAMES:-$lvp}"
fi
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
for job in "7 a" "7 b" "8 c"; do
  set -- $job
  timeout 120 "${run[@]}" "$bin" "$tmp/$2.png" "$1" >"$tmp/$2.log" 2>&1 \
    || { tail -20 "$tmp/$2.log"; echo "FAIL render seed $1"; exit 1; }
  [ -s "$tmp/$2.png" ] || { tail -20 "$tmp/$2.log"; echo "FAIL no screenshot for seed $1"; exit 1; }
done
grep -ao 'AdapterInfo { name: "[^"]*"' "$tmp/a.log" | head -1 || true
python3 "$here/check_nannou.py" "$tmp/a.png" "$tmp/b.png" "$tmp/c.png"
if [ -n "$out" ]; then cp "$tmp/a.png" "$out"; fi
