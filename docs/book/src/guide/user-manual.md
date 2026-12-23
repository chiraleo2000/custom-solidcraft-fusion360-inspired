# SolidCraft Illustrated User Manual

Welcome to **SolidCraft**, an open-source, pure-Rust parametric 3D CAD application inspired by modern mechanical engineering workflows (sketches with constraints, feature timeline, assemblies with joints, sheet metal, plastic features, static stress analysis, and a GPU-accelerated viewport).

> **Tip:** Open this guide inside the app anytime from **Help › Learn SolidCraft…**.

---

## 1. Workspace Overview

![SolidCraft workspace overview with numbered callouts](../../../screenshots/manual/01-workspace-overview.png)

| # | Area | What it does |
|---|---|---|
| **1** | **Workspace Tabs & Ribbon** | Switch between `SOLID`, `SURFACE`, `SHEET METAL`, `MESH`, `PLASTIC`, and `UTILITIES`. Every button runs a documented command (also reachable with **`S`** command search). |
| **2** | **Browser Tree** | Inspect origins, planes, sketches, solid bodies, physical materials, components, occurrences, and joints. Toggle visibility with the eye icon. |
| **3** | **Axis View / ViewCube** | Click faces/corners to snap to standard views (`Front`, `Top`, `Right`, `Iso`), or drag to orbit. |
| **4** | **GPU-Accelerated 3D Viewport** | Smooth shaded/wireframe/hidden-edge rendering with depth-tested silhouettes, translucent glass sorting, and reusable GPU vertex buffers. |
| **5** | **Parametric Feature Timeline** | Every sketch and feature appears chronologically. Drag the history marker, double-click to edit, or right-click to suppress/rename/delete. |

### Navigation Controls
- **Orbit:** Middle-drag (or Shift + Right-drag).
- **Pan:** Shift + Middle-drag.
- **Zoom:** Mouse wheel (zooms toward pointer).
- **Command Search:** Press **`S`** anywhere to search by name or synonym.

---

## 2. Start Page & 12 Built-in Interactive Samples

![SolidCraft Start Page showing the 12 built-in sample cards](../../../screenshots/manual/02-home-samples.png)

Click the **Home** icon (house button in the tab bar) to browse recent designs and **12 built-in samples**. Thumbnails render asynchronously in the background so startup stays instant.

### Foundational Samples
1. **Sample Plate** — Parametric plate with fillets, holes, and a bored boss (`width`, `depth`, `thickness` parameters).
2. **Sheet Metal Bracket** — Base flange, edge flanges, and a hem driven by a 2 mm sheet rule.
3. **Hinge Assembly** — Two components joined by a live revolute joint driven to 60°.
4. **Plastic Enclosure** — Shelled housing with a lip, screw bosses, a rest, and a snap fit.
5. **Bolted Flange** — Hub and flange with a circular bolt-hole pattern driven by `bolts` and `pcd`.
6. **Vent Plate** — Rectangular slot pattern driven by `rows`, `cols`, and `pitch`.

### Interactive Showcase Assemblies
7. **8:1 6-Gear Gearbox** — 3-stage compound spur reduction in a thin rectangular enclosure with live revolute joints.
8. **Air Duct Axial Fan** — Shrouded 6-blade axial fan with mounting flanges and `J_FanSpin` rotor joint.
9. **Arduino UNO + Shield** — UNO R3 PCB with USB-B, barrel jack, DIP MCU, headers, and removable `J_ShieldDock` shield.
10. **Tied Arch Bridge** — Twin parabolic steel arches, deck, 7 hangers, and sliding `J_VehicleDrive` test vehicle.
11. **Diamond-Frame Bicycle** — Tubular frame, steering fork, handlebars, drivetrain, and rotating wheels.
12. **3-DOF Robot Arm** — Base turret, shoulder/elbow links, and 2-finger gripper with 3 revolute joints.

---

## 3. Core Modeling Workflow

1. **Create Parameters (`PARAMETERS`):** Define driving names like `width = 80 mm` or `wall = 2.5 mm`. Reference them anywhere in dimensions and feature distances.
2. **Sketch & Constrain (`SOLID › CREATE › Create Sketch`):**
   - Pick `XY`, `XZ`, `YZ`, or any planar face.
   - Draw profiles (`Line`, `Rectangle`, `Circle`, `Arc`, `Polygon`).
   - Add geometric constraints (`Coincident`, `Parallel`, `Perpendicular`, `Tangent`, `Symmetric`, `Equal`) and dimensions (`D`).
   - Click **Finish Sketch** when fully defined.
3. **Build 3D Solids:**
   - **Extrude (`E`)**, **Revolve**, **Sweep**, **Loft**, **Pipe**, **Hole**, or primitives (`Box`, `Cylinder`, `Sphere`, `Torus`).
   - Choose `New Body`, `Join`, `Cut`, or `Intersect`.
4. **Refine & Pattern:**
   - **Fillet (`F`)**, **Chamfer**, **Shell**, **Draft**, **Offset Face**, **Combine**, **Mirror**, **Rectangular/Circular Pattern**.
5. **Assemblies & Motion:**
   - Create components, ground the base with `occurrence.ground`, and connect parts with `Revolute`, `Slider`, `Cylindrical`, `Planar`, or `As-Built` joints.
   - Couple gears with `motion_link` and test clearances with **Interference**.

---

## 4. Mechanical Engineering: Static Stress & Strength Calculator

Open **`SOLID › INSPECT › Static Stress`** (or press `S` and type `static`) to run quick analytical strength checks directly on any solid body **without modifying its geometry**.

![Static Stress & Strength Calculator running live on a steel cantilever beam](../../../screenshots/manual/03-static-stress-dialog.png)

### Supported Load Cases & Formulas

| Calculation | Formula | Units |
|---|---|---|
| **Cantilever Bending** (end load $F$) | $\delta = \dfrac{F L^3}{3 E I}$, $\quad M_{\max} = F L$, $\quad \sigma_b = \dfrac{M_{\max} (h/2)}{I}$ | mm, MPa |
| **Simply Supported 3-Point Bending** | $\delta = \dfrac{F L^3}{48 E I}$, $\quad M_{\max} = \dfrac{F L}{4}$, $\quad \sigma_b = \dfrac{M_{\max} (h/2)}{I}$ | mm, MPa |
| **Axial Normal Stress** | $\sigma_a = \dfrac{F_a}{A}$ | MPa |
| **Saint-Venant Rectangular Torsion** | $\tau = \dfrac{|T|}{\alpha a b^2}$, $\;\alpha = \dfrac{1}{3}\!\left(1 - \dfrac{0.630}{r}\!\left(1 - \dfrac{1}{12 r^4}\right)\right)$, $\;r = \dfrac{a}{b}$ | MPa |
| **Combined Von Mises Stress** | $\sigma_{vm} = \sqrt{(\sigma_b + |\sigma_a|)^2 + 3 \tau^2}$ | MPa |
| **Factor of Safety (FoS)** | $\text{FoS} = \dfrac{\sigma_y}{\sigma_{vm}}$ | ratio |

**Safety Status Thresholds:**
- **PASS** (Green): $\text{FoS} \ge 2.0$
- **CAUTION** (Amber): $1.0 \le \text{FoS} < 2.0$
- **FAIL** (Red): $\text{FoS} < 1.0$

> **Note:** For non-box solids under general 3D face loads, SolidCraft automatically falls back to its capped 3D hex-grid voxel solver (`solidcraft-hex-grid`), reporting combined min/max stress and displacement.

### Built-in Material Mechanical Properties

| Material | Density (g/cm³) | Modulus $E$ (GPa) | Yield $\sigma_y$ (MPa) | UTS $\sigma_{uts}$ (MPa) | Poisson $\nu$ |
|---|---:|---:|---:|---:|---:|
| Steel | 7.85 | 200 | 250 | 400 | 0.30 |
| Stainless Steel | 8.00 | 193 | 215 | 505 | 0.29 |
| Aluminum | 2.70 | 69 | 276 | 310 | 0.33 |
| Brass | 8.50 | 100 | 200 | 350 | 0.34 |
| Copper | 8.96 | 117 | 70 | 220 | 0.34 |
| Titanium | 4.43 | 114 | 880 | 950 | 0.34 |
| Cast Iron | 7.20 | 100 | 200 | 250 | 0.26 |
| ABS Plastic | 1.06 | 2.3 | 40 | 44 | 0.35 |
| PLA | 1.24 | 3.5 | 50 | 60 | 0.36 |
| Nylon | 1.14 | 2.5 | 55 | 75 | 0.39 |
| Polycarbonate | 1.20 | 2.3 | 60 | 65 | 0.37 |
| Oak | 0.75 | 12 | 45 | 85 | 0.35 |
| Glass | 2.50 | 70 | 50 | 70 | 0.22 |

### Automation / CLI Example
```json
{
  "command": "sim.static",
  "params": {
    "name": "BracketCheck",
    "body": "CantileverBeam",
    "material": "Steel",
    "support": "cantilever",
    "force": 500,
    "axial_force": 0,
    "torque": 2500
  }
}
```
Pass `"yield_strength": 350` to override the material yield limit with a custom alloy or heat-treatment spec.

---

## 5. Interactive Showcase Gallery

![8:1 6-Gear Compound Gearbox annotated showcase](../../../screenshots/manual/04-gearbox-8to1.png)

![Air Duct Axial Fan and Arduino UNO + Shield side-by-side](../../../screenshots/manual/05-air-duct-fan-and-arduino.png)

![Tied Arch Bridge, Diamond-Frame Bicycle, and 3-DOF Robot Arm](../../../screenshots/manual/06-bridge-bicycle-robot.png)

For full step-by-step parametric build instructions for each model, see **[Step-by-step model tutorials](model-tutorials.md)**.

---

## 6. GPU Acceleration & Performance Optimization

SolidCraft renders its 3D viewport directly through `wgpu` (DirectX 12, Vulkan, Metal, or WebGPU/WebGL in the browser):

- **High-Performance Adapter Selection:** On systems with dual GPUs (iGPU + discrete GPU), SolidCraft automatically requests `PowerPreference::HighPerformance` (`WGPU_POWER_PREF` overrides it if needed).
- **High-Throughput Frame Pipeline:** Desktop builds configure `SurfaceConfig::HIGH_THROUGHPUT` (2 frames in flight) so camera orbit, pan, and zoom stay smooth with less CPU stall waiting on swapchain presentation.
- **Reusable GPU Vertex Buffers:** Hover highlights, sketches, live feature previews, and model updates reuse existing GPU buffers in-place via `queue.write_buffer` instead of allocating and destroying GPU memory on every edit.
- **Zero-Allocation Frame Uniforms & Cached Image Quads:** Per-frame camera uniforms pack into a fixed 208-byte stack array, translucent glass sorts using reusable scratch buffers, and reference canvases cache their quad vertex buffers.
- **Inspect Your Active GPU:** Set `SOLIDCRAFT_GPU_INFO=1` before launching `solidcraft` to print the exact GPU adapter name, device type, backend, driver, and MSAA sample count to stderr.

---

## 7. Exports, CLI & Installers

- **Supported Formats:** `.solidcraft`, `.step` / `.stp`, `.igs` / `.iges`, `.stl`, `.3mf`, `.obj`, `.svg`, `.dxf`.
- **Headless CLI:**
  ```sh
  solidcraft-cli run examples/gearbox_8to1.json --out gearbox.step
  solidcraft-cli eval design.solidcraft
  solidcraft-cli snapshot examples/bicycle.json --out bike.png
  solidcraft-cli commands
  ```
- **Windows Installers:** `.msi` installer, standalone `.exe`, and portable `.zip` built via `packaging/windows/package.ps1 -Arch x64`.
- **Linux / macOS Installer:** `./packaging/install.sh --from-build .` (or `--uninstall`).
