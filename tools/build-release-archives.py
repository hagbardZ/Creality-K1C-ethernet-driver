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
    if rel.suffix in {".sh", ".py"} and (parts[0] in {"scripts", "runtime", "tests", "tools"} or parts[0] == "package"):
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

    hash_lines = [f"{digests[name]}  modules/{name}" for name in MODULES]
    (package / "module-hashes.sha256").write_text("\n".join(hash_lines) + "\n", encoding="utf-8", newline="\n")

    manifest = [
        "package=k1c-usb-ethernet",
        f"version={VERSION}",
        "build_source=local-build-tools-release-archive",
        "install_location=selected_by_local_installer",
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
        "The runtime scripts use the local build-tools paths. The SDK, kernel "
        "tree, cross-toolchain and private build paths are not bundled. No "
        "physical field test was performed for the newly supported adapters.\n",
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
        (Path("package") / p.relative_to(package) for p in package.rglob("*") if p.is_file()),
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
