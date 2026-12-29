#!/bin/sh
# Run after build.sh. The locked Core tree supplies the Rust reference.
set -eu
umask 077
core=$(cd "$1" && pwd)
out=$(cd "$2" && pwd)
scene=$3
python3 -B "$core/after-dawn/check_embodiment.py" "$scene" > "$out/legacy.json"
cd "$(dirname "$0")"
export CARGO_TARGET_DIR="$out/rust-target"
cargo test --locked --offline --manifest-path "$core/Cargo.toml" -p finalverse-embodiment > "$out/rust.log"
deps="$out/refs"
mkdir -p "$deps"
find "$CARGO_TARGET_DIR/debug" \( -name '*.rlib' -o -name '*.dylib' \) -exec ln -sf {} "$deps/" \;
set -- "$deps"/libfinalverse_embodiment-*.rlib
test "$#" = 1
rustc --edition=2024 --extern finalverse_embodiment="$1" -L "dependency=$deps" compare.rs \
  -C "link-arg=$out/Guest.o" -C "link-arg=$out/civ.o" -l c++ -o "$out/compare"
"$out/compare" > "$out/comparison.txt"
