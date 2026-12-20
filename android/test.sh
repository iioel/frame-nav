#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

OUT="$(mktemp -d)"
trap 'rm -rf "$OUT"' EXIT

javac --release 8 -d "$OUT" src/com/photoframe/navbar/NavValidation.java tests/NavValidationTest.java
java -cp "$OUT" com.photoframe.navbar.NavValidationTest
