#!/usr/bin/env python3
"""Regression checks for packaging/install.sh."""

from __future__ import annotations

import io
import os
import pathlib
import shutil
import subprocess
import sys
import tarfile
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "packaging" / "install.sh"
APP_ID = "ai.storyteller.solvecraft"


def make_synthetic_tarball(dest: pathlib.Path) -> None:
    prefix = "solidcraft-0.0.0-linux-x86_64"
    files: dict[str, tuple[bytes, int]] = {
        f"{prefix}/bin/solidcraft": (b"#!/bin/sh\necho solidcraft-stub\n", 0o755),
        f"{prefix}/bin/solidcraft-cli": (b"#!/bin/sh\necho solidcraft-cli-stub\n", 0o755),
        f"{prefix}/share/applications/{APP_ID}.desktop": (
            (
                "[Desktop Entry]\n"
                "Type=Application\n"
                "Name=SolidCraft\n"
                "Exec=solidcraft %f\n"
                "TryExec=solidcraft\n"
                f"Icon={APP_ID}\n"
            ).encode("utf-8"),
            0o644,
        ),
        f"{prefix}/share/mime/packages/{APP_ID}.xml": (b"<mime-info/>\n", 0o644),
        f"{prefix}/share/metainfo/{APP_ID}.metainfo.xml": (b"<component/>\n", 0o644),
        f"{prefix}/share/icons/hicolor/64x64/apps/{APP_ID}.png": (b"PNG", 0o644),
        f"{prefix}/share/doc/solidcraft/LICENSE-MIT": (b"MIT\n", 0o644),
    }
    with tarfile.open(dest, "w:gz") as tf:
        for name, (data, mode) in files.items():
            info = tarfile.TarInfo(name=name)
            info.size = len(data)
            info.mode = mode
            tf.addfile(info, io.BytesIO(data))


def find_usable_bash() -> str | None:
    candidates = [shutil.which("bash")]
    if sys.platform == "win32":
        # Prefer Git Bash on Windows; system32/bash.exe may be an unconfigured WSL stub.
        for path in (
            r"C:\Program Files\Git\bin\bash.exe",
            r"C:\Program Files (x86)\Git\bin\bash.exe",
        ):
            if os.path.isfile(path):
                candidates.insert(0, path)
    for cand in candidates:
        if not cand:
            continue
        if sys.platform == "win32" and cand.lower().endswith(r"\system32\bash.exe"):
            continue
        try:
            proc = subprocess.run([cand, "-c", "echo ok"], capture_output=True, text=True, timeout=10)
            if proc.returncode == 0 and proc.stdout.strip() == "ok":
                return cand
        except (OSError, subprocess.SubprocessError):
            continue
    return None


def main() -> int:
    raw = SCRIPT.read_bytes()
    assert b"\r\n" not in raw, "packaging/install.sh must use LF line endings, not CRLF"
    assert raw.startswith(b"#!/usr/bin/env bash\n"), "packaging/install.sh must start with bash shebang"

    bash = find_usable_bash()
    if bash is None:
        print("install_sh_test: LF/shebang ok (no usable bash found on this host; skipping runtime test)")
        return 0

    subprocess.run([bash, "-n", str(SCRIPT)], check=True)
    help_out = subprocess.run([bash, str(SCRIPT), "--help"], check=True, capture_output=True, text=True)
    assert "--from" in help_out.stdout and "--uninstall" in help_out.stdout

    # Full install/uninstall round-trip only runs on Unix hosts (Linux/macOS).
    if sys.platform == "win32":
        print("install_sh_test: LF/shebang/syntax/--help ok (skipping POSIX install test on Windows)")
        return 0

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = pathlib.Path(tmp)
        tarball = tmp_path / "solidcraft-0.0.0-linux-x86_64.tar.gz"
        prefix = tmp_path / "prefix"
        make_synthetic_tarball(tarball)

        subprocess.run([bash, str(SCRIPT), "--from", str(tarball), "--prefix", str(prefix)], check=True)
        assert (prefix / "bin" / "solidcraft").is_file()
        assert (prefix / "bin" / "solidcraft-cli").is_file()
        desktop = prefix / "share" / "applications" / f"{APP_ID}.desktop"
        assert desktop.is_file()
        desktop_text = desktop.read_text(encoding="utf-8")
        assert f'Exec="{prefix / "bin" / "solidcraft"}" %f' in desktop_text, desktop_text
        assert (prefix / "share" / "mime" / "packages" / f"{APP_ID}.xml").is_file()
        assert (prefix / "share" / "metainfo" / f"{APP_ID}.metainfo.xml").is_file()
        assert (prefix / "share" / "icons" / "hicolor" / "64x64" / "apps" / f"{APP_ID}.png").is_file()
        assert (prefix / "share" / "doc" / "solidcraft" / "LICENSE-MIT").is_file()

        subprocess.run([bash, str(SCRIPT), "--uninstall", "--prefix", str(prefix)], check=True)
        assert not (prefix / "bin" / "solidcraft").exists()
        assert not (prefix / "bin" / "solidcraft-cli").exists()
        assert not desktop.exists()
        assert not (prefix / "share" / "mime" / "packages" / f"{APP_ID}.xml").exists()
        assert not (prefix / "share" / "metainfo" / f"{APP_ID}.metainfo.xml").exists()
        assert not (prefix / "share" / "icons" / "hicolor" / "64x64" / "apps" / f"{APP_ID}.png").exists()
        assert not (prefix / "share" / "doc" / "solidcraft").exists()

    print("install_sh_test: ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
