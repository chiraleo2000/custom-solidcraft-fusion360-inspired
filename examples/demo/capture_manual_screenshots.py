#!/usr/bin/env python3
"""Capture and annotate illustrated User Manual screenshots from the live
SolidCraft desktop app via its localhost control channel.

Outputs compressed <=1280px PNGs into docs/screenshots/manual/.
Every file written here has a matching row in ATTRIBUTION.md.
"""

from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
EXE_CANDIDATES = [
    ROOT / "target" / "x86_64-pc-windows-msvc" / "release" / "solidcraft.exe",
    ROOT / "target" / "release" / "solidcraft.exe",
]
OUT = ROOT / "docs" / "screenshots" / "manual"
SCRATCH = ROOT / "dist" / "manual-raw"
PORT = 9889


def pick_exe() -> Path:
    for cand in EXE_CANDIDATES:
        if cand.is_file():
            return cand
    raise FileNotFoundError(f"Could not find solidcraft.exe in {EXE_CANDIDATES}")


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for cand in [
        Path(r"C:\Windows\Fonts\segoeuib.ttf"),
        Path(r"C:\Windows\Fonts\arialbd.ttf"),
        Path(r"C:\Windows\Fonts\segoeui.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ]:
        if cand.is_file():
            return ImageFont.truetype(str(cand), size)
    return ImageFont.load_default()


def load_font_regular(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for cand in [
        Path(r"C:\Windows\Fonts\segoeui.ttf"),
        Path(r"C:\Windows\Fonts\arial.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ]:
        if cand.is_file():
            return ImageFont.truetype(str(cand), size)
    return ImageFont.load_default()


def call(sock: socket.socket, method: str, params: dict | None = None, timeout: float = 60.0):
    request = {"id": 1, "method": method, "params": params or {}}
    sock.sendall((json.dumps(request) + "\n").encode())
    sock.settimeout(timeout)
    data = b""
    while b"\n" not in data:
        chunk = sock.recv(1 << 20)
        if not chunk:
            raise RuntimeError(f"{method} closed the control connection")
        data += chunk
    reply = json.loads(data.split(b"\n", 1)[0])
    if not reply.get("ok"):
        raise RuntimeError(f"{method} {params}: {reply.get('error')}")
    return reply.get("result")


def park_crash_reports():
    base = Path(os.environ.get("LOCALAPPDATA", "")) / "SolidCraft" / "crashes"
    held = base.with_name("crashes-held-for-manual")
    if held.exists():
        shutil.rmtree(held, ignore_errors=True)
    if base.exists():
        try:
            base.rename(held)
        except OSError:
            return base, None
        return base, held
    return base, held


def restore_crash_reports(base: Path, held: Path | None):
    if held is None:
        return
    fresh = base if base.exists() else None
    if fresh is not None and fresh != held:
        shutil.rmtree(fresh, ignore_errors=True)
    if held.exists() and not base.exists():
        held.rename(base)


def shoot(sock: socket.socket, path: Path, wait_s: float = 0.5):
    time.sleep(wait_s)
    call(sock, "ui.screenshot", {"path": str(path)})
    if not path.is_file() or path.stat().st_size < 1000:
        raise RuntimeError(f"screenshot did not write {path}")
    print(f"captured {path.name} ({path.stat().st_size} bytes)", flush=True)


def fit_1280(im: Image.Image) -> Image.Image:
    w, h = im.size
    if w <= 1280:
        return im
    nh = int(round(h * (1280.0 / w)))
    return im.resize((1280, nh), Image.Resampling.LANCZOS)


def draw_badge(draw: ImageDraw.ImageDraw, cx: int, cy: int, num: str, accent=(32, 118, 224)):
    r = 14
    draw.ellipse([cx - r - 2, cy - r - 2, cx + r + 2, cy + r + 2], fill=(255, 255, 255))
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=accent)
    font = load_font(15)
    bbox = draw.textbbox((0, 0), num, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text((cx - tw / 2, cy - th / 2 - 2), num, fill=(255, 255, 255), font=font)


def draw_callout(
    draw: ImageDraw.ImageDraw,
    num: str,
    target: tuple[int, int],
    label_pos: tuple[int, int],
    text: str,
    accent=(32, 118, 224),
):
    tx, ty = target
    lx, ly = label_pos
    font = load_font(14)
    tb = draw.textbbox((0, 0), text, font=font)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    pad_x, pad_y = 10, 6
    box = [lx, ly, lx + tw + 2 * pad_x + 22, ly + th + 2 * pad_y]
    # Leader line
    ax = box[0] if tx < box[0] else (box[2] if tx > box[2] else (box[0] + box[2]) // 2)
    ay = box[1] if ty < box[1] else (box[3] if ty > box[3] else (box[1] + box[3]) // 2)
    draw.line([tx, ty, ax, ay], fill=(255, 255, 255), width=5)
    draw.line([tx, ty, ax, ay], fill=accent, width=3)
    draw.ellipse([tx - 5, ty - 5, tx + 5, ty + 5], fill=accent, outline=(255, 255, 255), width=2)
    # Pill
    draw.rounded_rectangle([box[0] + 2, box[1] + 2, box[2] + 2, box[3] + 2], radius=8, fill=(0, 0, 0, 90))
    draw.rounded_rectangle(box, radius=8, fill=(20, 26, 34), outline=accent, width=2)
    draw_badge(draw, box[0] + 15, (box[1] + box[3]) // 2, num, accent=accent)
    draw.text((box[0] + 34, box[1] + pad_y - 1), text, fill=(245, 248, 252), font=font)


def draw_banner(im: Image.Image, title: str, subtitle: str) -> Image.Image:
    w, h = im.size
    bar_h = 46
    canvas = Image.new("RGB", (w, h + bar_h), (18, 24, 32))
    canvas.paste(im, (0, bar_h))
    d = ImageDraw.Draw(canvas)
    d.rectangle([0, 0, w, bar_h], fill=(18, 24, 32))
    d.rectangle([0, bar_h - 2, w, bar_h], fill=(32, 118, 224))
    d.text((16, 7), title, fill=(245, 248, 252), font=load_font(17))
    d.text((16, 27), subtitle, fill=(176, 194, 214), font=load_font_regular(12))
    return canvas


def wait_for_control(port: int, timeout_s: float = 60.0) -> socket.socket:
    deadline = time.time() + timeout_s
    last_err = None
    while time.time() < deadline:
        try:
            sock = socket.create_connection(("127.0.0.1", port), timeout=2.0)
            return sock
        except OSError as exc:
            last_err = exc
            time.sleep(0.25)
    raise RuntimeError(f"control port {port} did not open within {timeout_s}s: {last_err}")


def make_side_by_side(left_path: Path, right_path: Path, left_label: str, right_label: str, out_path: Path):
    l_im = Image.open(left_path).convert("RGB")
    r_im = Image.open(right_path).convert("RGB")
    panel_w, panel_h = 628, 380
    l_im = l_im.resize((panel_w, panel_h), Image.Resampling.LANCZOS)
    r_im = r_im.resize((panel_w, panel_h), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (1280, panel_h + 76), (18, 24, 32))
    canvas.paste(l_im, (8, 50))
    canvas.paste(r_im, (644, 50))
    d = ImageDraw.Draw(canvas)
    d.text((16, 10), "Interactive Showcase Models  —  Part 1", fill=(245, 248, 252), font=load_font(17))
    d.text((16, 30), "Open either model directly from Home › Samples", fill=(176, 194, 214), font=load_font_regular(12))
    d.rectangle([0, 48, 1280, 50], fill=(32, 118, 224))
    d.text((14, panel_h + 54), left_label, fill=(230, 238, 248), font=load_font(13))
    d.text((650, panel_h + 54), right_label, fill=(230, 238, 248), font=load_font(13))
    canvas.save(out_path, optimize=True)


def make_triptych(paths: list[tuple[Path, str]], out_path: Path):
    panel_w, panel_h = 416, 265
    canvas = Image.new("RGB", (1280, panel_h + 84), (18, 24, 32))
    d = ImageDraw.Draw(canvas)
    d.text((16, 10), "Interactive Showcase Models  —  Part 2", fill=(245, 248, 252), font=load_font(17))
    d.text((16, 30), "Bridge, Bicycle & 3-DOF Robot Arm with live revolute/slider joints", fill=(176, 194, 214), font=load_font_regular(12))
    d.rectangle([0, 48, 1280, 50], fill=(32, 118, 224))
    for idx, (p, lbl) in enumerate(paths):
        im = Image.open(p).convert("RGB").resize((panel_w, panel_h), Image.Resampling.LANCZOS)
        x = 8 + idx * (panel_w + 8)
        canvas.paste(im, (x, 54))
        d.text((x + 6, panel_h + 60), lbl, fill=(230, 238, 248), font=load_font(12))
    canvas.save(out_path, optimize=True)


def main():
    exe = pick_exe()
    OUT.mkdir(parents=True, exist_ok=True)
    SCRATCH.mkdir(parents=True, exist_ok=True)
    base, held = park_crash_reports()
    env = os.environ.copy()
    env["SOLIDCRAFT_GPU_INFO"] = "1"
    # Temporarily hide app.ron so Home shows zero personal Recent paths and all 12 Samples clearly.
    app_ron = Path(os.environ.get("APPDATA", "")) / "SolidCraft" / "data" / "app.ron"
    app_ron_bak = app_ron.with_name("app.ron.manual-bak")
    if app_ron.exists():
        app_ron.replace(app_ron_bak)
    proc = subprocess.Popen(
        [str(exe), "--sample", "--control", str(PORT)],
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    try:
        sock = wait_for_control(PORT, timeout_s=60.0)
        try:
            time.sleep(1.5)
            # Dismiss coaching cards for clean manual screenshots
            call(sock, "engine.execute", {"command": "ui.coaching.set", "params": {"enabled": False, "steps": 11}})
            call(sock, "engine.execute", {"command": "ui.coaching.dismiss", "params": {"steps": 11}})

            # 1. Workspace Overview on Sample Plate
            call(sock, "ui.view", {"view": "iso", "animate": False})
            call(sock, "ui.view", {"view": "fit", "animate": False})
            raw_ws = SCRATCH / "01_workspace_raw.png"
            shoot(sock, raw_ws, wait_s=0.8)
            im = fit_1280(Image.open(raw_ws).convert("RGB"))
            d = ImageDraw.Draw(im)
            w, h = im.size
            draw_callout(d, "1", (int(w * 0.28), int(h * 0.08)), (int(w * 0.35), int(h * 0.145)), "Workspace Tabs & Ribbon")
            draw_callout(d, "2", (int(w * 0.08), int(h * 0.36)), (int(w * 0.18), int(h * 0.31)), "Browser Tree (Bodies & Joints)")
            draw_callout(d, "3", (int(w * 0.94), int(h * 0.20)), (int(w * 0.67), int(h * 0.15)), "Axis View / ViewCube")
            draw_callout(d, "4", (int(w * 0.50), int(h * 0.48)), (int(w * 0.57), int(h * 0.60)), "GPU-Accelerated 3D Viewport")
            draw_callout(d, "5", (int(w * 0.17), int(h * 0.98)), (int(w * 0.22), int(h * 0.80)), "Parametric Feature Timeline")
            im = draw_banner(im, "1. SolidCraft Workspace Overview", "Fusion-inspired parametric layout: ribbon toolbar, browser tree, GPU viewport, and timeline")
            im.save(OUT / "01-workspace-overview.png", optimize=True)

            # 2. Home Gallery with 12 Built-in Samples (clean app.ron: no personal paths, wait for all 12 thumbnails)
            call(sock, "ui.home", {"open": True})
            time.sleep(30.0)
            raw_home = SCRATCH / "02_home_raw.png"
            shoot(sock, raw_home, wait_s=1.0)
            im = fit_1280(Image.open(raw_home).convert("RGB"))
            d = ImageDraw.Draw(im)
            w, h = im.size
            draw_callout(d, "1", (int(w * 0.18), int(h * 0.165)), (int(w * 0.30), int(h * 0.14)), "New / Open Design & Quick Links")
            draw_callout(d, "2", (int(w * 0.65), int(h * 0.50)), (int(w * 0.56), int(h * 0.28)), "12 Built-in 1-Click Showcase Samples", accent=(45, 165, 85))
            im = draw_banner(im, "2. Start Page & 12 Built-in Samples", "6 foundational parts + 6 interactive assemblies (Gearbox, Duct Fan, Arduino UNO, Bridge, Bicycle, Robot Arm)")
            im.save(OUT / "02-home-samples.png", optimize=True)
            call(sock, "ui.home", {"open": False})

            # 3. Static Stress & Strength Calculator dialog
            call(sock, "engine.execute", {"command": "file.new", "params": {}})
            call(sock, "engine.execute", {"command": "ui.coaching.set", "params": {"enabled": False, "steps": 11}})
            call(sock, "engine.execute", {"command": "ui.coaching.dismiss", "params": {"steps": 11}})
            call(sock, "engine.execute", {"command": "solid.box", "params": {"length": 120, "width": 16, "height": 12, "body_name": "CantileverBeam"}})
            call(sock, "engine.execute", {"command": "material.assign", "params": {"bodies": ["CantileverBeam"], "material": "Steel"}})
            call(sock, "ui.view", {"view": "iso", "animate": False})
            call(sock, "ui.view", {"view": "fit", "animate": False})
            call(sock, "ui.start", {"command": "sim.static"})
            time.sleep(0.8)  # dialog auto-selects CantileverBeam and auto-calculates live readout
            res = call(sock, "engine.execute", {"command": "sim.static", "params": {"name": "Static Stress", "body": "CantileverBeam", "material": "Steel", "support": "cantilever", "force": 500}})
            print(f"sim.static result: FoS={res['safety_factor']:.2f}, VM={res['von_mises_max_mpa']:.1f} MPa, status={res['status']}", flush=True)
            raw_ss = SCRATCH / "03_stress_raw.png"
            shoot(sock, raw_ss, wait_s=0.6)
            im = fit_1280(Image.open(raw_ss).convert("RGB"))
            d = ImageDraw.Draw(im)
            w, h = im.size
            draw_callout(d, "1", (int(w * 0.85), int(h * 0.34)), (int(w * 0.49), int(h * 0.24)), "Live Static Stress & FoS Dialog", accent=(220, 95, 45))
            draw_callout(d, "2", (int(w * 0.85), int(h * 0.56)), (int(w * 0.49), int(h * 0.54)), "PASS / CAUTION / FAIL + Von Mises MPa", accent=(45, 165, 85))
            im = draw_banner(im, "3. Static Strength & Stress Calculator", "Analytic Euler-Bernoulli bending, axial load, Saint-Venant torsion, Von Mises stress & Factor of Safety")
            im.save(OUT / "03-static-stress-dialog.png", optimize=True)
            call(sock, "ui.key", {"key": "Escape"})

            # 4. 8:1 6-Gear Gearbox
            gb_path = ROOT / "examples" / "gearbox_8to1.json"
            if gb_path.is_file():
                call(sock, "engine.execute", {"command": "file.new", "params": {}})
                call(sock, "engine.execute", {"command": "ui.coaching.set", "params": {"enabled": False, "steps": 11}})
                call(sock, "engine.execute", {"command": "ui.coaching.dismiss", "params": {"steps": 11}})
                script = json.loads(gb_path.read_text(encoding="utf-8"))
                for step in script["commands"]:
                    call(sock, "engine.execute", {"command": step["command"], "params": step.get("params", {})})
                call(sock, "engine.execute", {"command": "browser.visibility", "params": {"folder": "sketches", "visible": False}})
                call(sock, "engine.execute", {"command": "browser.visibility", "params": {"folder": "origin", "visible": False}})
                call(sock, "ui.view", {"view": "iso", "animate": False})
                call(sock, "ui.view", {"view": "fit", "animate": False})
                raw_gb = SCRATCH / "04_gearbox_raw.png"
                shoot(sock, raw_gb, wait_s=0.8)
                im = fit_1280(Image.open(raw_gb).convert("RGB"))
                d = ImageDraw.Draw(im)
                w, h = im.size
                draw_callout(d, "1", (int(w * 0.42), int(h * 0.48)), (int(w * 0.16), int(h * 0.24)), "Stage 1: 12T → 24T (2:1)")
                draw_callout(d, "2", (int(w * 0.54), int(h * 0.44)), (int(w * 0.58), int(h * 0.18)), "Stage 2 & 3: 4:1 × 2:1 = 8:1", accent=(45, 165, 85))
                draw_callout(d, "3", (int(w * 0.62), int(h * 0.62)), (int(w * 0.58), int(h * 0.76)), "Thin Rectangular Enclosure + Joints", accent=(220, 140, 40))
                im = draw_banner(im, "4. Showcase: 8:1 6-Gear Compound Gearbox", "Three 2:1 reduction stages in a thin housing — exact 8:1 kinematics with zero interference")
                im.save(OUT / "04-gearbox-8to1.png", optimize=True)
        finally:
            sock.close()
    finally:
        proc.terminate()
        try:
            _, stderr = proc.communicate(timeout=5)
            if stderr:
                print(stderr.decode(errors="replace").strip(), flush=True)
        except subprocess.TimeoutExpired:
            proc.kill()
        restore_crash_reports(base, held)
        if app_ron_bak.exists():
            if app_ron.exists():
                app_ron.unlink(missing_ok=True)
            app_ron_bak.replace(app_ron)

    # 5 & 6. Composites built from existing verified showcase renders if present
    sc_dir = ROOT / "dist" / "showcase-models"
    fan = sc_dir / "air_duct_fan" / "air_duct_fan_iso.png"
    uno = sc_dir / "arduino_uno" / "arduino_uno_iso.png"
    if fan.is_file() and uno.is_file():
        make_side_by_side(
            fan,
            uno,
            "Air Duct Axial Fan — 6 twisted blades, shroud & J_FanSpin",
            "Arduino UNO + Shield — PCB, headers & J_ShieldDock",
            OUT / "05-air-duct-fan-and-arduino.png",
        )
    bridge = sc_dir / "tied_arch_bridge" / "tied_arch_bridge_iso.png"
    bike = sc_dir / "bicycle" / "bicycle_iso.png"
    arm = sc_dir / "robot_arm" / "robot_arm_iso.png"
    if bridge.is_file() and bike.is_file() and arm.is_file():
        make_triptych(
            [
                (bridge, "Tied Arch Bridge (J_VehicleDrive)"),
                (bike, "Diamond-Frame Bicycle (J_Wheels/Steer)"),
                (arm, "3-DOF Robot Arm (Base/Shoulder/Elbow)"),
            ],
            OUT / "06-bridge-bicycle-robot.png",
        )
    print(f"Done. Manual screenshots written to {OUT}", flush=True)


if __name__ == "__main__":
    main()
