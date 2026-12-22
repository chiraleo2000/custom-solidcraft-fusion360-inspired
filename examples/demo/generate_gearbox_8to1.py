#!/usr/bin/env python3
"""Generate examples/gearbox_8to1.json: a parametric 8:1 compound spur gearbox
with 6 gears on 4 parallel shafts inside a thin rectangular housing (164 x 64 x 20 mm).

Gear ratio:
  Stage 1: Gear1_12T -> Gear2_24T   (2:1, reverses direction)
  Stage 2: Gear3_12T -> Gear4_24T   (2:1, reverses direction)
  Stage 3: Gear5_12T -> Gear6_24T   (2:1, reverses direction)
  Total:   2 x 2 x 2 = 8:1          (360 deg input -> -45 deg output)

Pure Python stdlib. All lengths in millimetres.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "examples" / "gearbox_8to1.json"

# Gear parameters (metric module m = 2.0 mm).
MODULE = 2.0
ADDENDUM = 0.85 * MODULE      # 1.7 mm
DEDENDUM = 1.15 * MODULE      # 2.3 mm
PRESSURE_ANGLE_DEG = 20.0
TOOTH_FACTOR = 0.45           # < 0.50 leaves clean backlash so meshing teeth never collide
GEAR_THICKNESS = 4.0

Z_PINION = 12
Z_WHEEL = 24
R_PINION = MODULE * Z_PINION / 2.0   # 12.0 mm
R_WHEEL = MODULE * Z_WHEEL / 2.0     # 24.0 mm
CENTER_DIST = R_PINION + R_WHEEL     # 36.0 mm

# Housing dimensions (thin rectangular box).
BOX_L = 164.0
BOX_W = 64.0
BOX_H = 18.0
LID_H = 2.0
WALL = 2.5
FLOOR = 2.0
CORNER_R = 3.0

# Shaft centers (4 inline shafts along y = BOX_W / 2).
Y_CENTER = BOX_W / 2.0
SHAFTS = [22.0, 22.0 + CENTER_DIST, 22.0 + 2 * CENTER_DIST, 22.0 + 3 * CENTER_DIST]
SHAFT_D = 6.0
LID_HOLE_D = 8.0

# Stage Z positions (inside cavity z = 2.0 .. 18.0 with 1.0 mm vertical clearances).
Z_STAGE1 = 3.0   # 3.0 .. 7.0
Z_STAGE2 = 8.0   # 8.0 .. 12.0
Z_STAGE3 = 13.0  # 13.0 .. 17.0


def gear_points(cx: float, cy: float, teeth: int, phase_deg: float = 0.0) -> list[list[float]]:
    """Return a closed polygonal spur-gear tooth outline (4 vertices per tooth)."""
    rp = MODULE * teeth / 2.0
    ro = rp + ADDENDUM
    rr = rp - DEDENDUM
    pitch = 2.0 * math.pi / teeth
    pressure = math.radians(PRESSURE_ANGLE_DEG)

    # Tooth arc thickness at pitch circle (standard is 0.5 * pi * m).
    half_pitch = (TOOTH_FACTOR * math.pi * MODULE / rp) / 2.0
    # Slight linear taper matching the pressure angle for involute-like trapezoidal teeth.
    delta_root = (DEDENDUM * math.tan(pressure)) / rp * 0.75
    delta_tip = (ADDENDUM * math.tan(pressure)) / rp * 0.85
    half_root = min(half_pitch + delta_root, pitch * 0.40)
    half_tip = max(half_pitch - delta_tip, pitch * 0.10)

    phase = math.radians(phase_deg)
    pts: list[list[float]] = []
    for k in range(teeth):
        a = phase + k * pitch
        for angle, radius in (
            (a - half_root, rr),
            (a - half_tip, ro),
            (a + half_tip, ro),
            (a + half_root, rr),
        ):
            pts.append([round(cx + radius * math.cos(angle), 4), round(cy + radius * math.sin(angle), 4)])
    return pts


def add_gear(cmds: list[dict], name: str, cx: float, cy: float, z0: float, teeth: int, phase_deg: float) -> None:
    sk = f"{name}_sk"
    cmds.append({"command": "sketch.create", "params": {"plane": "XY", "offset": str(z0), "name": sk}})
    cmds.append(
        {
            "command": "sketch.line",
            "params": {"points": gear_points(cx, cy, teeth, phase_deg), "closed": True, "infer": False},
        }
    )
    cmds.append({"command": "sketch.finish", "params": {}})
    cmds.append(
        {
            "command": "solid.extrude",
            "params": {
                "sketch": sk,
                "distance": str(GEAR_THICKNESS),
                "direction": "positive",
                "operation": "new",
                "name": f"Extrude_{name}",
                "body_name": name,
            },
        }
    )


def add_pointer(cmds: list[dict], name: str, cx: float, cy: float, z0: float, length: float, height: float) -> None:
    sk = f"{name}_sk"
    half_w = 1.5
    cmds.append({"command": "sketch.create", "params": {"plane": "XY", "offset": str(z0), "name": sk}})
    cmds.append(
        {
            "command": "sketch.rectangle.two_point",
            "params": {"p0": [cx, cy - half_w], "p1": [cx + length, cy + half_w]},
        }
    )
    cmds.append({"command": "sketch.finish", "params": {}})
    cmds.append(
        {
            "command": "solid.extrude",
            "params": {
                "sketch": sk,
                "distance": str(height),
                "direction": "positive",
                "operation": "new",
                "name": f"Extrude_{name}",
                "body_name": name,
            },
        }
    )


def build_commands() -> list[dict]:
    cmds: list[dict] = []

    # 1. Grounded thin rectangular housing (164 x 64 x 18 mm, 2 mm floor, 2.5 mm walls).
    cmds.append({"command": "component.create", "params": {"name": "Housing", "activate": True}})
    cmds.append(
        {
            "command": "solid.box",
            "params": {
                "length": str(BOX_L),
                "width": str(BOX_W),
                "height": str(BOX_H),
                "corner": [0, 0, 0],
                "operation": "new",
                "name": "HousingOuter",
                "body_name": "HousingBody",
            },
        }
    )
    cmds.append(
        {
            "command": "solid.fillet",
            "params": {
                "body": "HousingBody",
                "edges": [[0, 0, BOX_H / 2], [BOX_L, 0, BOX_H / 2], [BOX_L, BOX_W, BOX_H / 2], [0, BOX_W, BOX_H / 2]],
                "radius": str(CORNER_R),
                "name": "HousingCorners",
            },
        }
    )
    cmds.append({"command": "sketch.create", "params": {"plane": "XY", "offset": str(BOX_H), "name": "Cavity_sk"}})
    cmds.append(
        {
            "command": "sketch.rectangle.two_point",
            "params": {"p0": [WALL, WALL], "p1": [BOX_L - WALL, BOX_W - WALL]},
        }
    )
    cmds.append({"command": "sketch.finish", "params": {}})
    cmds.append(
        {
            "command": "solid.extrude",
            "params": {
                "sketch": "Cavity_sk",
                "distance": str(BOX_H - FLOOR),
                "direction": "negative",
                "operation": "cut",
                "targets": ["HousingBody"],
                "name": "HousingCavity",
            },
        }
    )
    cmds.append({"command": "component.activate", "params": {"component": "root"}})

    # 2. Removable translucent top lid (164 x 64 x 2 mm) with Ø8 mm shaft clearance holes.
    cmds.append({"command": "component.create", "params": {"name": "TopLid", "activate": True}})
    cmds.append(
        {
            "command": "solid.box",
            "params": {
                "length": str(BOX_L),
                "width": str(BOX_W),
                "height": str(LID_H),
                "corner": [0, 0, BOX_H],
                "operation": "new",
                "name": "LidPlate",
                "body_name": "TopLidBody",
            },
        }
    )
    cmds.append(
        {
            "command": "solid.fillet",
            "params": {
                "body": "TopLidBody",
                "edges": [
                    [0, 0, BOX_H + LID_H / 2],
                    [BOX_L, 0, BOX_H + LID_H / 2],
                    [BOX_L, BOX_W, BOX_H + LID_H / 2],
                    [0, BOX_W, BOX_H + LID_H / 2],
                ],
                "radius": str(CORNER_R),
                "name": "LidCorners",
            },
        }
    )
    cmds.append({"command": "sketch.create", "params": {"plane": "XY", "offset": str(BOX_H + LID_H), "name": "LidHoles_sk"}})
    cmds.append({"command": "sketch.circle.center", "params": {"center": [SHAFTS[0], Y_CENTER], "diameter": LID_HOLE_D}})
    cmds.append({"command": "sketch.circle.center", "params": {"center": [SHAFTS[3], Y_CENTER], "diameter": LID_HOLE_D}})
    cmds.append({"command": "sketch.finish", "params": {}})
    cmds.append(
        {
            "command": "solid.extrude",
            "params": {
                "sketch": "LidHoles_sk",
                "profiles": "all",
                "distance": str(LID_H + 1.0),
                "direction": "negative",
                "operation": "cut",
                "targets": ["TopLidBody"],
                "name": "LidShaftHoles",
            },
        }
    )
    cmds.append({"command": "component.activate", "params": {"component": "root"}})

    # 3. Shaft 1 (Input): Gear1_12T + protruding shaft + pointer bar.
    cmds.append({"command": "component.create", "params": {"name": "Shaft1_Input", "activate": True}})
    add_gear(cmds, "Gear1_12T", SHAFTS[0], Y_CENTER, Z_STAGE1, Z_PINION, phase_deg=0.0)
    cmds.append(
        {
            "command": "solid.cylinder",
            "params": {
                "diameter": str(SHAFT_D),
                "height": "22.7",
                "base": [SHAFTS[0], Y_CENTER, 2.3],
                "axis": "Z",
                "operation": "new",
                "name": "Shaft1Cyl",
                "body_name": "Shaft1Pin",
            },
        }
    )
    add_pointer(cmds, "InputPointer", SHAFTS[0], Y_CENTER, 23.0, length=10.0, height=2.0)
    cmds.append({"command": "component.activate", "params": {"component": "root"}})

    # 4. Shaft 2 (Compound 1): Gear2_24T (Stage 1) + Gear3_12T (Stage 2) + internal shaft.
    cmds.append({"command": "component.create", "params": {"name": "Shaft2_Compound", "activate": True}})
    add_gear(cmds, "Gear2_24T", SHAFTS[1], Y_CENTER, Z_STAGE1, Z_WHEEL, phase_deg=360.0 / (2 * Z_WHEEL))
    add_gear(cmds, "Gear3_12T", SHAFTS[1], Y_CENTER, Z_STAGE2, Z_PINION, phase_deg=0.0)
    cmds.append(
        {
            "command": "solid.cylinder",
            "params": {
                "diameter": str(SHAFT_D),
                "height": "15.4",
                "base": [SHAFTS[1], Y_CENTER, 2.3],
                "axis": "Z",
                "operation": "new",
                "name": "Shaft2Cyl",
                "body_name": "Shaft2Pin",
            },
        }
    )
    cmds.append({"command": "component.activate", "params": {"component": "root"}})

    # 5. Shaft 3 (Compound 2): Gear4_24T (Stage 2) + Gear5_12T (Stage 3) + internal shaft.
    cmds.append({"command": "component.create", "params": {"name": "Shaft3_Compound", "activate": True}})
    add_gear(cmds, "Gear4_24T", SHAFTS[2], Y_CENTER, Z_STAGE2, Z_WHEEL, phase_deg=360.0 / (2 * Z_WHEEL))
    add_gear(cmds, "Gear5_12T", SHAFTS[2], Y_CENTER, Z_STAGE3, Z_PINION, phase_deg=0.0)
    cmds.append(
        {
            "command": "solid.cylinder",
            "params": {
                "diameter": str(SHAFT_D),
                "height": "15.4",
                "base": [SHAFTS[2], Y_CENTER, 2.3],
                "axis": "Z",
                "operation": "new",
                "name": "Shaft3Cyl",
                "body_name": "Shaft3Pin",
            },
        }
    )
    cmds.append({"command": "component.activate", "params": {"component": "root"}})

    # 6. Shaft 4 (Output): Gear6_24T (Stage 3) + protruding shaft + pointer bar.
    cmds.append({"command": "component.create", "params": {"name": "Shaft4_Output", "activate": True}})
    add_gear(cmds, "Gear6_24T", SHAFTS[3], Y_CENTER, Z_STAGE3, Z_WHEEL, phase_deg=360.0 / (2 * Z_WHEEL))
    cmds.append(
        {
            "command": "solid.cylinder",
            "params": {
                "diameter": str(SHAFT_D),
                "height": "22.7",
                "base": [SHAFTS[3], Y_CENTER, 2.3],
                "axis": "Z",
                "operation": "new",
                "name": "Shaft4Cyl",
                "body_name": "Shaft4Pin",
            },
        }
    )
    add_pointer(cmds, "OutputPointer", SHAFTS[3], Y_CENTER, 23.0, length=16.0, height=2.0)
    cmds.append({"command": "component.activate", "params": {"component": "root"}})

    # 7. Ground the housing & lid, wire 4 revolute joints + 3 chained -0.5 motion links (8:1).
    cmds.append({"command": "occurrence.ground", "params": {"occurrence": "Housing:1", "grounded": True}})
    cmds.append({"command": "occurrence.ground", "params": {"occurrence": "TopLid:1", "grounded": True}})

    for jname, occ, x, z in (
        ("J1_Input", "Shaft1_Input", SHAFTS[0], 5.0),
        ("J2_Compound1", "Shaft2_Compound", SHAFTS[1], 7.5),
        ("J3_Compound2", "Shaft3_Compound", SHAFTS[2], 12.5),
        ("J4_Output", "Shaft4_Output", SHAFTS[3], 15.0),
    ):
        cmds.append(
            {
                "command": "joint.as_built",
                "params": {
                    "type": "revolute",
                    "a": "Housing",
                    "b": occ,
                    "at": {"occurrence": "Housing", "point": [x, Y_CENTER, z], "z": [0, 0, 1]},
                    "name": jname,
                },
            }
        )

    cmds.append({"command": "joint.motion_link", "params": {"a": "J1_Input", "b": "J2_Compound1", "ratio": -0.5}})
    cmds.append({"command": "joint.motion_link", "params": {"a": "J2_Compound1", "b": "J3_Compound2", "ratio": -0.5}})
    cmds.append({"command": "joint.motion_link", "params": {"a": "J3_Compound2", "b": "J4_Output", "ratio": -0.5}})

    # 8. Motion study driving input shaft 1 full revolution (output turns -45 deg).
    cmds.append(
        {
            "command": "motion.study",
            "params": {
                "name": "Gearbox_8to1_Run",
                "steps": 40,
                "keys": [{"joint": "J1_Input", "points": [[0, "0 deg"], [40, "360 deg"]]}],
            },
        }
    )

    # 9. Distinct PBR appearances for each stage, housing, lid, and pointers.
    cmds.extend(
        [
            {"command": "appearance.assign", "params": {"bodies": ["HousingBody"], "color": "#8e99a6", "metalness": 0.7, "roughness": 0.35}},
            {"command": "appearance.assign", "params": {"bodies": ["TopLidBody"], "color": "#b8dcff", "opacity": 0.25, "roughness": 0.15}},
            {"command": "appearance.assign", "params": {"bodies": ["Gear1_12T", "Gear2_24T"], "color": "#d8a648", "metalness": 0.8, "roughness": 0.3}},
            {"command": "appearance.assign", "params": {"bodies": ["Gear3_12T", "Gear4_24T"], "color": "#4f7eb3", "metalness": 0.75, "roughness": 0.3}},
            {"command": "appearance.assign", "params": {"bodies": ["Gear5_12T", "Gear6_24T"], "color": "#c96f44", "metalness": 0.8, "roughness": 0.3}},
            {
                "command": "appearance.assign",
                "params": {"bodies": ["Shaft1Pin", "Shaft2Pin", "Shaft3Pin", "Shaft4Pin"], "color": "#353d47", "metalness": 0.8, "roughness": 0.3},
            },
            {"command": "appearance.assign", "params": {"bodies": ["InputPointer"], "color": "#e04f4f", "metalness": 0.2, "roughness": 0.4}},
            {"command": "appearance.assign", "params": {"bodies": ["OutputPointer"], "color": "#3fa86a", "metalness": 0.2, "roughness": 0.4}},
        ]
    )

    return cmds


def main() -> int:
    cmds = build_commands()
    payload = {"name": "Gearbox_8to1_6Gears", "commands": cmds}
    OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUT} ({len(cmds)} commands)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
