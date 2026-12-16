#!/usr/bin/env bash
# Builds glicol-render (the `glicol` crate from crates.io, MIT) and runs check_glicol.py on the scenes.
# Usage: run_glicol.sh <out.png>
# The build goes to $GLICOL_TARGET (default ~/.cache/creative-coding-skills/glicol-target), never into the repo.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
PNG="$1"
CARGO="$(command -v cargo || echo "$HOME/.cargo/bin/cargo")"
export CARGO_TARGET_DIR="${GLICOL_TARGET:-${XDG_CACHE_HOME:-$HOME/.cache}/creative-coding-skills/glicol-target}"
"$CARGO" build --quiet --release --locked --manifest-path "$HERE/Cargo.toml"
python3 -I "$HERE/check_glicol.py" --bin "$CARGO_TARGET_DIR/release/glicol-render" --png "$PNG"
