# Step-by-Step Model Tutorials

Each example below is an interactive multi-component assembly built purely from
SolidCraft commands. You can follow the steps interactively in the desktop app,
press **S** to search any command by name, or replay the matching JSON recipe
under `examples/` with `solidcraft-cli`.

> Tip: When creating assemblies, always keep **Ground** on the stationary frame
> component (`Housing:1`, `DuctShroud:1`, `UnoBoard:1`, `BridgeStructure:1`,
> `BikeFrame:1`, `RobotBase:1`) before adding joints so moving parts stay
> anchored to the frame.

---

## 1. 8:1 Ratio 6-Gear Gearbox (Thin Rectangular Box)

**Recipe:** `examples/gearbox_8to1.json` · **Generator:** `examples/demo/generate_gearbox_8to1.py`

A 3-stage compound spur gearbox (`12T→24T` × 3 = `2 × 2 × 2 = 8:1`) inside a
`164 × 64 × 20 mm` housing with a translucent removable cover.

1. **Housing (`Housing` component)**
   - **SOLID › ASSEMBLE › New Component** → name `Housing`.
   - **SOLID › CREATE › Box** → `164 × 64 × 18 mm` at corner `[0, 0, 0]`.
   - **SOLID › MODIFY › Fillet (F)** → select the 4 vertical outer corners, radius `3 mm`.
   - **SOLID › CREATE › Sketch** on top face (`XY`, offset `18 mm`), draw a **2-Point Rectangle (R)** from `[2.5, 2.5]` to `[161.5, 61.5]`.
   - **SOLID › CREATE › Extrude (E)** → `16 mm` downward (`Cut`) to leave a `2 mm` floor and `2.5 mm` walls.
2. **Translucent lid (`TopLid` component)**
   - Activate root, create **New Component** `TopLid`.
   - Create a **Box** `164 × 64 × 2 mm` at `[0, 0, 18]`, fillet outer vertical corners `3 mm`.
   - Sketch two `Ø8 mm` circles at `[22, 32]` and `[130, 32]` on the lid top, **Extrude** `Cut` through.
   - **SOLID › MODIFY › Appearance (A)** → light blue (`#b8dcff`), opacity `0.25`.
3. **Three stacked gear stages (`m = 2.0 mm`, face width `4.0 mm`)**
   - Center distance between every adjacent shaft is `C = (12 + 24) / 2 × 2 = 36 mm` along `y = 32`:
     `x = 22, 58, 94, 130 mm`.
   - **Shaft1_Input** at `x = 22`: `Gear1_12T` (`z = 3..7 mm`, phase `0°`), `Ø6 mm` shaft (`z = 2.3..25 mm`), red pointer bar.
   - **Shaft2_Compound** at `x = 58`: `Gear2_24T` (`z = 3..7 mm`, phase `7.5°`), `Gear3_12T` (`z = 8..12 mm`, phase `0°`), internal `Ø6 mm` shaft (`z = 2.3..17.7 mm`).
   - **Shaft3_Compound** at `x = 94`: `Gear4_24T` (`z = 8..12 mm`, phase `7.5°`), `Gear5_12T` (`z = 13..17 mm`, phase `0°`), internal `Ø6 mm` shaft (`z = 2.3..17.7 mm`).
   - **Shaft4_Output** at `x = 130`: `Gear6_24T` (`z = 13..17 mm`, phase `7.5°`), `Ø6 mm` shaft (`z = 2.3..25 mm`), green pointer bar.
   - Color each stage separately (`Appearance`) so meshing pairs are easy to follow.
4. **Joints & 8:1 motion links**
   - Right-click `Housing:1` and `TopLid:1` → **Ground**.
   - **SOLID › ASSEMBLE › As-Built Joint** (`Revolute`, Z axis) between `Housing` and each of the 4 shaft components.
   - **SOLID › ASSEMBLE › Motion Link**: link `J1_Input → J2_Compound1` (`ratio = -0.5`), `J2_Compound1 → J3_Compound2` (`ratio = -0.5`), and `J3_Compound2 → J4_Output` (`ratio = -0.5`).
   - **SOLID › ASSEMBLE › Motion Study**: key `J1_Input` from `0 deg` to `360 deg`. Driving `J1_Input` to `360°` turns the output pointer `-45°` with zero interference.

---

## 2. Flanged Air Duct Axial Fan

**Recipe:** `examples/air_duct_fan.json` · **Generator:** `examples/demo/generate_showcase_models.py`

A `120 × 120 × 38 mm` ducted fan housing with a 7-blade pitched rotor and central nose cone.

1. **Duct housing (`DuctShroud`)**
   - Create component `DuctShroud` and draw a **Box** `120 × 120 × 38 mm` centered on XY (`corner = [-60, -60, 0]`).
   - **Fillet (F)** the 4 vertical outer corners at `10 mm`.
   - Sketch a `Ø108 mm` circle at `[0, 0]` on top (`z = 38`), **Extrude** `Cut` all the way through.
   - Sketch 4 `Ø5.5 mm` mounting holes at `(±50, ±50)`, **Extrude** `Cut` through.
   - Add the rear stator: `Ø30 × 4 mm` central cylinder at `z = 2..6 mm` plus two crossed `110 × 4.5 × 4 mm` bars spanning across the bore.
2. **Spinning 7-blade impeller (`FanRotor`)**
   - Create component `FanRotor`, add a `Ø34 × 21 mm` hub cylinder (`z = 9..30 mm`), a `r = 17 mm` **Sphere** nose cone centered at `[0, 0, 29]`, and a small red stripe bar on top so rotation is unmistakable.
   - Create 7 angled custom planes pitched `32°` around the radial axis at `θ = k · 360°/7` (`origin = [0, 0, 20]`).
   - On each plane, sketch a tapered trapezoid (`r = 14..50.5 mm`, chord `11 → 21 mm`) and **Extrude** `Symmetric` by `2.2 mm`. Tip clearance inside the `Ø108 mm` bore is `> 2 mm`.
3. **Interaction**
   - **Ground** `DuctShroud:1`.
   - Add **As-Built Joint** `J_FanSpin` (`Revolute`, Z axis at `[0, 0, 20]`).
   - **Motion Study** `Fan_Spin`: key `J_FanSpin` from `0°` to `360°` over 36 steps.

---

## 3. Arduino UNO Board with Reset Button & Dockable Shield

**Recipe:** `examples/arduino_uno.json` · **Generator:** `examples/demo/generate_showcase_models.py`

A detailed `68.6 × 53.3 mm` microcontroller board with an interactive tactile reset plunger and translucent expansion shield that slides onto the headers.

1. **Main PCB (`UnoBoard`)**
   - Create component `UnoBoard`, add a `68.6 × 53.3 × 1.6 mm` **Box**, and assign teal appearance (`#007b80`).
   - Sketch and **Extrude Cut** 4 `Ø3.2 mm` mounting holes at `(14.0, 2.5)`, `(15.3, 50.8)`, `(66.1, 7.6)`, and `(66.1, 35.6)`.
   - Place board components as stacked boxes/cylinders starting at `z = 1.6 mm`:
     - Silver **USB-B port** (`16 × 12 × 10.8 mm`) and black **DC barrel jack** (`14.4 × 9 × 10.8 mm`)
     - **ATmega328P** DIP IC & socket, 16 MHz crystal, electrolytic capacitors, voltage regulator
     - Black female headers along top (`D8–AREF`, `D0–D7`), bottom (`POWER`, `A0–A5`), and right (`ICSP`)
     - Reset switch base at `(5.5, 45.5, 1.6)` plus green `ON` and amber `L/TX/RX` LEDs.
2. **Interactive plunger (`ResetButton`)**
   - Create component `ResetButton` with a red `Ø3.4 × 2.8 mm` cylinder at `[5.5, 45.5, 4.6]`.
   - Add **As-Built Joint** `J_ResetPress` (`Slider`, Z axis) with **Joint Limits** `[-1.2, 0] mm`.
3. **Dockable shield (`ProtoShield`)**
   - Create component `ProtoShield`: `52 × 53.3 × 1.6 mm` translucent amber PCB (`opacity = 0.45`) at `z = 16 mm`, 4 male header pin strips extending downward (`z = 10.2..16 mm`), and a white mini-breadboard block on top.
   - **Ground** `UnoBoard:1`, add **As-Built Joint** `J_ShieldDock` (`Slider`, Z axis) with limits `[-2, 20] mm`.
   - **Motion Study** `Shield_Dock_And_Reset`: lower the shield from `+14 mm` down to `0 mm`, press reset `-1.2 mm`, then lift back up.

---

## 4. Tied Arch (Bowstring) Bridge with Moving Test Vehicle

**Recipe:** `examples/tied_arch_bridge.json` · **Generator:** `examples/demo/generate_showcase_models.py`

A `240 mm` span twin-arch steel bridge with vertical hangers, overhead bracing, and a scale test tram that drives across the deck.

1. **Substructure & roadway (`BridgeStructure`)**
   - Create component `BridgeStructure`. Add two concrete end piers (`16 × 48 × 14 mm`) below `z = 0`.
   - Add the `240 × 44 × 6 mm` deck slab (`z = 0..6`), twin side curbs (`z = 6..8.5`), dark asphalt layer (`z = 6..6.4`), and dashed yellow centerline stripes.
2. **Twin parabolic arches, hangers & bracing**
   - On custom XZ planes at `y = 2` and `y = 42`, sketch a closed 24-segment parabolic arch rib from `x = 12` to `x = 228` rising `53 mm` above the deck (`rib depth = 4.2 mm`). **Extrude** `Symmetric` by `2.8 mm` and paint steel red (`#c84638`).
   - Add 9 pairs of `Ø1.5 mm` vertical steel hanger cylinders connecting the deck tie girders up to the arch centerline.
   - Add 7 overhead lateral wind-bracing bars between `y = 2` and `y = 42`.
3. **Moving test vehicle (`BridgeVehicle`)**
   - Create component `BridgeVehicle` resting on the asphalt (`z = 6.5 mm`): red chassis, white cabin, translucent blue windshield, and 4 dark wheels.
   - **Ground** `BridgeStructure:1`, add **As-Built Joint** `J_VehicleDrive` (`Slider`, X axis) with limits `[0, 155] mm`.
   - **Motion Study** `Bridge_Load_Crossing`: drive `J_VehicleDrive` from `0` to `155 mm` across the span.

---

## 5. Diamond-Frame Bicycle (Steerable Fork + 2.5:1 Drivetrain)

**Recipe:** `examples/bicycle.json` · **Generator:** `examples/demo/generate_showcase_models.py`

A ~1:10 scale diamond-frame bicycle with a steering front fork and crankset linked to both wheels at a `2.5:1` ratio.

1. **Diamond frame (`BikeFrame`)**
   - Create component `BikeFrame`. Place exact tubes (`solid.cylinder` aligned along vertex vectors) connecting:
     - Rear axle `R = (35, 0, 32)`, Bottom bracket `BB = (78, 0, 29)`, Seat cluster `SC = (63, 0, 74)`
     - Head tube top `HT = (122, 0, 77)` and bottom `HB = (128, 0, 61)`
   - Add twin chainstays/seatstays branching to `y = ±5.5 mm` at `R`, bottom-bracket shell, seatpost, and dark saddle.
2. **Steerable fork (`FrontFork`)**
   - Create component `FrontFork`: fork crown at `HB`, twin angled blades down to `F = (142, 0, 32)` (`y = ±5.5`), stem up to `(130, 0, 88)`, horizontal handlebar, and rubber grips.
   - Add **As-Built Joint** `J_Steer` (`Revolute`) along the head-tube axis (`HT − HB`) with limits `[-40°, 40°]`.
3. **Wheels & crankset (`FrontWheel`, `RearWheel`, `Crankset`)**
   - On custom XZ planes at `F` and `R`, sketch concentric circles and **Extrude** `Symmetric` for the rubber tire (`r = 28..32 mm`) and silver rim (`r = 25.5..28 mm`), then add hub cylinder and 8 radial spokes.
   - Mount `FrontWheel` to **`FrontFork`** (`J_FrontWheel`, Y axis) so it steers with the fork!
   - Mount `RearWheel` (plus rear sprocket) and `Crankset` (chainring + 180° opposed arms + pedals) to **`BikeFrame`** (`J_RearWheel`, `J_Crank`, Y axis).
4. **Coupled motion**
   - **Ground** `BikeFrame:1`.
   - Add two **Motion Links**: `J_Crank → J_RearWheel` (`ratio = 2.5`) and `J_Crank → J_FrontWheel` (`ratio = 2.5`).
   - **Motion Study** `Bike_Ride_And_Steer`: pedal `J_Crank` `0° → 360°` while steering `J_Steer` `0° → 25° → -25° → 0°`.

---

## 6. 3-DOF Articulated Robot Arm

**Recipe:** `examples/robot_arm.json` · **Generator:** `examples/demo/generate_showcase_models.py`

A tabletop robotic arm chaining three revolute joints (`Base Yaw → Shoulder → Elbow`).

1. **Base (`RobotBase`)**: `Ø76 × 14 mm` pedestal cylinder with 4 corner mounting bolt bosses.
2. **Turret (`Turret`)**: `Ø54 × 24 mm` rotating housing (`z = 14..38 mm`), twin clevis ears, and shoulder pivot pin at `z = 48 mm`.
3. **Upper arm (`UpperArm`)**: orange `18 × 16 × 86 mm` link rising from `z = 47` to `z = 133 mm` with elbow pivot pin.
4. **Forearm & gripper (`Forearm`)**: dark-silver `70 × 14 × 14 mm` link extending along `+X`, wrist flange, gripper base, and 2 parallel fingers.
5. **Chained joints & study**
   - **Ground** `RobotBase:1`.
   - Add **As-Built Joints**: `J_BaseYaw` (`RobotBase ↔ Turret`, Z axis), `J_Shoulder` (`Turret ↔ UpperArm`, Y axis, `[-70°, 70°]`), and `J_Elbow` (`UpperArm ↔ Forearm`, Y axis, `[-90°, 90°]`).
   - **Motion Study** `Robot_Pick_And_Place`: sweep yaw `-35° → +35°`, shoulder `0° → 30°`, and elbow `0° → -35°`.
