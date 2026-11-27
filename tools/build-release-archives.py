#!/usr/bin/env python3
import argparse
import gzip
import hashlib
import io
import shutil
import tarfile
import zipfile
from pathlib import Path

PROJECT = "creality-k1c-ethernet-driver"
VERSION = (Path(__file__).resolve().parents[1] / "VERSION").read_text(encoding="utf-8").strip()
PREFIX = f"{PROJECT}-v{VERSION}"
EPOCH = 1704067200
ZIP_DT = (2024, 1, 1, 0, 0, 0)
MODULES = ("mii.ko", "usbnet.ko", "asix.ko", "cdc_ncm.ko", "r8152.ko")
EXCLUDE_DIRS = {
    ".git",
    ".github",
    "__pycache__",
    "dist",
    "output",
    "build",
    "package-work",
    "downloads",
    "vendor",
    "sdk",
    "toolchain",
    "kernel",
    "sysroot",
    "firmware",
    "private",
    "evidence",
    "ingenic-linux-kernel4.4.94-x2000_v12-v8.0-20220125",
}
EXCLUDE_FILES = {
    "RELEASE-FILES.sha256",
    "ingenic-linux-kernel4.4.94-x2000_v12-v8.0-20220125.tar.bz2",
    "k1c-usb-ethernet-v1.0.5-runtime.tar.gz",
}

INSTALLER = """#!/bin/sh
set -eu

VERSION=__VERSION__
EXPECTED_KERNEL=4.4.94
DEFAULT_INSTALL_DIR=/usr/data/k1c-usb-ethernet-local
BOOT_HOOK="${BOOT_HOOK:-/etc/init.d/usb_ethernet_primary}"
SCRIPT_DIR="$(CDPATH= cd "$(dirname "$0")" && pwd)"
PACKAGE_DIR="$SCRIPT_DIR"

usage() {
  cat <<EOF
Usage: sh install.sh [--enable-boot] [--dest DIR]

Installs the v$VERSION local-build USB Ethernet runtime for the supported K1C ABI.
Without --enable-boot, boot integration is left unchanged. A successful
--enable-boot installation adds $BOOT_HOOK.
EOF
}

enable_boot=0
dest="$DEFAULT_INSTALL_DIR"

while [ "$#" -gt 0 ]; do
  case "$1" in
    --enable-boot)
      enable_boot=1
      shift
      ;;
    --dest)
      [ "$#" -ge 2 ] || { usage >&2; exit 2; }
      dest="$2"
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      usage >&2
      exit 2
      ;;
  esac
done

fail() {
  echo "install: ERROR: $*" >&2
  exit 1
}

[ "$(uname -r)" = "$EXPECTED_KERNEL" ] ||
  fail "unsupported kernel $(uname -r), expected $EXPECTED_KERNEL"
[ -f "$PACKAGE_DIR/module-hashes.sha256" ] ||
  fail "missing module-hashes.sha256 beside install.sh: $PACKAGE_DIR/module-hashes.sha256"
[ -f "$PACKAGE_DIR/SHA256SUMS" ] ||
  fail "missing SHA256SUMS beside install.sh: $PACKAGE_DIR/SHA256SUMS"
[ -f "$PACKAGE_DIR/S46usb_ethernet_primary" ] ||
  fail "missing S46usb_ethernet_primary beside install.sh: $PACKAGE_DIR/S46usb_ethernet_primary"
( cd "$PACKAGE_DIR" && sha256sum -c module-hashes.sha256 ) ||
  fail "module hash verification failed"
( cd "$PACKAGE_DIR" && sha256sum -c SHA256SUMS ) ||
  fail "package integrity verification failed"

case "$dest" in
  /*) ;;
  *) fail "installation destination must be an absolute path" ;;
esac
case "$dest" in
  /|*/.|*/..|*/../*|*/./*) fail "unsafe installation destination: $dest" ;;
esac
[ ! -e "$dest" ] && [ ! -L "$dest" ] ||
  fail "destination exists at $dest; preserve any logs, uninstall the old package or inspect an earlier partial install before retrying"

if [ "$enable_boot" -eq 1 ]; then
  [ "$dest" = "$DEFAULT_INSTALL_DIR" ] ||
    fail "--enable-boot requires default install path; the boot hook uses $DEFAULT_INSTALL_DIR"
  [ ! -e "$BOOT_HOOK" ] && [ ! -L "$BOOT_HOOK" ] ||
    fail "boot hook already exists at $BOOT_HOOK; refusing to replace it"
  [ -d "$(dirname "$BOOT_HOOK")" ] ||
    fail "boot directory not present: $(dirname "$BOOT_HOOK")"
fi

boot_stage=""
boot_installed=0
created_dest=0
cleanup() {
  rc="$1"
  trap - 0
  if [ -n "$boot_stage" ]; then
    rm -f "$boot_stage" || :
  fi
  if [ "$rc" -ne 0 ]; then
    if [ "$boot_installed" -eq 1 ]; then
      rm -f "$BOOT_HOOK" || echo "install: WARN: failed to remove new boot hook $BOOT_HOOK" >&2
    fi
    if [ "$created_dest" -eq 1 ]; then
      rm -rf "$dest" || echo "install: WARN: failed to remove partial install $dest" >&2
    fi
  fi
  exit "$rc"
}
trap 'cleanup $?' 0
trap 'exit 130' INT
trap 'exit 143' TERM

if [ "$enable_boot" -eq 1 ]; then
  boot_stage="$BOOT_HOOK.k1c-pending-$$"
  [ ! -e "$boot_stage" ] && [ ! -L "$boot_stage" ] ||
    fail "boot staging path already exists: $boot_stage"
  cp "$PACKAGE_DIR/S46usb_ethernet_primary" "$boot_stage" ||
    fail "cannot stage boot hook in $(dirname "$BOOT_HOOK") (check overlay free space); no package was installed. Free overlay space safely or install without --enable-boot"
  chmod 755 "$boot_stage" ||
    fail "cannot set boot hook permissions on $boot_stage"
fi

mkdir -p "$dest" || fail "cannot create installation directory $dest"
created_dest=1
cp -R "$PACKAGE_DIR"/. "$dest"/ ||
  fail "cannot copy runtime package to $dest"
( cd "$dest" && sha256sum -c module-hashes.sha256 ) ||
  fail "installed module hash verification failed"
( cd "$dest" && sha256sum -c SHA256SUMS ) ||
  fail "installed package integrity verification failed"

chmod 755 "$dest"/*.sh "$dest/S46usb_ethernet_primary" ||
  fail "cannot set runtime script permissions"

if [ "$enable_boot" -eq 1 ]; then
  mv "$boot_stage" "$BOOT_HOOK" ||
    fail "cannot atomically install boot hook at $BOOT_HOOK"
  boot_stage=""
  boot_installed=1
fi

printf 'k1c-usb-ethernet-local v%s package-owned install tree\\n' "$VERSION" > "$dest/.package-owned" ||
  fail "cannot finalize package marker"

trap - 0
if [ "$enable_boot" -eq 1 ]; then
  echo "install: boot integration enabled at $BOOT_HOOK"
else
  echo "install: boot integration not enabled (manual start still supported)"
fi
echo "install: installed v$VERSION to $dest"
echo "install: run $dest/start-primary-ethernet.sh to start Ethernet-primary mode"
"""

ROOT_INSTALLER = (
    INSTALLER.replace('PACKAGE_DIR="$SCRIPT_DIR"', 'PACKAGE_DIR="$SCRIPT_DIR/package"')
    .replace(
        "missing module-hashes.sha256 beside install.sh:",
        "missing package/module-hashes.sha256:",
    )
    .replace(
        "missing SHA256SUMS beside install.sh:",
        "missing package/SHA256SUMS:",
    )
    .replace(
        "missing S46usb_ethernet_primary beside install.sh:",
        "missing package/S46usb_ethernet_primary:",
    )
)

BOOT_HOOK_SCRIPT = """#!/bin/sh

PACKAGE_DIR=/usr/data/k1c-usb-ethernet-local
LOG_FILE="$PACKAGE_DIR/primary-ethernet-boot.log"

log() {
  printf '%s boot-primary[%s] %s\\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$$" "$*" >> "$LOG_FILE"
}

device_visible() {
  lsusb 2>/dev/null | grep -Eqi '2001:3c05|0bda:8153|0b95:1790'
}

start_background() {
  (
    i=0
    while [ "$i" -lt 45 ]; do
      if device_visible; then
        log "USB Ethernet device visible after ${i}s"
        "$PACKAGE_DIR/start-primary-ethernet.sh" >> "$LOG_FILE" 2>&1
        log "start-primary rc=$?"
        exit 0
      fi
      sleep 1
      i=$((i + 1))
    done
    log "USB Ethernet device not visible within bounded wait"
  ) &
  log "background starter pid=$!"
}

case "${1:-start}" in
  start)
    log "start requested"
    start_background
    ;;
  stop)
    log "stop requested"
    "$PACKAGE_DIR/stop-primary-ethernet.sh" >> "$LOG_FILE" 2>&1
    log "stop complete"
    ;;
  restart)
    "$0" stop
    "$0" start
    ;;
  *)
    echo "usage: $0 {start|stop|restart}" >&2
    exit 2
    ;;
esac

exit 0
"""


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def source_rels(root: Path) -> list[Path]:
    out = []
    for path in root.rglob("*"):
        rel = path.relative_to(root)
        if path.is_dir():
            continue
        if any(part in EXCLUDE_DIRS for part in rel.parts):
            continue
        if path.name in EXCLUDE_FILES:
            continue
        out.append(rel)
    return sorted(out, key=lambda p: p.as_posix())


def mode_for(rel: Path) -> int:
    parts = rel.parts
    if not parts:
        return 0o644
    if len(parts) == 1 and rel.name == "install.sh":
        return 0o755
    if rel.suffix in {".sh", ".py"} and (parts[0] in {"scripts", "runtime", "tests", "tools"} or parts[0] == "package"):
        return 0o755
    if parts[0] == "package" and rel.name == "S46usb_ethernet_primary":
        return 0o755
    return 0o644


def digest_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def digest_file(path: Path) -> str:
    return digest_bytes(path.read_bytes())


def build_metadata(root: Path) -> str:
    path = root / "output" / "modules" / "build-metadata.txt"
    if not path.is_file():
        return "unknown"
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("built_utc="):
            return line.split("=", 1)[1]
    return "unknown"


def generate_package(root: Path, modules_dir: Path, work: Path) -> list[Path]:
    if work.exists():
        shutil.rmtree(work)
    package = work / "package"
    (package / "modules").mkdir(parents=True)

    digests = {}
    for name in MODULES:
        src = modules_dir / name
        if not src.is_file():
            raise SystemExit(f"missing module for release archive: {src}")
        data = src.read_bytes()
        if not data.startswith(b"\x7fELF"):
            raise SystemExit(f"module does not look like ELF: {src}")
        (package / "modules" / name).write_bytes(data)
        digests[name] = digest_bytes(data)

    for script in sorted((root / "runtime").glob("*.sh")):
        shutil.copyfile(script, package / script.name)
    shutil.copyfile(root / "config" / "runtime.conf.example", package / "config.conf.example")
    (package / "install.sh").write_text(
        INSTALLER.replace("__VERSION__", VERSION),
        encoding="utf-8",
        newline="\n",
    )
    (package / "S46usb_ethernet_primary").write_text(
        BOOT_HOOK_SCRIPT,
        encoding="utf-8",
        newline="\n",
    )
    (work / "install.sh").write_text(
        ROOT_INSTALLER.replace("__VERSION__", VERSION),
        encoding="utf-8",
        newline="\n",
    )

    hash_lines = [f"{digests[name]}  modules/{name}" for name in MODULES]
    (package / "module-hashes.sha256").write_text("\n".join(hash_lines) + "\n", encoding="utf-8", newline="\n")

    manifest = [
        "package=k1c-usb-ethernet",
        f"version={VERSION}",
        "build_source=local-build-tools-release-archive",
        "install_location=/usr/data/k1c-usb-ethernet-local",
        "default_boot_hook=/etc/init.d/usb_ethernet_primary",
        "boot_integration=opt_in_via_installer_flag",
        "expected_kernel=4.4.94",
        "vermagic=4.4.94 SMP preempt mod_unload MIPS32_R2 32BIT",
        "runtime_modules=locally_built",
        "modules=" + " ".join(MODULES),
    ]
    for name in MODULES:
        manifest.append(f"module_{Path(name).stem}_sha256={digests[name]}")
    manifest.extend([
        "adapter_usb_id=2001:3c05",
        "adapter_driver=asix",
        "adapter_usb_id=0bda:8153",
        "adapter_driver=r8152",
        f"built_utc={build_metadata(root)}",
        "field_test=asix_user_reported_link_up_100mbps_full_duplex_rtl8152_not_performed",
        "external_inputs=compatible_prepared_kernel_tree_and_ingenic_mips_toolchain_not_bundled",
    ])
    (package / "package-manifest.txt").write_text("\n".join(manifest) + "\n", encoding="utf-8", newline="\n")

    (package / "README.md").write_text(
        "# Release Package\n\n"
        "This directory mirrors the v1.0.5 runtime payload and bundles the five "
        f"modules built by the v{VERSION} local build-tools workflow.\n\n"
        "## Included Modules\n\n"
        "```text\n"
        + "\n".join(f"modules/{name}" for name in MODULES)
        + "\n```\n\n"
        "Verify the payload from this directory:\n\n"
        "```sh\n"
        "sha256sum -c module-hashes.sha256\n"
        "sha256sum -c SHA256SUMS\n"
        "```\n\n"
        "## Installation\n\n"
        "The archive-root `install.sh` is a full installer that installs this "
        "package directly. You can also run `sh install.sh` from this directory "
        "on a K1C with Linux 4.4.94. "
        "The installer verifies module hashes and package integrity, refuses "
        "an existing destination, and installs to "
        "`/usr/data/k1c-usb-ethernet-local` by default. Use `--dest DIR` for "
        "another absolute path. Boot integration is unchanged unless "
        "`--enable-boot` is passed with the default destination.\n\n"
        "```sh\n"
        "sh install.sh\n"
        "sh install.sh --enable-boot\n"
        "```\n\n"
        "The SDK, kernel tree, cross-toolchain and private build paths are not "
        "bundled. No physical field test was performed for the newly supported "
        "adapters.\n",
        encoding="utf-8",
        newline="\n",
    )

    package_files = sorted(
        (p for p in package.rglob("*") if p.is_file() and p.name != "SHA256SUMS"),
        key=lambda p: p.relative_to(package).as_posix(),
    )
    sums = [f"{digest_file(p)}  {p.relative_to(package).as_posix()}" for p in package_files]
    (package / "SHA256SUMS").write_text("\n".join(sums) + "\n", encoding="utf-8", newline="\n")

    return sorted(
        [Path("install.sh")]
        + [Path("package") / p.relative_to(package) for p in package.rglob("*") if p.is_file()],
        key=lambda p: p.as_posix(),
    )


def archive_entries(root: Path, rels: list[Path], entries: dict[str, tuple[bytes, int]]) -> None:
    for rel in rels:
        entries[f"{PREFIX}/{rel.as_posix()}"] = ((root / rel).read_bytes(), mode_for(rel))


def make_tar(entries: dict[str, tuple[bytes, int]], out: Path) -> None:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tf:
        for name in sorted(entries):
            data, mode = entries[name]
            info = tarfile.TarInfo(name)
            info.size = len(data)
            info.mtime = EPOCH
            info.uid = 0
            info.gid = 0
            info.uname = ""
            info.gname = ""
            info.mode = mode
            tf.addfile(info, io.BytesIO(data))
    with out.open("wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=EPOCH) as gz:
            gz.write(buf.getvalue())


def make_zip(entries: dict[str, tuple[bytes, int]], out: Path) -> None:
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for name in sorted(entries):
            data, mode = entries[name]
            zi = zipfile.ZipInfo(name, ZIP_DT)
            zi.external_attr = (mode & 0xFFFF) << 16
            zf.writestr(zi, data, compress_type=zipfile.ZIP_DEFLATED)


def sha256(path: Path) -> str:
    return digest_file(path)


def main() -> int:
    root = project_root()
    parser = argparse.ArgumentParser()
    parser.add_argument("--modules-dir", default=str(root / "output" / "modules"))
    parser.add_argument("--out", default=str(root / "dist"))
    args = parser.parse_args()

    modules_dir = Path(args.modules_dir).resolve()
    dist = Path(args.out).resolve()
    dist.mkdir(parents=True, exist_ok=True)

    rels = source_rels(root)
    package_rels = generate_package(root, modules_dir, root / "package-work" / "release-archive")

    entries: dict[str, tuple[bytes, int]] = {}
    archive_entries(root, rels, entries)
    archive_entries(root / "package-work" / "release-archive", package_rels, entries)

    tar_path = dist / f"{PREFIX}.tar.gz"
    zip_path = dist / f"{PREFIX}.zip"
    make_tar(entries, tar_path)
    make_zip(entries, zip_path)

    lines = [
        f"{sha256(tar_path)}  {tar_path.name}",
        f"{sha256(zip_path)}  {zip_path.name}",
    ]
    (dist / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    (root / "RELEASE-FILES.sha256").write_text(
        "\n".join(f"{sha256(dist / name)}  dist/{name}" for name in [tar_path.name, zip_path.name]) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
