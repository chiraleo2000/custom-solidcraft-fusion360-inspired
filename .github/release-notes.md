**Custom SolidCraft v{version}** — an open-source, pure-Rust parametric 3D CAD application inspired by modern mechanical engineering workflows (sketches with constraints, feature timeline, assemblies with joints, sheet metal, plastic features, static stress & strength calculation, and GPU-accelerated viewport).

Repository: [chiraleo2000/custom-solidcraft-fusion360-inspired](https://github.com/chiraleo2000/custom-solidcraft-fusion360-inspired)
· [Illustrated User Manual](https://github.com/chiraleo2000/custom-solidcraft-fusion360-inspired/blob/dev/docs/book/src/guide/user-manual.md)
· [Step-by-step Model Tutorials](https://github.com/chiraleo2000/custom-solidcraft-fusion360-inspired/blob/dev/docs/book/src/guide/model-tutorials.md)
· [Report Issues](https://github.com/chiraleo2000/custom-solidcraft-fusion360-inspired/issues)

### Why v{version}
Patch release restoring top-level File menu CAD/mesh export shortcuts (`Export STEP…`, `Export STL…`, `Export 3MF…`, `Export IGES…`) and fixing cross-platform release automation (`macos-15` runner and fork-safe Flatpak Pages workflow), building on all v0.7.1 features.

### What's new
- **File Menu Export Fixes:** Kept **Export STEP…**, **Export STL…**, **Export 3MF…**, and **Export IGES…** directly at the top level alongside **Export 3D Model…**, **More 3D Formats ▸**, and **Export 2D Drawing ▸** (`PDF`, `DXF`, `SVG`, `Sketch DXF`).
- **Release Pipeline Fixes:** Updated macOS universal build runner from deprecated `macos-14` to `macos-15` so all platforms build cleanly (Windows x64/x86/arm64, macOS universal, Linux x86_64/aarch64 AppImage/deb/rpm/tar.gz/Flatpak/Snap, FreeBSD, Web). Updated `flatpak-pages.yml` to skip cleanly when GitHub Pages is disabled and target the repository's default branch.
- **Standard 3D & 2D Drawing Exports (Native Save As Dialogs):**
  - Unified **File ▸ Export 3D Model…** dialog with descriptive standard format filters: **STEP (ISO 10303)**, **IGES**, **STL**, **3MF**, **OBJ (+ MTL)**, **glTF 2.0**, **GLB**, **PLY**, **OpenUSD (`.usda`)**, **COLLADA (`.dae`)**, **AMF**, and **X3D**.
  - **File ▸ Export 2D Drawing** submenu & `DRAWING` ribbon export actions: **PDF Drawing (ISO 32000-1)**, **AutoCAD DXF**, **SVG Vector Drawing**, and **Sketch DXF**. Automatically generates a standard multi-view orthographic + isometric drawing sheet with title block & parts list if none exists yet.
  - Automatic standard file extension handling when saving without typing an extension.
  - `drawing.export_svg` now accepts an optional `path` parameter and writes via VFS like PDF/DXF.
- **12 Built-in Interactive Samples:** Home › Samples now includes 6 foundational parts plus 6 interactive assemblies (`8:1 6-Gear Gearbox`, `Air Duct Axial Fan`, `Arduino UNO + Shield`, `Tied Arch Bridge`, `Diamond-Frame Bicycle`, `3-DOF Robot Arm`) with live joints.
- **Static Stress & Strength Calculator (`SOLID › INSPECT › Static Stress`):** Analytic Euler-Bernoulli cantilever & simply-supported 3-point bending, axial load, Saint-Venant rectangular torsion, combined Von Mises stress, deflection, Factor of Safety, and color-coded `PASS` / `CAUTION` / `FAIL` status across all 14 built-in engineering materials (with custom `yield_strength` override via JSON/CLI).
- **GPU Acceleration & Lower CPU Load:** Requests `PowerPreference::HighPerformance` + `SurfaceConfig::HIGH_THROUGHPUT`, reuses GPU vertex buffers in-place (`queue.write_buffer`), zero-allocation 208-byte camera uniforms, scratch-buffer translucent sorting, and cached reference-image quad buffers. Set `SOLIDCRAFT_GPU_INFO=1` to inspect the active GPU adapter.
- **Desktop Installer Polish:** Windows `.msi` installer now creates both **Desktop** and **Start Menu** shortcuts alongside file associations for `.solidcraft`, `.step`/`.stp`, `.igs`/`.iges`, `.3mf`, and `.stl`. Includes Linux/macOS `solidcraft-install.sh`.
- **Illustrated User Manual:** Added `docs/book/src/guide/user-manual.md` with annotated screenshots covering the workspace, 12 samples, Static Stress dialog, and interactive showcase gallery.

### Which file?
- **Windows (x64):**
  - `solidcraft-{version}-windows-x64.msi` (or `solidcraft-windows-x64.msi`) — standard installer with Start Menu & Desktop shortcuts.
  - `SolidCraft-{version}-windows-x64.exe` — standalone app executable (runs directly).
  - `solidcraft-{version}-windows-x64-portable.zip` (or `solidcraft-windows-x64-portable.zip`) — portable archive (no install required).
- **Linux / macOS (when built by Actions):** `.AppImage`, `.deb`, `.rpm`, `.flatpak`, `.snap`, `.dmg`, or `solidcraft-install.sh`.
- **Checksums:** verify with `sha256sum -c SHA256SUMS.txt --ignore-missing`.

### Important note
These packages are **unsigned**. On Windows, if SmartScreen shows *"Windows protected your PC"*, click **More info → Run anyway**. On macOS, right-click `SolidCraft.app` and choose **Open** on first launch.

Licences are built into **Help ▸ About ▸ Licences** (`solidcraft-cli licences`) and shipped as `THIRD-PARTY-LICENSES.txt` (MIT OR Apache-2.0).
