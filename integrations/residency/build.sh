#!/bin/sh
# Run from the KINETIQ checkout on a Mac with the reviewed source worktrees.
set -eu
: "${CORE:?set CORE}" "${STORM:?set STORM}" "${SPATIALDB:?set SPATIALDB}" "${MUTSEA:?set MUTSEA}" "${VIEWER:?set VIEWER}"
out=${1:-dist/residency}
mkdir -p "$out"
out=$(cd "$out" && pwd)
base=${CORE_BUILD:-$out/core}
if [ -z "${CORE_BUILD:-}" ]; then
    cmake -S "$CORE" -B "$base" -G Ninja -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
        -DOPENSSL_ROOT_DIR="$(brew --prefix openssl)"
    cmake --build "$base" --parallel 5
    ctest --test-dir "$base" --output-on-failure
fi
cmake -S integrations/residency -B "$out" -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DCORE="$CORE" -DCORE_BUILD="$base" -DSTORM="$STORM" -DSPATIALDB="$SPATIALDB" -DMUTSEA="$MUTSEA"
cmake --build "$out" --parallel 5
swiftc "$VIEWER/viewer-x/WorldseedNavigation.swift" integrations/residency/main.swift -o "$out/navigation"
