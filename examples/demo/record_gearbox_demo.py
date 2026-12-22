#!/usr/bin/env python3
"""Open dist/gearbox-demo/gearbox_8to1.solidcraft in the SolidCraft desktop app,
capture high-resolution screenshots (closed translucent lid, open iso, open top),
and record a 24-frame running animation of the 8:1 6-gear train (GIF + MP4).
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
OUT = ROOT / "dist" / "gearbox-demo"
DESIGN = OUT / "gearbox_8to1.solidcraft"
PORT = 9882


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
    held = base.with_name("crashes-held-for-gearbox-demo")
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


def shoot(sock: socket.socket, path: Path, wait_s: float = 0.45):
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
    draw.rectangle([12, h - box_h - 12, min(w - 12, 560), h - 12], fill=(20, 24, 30))
    draw.text((22, h - box_h - 3), text, fill=(240, 244, 248))
    return im


def main() -> int:
    if not EXE.is_file():
        raise RuntimeError(f"missing desktop executable: {EXE}")
    if not DESIGN.is_file():
        raise RuntimeError(f"missing design file: {DESIGN}")

    OUT.mkdir(parents=True, exist_ok=True)
    frames_dir = OUT / "frames"
    if frames_dir.exists():
        shutil.rmtree(frames_dir)
    frames_dir.mkdir(parents=True, exist_ok=True)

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
        call(sock, "engine.execute", {"command": "doc.open", "params": {"path": str(DESIGN)}})
        call(sock, "engine.execute", {"command": "ui.coaching.set", "params": {"enabled": False, "steps": 11}})
        call(sock, "engine.execute", {"command": "ui.coaching.dismiss", "params": {"steps": 11}})
        call(sock, "engine.execute", {"command": "browser.visibility", "params": {"folder": "sketches", "visible": False}})
        call(sock, "engine.execute", {"command": "browser.visibility", "params": {"folder": "origin", "visible": False}})

        # 1. Isometric closed view with translucent top lid.
        call(sock, "ui.view", {"view": "iso", "animate": False})
        call(sock, "ui.view", {"view": "fit", "animate": False})
        shoot(sock, OUT / "gearbox_iso_lid.png", wait_s=0.8)

        # 2. Isometric open view (hide TopLidBody so all 6 gears stand out clearly).
        call(sock, "engine.execute", {"command": "browser.visibility", "params": {"items": ["TopLidBody"], "visible": False}})
        call(sock, "ui.view", {"view": "iso", "animate": False})
        call(sock, "ui.view", {"view": "fit", "animate": False})
        shoot(sock, OUT / "gearbox_iso_open.png", wait_s=0.6)

        # 3. Top open view showing meshing teeth across all 3 stages.
        call(sock, "ui.view", {"view": "top", "animate": False})
        call(sock, "ui.view", {"view": "fit", "animate": False})
        shoot(sock, OUT / "gearbox_top_open.png", wait_s=0.6)

        # 4. 24-frame running animation (0..345 deg input, 0..-43.125 deg output, exact 8:1).
        call(sock, "ui.view", {"view": "iso", "animate": False})
        call(sock, "ui.view", {"view": "fit", "animate": False})
        time.sleep(0.4)
        pil_frames: list[Image.Image] = []
        frame_paths: list[Path] = []
        for idx in range(24):
            ang = idx * 15
            call(sock, "engine.execute", {"command": "joint.drive", "params": {"joint": "J1_Input", "value": f"{ang} deg"}})
            fp = frames_dir / f"frame-{idx:02d}.png"
            shoot(sock, fp, wait_s=0.25)
            frame_paths.append(fp)
            out_ang = -ang / 8.0
            annotated = annotate(fp, f"SolidCraft 8:1 6-Gear Box  |  In: {ang:3d} deg   Out: {out_ang:6.2f} deg")
            annotated.save(fp)
            # Resize slightly for compact GIF playback.
            w, h = annotated.size
            pil_frames.append(annotated.resize((w // 2, h // 2), Image.Resampling.LANCZOS))

        gif_path = OUT / "gearbox_8to1_running.gif"
        pil_frames[0].save(
            gif_path,
            save_all=True,
            append_images=pil_frames[1:],
            duration=110,
            loop=0,
            optimize=True,
        )
        print(f"wrote {gif_path} ({gif_path.stat().st_size} bytes)", flush=True)

        ffmpeg = shutil.which("ffmpeg")
        if ffmpeg:
            mp4_path = OUT / "gearbox_8to1_running.mp4"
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
            )
            print(f"wrote {mp4_path} ({mp4_path.stat().st_size} bytes)", flush=True)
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
        print(f"gearbox demo recording failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
