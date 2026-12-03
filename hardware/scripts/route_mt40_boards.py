"""Automated Specctra DSN -> Freerouting v2.2.4 -> SES routing and native KiCad 10
ground-plane / keepout zone generation for all three MT-40 PCBs.

Must be invoked with KiCad 10 Python (`C:/Program Files/KiCad/10.0/bin/python.exe`) so
`pcbnew.ExportSpecctraDSN` and `pcbnew.ImportSpecctraSES` run natively.

Design discipline applied ("50-year phenolic" + mixed-signal MT-40 architecture):
- Uses a space-free temporary directory (`C:/mt40_route_tmp`) to avoid KiCad/Java space-in-path bugs.
- Strips any prior routed tracks/vias/zones before each run for 100% deterministic idempotency.
- Baseboard (4L): locks `In1.Cu` as a dedicated power/ground plane in DSN + adds `U8` ESP32-S3
  antenna keepout (`x=0..6.5mm, y=32..52mm`) across all 4 layers; splits `In1.Cu` into `DGND`
  (left digital/power) and `AGND` (right analog, excluding `U12` Class-D pocket) separated by a
  `1.0 mm` moat joined solely at star-ground tie `R1`.
- Voice Card (2L): solid `B.Cu` `/AGND` ground plane beneath left-to-right voice strips.
- UI Panel (2L): isolated `B.Cu` `/AGND` island (`RV1/RV2/J4`) separated by a `4.0 mm` moat
  from the `B.Cu` `/DGND` pour, respecting the `D54 mm` internal speaker cutout.
- Fills all copper pours natively via `kicad-cli.exe pcb drc --refill-zones --save-board`.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import shutil
import subprocess
import uuid
from collections import Counter

import pcbnew

ROOT = pathlib.Path(r"C:\Users\Chris Williams\Documents\GitHub\Mt40")
JAVA_EXE = pathlib.Path(r"C:\Program Files\Eclipse Adoptium\jre-25.0.3.9-hotspot\bin\java.exe")
FREEROUTING_JAR = pathlib.Path(
    r"C:\Users\Chris Williams\Documents\kicad\10.0\3rdparty\plugins\app_freerouting_kicad-plugin\jar\freerouting-2.2.4.jar"
)
KICAD_CLI = pathlib.Path(r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe")
TMP_DIR = pathlib.Path("C:/mt40_route_tmp")
DRC_DIR = pathlib.Path(
    r"C:\Users\Chris Williams\.gemini\antigravity\brain\9f8e4eca-e796-47e3-b922-69debb17be99\scratch"
)

BOARDS = {
    "ui_panel": {
        "pcb": ROOT / "hardware" / "ui_panel" / "MT40_UI_Panel.kicad_pcb",
        "max_passes": 40,
        "drc": DRC_DIR / "ui_routed_drc.json",
    },
    "voice_card": {
        "pcb": ROOT / "hardware" / "voice_card" / "MT40_Analog_Voice_Card.kicad_pcb",
        "max_passes": 60,
        "drc": DRC_DIR / "voice_routed_drc.json",
    },
    "baseboard": {
        "pcb": ROOT / "hardware" / "baseboard" / "MT40_Baseboard.kicad_pcb",
        "max_passes": 100,
        "drc": DRC_DIR / "baseboard_routed_drc.json",
    },
}


def strip_prior_routing_sexp(pcb_path: pathlib.Path) -> None:
    """Remove top-level `(segment ...)`, `(arc ...)`, `(via ...)`, and `(zone ...)` blocks."""
    text = pcb_path.read_text(encoding="utf-8")
    out: list[str] = []
    i = 0
    n = len(text)
    strip_prefixes = ("(segment", "(arc", "(via", "(zone")
    removed = 0
    while i < n:
        # Match top-level routed/zone items regardless of whether KiCad saved them at col 0 or indented
        matched = False
        if i == 0 or text[i - 1] == "\n":
            ws_end = i
            while ws_end < n and text[ws_end] in (" ", "\t"):
                ws_end += 1
            for pref in strip_prefixes:
                if text.startswith(pref, ws_end):
                    next_ch = text[ws_end + len(pref) : ws_end + len(pref) + 1]
                    if next_ch in (" ", "\t", "\r", "\n"):
                        matched = True
                        break
        if matched:
            depth = 0
            in_str = False
            esc = False
            j = text.find("(", i)
            while j < n:
                ch = text[j]
                if esc:
                    esc = False
                elif ch == "\\" and in_str:
                    esc = True
                elif ch == '"':
                    in_str = not in_str
                elif not in_str:
                    if ch == "(":
                        depth += 1
                    elif ch == ")":
                        depth -= 1
                        if depth == 0:
                            j += 1
                            if j < n and text[j] == "\r":
                                j += 1
                            if j < n and text[j] == "\n":
                                pass  # keep newline so the next block still sees text[i-1] == '\n'
                            break
                j += 1
            i = j
            removed += 1
            continue
        nl = text.find("\n", i)
        if nl == -1:
            out.append(text[i:])
            break
        out.append(text[i : nl + 1])
        i = nl + 1
    if removed:
        pcb_path.write_text("".join(out), encoding="utf-8")
        print(f"  Stripped {removed} prior routing/zone blocks from {pcb_path.name}")


def patch_dsn(dsn_raw: pathlib.Path, dsn_clean: pathlib.Path, board_key: str) -> None:
    """Sanitize KiCad DSN and inject layer/keepout rules for Freerouting."""
    lines = dsn_raw.read_text(encoding="utf-8").splitlines(keepends=True)
    out: list[str] = []
    in_in1_layer = False
    injected_keepout = False

    for idx, line in enumerate(lines):
        if idx == 0:
            out.append(f"(pcb {dsn_clean.name}\n")
            continue

        clean = re.sub(r"[ΩµΦ]", "", line)

        if "(clearance 200)" in clean:
            clean = clean.replace("(clearance 200)", "(clearance 205)" if board_key == "baseboard" else "(clearance 220)")
        if "(type smd_smd)" in clean:
            clean = clean.replace("(clearance 50 ", "(clearance 120 " if board_key == "baseboard" else "(clearance 100 ")

        if board_key == "baseboard":
            if "(layer In1.Cu" in clean:
                in_in1_layer = True
            elif in_in1_layer and "(type signal)" in clean:
                # Lock In1.Cu as ground plane layer so signal routes never slot it
                clean = clean.replace("(type signal)", "(type power)")
                in_in1_layer = False

            # Inject U8 ESP32-S3 antenna keepout polygon (0..6.5 mm, y=32..52 mm -> Specctra Y-up y=-52000..-32000)
            if not injected_keepout and clean.lstrip().startswith("(via "):
                out.append(
                    '    (keepout "" (polygon signal 0  0 -52000  6500 -52000  6500 -32000  0 -32000  0 -52000))\n'
                )
                injected_keepout = True

        out.append(clean)

    dsn_clean.write_text("".join(out), encoding="utf-8")


def copper_zone_sexp(
    net_code: int,
    net_name: str,
    layer: str,
    pts: list[tuple[float, float]],
    *,
    clearance: float = 0.25,
    min_thickness: float = 0.25,
    thermal_gap: float = 0.35,
    thermal_bridge: float = 0.35,
    priority: int = 0,
) -> str:
    pts_str = " ".join(f"(xy {x:.3f} {y:.3f})" for x, y in pts)
    prio_line = f"\n\t\t(priority {priority})" if priority else ""
    return (
        f"\t(zone\n"
        f"\t\t(net {net_code})\n"
        f'\t\t(net_name "{net_name}")\n'
        f'\t\t(layer "{layer}")\n'
        f'\t\t(uuid "{uuid.uuid4()}"){prio_line}\n'
        f"\t\t(hatch edge 0.5)\n"
        f"\t\t(connect_pads\n"
        f"\t\t\t(clearance {clearance})\n"
        f"\t\t)\n"
        f"\t\t(min_thickness {min_thickness})\n"
        f"\t\t(filled_areas_thickness no)\n"
        f"\t\t(fill\n"
        f"\t\t\t(thermal_gap {thermal_gap})\n"
        f"\t\t\t(thermal_bridge_width {thermal_bridge})\n"
        f"\t\t\t(island_removal_mode 0)\n"
        f"\t\t)\n"
        f"\t\t(polygon\n"
        f"\t\t\t(pts\n"
        f"\t\t\t\t{pts_str}\n"
        f"\t\t\t)\n"
        f"\t\t)\n"
        f"\t)\n"
    )


def keepout_zone_sexp(layers: list[str], pts: list[tuple[float, float]]) -> str:
    layers_str = " ".join(f'"{ly}"' for ly in layers)
    pts_str = " ".join(f"(xy {x:.3f} {y:.3f})" for x, y in pts)
    return (
        f"\t(zone\n"
        f"\t\t(net 0)\n"
        f'\t\t(net_name "")\n'
        f"\t\t(layers {layers_str})\n"
        f'\t\t(uuid "{uuid.uuid4()}")\n'
        f"\t\t(hatch edge 0.5)\n"
        f"\t\t(connect_pads\n"
        f"\t\t\t(clearance 0)\n"
        f"\t\t)\n"
        f"\t\t(min_thickness 0.25)\n"
        f"\t\t(keepout\n"
        f"\t\t\t(tracks not_allowed)\n"
        f"\t\t\t(vias not_allowed)\n"
        f"\t\t\t(pads allowed)\n"
        f"\t\t\t(copperpour not_allowed)\n"
        f"\t\t\t(footprints allowed)\n"
        f"\t\t)\n"
        f"\t\t(fill\n"
        f"\t\t\t(thermal_gap 0.5)\n"
        f"\t\t\t(thermal_bridge_width 0.5)\n"
        f"\t\t\t(island_removal_mode 0)\n"
        f"\t\t)\n"
        f"\t\t(polygon\n"
        f"\t\t\t(pts\n"
        f"\t\t\t\t{pts_str}\n"
        f"\t\t\t)\n"
        f"\t\t)\n"
        f"\t)\n"
    )


def build_zones_for_board(board: pcbnew.BOARD, board_key: str) -> list[str]:
    def net_code(name: str) -> int:
        ni = board.FindNet(name)
        if ni is None:
            raise KeyError(f"Net '{name}' not found on {board_key}")
        return ni.GetNetCode()

    blocks: list[str] = []
    if board_key == "voice_card":
        blocks.append(
            copper_zone_sexp(
                net_code("/AGND"),
                "/AGND",
                "B.Cu",
                [(0.8, 0.8), (99.2, 0.8), (99.2, 54.2), (0.8, 54.2)],
                clearance=0.25,
                min_thickness=0.25,
                thermal_gap=0.35,
                thermal_bridge=0.35,
            )
        )
    elif board_key == "ui_panel":
        # Isolated right-side AGND island beneath RV1, RV2, J4
        blocks.append(
            copper_zone_sexp(
                net_code("/AGND"),
                "/AGND",
                "B.Cu",
                [(166.0, 20.0), (221.0, 20.0), (221.0, 63.0), (166.0, 63.0)],
                clearance=0.30,
                min_thickness=0.25,
                thermal_gap=0.35,
                thermal_bridge=0.35,
                priority=1,
            )
        )
        # Main DGND pour separated from AGND island by a >=4 mm moat, avoiding D54 mm speaker cutout cleanly
        blocks.append(
            copper_zone_sexp(
                net_code("/DGND"),
                "/DGND",
                "B.Cu",
                [
                    (2.5, 2.5),
                    (162.0, 2.5),
                    (162.0, 67.0),
                    (221.5, 67.0),
                    (221.5, 133.5),
                    (2.5, 133.5),
                ],
                clearance=0.30,
                min_thickness=0.25,
                thermal_gap=0.35,
                thermal_bridge=0.35,
                priority=0,
            )
        )
    elif board_key == "baseboard":
        # 1. All-layer copper/track/via keepout beneath ESP32-S3-WROOM-1 PCB antenna (clears U8 pads 1/40 at x>=7.09)
        blocks.append(
            keepout_zone_sexp(
                ["F.Cu", "In1.Cu", "In2.Cu", "B.Cu"],
                [(0.0, 32.0), (6.5, 32.0), (6.5, 52.0), (0.0, 52.0)],
            )
        )
        # 2. In1.Cu DGND plane (left half + J10 HP-detect pocket + bottom-right U12 Class-D bay via 1.3mm south trunk)
        blocks.append(
            copper_zone_sexp(
                net_code("/DGND"),
                "/DGND",
                "In1.Cu",
                [
                    (0.5, 0.5),
                    (57.5, 0.5),
                    (57.5, 11.8),
                    (71.0, 11.8),
                    (71.0, 16.5),
                    (57.5, 16.5),
                    (57.5, 68.2),
                    (88.8, 68.2),
                    (88.8, 54.0),
                    (99.5, 54.0),
                    (99.5, 69.5),
                    (0.5, 69.5),
                    (0.5, 52.3),
                    (6.7, 52.3),
                    (6.7, 31.7),
                    (0.5, 31.7),
                ],
                clearance=0.25,
                min_thickness=0.25,
                thermal_gap=0.25,
                thermal_bridge=0.25,
                priority=1,
            )
        )
        # 3. In1.Cu AGND plane (right analog half: L78M12, TL072, NJM4556AD, Line/HP audio; continuous 1.0mm moat)
        blocks.append(
            copper_zone_sexp(
                net_code("/AGND"),
                "/AGND",
                "In1.Cu",
                [
                    (58.5, 0.5),
                    (99.5, 0.5),
                    (99.5, 53.0),
                    (87.8, 53.0),
                    (87.8, 67.2),
                    (58.5, 67.2),
                    (58.5, 17.5),
                    (72.0, 17.5),
                    (72.0, 10.8),
                    (58.5, 10.8),
                ],
                clearance=0.25,
                min_thickness=0.25,
                thermal_gap=0.25,
                thermal_bridge=0.25,
                priority=1,
            )
        )
    return blocks


def inject_zones_into_pcb(pcb_path: pathlib.Path, zone_blocks: list[str]) -> None:
    text = pcb_path.read_text(encoding="utf-8")
    matches = list(re.finditer(r"^\t\(embedded_fonts\b", text, re.MULTILINE))
    idx = matches[-1].start() if matches else text.rfind("\n)")
    if idx == -1:
        raise RuntimeError(f"Could not locate end anchor in {pcb_path}")
    new_text = text[:idx] + "".join(zone_blocks) + text[idx:]
    pcb_path.write_text(new_text, encoding="utf-8")


def verify_board_zones(board_key: str, pcb_path: pathlib.Path) -> None:
    expected = {"ui_panel": 2, "voice_card": 1, "baseboard": 3}[board_key]
    board = pcbnew.LoadBoard(str(pcb_path))
    zs = list(board.Zones())
    assert len(zs) == expected, f"{board_key}: expected {expected} board zones, found {len(zs)}"
    for z in zs:
        layers = [board.GetLayerName(l) for l in z.GetLayerSet().CuStack()]
        if z.GetIsRuleArea():
            print(f"  Zone verified: KEEPOUT layers={layers}")
        else:
            cu_layers = list(z.GetLayerSet().CuStack())
            assert len(cu_layers) > 0, f"{board_key}: zone '{z.GetNetname()}' has no copper layers"
            poly_cnt = sum(z.GetFilledPolysList(l).OutlineCount() for l in cu_layers)
            assert poly_cnt > 0, f"{board_key}: zone '{z.GetNetname()}' on {layers} has 0 filled polys!"
            print(f"  Zone verified: net={z.GetNetname()} layers={layers} filled_polys={poly_cnt}")


def run_drc_refill(pcb_path: pathlib.Path, drc_json: pathlib.Path) -> tuple[int, int, Counter]:
    cmd = [
        str(KICAD_CLI),
        "pcb",
        "drc",
        "--refill-zones",
        "--save-board",
        "--format",
        "json",
        "--output",
        str(drc_json),
        str(pcb_path),
    ]
    res = subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace", check=True)
    data = json.loads(drc_json.read_text(encoding="utf-8"))
    errors = [v for v in data.get("violations", []) if v.get("severity") == "error"]
    unconn = len(data.get("unconnected_items", []))
    by_type = Counter(v.get("type") for v in data.get("violations", []))
    print(f"  DRC {pcb_path.name}: errors={len(errors)}, unconnected={unconn}, all_violations={dict(by_type)}")
    for v in errors[:10]:
        items = [it.get("description", "") for it in v.get("items", [])]
        print(f"    [error] {v.get('type')}: {v.get('description')} -> {items}")
    return len(errors), unconn, by_type


def route_one(board_key: str) -> tuple[int, int]:
    cfg = BOARDS[board_key]
    pcb_path: pathlib.Path = cfg["pcb"]
    drc_json: pathlib.Path = cfg["drc"]
    print(f"\n=== Routing {board_key} ({pcb_path.name}) ===")

    # 1. Clean prior tracks/vias/zones so each run is deterministic
    strip_prior_routing_sexp(pcb_path)

    # 2. Export Specctra DSN into space-free directory
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    dsn_raw = TMP_DIR / f"{board_key}_raw.dsn"
    dsn_clean = TMP_DIR / f"{board_key}.dsn"
    ses_path = TMP_DIR / f"{board_key}.ses"
    for p in (dsn_raw, dsn_clean, ses_path):
        p.unlink(missing_ok=True)

    board = pcbnew.LoadBoard(str(pcb_path))
    if not pcbnew.ExportSpecctraDSN(board, str(dsn_raw)):
        raise RuntimeError(f"ExportSpecctraDSN failed for {pcb_path}")
    patch_dsn(dsn_raw, dsn_clean, board_key)

    # 3. Execute Freerouting v2.2.4 headlessly
    cmd = [
        str(JAVA_EXE),
        "-jar",
        str(FREEROUTING_JAR),
        "-de",
        str(dsn_clean),
        "-do",
        str(ses_path),
        "-mp",
        str(cfg["max_passes"]),
        "--gui.enabled=false",
    ]
    print(f"  Running Freerouting ({cfg['max_passes']} max passes)...")
    res = subprocess.run(
        cmd,
        cwd=str(TMP_DIR),
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=600,
    )
    if res.returncode != 0 or not ses_path.is_file():
        print(res.stdout[-2000:])
        print(res.stderr[-2000:])
        raise RuntimeError(f"Freerouting failed for {board_key} (exit={res.returncode})")
    for line in res.stdout.splitlines():
        if "Auto-router session completed" in line:
            print("  " + line.strip())

    # 4. Import SES into fresh board and save
    board = pcbnew.LoadBoard(str(pcb_path))
    if not pcbnew.ImportSpecctraSES(board, str(ses_path)):
        raise RuntimeError(f"ImportSpecctraSES failed for {board_key}")
    zone_blocks = build_zones_for_board(board, board_key)
    board.Save(str(pcb_path))

    # 5. Inject copper zones & antenna keepout, then fill natively via kicad-cli
    inject_zones_into_pcb(pcb_path, zone_blocks)
    errs, unconn, _ = run_drc_refill(pcb_path, drc_json)
    verify_board_zones(board_key, pcb_path)
    return errs, unconn


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--boards",
        nargs="+",
        choices=list(BOARDS.keys()),
        default=list(BOARDS.keys()),
    )
    parser.add_argument("--keep-tmp", action="store_true")
    args = parser.parse_args()

    summary: dict[str, tuple[int, int]] = {}
    for key in args.boards:
        summary[key] = route_one(key)

    if not args.keep_tmp and TMP_DIR.exists():
        shutil.rmtree(TMP_DIR, ignore_errors=True)

    print("\n=== SUMMARY ===")
    for k, (e, u) in summary.items():
        print(f"  {k}: errors={e}, unconnected={u}")


if __name__ == "__main__":
    main()
