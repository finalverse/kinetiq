#!/bin/sh
# Usage: sh integrations/forms/build.sh /path/to/finalverse /empty/output
set -eu
umask 077
core=$(cd "$1" && pwd)
mkdir -p "$2"
out=$(cd "$2" && pwd)
cd "$(dirname "$0")"
clang++ -O2 -std=c++20 -I"$core/core/include" -I"$core/civilization/include" \
  -c "$core/civilization/src/civilization_os.cpp" -o "$out/civ.o"
clang -O2 -std=c17 -pedantic-errors -I"$core/core/include" -I"$core/civilization/include" \
  -c Guest.c -o "$out/Guest.o"
swiftc -O -import-objc-header Guest.h River.swift "$out/civ.o" "$out/Guest.o" -lc++ -o "$out/River"
cat > "$out/Open River.command" <<'LAUNCH'
#!/bin/sh
set -eu
cd "$(dirname "$0")"
exec ./River
LAUNCH
chmod 700 "$out/Open River.command"
