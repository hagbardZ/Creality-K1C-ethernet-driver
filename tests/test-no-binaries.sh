#!/bin/sh
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
LOCAL_SDK="$ROOT/ingenic-linux-kernel4.4.94-x2000_v12-v8.0-20220125"
LOCAL_OUTPUT="$ROOT/output"
LOCAL_PACKAGE_WORK="$ROOT/package-work"
bad=$(find "$ROOT" \( -path "$ROOT/.git" -o -path "$LOCAL_SDK" -o -path "$LOCAL_OUTPUT" -o -path "$LOCAL_PACKAGE_WORK" \) -prune -o -type f \( -name '*.ko' -o -name '*.o' -o -name '*.a' -o -name '*.so' -o -name '*.bin' -o -name '*.img' -o -name '*.elf' \) -print)
[ -z "$bad" ] || { echo "$bad"; exit 1; }
echo "no binaries=pass"

