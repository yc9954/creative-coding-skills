#!/usr/bin/env bash
# Builds TidalCases.hs against tidal-core (TidalCycles' pattern library, GPL-3, used as a dependency and
# not vendored), runs its checks, then queries the same patterns in Strudel and compares the two engines.
# Usage: run_tidal.sh <strudelDepsDir> <out.png>
# Needs: ghc + the colour library (apt-get install ghc libghc-colour-dev; base/containers/text/parsec/deepseq
#        ship with GHC), node, python3 + matplotlib.
# Env:   TIDAL_CORE_SRC=<dir with tidal-core.cabal>  use an unpacked tidal-core instead of downloading
#        tidal-core-1.10.2 from Hackage (checked against the sha256 below).
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
DEPS=$1; PNG=$2
WORK=$(mktemp -d); trap 'rm -rf "$WORK"' EXIT
if [ -z "${TIDAL_CORE_SRC:-}" ]; then
  curl -sSfL -o "$WORK/tc.tar.gz" https://hackage.haskell.org/package/tidal-core-1.10.2/tidal-core-1.10.2.tar.gz
  echo "84c2b0b66e05e2cf0c503fc504bc5201c1d93cd0f38cbdcaf8088794756b1d1d  $WORK/tc.tar.gz" | sha256sum -c --quiet
  mkdir "$WORK/src" && tar -xzf "$WORK/tc.tar.gz" -C "$WORK/src"
  TIDAL_CORE_SRC="$WORK/src/tidal-core-1.10.2"
fi
ghc -O1 -v0 -i"$TIDAL_CORE_SRC/src" -outputdir "$WORK/build" -o "$WORK/tidal-cases" "$HERE/TidalCases.hs"
"$WORK/tidal-cases"
"$WORK/tidal-cases" --dump > "$WORK/tidal.tsv"
node "$HERE/cases.mjs" "$DEPS" 2>&1 | grep -v -e "loaded 🌀" -e "not in browser" > "$WORK/strudel.tsv"
python3 -I "$HERE/compare_tidal_strudel.py" "$WORK/tidal.tsv" "$WORK/strudel.tsv" --png "$PNG"
