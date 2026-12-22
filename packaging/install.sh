#!/usr/bin/env bash
# End-user installer for SolidCraft (Linux x86_64/aarch64 and macOS arm64/x86_64).
#
# Installs `solidcraft` and `solidcraft-cli` (plus the `solvecraft-cli` shim if present),
# along with desktop launcher, MIME definitions, AppStream metadata, icons, and licence files
# on Linux, or `SolidCraft.app` and `solidcraft-cli` on macOS.
#
# Usage:
#   ./install.sh [options]
#
# Options:
#   --version <ver|latest>   Release version/tag to download (default: latest)
#   --from <path>            Offline install from a local .tar.gz, extracted FHS dir, or .dmg
#   --from-build [dir]       Install from a local Cargo release build (default dir: .)
#   --prefix <dir>           Install prefix for bin/ and share/
#                            (default: /usr/local when root, else $HOME/.local)
#   --app-dir <dir>          macOS .app destination
#                            (default: /Applications when root, else $HOME/Applications)
#   --no-verify              Skip SHA256SUMS.txt checksum verification on download
#   --uninstall              Remove installed SolidCraft files from --prefix / --app-dir
#   --dry-run                Print actions without modifying the filesystem
#   -h, --help               Show this help and exit
#
# Environment:
#   SOLIDCRAFT_REPO          GitHub repository (owner/name) for downloads
#                            (default: chiraleo2000/custom-solidcraft-fusion360-inspired)
#   CARGO_TARGET_DIR         Override Cargo target dir for --from-build (default: <dir>/target)
set -euo pipefail

APP_ID="ai.storyteller.solvecraft"
REPO="${SOLIDCRAFT_REPO:-chiraleo2000/custom-solidcraft-fusion360-inspired}"
VERSION="latest"
FROM_PATH=""
FROM_BUILD=""
PREFIX=""
APP_DIR=""
VERIFY=1
UNINSTALL=0
DRY_RUN=0

TMP_DIR=""
MOUNT_DIR=""

cleanup() {
  if [ -n "$MOUNT_DIR" ] && [ -d "$MOUNT_DIR" ]; then
    hdiutil detach "$MOUNT_DIR" >/dev/null 2>&1 || true
    rmdir "$MOUNT_DIR" >/dev/null 2>&1 || true
  fi
  if [ -n "$TMP_DIR" ] && [ -d "$TMP_DIR" ]; then
    rm -rf "$TMP_DIR"
  fi
}
trap cleanup EXIT

die() {
  printf 'error: %s\n' "$*" >&2
  exit 1
}

info() {
  printf '==> %s\n' "$*"
}

usage() {
  sed -n '2,28p' "$0" | sed 's/^# \{0,1\}//'
}

run_cmd() {
  if [ "$DRY_RUN" = 1 ]; then
    printf '[dry-run]'
    printf ' %q' "$@"
    printf '\n'
  else
    "$@"
  fi
}

while [ $# -gt 0 ]; do
  case "$1" in
    --version)
      [ $# -ge 2 ] || die "--version requires a value"
      VERSION="$2"
      shift 2
      ;;
    --from)
      [ $# -ge 2 ] || die "--from requires a path"
      FROM_PATH="$2"
      shift 2
      ;;
    --from-build)
      if [ $# -ge 2 ] && [ "${2#-}" = "$2" ]; then
        FROM_BUILD="$2"
        shift 2
      else
        FROM_BUILD="."
        shift
      fi
      ;;
    --prefix)
      [ $# -ge 2 ] || die "--prefix requires a directory"
      PREFIX="$2"
      shift 2
      ;;
    --app-dir)
      [ $# -ge 2 ] || die "--app-dir requires a directory"
      APP_DIR="$2"
      shift 2
      ;;
    --no-verify)
      VERIFY=0
      shift
      ;;
    --uninstall)
      UNINSTALL=1
      shift
      ;;
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    -h | --help)
      usage
      exit 0
      ;;
    *)
      die "unknown option: $1 (try --help)"
      ;;
  esac
done

if [ -n "$FROM_PATH" ] && [ -n "$FROM_BUILD" ]; then
  die "use only one of --from or --from-build"
fi

OS="$(uname -s)"
case "$OS" in
  Linux) OS_KIND="linux" ;;
  Darwin) OS_KIND="macos" ;;
  *) die "unsupported operating system: $OS (Windows users should use the .msi or .exe)" ;;
esac

RAW_ARCH="$(uname -m)"
case "$RAW_ARCH" in
  x86_64 | amd64) ARCH="x86_64" ;;
  aarch64 | arm64) ARCH="aarch64" ;;
  *) die "unsupported architecture: $RAW_ARCH" ;;
esac

if [ -z "$PREFIX" ]; then
  if [ "$(id -u)" = 0 ]; then
    PREFIX="/usr/local"
  else
    PREFIX="${HOME:?HOME is not set}/.local"
  fi
fi
PREFIX="${PREFIX%/}"
[ -n "$PREFIX" ] || PREFIX="/"

if [ -z "$APP_DIR" ]; then
  if [ "$(id -u)" = 0 ]; then
    APP_DIR="/Applications"
  else
    APP_DIR="${HOME:?HOME is not set}/Applications"
  fi
fi
APP_DIR="${APP_DIR%/}"

refresh_linux_caches() {
  local share="$1"
  if [ "$DRY_RUN" = 1 ]; then
    return 0
  fi
  if command -v update-desktop-database >/dev/null 2>&1 && [ -d "$share/applications" ]; then
    update-desktop-database -q "$share/applications" >/dev/null 2>&1 || true
  fi
  if command -v update-mime-database >/dev/null 2>&1 && [ -d "$share/mime" ]; then
    update-mime-database "$share/mime" >/dev/null 2>&1 || true
  fi
  if command -v gtk-update-icon-cache >/dev/null 2>&1 && [ -d "$share/icons/hicolor" ]; then
    gtk-update-icon-cache -q -t -f "$share/icons/hicolor" >/dev/null 2>&1 || true
  fi
}

install_desktop_file() {
  local src="$1"
  local dest="$2"
  local bin_dir="$3"
  local prefix="$4"
  if [ "$DRY_RUN" = 1 ]; then
    printf '[dry-run] install -Dm644 %q %q\n' "$src" "$dest"
    return 0
  fi
  mkdir -p "$(dirname "$dest")"
  if [ "$prefix" = "/usr" ]; then
    install -m644 "$src" "$dest"
  else
    local esc
    esc="$(printf '%s' "$bin_dir/solidcraft" | sed 's/[\\&|]/\\&/g')"
    sed -e "s|^Exec=.*|Exec=\"$esc\" %f|" -e "s|^TryExec=.*|TryExec=$esc|" "$src" >"$dest"
    chmod 644 "$dest"
  fi
}

install_linux_tree() {
  local src="$1"
  local bin_dir="$PREFIX/bin"
  local share_dir="$PREFIX/share"
  local found=0

  [ -d "$src/bin" ] || die "missing bin/ directory inside $src"
  run_cmd mkdir -p "$bin_dir"
  for bin in solidcraft solidcraft-cli solvecraft-cli; do
    if [ -f "$src/bin/$bin" ]; then
      run_cmd install -m755 "$src/bin/$bin" "$bin_dir/$bin"
      found=1
    fi
  done
  [ "$found" = 1 ] || die "no solidcraft binaries found in $src/bin"

  if [ -f "$src/share/applications/$APP_ID.desktop" ]; then
    install_desktop_file "$src/share/applications/$APP_ID.desktop" "$share_dir/applications/$APP_ID.desktop" "$bin_dir" "$PREFIX"
  fi
  if [ -f "$src/share/mime/packages/$APP_ID.xml" ]; then
    run_cmd mkdir -p "$share_dir/mime/packages"
    run_cmd install -m644 "$src/share/mime/packages/$APP_ID.xml" "$share_dir/mime/packages/$APP_ID.xml"
  fi
  if [ -f "$src/share/metainfo/$APP_ID.metainfo.xml" ]; then
    run_cmd mkdir -p "$share_dir/metainfo"
    run_cmd install -m644 "$src/share/metainfo/$APP_ID.metainfo.xml" "$share_dir/metainfo/$APP_ID.metainfo.xml"
  fi
  if [ -d "$src/share/icons/hicolor" ]; then
    local f rel
    while IFS= read -r -d '' f; do
      rel="${f#"$src/share/icons/hicolor/"}"
      run_cmd mkdir -p "$share_dir/icons/hicolor/$(dirname "$rel")"
      run_cmd install -m644 "$f" "$share_dir/icons/hicolor/$rel"
    done < <(find "$src/share/icons/hicolor" -type f -print0)
  fi
  if [ -d "$src/share/doc/solidcraft" ]; then
    run_cmd mkdir -p "$share_dir/doc/solidcraft"
    local d
    for d in "$src/share/doc/solidcraft"/*; do
      [ -f "$d" ] || continue
      run_cmd install -m644 "$d" "$share_dir/doc/solidcraft/$(basename "$d")"
    done
  fi
  refresh_linux_caches "$share_dir"
  info "Installed SolidCraft to $PREFIX"
  case ":${PATH:-}:" in
    *":$bin_dir:"*) ;;
    *) printf 'Note: add %s to your PATH to run solidcraft and solidcraft-cli directly.\n' "$bin_dir" ;;
  esac
}

locate_fhs_root() {
  local dir="$1"
  if [ -d "$dir/usr/bin" ]; then
    printf '%s\n' "$dir/usr"
    return 0
  fi
  if [ -d "$dir/bin" ]; then
    printf '%s\n' "$dir"
    return 0
  fi
  local child
  child="$(find "$dir" -mindepth 1 -maxdepth 2 -type d -name bin -print -quit 2>/dev/null || true)"
  if [ -n "$child" ]; then
    dirname "$child"
    return 0
  fi
  return 1
}

install_macos_dmg() {
  local dmg="$1"
  [ -f "$dmg" ] || die "file not found: $dmg"
  command -v hdiutil >/dev/null 2>&1 || die "hdiutil is required to mount macOS .dmg files"
  MOUNT_DIR="$(mktemp -d)"
  info "Mounting $dmg"
  hdiutil attach -readonly -nobrowse -mountpoint "$MOUNT_DIR" "$dmg" >/dev/null
  [ -d "$MOUNT_DIR/SolidCraft.app" ] || die "SolidCraft.app not found in $dmg"
  run_cmd mkdir -p "$APP_DIR"
  if [ -d "$APP_DIR/SolidCraft.app" ]; then
    run_cmd rm -rf "$APP_DIR/SolidCraft.app"
  fi
  run_cmd cp -R "$MOUNT_DIR/SolidCraft.app" "$APP_DIR/SolidCraft.app"
  info "Installed SolidCraft.app to $APP_DIR/SolidCraft.app"
}

uninstall_solidcraft() {
  local bin_dir="$PREFIX/bin"
  local share_dir="$PREFIX/share"
  info "Uninstalling SolidCraft from $PREFIX"
  if [ "$OS_KIND" = "macos" ] && [ -d "$APP_DIR/SolidCraft.app" ]; then
    run_cmd rm -rf "$APP_DIR/SolidCraft.app"
  fi
  for bin in solidcraft solidcraft-cli solvecraft-cli; do
    if [ -e "$bin_dir/$bin" ] || [ -L "$bin_dir/$bin" ]; then
      run_cmd rm -f "$bin_dir/$bin"
    fi
  done
  for f in \
    "$share_dir/applications/$APP_ID.desktop" \
    "$share_dir/mime/packages/$APP_ID.xml" \
    "$share_dir/metainfo/$APP_ID.metainfo.xml"; do
    if [ -e "$f" ] || [ -L "$f" ]; then
      run_cmd rm -f "$f"
    fi
  done
  if [ -d "$share_dir/icons/hicolor" ]; then
    local icon
    while IFS= read -r -d '' icon; do
      run_cmd rm -f "$icon"
    done < <(find "$share_dir/icons/hicolor" -type f -name "$APP_ID.png" -print0)
  fi
  if [ -d "$share_dir/doc/solidcraft" ]; then
    run_cmd rm -rf "$share_dir/doc/solidcraft"
  fi
  if [ "$OS_KIND" = "linux" ]; then
    refresh_linux_caches "$share_dir"
  fi
  info "Uninstall complete"
}

install_from_build() {
  local repo_root="$1"
  [ -d "$repo_root" ] || die "build directory not found: $repo_root"
  repo_root="$(cd "$repo_root" && pwd)"
  local target_dir="${CARGO_TARGET_DIR:-$repo_root/target}"
  local bin_dir="$target_dir/release"
  [ -f "$bin_dir/solidcraft" ] || die "missing $bin_dir/solidcraft (run: cargo build --release -p solidcraft -p solidcraft-cli)"
  [ -f "$bin_dir/solidcraft-cli" ] || die "missing $bin_dir/solidcraft-cli (run: cargo build --release -p solidcraft -p solidcraft-cli)"

  if [ "$OS_KIND" = "macos" ]; then
    local dest_bin="$PREFIX/bin"
    run_cmd mkdir -p "$dest_bin"
    run_cmd install -m755 "$bin_dir/solidcraft" "$dest_bin/solidcraft"
    run_cmd install -m755 "$bin_dir/solidcraft-cli" "$dest_bin/solidcraft-cli"
    if [ -f "$bin_dir/solvecraft-cli" ]; then
      run_cmd install -m755 "$bin_dir/solvecraft-cli" "$dest_bin/solvecraft-cli"
    fi
    info "Installed SolidCraft binaries to $dest_bin"
    return 0
  fi

  TMP_DIR="$(mktemp -d)"
  local stage="$TMP_DIR/stage"
  mkdir -p "$stage/bin" "$stage/share/doc/solidcraft"
  install -m755 "$bin_dir/solidcraft" "$stage/bin/solidcraft"
  install -m755 "$bin_dir/solidcraft-cli" "$stage/bin/solidcraft-cli"
  if [ -f "$bin_dir/solvecraft-cli" ]; then
    install -m755 "$bin_dir/solvecraft-cli" "$stage/bin/solvecraft-cli"
  fi
  if [ -f "$repo_root/packaging/linux/$APP_ID.desktop" ]; then
    mkdir -p "$stage/share/applications"
    install -m644 "$repo_root/packaging/linux/$APP_ID.desktop" "$stage/share/applications/$APP_ID.desktop"
  fi
  if [ -f "$repo_root/packaging/linux/$APP_ID.mime.xml" ]; then
    mkdir -p "$stage/share/mime/packages"
    install -m644 "$repo_root/packaging/linux/$APP_ID.mime.xml" "$stage/share/mime/packages/$APP_ID.mime.xml"
  fi
  if [ -f "$repo_root/packaging/linux/$APP_ID.metainfo.xml.in" ]; then
    local today ver
    today="$(date -u +%Y-%m-%d)"
    ver="$(awk '/^\[/{in_pkg=($0=="[workspace.package]");next} in_pkg && $1=="version"{gsub(/[" ]/,"",$3);print $3;exit}' "$repo_root/Cargo.toml" 2>/dev/null || printf '0.0.0')"
    mkdir -p "$stage/share/metainfo"
    sed -e "s/@VERSION@/${ver:-0.0.0}/g" -e "s/@DATE@/$today/g" \
      "$repo_root/packaging/linux/$APP_ID.metainfo.xml.in" >"$stage/share/metainfo/$APP_ID.metainfo.xml"
  fi
  if [ "$DRY_RUN" = 0 ]; then
    local s
    for s in 16 24 32 48 64 128 256 512; do
      mkdir -p "$stage/share/icons/hicolor/${s}x${s}/apps"
      "$bin_dir/solidcraft-cli" icon --size "$s" --out "$stage/share/icons/hicolor/${s}x${s}/apps/$APP_ID.png" >/dev/null 2>&1 || true
    done
  fi
  for f in README.md LICENSE-MIT LICENSE-APACHE NOTICE THIRD-PARTY-LICENSES.txt; do
    if [ -f "$repo_root/$f" ]; then
      install -m644 "$repo_root/$f" "$stage/share/doc/solidcraft/$f"
    fi
  done
  install_linux_tree "$stage"
}

verify_checksum() {
  local sums="$1"
  local file="$2"
  local base expected actual
  base="$(basename "$file")"
  expected="$(awk -v name="$base" '$2 == name || $2 == "*" name { print $1; exit }' "$sums")"
  [ -n "$expected" ] || die "checksum entry for $base not found in SHA256SUMS.txt"
  if command -v sha256sum >/dev/null 2>&1; then
    actual="$(sha256sum "$file" | awk '{ print $1 }')"
  elif command -v shasum >/dev/null 2>&1; then
    actual="$(shasum -a 256 "$file" | awk '{ print $1 }')"
  else
    die "neither sha256sum nor shasum found (rerun with --no-verify to skip checksum check)"
  fi
  [ "$actual" = "$expected" ] || die "SHA-256 mismatch for $base (expected $expected, got $actual)"
  info "Checksum verified: $base"
}

download_file() {
  local url="$1"
  local dest="$2"
  if command -v curl >/dev/null 2>&1; then
    curl -fsSL -o "$dest" "$url"
  elif command -v wget >/dev/null 2>&1; then
    wget -qO "$dest" "$url"
  else
    die "neither curl nor wget found"
  fi
}

install_from_release() {
  TMP_DIR="$(mktemp -d)"
  local base_url asset sums_url archive
  if [ "$VERSION" = "latest" ]; then
    base_url="https://github.com/$REPO/releases/latest/download"
  else
    local tag="$VERSION"
    case "$tag" in v*) ;; *) tag="v$tag" ;; esac
    base_url="https://github.com/$REPO/releases/download/$tag"
  fi

  if [ "$OS_KIND" = "linux" ]; then
    if [ "$VERSION" = "latest" ]; then
      asset="solidcraft-linux-$ARCH.tar.gz"
    else
      local v="${VERSION#v}"
      asset="solidcraft-$v-linux-$ARCH.tar.gz"
    fi
  else
    if [ "$VERSION" = "latest" ]; then
      asset="solidcraft-macos-universal.dmg"
    else
      local v="${VERSION#v}"
      asset="solidcraft-$v-macos-universal.dmg"
    fi
  fi

  archive="$TMP_DIR/$asset"
  info "Downloading $base_url/$asset"
  download_file "$base_url/$asset" "$archive"
  if [ "$VERIFY" = 1 ]; then
    sums_url="$base_url/SHA256SUMS.txt"
    download_file "$sums_url" "$TMP_DIR/SHA256SUMS.txt"
    verify_checksum "$TMP_DIR/SHA256SUMS.txt" "$archive"
  fi

  if [ "$OS_KIND" = "macos" ]; then
    install_macos_dmg "$archive"
  else
    local unpack="$TMP_DIR/unpack"
    mkdir -p "$unpack"
    tar -xzf "$archive" -C "$unpack"
    local root_dir
    root_dir="$(locate_fhs_root "$unpack")" || die "could not find bin/ in $archive"
    install_linux_tree "$root_dir"
  fi
}

if [ "$UNINSTALL" = 1 ]; then
  uninstall_solidcraft
  exit 0
fi

if [ -n "$FROM_BUILD" ]; then
  install_from_build "$FROM_BUILD"
  exit 0
fi

if [ -n "$FROM_PATH" ]; then
  if [ -d "$FROM_PATH" ]; then
    root_dir="$(locate_fhs_root "$FROM_PATH")" || die "could not find bin/ inside $FROM_PATH"
    install_linux_tree "$root_dir"
  elif [ -f "$FROM_PATH" ]; then
    case "$FROM_PATH" in
      *.dmg)
        [ "$OS_KIND" = "macos" ] || die ".dmg files can only be installed on macOS"
        install_macos_dmg "$FROM_PATH"
        ;;
      *.tar.gz | *.tgz)
        TMP_DIR="$(mktemp -d)"
        unpack="$TMP_DIR/unpack"
        mkdir -p "$unpack"
        tar -xzf "$FROM_PATH" -C "$unpack"
        root_dir="$(locate_fhs_root "$unpack")" || die "could not find bin/ in $FROM_PATH"
        install_linux_tree "$root_dir"
        ;;
      *)
        die "unsupported --from archive: $FROM_PATH (expected .tar.gz, .tgz, directory, or .dmg)"
        ;;
    esac
  else
    die "file or directory not found: $FROM_PATH"
  fi
  exit 0
fi

install_from_release
