#!/bin/sh
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
. "$ROOT/scripts/lib.sh"

ENV_FILE=
usage() {
  cat <<'EOF'
Build mii.ko, usbnet.ko, asix.ko, cdc_ncm.ko, and r8152.ko.

Usage:
  scripts/build-modules.sh --env ../k1c-build.env

Required:
  --env FILE    Build config copied from config/build.env.example.

Outputs:
  output/modules/mii.ko
  output/modules/usbnet.ko
  output/modules/asix.ko
  output/modules/cdc_ncm.ko
  output/modules/r8152.ko
  output/logs/build-modules.log

Safety:
  Confirms USB ID 2001:3c05 is declared in the ASIX source before building.
  Confirms USB ID 0bda:8153 is declared in the RTL8152 source before building.
  Builds only the five expected modules and copies them to output/modules/.
EOF
}
while [ "$#" -gt 0 ]; do
  case "$1" in
    --env) ENV_FILE=${2:-}; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) die "unknown argument: $1" ;;
  esac
done

[ -n "$ENV_FILE" ] || die "missing --env"
"$ROOT/scripts/check-environment.sh" --env "$ENV_FILE"
load_env_file "$ENV_FILE"
"$ROOT/scripts/check-asix-device-id.sh" --kernel-dir "$KERNEL_DIR"
"$ROOT/scripts/check-realtek-device-id.sh" --kernel-dir "$KERNEL_DIR"

OUTPUT_DIR=${OUTPUT_DIR:-output/modules}
BUILD_LOG_DIR=${BUILD_LOG_DIR:-output/logs}
mkdir -p "$OUTPUT_DIR" "$BUILD_LOG_DIR"

set --
for src in $(expected_module_source_paths); do
  set -- "$@" "$src"
done
log="$BUILD_LOG_DIR/build-modules.log"
note "building selected modules only"
make -C "$KERNEL_DIR" ARCH="$ARCH" CROSS_COMPILE="$CROSS_COMPILE" "$@" >"$log" 2>&1

for src in "$@"; do
  name=$(basename "$src")
  [ -f "$KERNEL_DIR/$src" ] || die "expected built module missing: $src"
  cp "$KERNEL_DIR/$src" "$OUTPUT_DIR/$name"
done

{
  printf 'version=%s\n' "$(cat "$ROOT/VERSION")"
  printf 'kernel_release=%s\n' "$KERNEL_RELEASE"
  printf 'arch=%s\n' "$ARCH"
  printf 'modules=%s\n' "mii.ko usbnet.ko asix.ko cdc_ncm.ko r8152.ko"
  date -u '+built_utc=%Y-%m-%dT%H:%M:%SZ'
} >"$OUTPUT_DIR/build-metadata.txt"

: >"$OUTPUT_DIR/SHA256SUMS"
for module in $(expected_modules); do
  sha256sum "$OUTPUT_DIR/$module" >>"$OUTPUT_DIR/SHA256SUMS"
done
note "modules copied to $OUTPUT_DIR"
