#!/usr/bin/env bash
# Render the printable parts with OpenSCAD (alternative to tools/build_meshes.py).
# Requires OpenSCAD (a recent nightly with the manifold backend is much faster) and python3.
#
#   tools/export_stl.sh                 # all parts -> stl/
#   tools/export_stl.sh tub_fl rail_l_1 # only these parts
#   JOBS=4 tools/export_stl.sh          # limit parallel jobs (default: all CPU cores)
#
# License: MIT (see tools/LICENSE).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/cad"
python3 nas_case_gen.py >/dev/null            # regenerate nas_case.scad + parts.txt from the parameters
mkdir -p "$ROOT/stl" "$ROOT/logs"
if [ $# -gt 0 ]; then PARTS="$*"; else PARTS=$(cut -d" " -f1 parts.txt); fi
JOBS="${JOBS:-$(nproc)}"
BACKEND=""
openscad --help 2>&1 | grep -q -- "--backend" && BACKEND="--backend=manifold"
export BACKEND ROOT

build_part() {
  p="$1"; log="$ROOT/logs/$p.log"; start=$(date +%s)
  if ! openscad $BACKEND --export-format binstl -o "$ROOT/stl/$p.stl" -D "part=\"$p\"" "$ROOT/cad/nas_case.scad" > "$log" 2>&1; then
    echo "FAILED  $p  (see $log)"; return 1
  fi
  if ! python3 "$ROOT/tools/check_mesh.py" "$ROOT/stl/$p.stl" >> "$log" 2>&1; then
    echo "MESH    $p  has bad edges (see $log)"
  else
    echo "ok      $p  ($(( $(date +%s) - start )) s)"
  fi
}
export -f build_part

printf '%s\n' $PARTS | xargs -P "$JOBS" -I{} bash -c 'build_part "$@"' _ {}
echo "Done: stl/"
