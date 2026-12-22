#!/usr/bin/env python3
"""Open each of the 5 showcase .solidcraft models in the SolidCraft desktop app,
capture hero + action screenshots, and record running GIF + MP4 animations.
"""

from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
EXE = ROOT / "target" / "x86_64-pc-windows-msvc" / "release" / "solidcraft.exe"
OUT = ROOT / "dist" / "showcase-models"
PORT = 9883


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
    held = base.with_name("crashes-held-for-showcase")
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


def shoot(sock: socket.socket, path: Path, wait_s: float = 0.35):
    time.sleep(wait_s)
    call(sock, "ui.screenshot", {"path": str(path)})
    if not path.is_file() or path.stat().st_size < 1000:
        raise RuntimeError(f"screenshot did not write {path}")
    print(f"captured {path.name} ({path.stat().st_size} bytes)", flush=True)


def annotate(path: Path, text: str) -> Image.Image:
    im = Image.open(path).convert("RGB")
    draw = ImageDraw.Draw(im)
    w, h = im.size
    box_h = 34
    draw.rectangle([12, h - box_h - 12, min(w - 12, 680), h - 12], fill=(20, 24, 30))
    draw.text((22, h - box_h - 3), text, fill=(240, 244, 248))
    return im


def frame_set_for(name: str) -> tuple[str, list[tuple[list[tuple[str, str]], str]]]:
    if name == "air_duct_fan":
        steps = []
        for i in range(18):
            ang = i * 20
            steps.append(([("J_FanSpin", f"{ang} deg")], f"Air Duct Axial Fan  |  Rotor: {ang:3d} deg"))
        return "iso", steps
    if name == "arduino_uno":
        steps = []
        for i in range(17):
            t = i / 8.0 if i <= 8 else (16 - i) / 8.0
            dock = round(14.0 * (1.0 - t), 2)
            rst = round(-1.2 * t, 2)
            steps.append(
                (
                    [("J_ShieldDock", str(dock)), ("J_ResetPress", str(rst))],
                    f"Arduino UNO  |  Shield height: {dock:5.2f} mm   Reset: {rst:5.2f} mm",
                )
            )
        return "iso", steps
    if name == "tied_arch_bridge":
        steps = []
        for i in range(16):
            pos = round(155.0 * i / 15.0, 1)
            steps.append(([("J_VehicleDrive", str(pos))], f"Tied Arch Bridge  |  Tram pos: {pos:5.1f} mm / 155 mm"))
        return "iso", steps
    if name == "bicycle":
        steps = []
        for i in range(18):
            crank = i * 20
            steer = round(25.0 * (0.0 if i == 0 else (1.0 if i <= 6 else (-1.0 if i <= 12 else 0.0))) * (1.0 - abs((i % 6) - 3) / 3.0), 1)
            if i == 0:
                steer = 0.0
            wheel = crank * 2.5
            steps.append(
                (
                    [("J_Crank", f"{crank} deg"), ("J_Steer", f"{steer} deg")],
                    f"Bicycle 2.5:1  |  Crank: {crank:3d} deg  Wheels: {wheel:5.1f} deg  Steer: {steer:5.1f} deg",
                )
            )
        return "iso", steps
    if name == "robot_arm":
        steps = []
        for i in range(18):
            t = i / 9.0 if i <= 9 else (18 - i) / 9.0
            yaw = round(-35.0 + 70.0 * t, 1)
            sh = round(30.0 * t, 1)
            el = round(-35.0 * t, 1)
            steps.append(
                (
                    [("J_BaseYaw", f"{yaw} deg"), ("J_Shoulder", f"{sh} deg"), ("J_Elbow", f"{el} deg")],
                    f"3-DOF Robot Arm  |  Yaw: {yaw:5.1f}  Shoulder: {sh:4.1f}  Elbow: {el:5.1f} deg",
                )
            )
        return "iso", steps
    raise ValueError(name)


def record_one(sock: socket.socket, name: str) -> None:
    model_dir = OUT / name
    design = model_dir / f"{name}.solidcraft"
    if not design.is_file():
        raise RuntimeError(f"missing {design}")
    frames_dir = model_dir / "frames"
    if frames_dir.exists():
        shutil.rmtree(frames_dir)
    frames_dir.mkdir(parents=True, exist_ok=True)

    call(sock, "engine.execute", {"command": "doc.open", "params": {"path": str(design)}})
    call(sock, "engine.execute", {"command": "ui.coaching.set", "params": {"enabled": False, "steps": 11}})
    call(sock, "engine.execute", {"command": "ui.coaching.dismiss", "params": {"steps": 11}})
    call(sock, "engine.execute", {"command": "browser.visibility", "params": {"folder": "sketches", "visible": False}})
    call(sock, "engine.execute", {"command": "browser.visibility", "params": {"folder": "origin", "visible": False}})

    view, steps = frame_set_for(name)
    call(sock, "ui.view", {"view": view, "animate": False})
    call(sock, "ui.view", {"view": "fit", "animate": False})
    shoot(sock, model_dir / f"{name}_iso.png", wait_s=0.7)

    pil_frames: list[Image.Image] = []
    mid = len(steps) // 2
    for idx, (drives, label) in enumerate(steps):
        for jname, val in drives:
            call(sock, "engine.execute", {"command": "joint.drive", "params": {"joint": jname, "value": val}})
        fp = frames_dir / f"frame-{idx:02d}.png"
        shoot(sock, fp, wait_s=0.22)
        im = annotate(fp, label)
        im.save(fp)
        if idx == mid:
            im.save(model_dir / f"{name}_action.png")
        w, h = im.size
        pil_frames.append(im.resize((w // 2, h // 2), Image.Resampling.LANCZOS))

    gif_path = model_dir / f"{name}_demo.gif"
    pil_frames[0].save(gif_path, save_all=True, append_images=pil_frames[1:], duration=120, loop=0, optimize=True)
    print(f"wrote {gif_path} ({gif_path.stat().st_size} bytes)", flush=True)

    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        mp4_path = model_dir / f"{name}_demo.mp4"
        subprocess.run(
            [
                ffmpeg,
                "-y",
                "-framerate",
                "8",
                "-i",
                str(frames_dir / "frame-%02d.png"),
                "-vf",
                "pad=ceil(iw/2)*2:ceil(ih/2)*2",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                str(mp4_path),
            ],
            check=True,
            capture_output=True,
        )
        print(f"wrote {mp4_path} ({mp4_path.stat().st_size} bytes)", flush=True)


def main() -> int:
    targets = sys.argv[1:] or ["air_duct_fan", "arduino_uno", "tied_arch_bridge", "bicycle", "robot_arm"]
    parked = park_crash_reports()
    app = subprocess.Popen([str(EXE), "--control", str(PORT)], cwd=ROOT)
    sock = None
    try:
        deadline = time.time() + 60.0
        while time.time() < deadline:
            try:
                sock = socket.create_connection(("127.0.0.1", PORT), timeout=1.0)
                break
            except OSError:
                if app.poll() is not None:
                    raise RuntimeError(f"app exited {app.returncode} before control port opened")
                time.sleep(0.2)
        else:
            raise RuntimeError("control port did not open")

        time.sleep(1.5)
        call(sock, "engine.execute", {"command": "ui.coaching.set", "params": {"enabled": False, "steps": 11}})
        call(sock, "engine.execute", {"command": "ui.coaching.dismiss", "params": {"steps": 11}})
        for name in targets:
            print(f"=== RECORDING {name} ===", flush=True)
            record_one(sock, name)
    finally:
        if sock is not None:
            sock.close()
        app.terminate()
        try:
            app.wait(timeout=8)
        except subprocess.TimeoutExpired:
            app.kill()
        restore_crash_reports(*parked)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"showcase recording failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
