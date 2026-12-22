#!/usr/bin/env python3
"""Generate 5 interactive SolidCraft showcase models (pure Python stdlib):
  1. examples/air_duct_fan.json       — Flanged 7-blade air duct axial fan (revolute rotor)
  2. examples/arduino_uno.json        — Arduino UNO board + reset plunger + dockable shield (sliders)
  3. examples/tied_arch_bridge.json   — Tied arch bowstring bridge + moving test vehicle (slider)
  4. examples/bicycle.json            — Diamond-frame bicycle (steering + 2.5:1 drivetrain)
  5. examples/robot_arm.json          — 3-DOF articulated robotic arm (base/shoulder/elbow)
"""

from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = ROOT / "examples"


def write_script(name: str, cmds: list[dict]) -> Path:
    path = EXAMPLES / f"{name}.json"
    path.write_text(json.dumps({"name": name, "commands": cmds}, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {path} ({len(cmds)} commands)")
    return path


def box(cmds: list[dict], body: str, l: float, w: float, h: float, corner: list[float], name: str | None = None) -> None:
    cmds.append(
        {
            "command": "solid.box",
            "params": {
                "length": str(l),
                "width": str(w),
                "height": str(h),
                "corner": corner,
                "operation": "new",
                "name": name or f"Box_{body}",
                "body_name": body,
            },
        }
    )


def cyl(
    cmds: list[dict],
    body: str,
    diameter: float,
    height: float,
    base: list[float],
    axis: str | list[float] = "Z",
    name: str | None = None,
) -> None:
    cmds.append(
        {
            "command": "solid.cylinder",
            "params": {
                "diameter": str(round(diameter, 4)),
                "height": str(round(height, 4)),
                "base": [round(v, 4) for v in base],
                "axis": axis if isinstance(axis, str) else [round(v, 6) for v in axis],
                "operation": "new",
                "name": name or f"Cyl_{body}",
                "body_name": body,
            },
        }
    )


def tube(cmds: list[dict], body: str, p1: tuple[float, float, float], p2: tuple[float, float, float], diameter: float) -> None:
    dx, dy, dz = p2[0] - p1[0], p2[1] - p1[1], p2[2] - p1[2]
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    axis = [dx / length, dy / length, dz / length]
    cyl(cmds, body, diameter, length, list(p1), axis)


def paint(cmds: list[dict], bodies: list[str], color: str, metalness: float = 0.2, roughness: float = 0.4, opacity: float = 1.0) -> None:
    params: dict = {"bodies": bodies, "color": color, "metalness": metalness, "roughness": roughness}
    if opacity < 1.0:
        params["opacity"] = opacity
    cmds.append({"command": "appearance.assign", "params": params})


def ann_ring_xz(
    cmds: list[dict],
    body: str,
    cx: float,
    cy: float,
    cz: float,
    r_inner: float,
    r_outer: float,
    thickness: float,
) -> None:
    sk = f"{body}_sk"
    r_mid = (r_inner + r_outer) / 2.0
    cmds.append(
        {
            "command": "sketch.create",
            "params": {
                "plane": {"origin": [cx, cy, cz], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]},
                "name": sk,
            },
        }
    )
    cmds.append({"command": "sketch.circle.center", "params": {"center": [0, 0], "radius": r_outer}})
    cmds.append({"command": "sketch.circle.center", "params": {"center": [0, 0], "radius": r_inner}})
    cmds.append({"command": "sketch.finish", "params": {}})
    cmds.append(
        {
            "command": "solid.extrude",
            "params": {
                "sketch": sk,
                "profiles": [{"point": [r_mid, 0]}],
                "distance": str(thickness),
                "direction": "symmetric",
                "operation": "new",
                "name": f"Ext_{body}",
                "body_name": body,
            },
        }
    )


# ---------------------------------------------------------------------------
# 1. Flanged Air Duct Axial Fan (7 pitched blades, spinning rotor)
# ---------------------------------------------------------------------------
def build_air_duct_fan() -> list[dict]:
    cmds: list[dict] = []

    cmds.append({"command": "component.create", "params": {"name": "DuctShroud", "activate": True}})
    box(cmds, "ShroudBody", 120, 120, 38, [-60, -60, 0], "ShroudBlock")
    cmds.append(
        {
            "command": "solid.fillet",
            "params": {
                "body": "ShroudBody",
                "edges": [[-60, -60, 19], [60, -60, 19], [60, 60, 19], [-60, 60, 19]],
                "radius": "10",
                "name": "ShroudCorners",
            },
        }
    )
    cmds.append({"command": "sketch.create", "params": {"plane": "XY", "offset": "38", "name": "Bore_sk"}})
    cmds.append({"command": "sketch.circle.center", "params": {"center": [0, 0], "diameter": 108}})
    cmds.append({"command": "sketch.finish", "params": {}})
    cmds.append(
        {
            "command": "solid.extrude",
            "params": {
                "sketch": "Bore_sk",
                "distance": "40",
                "direction": "negative",
                "operation": "cut",
                "targets": ["ShroudBody"],
                "name": "MainBoreCut",
            },
        }
    )
    cmds.append({"command": "sketch.create", "params": {"plane": "XY", "offset": "38", "name": "MountHoles_sk"}})
    for mx, my in ((-50, -50), (50, -50), (50, 50), (-50, 50)):
        cmds.append({"command": "sketch.circle.center", "params": {"center": [mx, my], "diameter": 5.5}})
    cmds.append({"command": "sketch.finish", "params": {}})
    cmds.append(
        {
            "command": "solid.extrude",
            "params": {
                "sketch": "MountHoles_sk",
                "profiles": "all",
                "distance": "40",
                "direction": "negative",
                "operation": "cut",
                "targets": ["ShroudBody"],
                "name": "MountHolesCut",
            },
        }
    )
    # Rear stator hub + 4 radial cross struts (z = 2..6 mm, clear of rotor at z >= 9 mm).
    cyl(cmds, "StatorHub", 30, 4, [0, 0, 2], "Z", "StatorHubCyl")
    box(cmds, "StatorArmX", 110, 4.5, 4, [-55, -2.25, 2], "StatorArmX")
    box(cmds, "StatorArmY", 4.5, 110, 4, [-2.25, -55, 2], "StatorArmY")
    cmds.append({"command": "component.activate", "params": {"component": "root"}})

    # Spinning 7-blade rotor.
    cmds.append({"command": "component.create", "params": {"name": "FanRotor", "activate": True}})
    cyl(cmds, "RotorHub", 34, 21, [0, 0, 9], "Z", "RotorHubCyl")
    cmds.append(
        {
            "command": "solid.sphere",
            "params": {"radius": "17", "center": [0, 0, 29], "operation": "new", "name": "NoseCone", "body_name": "RotorNose"},
        }
    )
    # Subtle pointer stripe on the nose cone so spinning angle reads immediately.
    box(cmds, "HubStripe", 16, 3.0, 2.2, [0, -1.5, 44.2], "HubStripe")

    pitch = math.radians(32.0)
    blades = []
    for k in range(7):
        theta = 2.0 * math.pi * k / 7.0
        ct, st = math.cos(theta), math.sin(theta)
        bname = f"Blade_{k + 1}"
        blades.append(bname)
        sk = f"{bname}_sk"
        cmds.append(
            {
                "command": "sketch.create",
                "params": {
                    "plane": {
                        "origin": [0, 0, 20],
                        "x_dir": [round(ct, 6), round(st, 6), 0],
                        "y_dir": [round(-st * math.cos(pitch), 6), round(ct * math.cos(pitch), 6), round(math.sin(pitch), 6)],
                    },
                    "name": sk,
                },
            }
        )
        cmds.append(
            {
                "command": "sketch.line",
                "params": {"points": [[14.0, -5.5], [50.5, -10.5], [50.5, 10.5], [14.0, 5.5]], "closed": True, "infer": False},
            }
        )
        cmds.append({"command": "sketch.finish", "params": {}})
        cmds.append(
            {
                "command": "solid.extrude",
                "params": {
                    "sketch": sk,
                    "distance": "2.2",
                    "direction": "symmetric",
                    "operation": "new",
                    "name": f"Ext_{bname}",
                    "body_name": bname,
                },
            }
        )
    cmds.append({"command": "component.activate", "params": {"component": "root"}})

    cmds.append({"command": "occurrence.ground", "params": {"occurrence": "DuctShroud:1", "grounded": True}})
    cmds.append(
        {
            "command": "joint.as_built",
            "params": {
                "type": "revolute",
                "a": "DuctShroud",
                "b": "FanRotor",
                "at": {"occurrence": "DuctShroud", "point": [0, 0, 20], "z": [0, 0, 1]},
                "name": "J_FanSpin",
            },
        }
    )
    cmds.append(
        {
            "command": "motion.study",
            "params": {
                "name": "Fan_Spin",
                "steps": 36,
                "keys": [{"joint": "J_FanSpin", "points": [[0, "0 deg"], [36, "360 deg"]]}],
            },
        }
    )

    paint(cmds, ["ShroudBody"], "#3b4450", metalness=0.25, roughness=0.55)
    paint(cmds, ["StatorHub", "StatorArmX", "StatorArmY"], "#9aa6b2", metalness=0.7, roughness=0.35)
    paint(cmds, blades, "#29a3b8", metalness=0.3, roughness=0.35)
    paint(cmds, ["RotorHub", "RotorNose"], "#dde6ef", metalness=0.35, roughness=0.3)
    paint(cmds, ["HubStripe"], "#e04f4f", metalness=0.1, roughness=0.45)
    return cmds


# ---------------------------------------------------------------------------
# 2. Arduino UNO Board + Reset Plunger + Dockable Proto Shield
# ---------------------------------------------------------------------------
def build_arduino_uno() -> list[dict]:
    cmds: list[dict] = []
    cmds.append({"command": "component.create", "params": {"name": "UnoBoard", "activate": True}})
    box(cmds, "UnoPCB", 68.6, 53.3, 1.6, [0, 0, 0], "UnoPCB")

    # 4 standard UNO mounting holes (Ø3.2 mm).
    cmds.append({"command": "sketch.create", "params": {"plane": "XY", "offset": "1.6", "name": "UnoHoles_sk"}})
    for hx, hy in ((14.0, 2.5), (15.3, 50.8), (66.1, 7.6), (66.1, 35.6)):
        cmds.append({"command": "sketch.circle.center", "params": {"center": [hx, hy], "diameter": 3.2}})
    cmds.append({"command": "sketch.finish", "params": {}})
    cmds.append(
        {
            "command": "solid.extrude",
            "params": {
                "sketch": "UnoHoles_sk",
                "profiles": "all",
                "distance": "3",
                "direction": "negative",
                "operation": "cut",
                "targets": ["UnoPCB"],
                "name": "UnoMountHoles",
            },
        }
    )

    # Major board hardware.
    box(cmds, "USB_B_Port", 16.0, 12.0, 10.8, [-6.0, 31.8, 1.6])
    box(cmds, "DC_Jack", 14.4, 9.0, 10.8, [-2.0, 3.3, 1.6])
    box(cmds, "IC_Socket", 35.5, 9.0, 2.0, [24.5, 10.3, 1.6])
    box(cmds, "ATmega328P", 34.5, 7.4, 3.0, [25.0, 11.1, 3.6])
    box(cmds, "Header_DigHigh", 25.4, 2.5, 8.5, [19.0, 49.5, 1.6])
    box(cmds, "Header_DigLow", 20.3, 2.5, 8.5, [46.0, 49.5, 1.6])
    box(cmds, "Header_Power", 20.3, 2.5, 8.5, [27.0, 1.3, 1.6])
    box(cmds, "Header_Analog", 15.2, 2.5, 8.5, [49.5, 1.3, 1.6])
    box(cmds, "Header_ICSP", 5.2, 7.6, 8.0, [61.5, 22.8, 1.6])
    box(cmds, "Crystal16MHz", 11.2, 4.6, 3.4, [24.5, 25.5, 1.6])
    cyl(cmds, "Cap1", 6.2, 6.8, [17.5, 14.5, 1.6], "Z")
    cyl(cmds, "Cap2", 6.2, 6.8, [17.5, 23.0, 1.6], "Z")
    box(cmds, "VoltReg", 6.6, 6.6, 2.6, [12.0, 6.5, 1.6])
    box(cmds, "ResetBase", 6.2, 6.2, 3.0, [2.4, 42.4, 1.6])
    box(cmds, "LED_ON", 2.2, 1.4, 1.0, [56.0, 38.0, 1.6])
    box(cmds, "LED_L", 2.2, 1.4, 1.0, [21.5, 39.5, 1.6])
    box(cmds, "LED_TX", 2.2, 1.4, 1.0, [21.5, 35.5, 1.6])
    box(cmds, "LED_RX", 2.2, 1.4, 1.0, [21.5, 32.5, 1.6])
    box(cmds, "USB_Chip", 5.2, 5.2, 1.2, [14.0, 35.0, 1.6])
    cmds.append({"command": "component.activate", "params": {"component": "root"}})

    # Interactive Reset button plunger (slider along Z).
    cmds.append({"command": "component.create", "params": {"name": "ResetButton", "activate": True}})
    cyl(cmds, "ResetPlunger", 3.4, 2.8, [5.5, 45.5, 4.6], "Z")
    cmds.append({"command": "component.activate", "params": {"component": "root"}})

    # Interactive dockable translucent ProtoShield (slider along Z).
    cmds.append({"command": "component.create", "params": {"name": "ProtoShield", "activate": True}})
    box(cmds, "ShieldPCB", 52.0, 53.3, 1.6, [16.6, 0.0, 16.0])
    box(cmds, "ShieldPinTopA", 24.0, 1.0, 5.8, [19.7, 50.2, 10.2])
    box(cmds, "ShieldPinTopB", 19.0, 1.0, 5.8, [46.6, 50.2, 10.2])
    box(cmds, "ShieldPinBotA", 19.0, 1.0, 5.8, [27.6, 2.0, 10.2])
    box(cmds, "ShieldPinBotB", 14.0, 1.0, 5.8, [50.1, 2.0, 10.2])
    box(cmds, "MiniBreadboard", 34.0, 26.0, 6.5, [24.0, 13.6, 17.6])
    cmds.append({"command": "component.activate", "params": {"component": "root"}})

    cmds.append({"command": "occurrence.ground", "params": {"occurrence": "UnoBoard:1", "grounded": True}})
    cmds.append(
        {
            "command": "joint.as_built",
            "params": {
                "type": "slider",
                "a": "UnoBoard",
                "b": "ResetButton",
                "at": {"occurrence": "UnoBoard", "point": [5.5, 45.5, 4.6], "z": [0, 0, 1]},
                "name": "J_ResetPress",
            },
        }
    )
    cmds.append({"command": "joint.limits", "params": {"joint": "J_ResetPress", "min": -1.2, "max": 0.0}})
    cmds.append(
        {
            "command": "joint.as_built",
            "params": {
                "type": "slider",
                "a": "UnoBoard",
                "b": "ProtoShield",
                "at": {"occurrence": "UnoBoard", "point": [42.0, 26.6, 16.0], "z": [0, 0, 1]},
                "name": "J_ShieldDock",
            },
        }
    )
    cmds.append({"command": "joint.limits", "params": {"joint": "J_ShieldDock", "min": -2.0, "max": 20.0}})
    cmds.append(
        {
            "command": "motion.study",
            "params": {
                "name": "Shield_Dock_And_Reset",
                "steps": 40,
                "keys": [
                    {"joint": "J_ShieldDock", "points": [[0, "14"], [20, "0"], [40, "14"]]},
                    {"joint": "J_ResetPress", "points": [[0, "0"], [20, "-1.2"], [40, "0"]]},
                ],
            },
        }
    )

    paint(cmds, ["UnoPCB"], "#007b80", metalness=0.1, roughness=0.45)
    paint(cmds, ["USB_B_Port", "Crystal16MHz", "Cap1", "Cap2", "ShieldPinTopA", "ShieldPinTopB", "ShieldPinBotA", "ShieldPinBotB"], "#c8d0d8", metalness=0.85, roughness=0.25)
    paint(cmds, ["DC_Jack", "IC_Socket", "ATmega328P", "Header_DigHigh", "Header_DigLow", "Header_Power", "Header_Analog", "Header_ICSP", "VoltReg", "ResetBase", "USB_Chip"], "#23272e", metalness=0.15, roughness=0.6)
    paint(cmds, ["ResetPlunger"], "#d94141", metalness=0.1, roughness=0.4)
    paint(cmds, ["LED_ON"], "#33d17a", metalness=0.05, roughness=0.2)
    paint(cmds, ["LED_L", "LED_TX", "LED_RX"], "#f5a623", metalness=0.05, roughness=0.2)
    paint(cmds, ["ShieldPCB"], "#d99b38", metalness=0.15, roughness=0.35, opacity=0.45)
    paint(cmds, ["MiniBreadboard"], "#f0efe8", metalness=0.05, roughness=0.65)
    return cmds


# ---------------------------------------------------------------------------
# 3. Tied Arch (Bowstring) Bridge + Moving Test Vehicle
# ---------------------------------------------------------------------------
def build_tied_arch_bridge() -> list[dict]:
    cmds: list[dict] = []
    span_x0, span_x1 = 12.0, 228.0
    mid_x = (span_x0 + span_x1) / 2.0
    half_span = (span_x1 - span_x0) / 2.0
    arch_base_z = 5.0
    arch_rise = 53.0
    rib_half = 2.1

    def arch_z(x: float) -> float:
        u = (x - mid_x) / half_span
        return arch_base_z + arch_rise * (1.0 - u * u)

    cmds.append({"command": "component.create", "params": {"name": "BridgeStructure", "activate": True}})
    # Concrete abutment piers + roadway deck + tie curbs.
    box(cmds, "PierLeft", 16, 48, 14, [0, -2, -14])
    box(cmds, "PierRight", 16, 48, 14, [224, -2, -14])
    box(cmds, "DeckSlab", 240, 44, 6, [0, 0, 0])
    box(cmds, "CurbSouth", 240, 4.0, 2.5, [0, 0, 6.0])
    box(cmds, "CurbNorth", 240, 4.0, 2.5, [0, 40.0, 6.0])
    box(cmds, "Asphalt", 240, 34.0, 0.4, [0, 5.0, 6.0])

    # Dashed yellow road centerline.
    stripes = []
    for i in range(11):
        sname = f"Stripe_{i + 1}"
        stripes.append(sname)
        box(cmds, sname, 12.0, 1.0, 0.25, [10.0 + i * 20.5, 21.5, 6.4])

    # Twin parabolic steel arch ribs (smooth closed 24-segment polygon on custom XZ planes).
    arches = []
    for side_name, y_arch in (("ArchSouth", 2.0), ("ArchNorth", 42.0)):
        arches.append(side_name)
        n = 24
        top_pts = []
        bot_pts = []
        for i in range(n + 1):
            x = span_x0 + (span_x1 - span_x0) * i / n
            z = arch_z(x)
            top_pts.append([round(x, 3), round(z + rib_half, 3)])
            bot_pts.append([round(x, 3), round(z - rib_half, 3)])
        pts = top_pts + list(reversed(bot_pts))
        sk = f"{side_name}_sk"
        cmds.append(
            {
                "command": "sketch.create",
                "params": {"plane": {"origin": [0, y_arch, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}, "name": sk},
            }
        )
        cmds.append({"command": "sketch.line", "params": {"points": pts, "closed": True, "infer": False}})
        cmds.append({"command": "sketch.finish", "params": {}})
        cmds.append(
            {
                "command": "solid.extrude",
                "params": {
                    "sketch": sk,
                    "distance": "2.8",
                    "direction": "symmetric",
                    "operation": "new",
                    "name": f"Ext_{side_name}",
                    "body_name": side_name,
                },
            }
        )

    # 9 pairs of vertical steel hangers + 7 overhead wind-bracing struts.
    hangers = []
    for i in range(9):
        x = 34.0 + i * 21.5
        hz = arch_z(x) - arch_base_z
        for label, y in (("S", 2.0), ("N", 42.0)):
            hname = f"Hanger_{label}_{i + 1}"
            hangers.append(hname)
            cyl(cmds, hname, 1.5, hz, [x, y, arch_base_z], "Z")

    braces = []
    for i in range(7):
        x = 64.0 + i * 18.7
        bz = arch_z(x)
        bname = f"CrossBrace_{i + 1}"
        braces.append(bname)
        box(cmds, bname, 2.2, 40.0, 1.8, [x - 1.1, 2.0, bz - 0.9])
    cmds.append({"command": "component.activate", "params": {"component": "root"}})

    # Interactive test tram/vehicle driving across the bridge.
    cmds.append({"command": "component.create", "params": {"name": "BridgeVehicle", "activate": True}})
    box(cmds, "TramChassis", 34.0, 14.0, 4.0, [20.0, 15.0, 8.6])
    box(cmds, "TramCabin", 26.0, 13.0, 6.2, [24.0, 15.5, 12.6])
    box(cmds, "TramWindshield", 2.0, 12.2, 4.0, [48.6, 15.9, 13.8])
    wheels = []
    for wi, (wx, wy) in enumerate(((26, 14.6), (26, 28.0), (48, 14.6), (48, 28.0))):
        wn = f"TramWheel_{wi + 1}"
        wheels.append(wn)
        cyl(cmds, wn, 4.2, 1.4, [wx, wy, 8.6], "Y")
    cmds.append({"command": "component.activate", "params": {"component": "root"}})

    cmds.append({"command": "occurrence.ground", "params": {"occurrence": "BridgeStructure:1", "grounded": True}})
    cmds.append(
        {
            "command": "joint.as_built",
            "params": {
                "type": "slider",
                "a": "BridgeStructure",
                "b": "BridgeVehicle",
                "at": {"occurrence": "BridgeStructure", "point": [37.0, 22.0, 10.0], "z": [1, 0, 0]},
                "name": "J_VehicleDrive",
            },
        }
    )
    cmds.append({"command": "joint.limits", "params": {"joint": "J_VehicleDrive", "min": 0.0, "max": 155.0}})
    cmds.append(
        {
            "command": "motion.study",
            "params": {
                "name": "Bridge_Load_Crossing",
                "steps": 40,
                "keys": [{"joint": "J_VehicleDrive", "points": [[0, "0"], [40, "155"]]}],
            },
        }
    )

    paint(cmds, ["PierLeft", "PierRight", "DeckSlab", "CurbSouth", "CurbNorth"], "#9aa1a8", metalness=0.1, roughness=0.75)
    paint(cmds, ["Asphalt"], "#343940", metalness=0.05, roughness=0.9)
    paint(cmds, stripes, "#e6b83a", metalness=0.05, roughness=0.6)
    paint(cmds, arches, "#c84638", metalness=0.55, roughness=0.35)
    paint(cmds, hangers + braces, "#d0d7de", metalness=0.75, roughness=0.3)
    paint(cmds, ["TramChassis"], "#d94141", metalness=0.3, roughness=0.35)
    paint(cmds, ["TramCabin"], "#eef2f6", metalness=0.2, roughness=0.35)
    paint(cmds, ["TramWindshield"], "#8bc8f0", metalness=0.1, roughness=0.1, opacity=0.55)
    paint(cmds, wheels, "#23272e", metalness=0.2, roughness=0.75)
    return cmds


# ---------------------------------------------------------------------------
# 4. Diamond-Frame Bicycle (steerable fork + 2.5:1 crank-to-wheel drivetrain)
# ---------------------------------------------------------------------------
def build_bicycle() -> list[dict]:
    cmds: list[dict] = []
    R = (35.0, 0.0, 32.0)    # Rear axle
    BB = (78.0, 0.0, 29.0)   # Bottom bracket
    SC = (63.0, 0.0, 74.0)   # Seat cluster
    HT = (122.0, 0.0, 77.0)  # Head tube top
    HB = (128.0, 0.0, 61.0)  # Head tube bottom
    F = (142.0, 0.0, 32.0)   # Front axle
    SP_TOP = (59.0, 0.0, 86.0)
    STEM = (130.0, 0.0, 88.0)

    def add_wheel(prefix: str, cx: float, cy: float, cz: float, with_sprocket: bool = False) -> list[str]:
        tire = f"{prefix}_Tire"
        rim = f"{prefix}_Rim"
        hub = f"{prefix}_Hub"
        ann_ring_xz(cmds, tire, cx, cy, cz, 28.0, 32.0, 4.8)
        ann_ring_xz(cmds, rim, cx, cy, cz, 25.5, 28.0, 3.6)
        cyl(cmds, hub, 5.2, 10.0, [cx, cy - 5.0, cz], "Y")
        bodies = [tire, rim, hub]
        for k in range(8):
            a = k * math.pi / 4.0
            sp = f"{prefix}_Spoke_{k + 1}"
            bodies.append(sp)
            tube(cmds, sp, (cx, cy, cz), (cx + 25.8 * math.cos(a), cy, cz + 25.8 * math.sin(a)), 0.9)
        if with_sprocket:
            cyl(cmds, "RearSprocket", 12.0, 2.0, [cx, cy - 7.0, cz], "Y")
            bodies.append("RearSprocket")
        return bodies

    cmds.append({"command": "component.create", "params": {"name": "BikeFrame", "activate": True}})
    frame_tubes = []
    for name, p1, p2, d in (
        ("SeatTube", BB, SC, 3.6),
        ("TopTube", SC, HT, 3.4),
        ("DownTube", BB, HB, 3.8),
        ("HeadTube", HB, HT, 4.6),
        ("ChainStayL", (BB[0], 3.5, BB[2]), (R[0], 5.5, R[2]), 2.2),
        ("ChainStayR", (BB[0], -3.5, BB[2]), (R[0], -5.5, R[2]), 2.2),
        ("SeatStayL", (SC[0], 2.0, SC[2]), (R[0], 5.5, R[2]), 2.0),
        ("SeatStayR", (SC[0], -2.0, SC[2]), (R[0], -5.5, R[2]), 2.0),
    ):
        frame_tubes.append(name)
        tube(cmds, name, p1, p2, d)
    cyl(cmds, "BBShell", 6.2, 10.0, [BB[0], -5.0, BB[2]], "Y")
    tube(cmds, "SeatPost", SC, SP_TOP, 2.8)
    box(cmds, "Saddle", 21.0, 10.0, 3.5, [SP_TOP[0] - 11.0, -5.0, SP_TOP[2]])
    cmds.append({"command": "component.activate", "params": {"component": "root"}})

    cmds.append({"command": "component.create", "params": {"name": "FrontFork", "activate": True}})
    tube(cmds, "ForkBladeL", (HB[0], 4.5, HB[2]), (F[0], 5.5, F[2]), 2.4)
    tube(cmds, "ForkBladeR", (HB[0], -4.5, HB[2]), (F[0], -5.5, F[2]), 2.4)
    box(cmds, "ForkCrown", 4.5, 11.5, 3.6, [HB[0] - 2.25, -5.75, HB[2] - 1.8])
    tube(cmds, "Stem", HT, STEM, 3.0)
    cyl(cmds, "Handlebar", 2.6, 44.0, [STEM[0], -22.0, STEM[2]], "Y")
    cyl(cmds, "GripL", 3.8, 10.0, [STEM[0], 13.0, STEM[2]], "Y")
    cyl(cmds, "GripR", 3.8, 10.0, [STEM[0], -23.0, STEM[2]], "Y")
    cmds.append({"command": "component.activate", "params": {"component": "root"}})

    cmds.append({"command": "component.create", "params": {"name": "FrontWheel", "activate": True}})
    fw_bodies = add_wheel("FW", F[0], F[1], F[2])
    cmds.append({"command": "component.activate", "params": {"component": "root"}})

    cmds.append({"command": "component.create", "params": {"name": "RearWheel", "activate": True}})
    rw_bodies = add_wheel("RW", R[0], R[1], R[2], with_sprocket=True)
    cmds.append({"command": "component.activate", "params": {"component": "root"}})

    cmds.append({"command": "component.create", "params": {"name": "Crankset", "activate": True}})
    cyl(cmds, "Chainring", 22.0, 2.2, [BB[0], -7.2, BB[2]], "Y")
    box(cmds, "CrankArmR", 2.8, 2.2, 16.0, [BB[0] - 1.4, -9.2, BB[2]])
    box(cmds, "PedalR", 8.0, 7.0, 2.2, [BB[0] - 4.0, -16.2, BB[2] + 14.5])
    box(cmds, "CrankArmL", 2.8, 2.2, 16.0, [BB[0] - 1.4, 6.2, BB[2] - 16.0])
    box(cmds, "PedalL", 8.0, 7.0, 2.2, [BB[0] - 4.0, 8.4, BB[2] - 16.7])
    cmds.append({"command": "component.activate", "params": {"component": "root"}})

    ht_dx, ht_dz = HT[0] - HB[0], HT[2] - HB[2]
    ht_len = math.hypot(ht_dx, ht_dz)
    steer_axis = [round(ht_dx / ht_len, 6), 0.0, round(ht_dz / ht_len, 6)]

    cmds.append({"command": "occurrence.ground", "params": {"occurrence": "BikeFrame:1", "grounded": True}})
    cmds.append(
        {
            "command": "joint.as_built",
            "params": {
                "type": "revolute",
                "a": "BikeFrame",
                "b": "FrontFork",
                "at": {"occurrence": "BikeFrame", "point": list(HB), "z": steer_axis},
                "name": "J_Steer",
            },
        }
    )
    cmds.append({"command": "joint.limits", "params": {"joint": "J_Steer", "min": -40.0, "max": 40.0}})
    cmds.append(
        {
            "command": "joint.as_built",
            "params": {
                "type": "revolute",
                "a": "FrontFork",
                "b": "FrontWheel",
                "at": {"occurrence": "FrontFork", "point": list(F), "z": [0, 1, 0]},
                "name": "J_FrontWheel",
            },
        }
    )
    cmds.append(
        {
            "command": "joint.as_built",
            "params": {
                "type": "revolute",
                "a": "BikeFrame",
                "b": "RearWheel",
                "at": {"occurrence": "BikeFrame", "point": list(R), "z": [0, 1, 0]},
                "name": "J_RearWheel",
            },
        }
    )
    cmds.append(
        {
            "command": "joint.as_built",
            "params": {
                "type": "revolute",
                "a": "BikeFrame",
                "b": "Crankset",
                "at": {"occurrence": "BikeFrame", "point": list(BB), "z": [0, 1, 0]},
                "name": "J_Crank",
            },
        }
    )
    cmds.append({"command": "joint.motion_link", "params": {"a": "J_Crank", "b": "J_RearWheel", "ratio": 2.5}})
    cmds.append({"command": "joint.motion_link", "params": {"a": "J_Crank", "b": "J_FrontWheel", "ratio": 2.5}})
    cmds.append(
        {
            "command": "motion.study",
            "params": {
                "name": "Bike_Ride_And_Steer",
                "steps": 36,
                "keys": [
                    {"joint": "J_Crank", "points": [[0, "0 deg"], [36, "360 deg"]]},
                    {"joint": "J_Steer", "points": [[0, "0 deg"], [12, "25 deg"], [24, "-25 deg"], [36, "0 deg"]]},
                ],
            },
        }
    )

    paint(cmds, frame_tubes + ["BBShell", "ForkBladeL", "ForkBladeR", "ForkCrown"], "#2e8b57", metalness=0.55, roughness=0.3)
    paint(cmds, ["SeatPost", "Stem", "Handlebar", "FW_Rim", "RW_Rim"] + [b for b in fw_bodies + rw_bodies if "Spoke" in b or "Hub" in b], "#cfd6de", metalness=0.85, roughness=0.25)
    paint(cmds, ["FW_Tire", "RW_Tire", "Saddle", "GripL", "GripR", "PedalL", "PedalR"], "#23272e", metalness=0.1, roughness=0.8)
    paint(cmds, ["Chainring", "RearSprocket"], "#d8a648", metalness=0.8, roughness=0.3)
    paint(cmds, ["CrankArmL", "CrankArmR"], "#7d8896", metalness=0.75, roughness=0.35)
    return cmds


# ---------------------------------------------------------------------------
# 5. Bonus: 3-DOF Articulated Robotic Arm
# ---------------------------------------------------------------------------
def build_robot_arm() -> list[dict]:
    cmds: list[dict] = []

    cmds.append({"command": "component.create", "params": {"name": "RobotBase", "activate": True}})
    cyl(cmds, "BasePedestal", 76.0, 14.0, [0, 0, 0], "Z")
    for i in range(4):
        a = i * math.pi / 2.0 + math.pi / 4.0
        cyl(cmds, f"BaseBolt_{i + 1}", 7.0, 3.0, [30.0 * math.cos(a), 30.0 * math.sin(a), 14.0], "Z")
    cmds.append({"command": "component.activate", "params": {"component": "root"}})

    cmds.append({"command": "component.create", "params": {"name": "Turret", "activate": True}})
    cyl(cmds, "TurretBody", 54.0, 24.0, [0, 0, 14.0], "Z")
    box(cmds, "ClevisL", 22.0, 6.0, 22.0, [-11.0, 11.0, 36.0])
    box(cmds, "ClevisR", 22.0, 6.0, 22.0, [-11.0, -17.0, 36.0])
    cyl(cmds, "ShoulderPin", 12.0, 36.0, [0, -18.0, 48.0], "Y")
    cmds.append({"command": "component.activate", "params": {"component": "root"}})

    cmds.append({"command": "component.create", "params": {"name": "UpperArm", "activate": True}})
    box(cmds, "UpperLink", 18.0, 16.0, 86.0, [-9.0, -8.0, 47.0])
    cyl(cmds, "ElbowPin", 12.0, 26.0, [0, -13.0, 133.0], "Y")
    cmds.append({"command": "component.activate", "params": {"component": "root"}})

    cmds.append({"command": "component.create", "params": {"name": "Forearm", "activate": True}})
    box(cmds, "ForearmLink", 70.0, 14.0, 14.0, [0.0, -7.0, 126.0])
    cyl(cmds, "WristFlange", 20.0, 8.0, [70.0, 0.0, 133.0], "X")
    box(cmds, "GripperBase", 6.0, 26.0, 10.0, [78.0, -13.0, 128.0])
    box(cmds, "FingerL", 16.0, 4.0, 6.0, [84.0, 8.0, 130.0])
    box(cmds, "FingerR", 16.0, 4.0, 6.0, [84.0, -12.0, 130.0])
    cmds.append({"command": "component.activate", "params": {"component": "root"}})

    cmds.append({"command": "occurrence.ground", "params": {"occurrence": "RobotBase:1", "grounded": True}})
    cmds.append(
        {
            "command": "joint.as_built",
            "params": {
                "type": "revolute",
                "a": "RobotBase",
                "b": "Turret",
                "at": {"occurrence": "RobotBase", "point": [0, 0, 14.0], "z": [0, 0, 1]},
                "name": "J_BaseYaw",
            },
        }
    )
    cmds.append(
        {
            "command": "joint.as_built",
            "params": {
                "type": "revolute",
                "a": "Turret",
                "b": "UpperArm",
                "at": {"occurrence": "Turret", "point": [0, 0, 48.0], "z": [0, 1, 0]},
                "name": "J_Shoulder",
            },
        }
    )
    cmds.append({"command": "joint.limits", "params": {"joint": "J_Shoulder", "min": -70.0, "max": 70.0}})
    cmds.append(
        {
            "command": "joint.as_built",
            "params": {
                "type": "revolute",
                "a": "UpperArm",
                "b": "Forearm",
                "at": {"occurrence": "UpperArm", "point": [0, 0, 133.0], "z": [0, 1, 0]},
                "name": "J_Elbow",
            },
        }
    )
    cmds.append({"command": "joint.limits", "params": {"joint": "J_Elbow", "min": -90.0, "max": 90.0}})
    cmds.append(
        {
            "command": "motion.study",
            "params": {
                "name": "Robot_Pick_And_Place",
                "steps": 36,
                "keys": [
                    {"joint": "J_BaseYaw", "points": [[0, "-35 deg"], [18, "35 deg"], [36, "-35 deg"]]},
                    {"joint": "J_Shoulder", "points": [[0, "0 deg"], [18, "30 deg"], [36, "0 deg"]]},
                    {"joint": "J_Elbow", "points": [[0, "0 deg"], [18, "-35 deg"], [36, "0 deg"]]},
                ],
            },
        }
    )

    paint(cmds, ["BasePedestal", "TurretBody", "ClevisL", "ClevisR", "ForearmLink"], "#3c434d", metalness=0.55, roughness=0.4)
    paint(cmds, ["UpperLink"], "#e07a2c", metalness=0.35, roughness=0.35)
    paint(cmds, ["BaseBolt_1", "BaseBolt_2", "BaseBolt_3", "BaseBolt_4", "ShoulderPin", "ElbowPin", "WristFlange", "GripperBase", "FingerL", "FingerR"], "#cfd6de", metalness=0.85, roughness=0.25)
    return cmds


def main() -> int:
    write_script("air_duct_fan", build_air_duct_fan())
    write_script("arduino_uno", build_arduino_uno())
    write_script("tied_arch_bridge", build_tied_arch_bridge())
    write_script("bicycle", build_bicycle())
    write_script("robot_arm", build_robot_arm())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
