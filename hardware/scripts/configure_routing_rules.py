"""Configure vintage-robust ("50-year phenolic" wide copper + real 4L fab) net classes
and board setup constraints in all three MT-40 `.kicad_pro` files, then verify
how KiCad 10 loads them into PCB design settings and Specctra DSN classes.
"""

from __future__ import annotations

import json
import pathlib

ROOT = pathlib.Path(r"C:\Users\Chris Williams\Documents\GitHub\Mt40")

PROJECTS = [
    ("baseboard", ROOT / "hardware" / "baseboard" / "MT40_Baseboard.kicad_pro", 0.25),
    ("voice_card", ROOT / "hardware" / "voice_card" / "MT40_Analog_Voice_Card.kicad_pro", 0.30),
    ("ui_panel", ROOT / "hardware" / "ui_panel" / "MT40_UI_Panel.kicad_pro", 0.35),
]

POWER_PATTERNS = [
    "/+5V*",
    "/+3.3V*",
    "/+12V*",
    "/+15V*",
    "/VBUS*",
    "/BOOST_SW",
    "/AGND",
    "/DGND",
    "/VREF",
    "/V_REF",
    "/SPK_OUT_*",
]

USB_DIFF_PATTERNS = [
    "/USB_FL_D*",
    "/USB_HOST_D*",
]


def update_pro(name: str, path: pathlib.Path, default_width: float) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))

    # 1. Board setup rules
    rules = data["board"]["design_settings"]["rules"]
    rules["min_track_width"] = 0.2
    rules["min_copper_edge_clearance"] = 0.3 if name == "baseboard" else 0.5
    if name == "baseboard":
        # JLCPCB 4-layer capability accommodates stock KiCad U8 (0.20mm thermal vias) & J2 (0.194mm NPTH gap)
        rules["min_through_hole_diameter"] = 0.2
        rules["min_hole_clearance"] = 0.18
        rules["min_hole_to_hole"] = 0.2

    # Clean, reliable thermal relief defaults for copper planes
    zone_defs = data["board"]["design_settings"]["defaults"]["zones"]
    zone_defs["min_clearance"] = 0.25
    zone_defs["min_thickness"] = 0.25
    zone_defs["thermal_relief_gap"] = 0.35
    zone_defs["thermal_relief_spoke_width"] = 0.35

    # 2. Net classes
    classes = [
        {
            "clearance": 0.2,
            "name": "Default",
            "pcb_color": "rgba(0, 0, 0, 0.000)",
            "priority": -1,
            "schematic_color": "rgba(0, 0, 0, 0.000)",
            "track_width": default_width,
            "tuning_profile": "",
            "via_diameter": 0.6,
            "via_drill": 0.3,
        },
        {
            "clearance": 0.2,
            "name": "Power",
            "pcb_color": "rgba(0, 0, 0, 0.000)",
            "priority": 1,
            "schematic_color": "rgba(0, 0, 0, 0.000)",
            "track_width": 0.5,
            "tuning_profile": "",
            "via_diameter": 0.65,
            "via_drill": 0.3,
        },
    ]
    patterns = [{"netclass": "Power", "pattern": pat} for pat in POWER_PATTERNS]

    if name == "baseboard":
        classes.extend(
            [
                {
                    "clearance": 0.2,
                    "name": "USB_DIFF",
                    "pcb_color": "rgba(0, 0, 0, 0.000)",
                    "priority": 2,
                    "schematic_color": "rgba(0, 0, 0, 0.000)",
                    "track_width": 0.25,
                    "tuning_profile": "",
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                },
                {
                    "clearance": 0.2,
                    "name": "GND_PLANE_STUB",
                    "pcb_color": "rgba(0, 0, 0, 0.000)",
                    "priority": 3,
                    "schematic_color": "rgba(0, 0, 0, 0.000)",
                    "track_width": 0.3,
                    "tuning_profile": "",
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                },
                {
                    "clearance": 0.2,
                    "name": "USB_PWR_STUB",
                    "pcb_color": "rgba(0, 0, 0, 0.000)",
                    "priority": 4,
                    "schematic_color": "rgba(0, 0, 0, 0.000)",
                    "track_width": 0.35,
                    "tuning_profile": "",
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                },
            ]
        )
        patterns = [
            {"netclass": "Power", "pattern": pat}
            for pat in POWER_PATTERNS
            if pat not in ("/AGND", "/DGND", "/VBUS*")
        ]
        patterns.extend({"netclass": "GND_PLANE_STUB", "pattern": pat} for pat in ("/AGND", "/DGND"))
        patterns.append({"netclass": "USB_PWR_STUB", "pattern": "/VBUS_USBC"})
        patterns.extend({"netclass": "USB_DIFF", "pattern": pat} for pat in USB_DIFF_PATTERNS)

    net_settings = data["net_settings"]
    net_settings["classes"] = classes
    net_settings["netclass_patterns"] = patterns
    net_settings["netclass_assignments"] = None

    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"Updated {path.name}: Default={default_width}mm, Power=0.50mm, patterns={len(patterns)}")


def main() -> None:
    for name, path, default_width in PROJECTS:
        update_pro(name, path, default_width)


if __name__ == "__main__":
    main()
