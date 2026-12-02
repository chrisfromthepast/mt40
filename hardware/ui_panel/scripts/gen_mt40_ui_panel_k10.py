"""Generate native KiCad 10 Rev 1 MT40_UI_Panel.kicad_sch from vetted symbols.

Scope (Phase 4 — Co-Planar Top-Panel UI PCB):
  - Interconnect Headers (1:1 parity with Baseboard J6, J7, J8, J12):
      * J1 (1x4): +3.3V_DIG, ADC_TEMPO, BEAT_LED_CONN, DGND
      * J2 (1x4): +3.3V_DIG, ADC_RHYTHM, DGND, MAT_C4
      * J3 (1x8): MAT_R0..3, MAT_C0..3
      * J4 (1x6): BASS_OUT, BLEND_WIPER, DRUM_OUT, AGND, MVOL_TOP, V_SUM (strictly isolated AGND)
  - Rhythm Pattern Selector (D6):
      * SW1 = Knitter-Switch MFP 1620 (MT40:SW_Slide_Knitter_MFP1620, verified 1:1 from PDF)
      * Even/Odd MBB ADC ladder (33k pull-up + 6.8k/10k/22k/47k/120k -> 0.00..2.76 V)
  - Tempo, Blend & Output Controls (Co-Planar for Uniform Z-Height):
      * RV1 (50kB Bass<->Drums Blend), RV2 (10kA Output), RV3 (10kB Tempo), D18 (3mm Red Beat LED)
  - 17-Key 5x4 Diode Matrix (SW2..SW18 + D1..D17 1N4148W):
      * 15 Uniform FOURTY Bass Keys + START/STOP + SYNCHRO/FILL-IN
  - Mechanical: H1..H4 M3 Mounting Holes
"""

from __future__ import annotations

import json
import math
import pathlib
import re
import uuid

KICAD_SYM_DIR = pathlib.Path(r"C:\Program Files\KiCad\10.0\share\kicad\symbols")
OUT_DIR = pathlib.Path(__file__).resolve().parent.parent
LOCAL_SYM_LIB = OUT_DIR / "MT40_UI_Local.kicad_sym"
OUT_SCH = OUT_DIR / "MT40_UI_Panel.kicad_sch"
OUT_REFMAP = OUT_DIR / "REFDES_MAP.md"
UUID_LOCK_PATH = pathlib.Path(__file__).resolve().parent / "symbol_uuids.json"
UUID_LOCK = json.loads(UUID_LOCK_PATH.read_text(encoding="utf-8"))

ROOT_UUID = UUID_LOCK["root_uuid"]


def sym_uid(ref: str, unit: int) -> str:
    return UUID_LOCK["symbols"].get(f"{ref}:{unit}") or str(
        uuid.uuid5(uuid.NAMESPACE_DNS, f"mt40.ui_panel.{ref}.{unit}")
    )


def uid() -> str:
    return str(uuid.uuid4())


def _extract_raw_symbol(lib_file: pathlib.Path, sym_name: str) -> str:
    txt = lib_file.read_text(encoding="utf-8")
    marker = f'\t(symbol "{sym_name}"'
    idx = txt.find(marker)
    if idx < 0:
        raise KeyError(f'Symbol "{sym_name}" not found in {lib_file}')
    depth = 0
    i = idx + 1
    while i < len(txt):
        ch = txt[i]
        if ch == '"':
            i += 1
            while i < len(txt) and txt[i] != '"':
                if txt[i] == "\\":
                    i += 1
                i += 1
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return txt[idx + 1 : i + 1]
        i += 1
    raise ValueError(f"Unclosed S-expression for {sym_name}")


def _split_top_children(sexp: str) -> list[str]:
    children: list[str] = []
    i = sexp.find("(") + 1
    while i < len(sexp):
        ch = sexp[i]
        if ch in " \t\r\n":
            i += 1
            continue
        if ch == ")":
            break
        if ch == '"':
            i += 1
            while i < len(sexp) and sexp[i] != '"':
                if sexp[i] == "\\":
                    i += 1
                i += 1
            i += 1
            continue
        if ch == "(":
            start = i
            depth = 0
            while i < len(sexp):
                c2 = sexp[i]
                if c2 == '"':
                    i += 1
                    while i < len(sexp) and sexp[i] != '"':
                        if sexp[i] == "\\":
                            i += 1
                        i += 1
                elif c2 == "(":
                    depth += 1
                elif c2 == ")":
                    depth -= 1
                    if depth == 0:
                        children.append(sexp[start : i + 1])
                        i += 1
                        break
                i += 1
            continue
        i += 1
    return children


def _parse_pins(sexp: str) -> dict[int, dict[str, tuple[float, float]]]:
    pin_coords: dict[int, dict[str, tuple[float, float]]] = {}
    for ch in _split_top_children(sexp):
        um = re.match(r'\(symbol\s+"[^"]+_(\d+)_\d+"', ch)
        if not um:
            continue
        unit_num = int(um.group(1))
        for pm in re.finditer(
            r'\(pin\s+\S+\s+\S+\s+\(at\s+([-+]?\d+(?:\.\d+)?)\s+([-+]?\d+(?:\.\d+)?)\s+[-+]?\d+(?:\.\d+)?\).*?\(number\s+"([^"]+)"',
            ch,
            re.DOTALL,
        ):
            pin_coords.setdefault(unit_num, {})[pm.group(3)] = (float(pm.group(1)), float(pm.group(2)))
    return pin_coords


def _flatten_extends(lib_file: pathlib.Path, sym_name: str, seen: set[str] | None = None) -> str:
    seen = seen or set()
    if sym_name in seen:
        raise ValueError(f"Cycle in extends for {sym_name}")
    seen.add(sym_name)
    raw = _extract_raw_symbol(lib_file, sym_name)
    m_ext = re.search(r'\(extends\s+"([^"]+)"\)', raw)
    if not m_ext:
        return raw
    parent_name = m_ext.group(1)
    parent_raw = _flatten_extends(lib_file, parent_name, seen)
    p_children = _split_top_children(parent_raw)
    c_children = _split_top_children(raw)
    c_props: dict[str, str] = {}
    for ch in c_children:
        pm = re.match(r'\(property\s+"([^"]+)"', ch)
        if pm:
            c_props[pm.group(1)] = ch
    merged: list[str] = []
    for ch in p_children:
        pm = re.match(r'\(property\s+"([^"]+)"', ch)
        if pm and pm.group(1) in c_props:
            merged.append(c_props[pm.group(1)])
            continue
        if re.match(r'\(symbol\s+"', ch):
            ch = ch.replace(f'"{parent_name}_', f'"{sym_name}_')
        merged.append(ch)
    for k, v in c_props.items():
        if not any(re.match(rf'\(property\s+"{re.escape(k)}"', x) for x in p_children):
            merged.append(v)
    return f'(symbol "{sym_name}"\n\t\t' + "\n\t\t".join(merged) + "\n\t)"


def load_vetted_symbol(lib_name: str, sym_name: str, lib_path: pathlib.Path | None = None) -> tuple[str, dict[int, dict[str, tuple[float, float]]]]:
    lib_file = lib_path or (KICAD_SYM_DIR / f"{lib_name}.kicad_sym")
    sexp = _flatten_extends(lib_file, sym_name)
    sexp = re.sub(
        rf'^\(symbol\s+"{re.escape(sym_name)}"',
        f'(symbol "{lib_name}:{sym_name}"',
        sexp,
        count=1,
    )
    return sexp, _parse_pins(sexp)


VETTED_SPECS = [
    ("Device", "R"),
    ("Device", "R_Potentiometer"),
    ("Device", "D"),
    ("Device", "LED"),
    ("Switch", "SW_Push"),
    ("Mechanical", "MountingHole"),
    ("Connector_Generic", "Conn_01x04"),
    ("Connector_Generic", "Conn_01x06"),
    ("Connector_Generic", "Conn_01x08"),
    ("power", "PWR_FLAG"),
]

LIB_DATA: dict[str, tuple[str, dict[int, dict[str, tuple[float, float]]]]] = {}
for _lib, _sym in VETTED_SPECS:
    LIB_DATA[f"{_lib}:{_sym}"] = load_vetted_symbol(_lib, _sym)
LIB_DATA["MT40_UI_Local:Knitter_MFP1620"] = load_vetted_symbol("MT40_UI_Local", "Knitter_MFP1620", LOCAL_SYM_LIB)

LIB_SYMBOLS_BLOCK = (
    "\t(lib_symbols\n\t\t"
    + "\n\t\t".join([LIB_DATA[f"{l}:{s}"][0] for l, s in VETTED_SPECS] + [LIB_DATA["MT40_UI_Local:Knitter_MFP1620"][0]])
    + "\n\t)"
)


elements: list[str] = []
ref_counters: dict[str, int] = {}
bom_records: list[tuple[str, str, str, str, str]] = []


def next_ref(prefix: str) -> str:
    ref_counters[prefix] = ref_counters.get(prefix, 0) + 1
    return f"{prefix}{ref_counters[prefix]}"


def snap(v: float) -> float:
    return round(round(v / 1.27) * 1.27, 4)


def pin_world_pos(lib_id: str, unit: int, pin_num: str, x0: float, y0: float, rot: int) -> tuple[float, float]:
    x0, y0 = snap(x0), snap(y0)
    _, coords_by_unit = LIB_DATA[lib_id]
    unit_map = coords_by_unit.get(unit) or coords_by_unit.get(0) or coords_by_unit.get(1)
    if not unit_map or pin_num not in unit_map:
        merged = {**coords_by_unit.get(0, {}), **coords_by_unit.get(unit, {})}
        xs, ys = merged[pin_num]
    else:
        xs, ys = unit_map[pin_num]
    rad = math.radians(rot)
    xr = xs * math.cos(rad) - ys * math.sin(rad)
    yr = xs * math.sin(rad) + ys * math.cos(rad)
    return round(x0 + xr, 4), round(y0 - yr, 4)


def add_text(txt: str, x: float, y: float, size: float = 2.0) -> None:
    elements.append(
        f'\t(text "{txt}"\n'
        f'\t\t(exclude_from_sim no)\n'
        f'\t\t(at {x:.4f} {y:.4f} 0)\n'
        f'\t\t(effects (font (size {size} {size}) (bold yes)) (justify left))\n'
        f'\t\t(uuid "{uid()}")\n'
        f'\t)'
    )


def add_label(name: str, x: float, y: float, rot: int = 0) -> None:
    x, y = snap(x), snap(y)
    elements.append(
        f'\t(label "{name}"\n'
        f'\t\t(at {x:.4f} {y:.4f} {rot})\n'
        f'\t\t(fields_autoplaced yes)\n'
        f'\t\t(effects (font (size 1.27 1.27)))\n'
        f'\t\t(uuid "{uid()}")\n'
        f'\t)'
    )


def place_sym(
    lib_id: str,
    ref: str,
    val: str,
    x: float,
    y: float,
    rot: int = 0,
    unit: int = 1,
    pins: list[str] | None = None,
    footprint: str = "",
    in_bom: str = "yes",
    on_board: str = "yes",
) -> None:
    x, y = snap(x), snap(y)
    pins = pins if pins is not None else []
    pin_lines = "\n".join(f'\t\t(pin "{p}" (uuid "{uid()}"))' for p in pins)
    fp_line = f'\t\t(property "Footprint" "{footprint}" (at {x:.4f} {y:.4f} 0) (effects (font (size 1.27 1.27)) (hide yes)))'
    elements.append(
        f'\t(symbol\n'
        f'\t\t(lib_id "{lib_id}")\n'
        f'\t\t(at {x:.4f} {y:.4f} {rot})\n'
        f'\t\t(unit {unit})\n'
        f'\t\t(exclude_from_sim no)\n'
        f'\t\t(in_bom {in_bom})\n'
        f'\t\t(on_board {on_board})\n'
        f'\t\t(dnp no)\n'
        f'\t\t(uuid "{sym_uid(ref, unit)}")\n'
        f'\t\t(property "Reference" "{ref}" (at {x:.4f} {y - 3.81:.4f} 0) (effects (font (size 1.27 1.27))))\n'
        f'\t\t(property "Value" "{val}" (at {x:.4f} {y + 3.81:.4f} 0) (effects (font (size 1.27 1.27))))\n'
        f'{fp_line}\n'
        f'\t\t(property "Datasheet" "" (at {x:.4f} {y:.4f} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
        f'{pin_lines}\n'
        f'\t\t(instances (project "MT40_UI_Panel" (path "/" (reference "{ref}") (unit {unit}))))\n'
        f'\t)'
    )


def wire_pins(lib_id: str, unit: int, x0: float, y0: float, mapping: dict[str, str], rot: int = 0) -> None:
    for pnum, net in mapping.items():
        px, py = pin_world_pos(lib_id, unit, pnum, x0, y0, rot)
        add_label(net, px, py)


def place_r(role: str, val: str, x: float, y: float, net1: str, net2: str, rot: int = 0) -> str:
    ref = next_ref("R")
    fp = "Resistor_SMD:R_0805_2012Metric"
    place_sym("Device:R", ref, val, x, y, rot=rot, pins=["1", "2"], footprint=fp)
    p1x, p1y = pin_world_pos("Device:R", 1, "1", x, y, rot)
    p2x, p2y = pin_world_pos("Device:R", 1, "2", x, y, rot)
    add_label(net1, p1x, p1y)
    add_label(net2, p2x, p2y)
    bom_records.append((ref, val, fp, role, f"{net1} <-> {net2}"))
    return ref


def place_pot(role: str, val: str, x: float, y: float, net1: str, net2: str, net3: str) -> str:
    ref = next_ref("RV")
    fp = "MT40:Potentiometer_Bourns_PTV09A-4_Vertical"
    place_sym("Device:R_Potentiometer", ref, val, x, y, rot=0, pins=["1", "2", "3"], footprint=fp)
    for p, n in [("1", net1), ("2", net2), ("3", net3)]:
        px, py = pin_world_pos("Device:R_Potentiometer", 1, p, x, y, 0)
        add_label(n, px, py)
    bom_records.append((ref, val, fp, role, f"1={net1}, 2={net2}, 3={net3}"))
    return ref


def place_pwr_flag(net: str, x: float, y: float) -> None:
    ref = next_ref("#FLG")
    place_sym("power:PWR_FLAG", ref, "PWR_FLAG", x, y, rot=0, pins=["1"], in_bom="no", on_board="no")
    px, py = pin_world_pos("power:PWR_FLAG", 1, "1", x, y, 0)
    add_label(net, px, py)


# ==============================================================================
# CIRCUIT TOPOLOGY (REV 1 TOP-PANEL UI PCB)
# ==============================================================================

add_text("MT40 Top-Panel UI PCB (Rev 1 — Co-Planar Controls, No LCD, MBB MFP 1620)", 16.0, 14.0, 2.8)
add_text("Strictly isolated DGND (matrix/ADC/LED) and AGND (Blend / Output pots)", 16.0, 22.0, 1.8)

place_pwr_flag("+3.3V_DIG", 20.0, 36.0)
place_pwr_flag("DGND", 36.0, 36.0)
place_pwr_flag("AGND", 52.0, 36.0)

# --- 1. Baseboard Interconnect Headers (J1..J4 matching Baseboard J6, J7, J8, J12) ---
add_text("BASEBOARD INTERCONNECT HEADERS (1:1 PARITY WITH BASEBOARD J6, J7, J8, J12)", 16.0, 48.0, 1.8)

j1_ref = next_ref("J")
place_sym("Connector_Generic:Conn_01x04", j1_ref, "UI_TEMPO_LED", 36.0, 68.0, pins=["1", "2", "3", "4"], footprint="Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical")
wire_pins("Connector_Generic:Conn_01x04", 1, 36.0, 68.0, {"1": "+3.3V_DIG", "2": "ADC_TEMPO", "3": "BEAT_LED_CONN", "4": "DGND"})
bom_records.append((j1_ref, "UI Header 1x04 (to Baseboard J6)", "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", "Tempo Pot + Beat LED Header", "1=+3.3V_DIG, 2=ADC_TEMPO, 3=BEAT_LED_CONN, 4=DGND"))

j2_ref = next_ref("J")
place_sym("Connector_Generic:Conn_01x04", j2_ref, "UI_RHYTHM_SW", 82.0, 68.0, pins=["1", "2", "3", "4"], footprint="Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical")
wire_pins("Connector_Generic:Conn_01x04", 1, 82.0, 68.0, {"1": "+3.3V_DIG", "2": "ADC_RHYTHM", "3": "DGND", "4": "MAT_C4"})
bom_records.append((j2_ref, "UI Header 1x04 (to Baseboard J7)", "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", "Rhythm Selector + Col4 Header", "1=+3.3V_DIG, 2=ADC_RHYTHM, 3=DGND, 4=MAT_C4"))

j3_ref = next_ref("J")
place_sym("Connector_Generic:Conn_01x08", j3_ref, "UI_MATRIX_R0_C3", 132.0, 68.0, pins=["1", "2", "3", "4", "5", "6", "7", "8"], footprint="Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical")
wire_pins("Connector_Generic:Conn_01x08", 1, 132.0, 68.0, {"1": "MAT_R0", "2": "MAT_R1", "3": "MAT_R2", "4": "MAT_R3", "5": "MAT_C0", "6": "MAT_C1", "7": "MAT_C2", "8": "MAT_C3"})
bom_records.append((j3_ref, "UI Header 1x08 (to Baseboard J8)", "Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical", "5x4 Key Matrix Header", "MAT_R0..3, MAT_C0..3"))

j4_ref = next_ref("J")
place_sym("Connector_Generic:Conn_01x06", j4_ref, "UI_ANALOG_VOLS", 184.0, 68.0, pins=["1", "2", "3", "4", "5", "6"], footprint="Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical")
wire_pins("Connector_Generic:Conn_01x06", 1, 184.0, 68.0, {"1": "BASS_OUT", "2": "BLEND_WIPER", "3": "DRUM_OUT", "4": "AGND", "5": "MVOL_TOP", "6": "V_SUM"})
bom_records.append((j4_ref, "UI Header 1x06 (to Baseboard J12)", "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical", "Shielded Analog Blend/Vols Header", "1=BASS_OUT, 2=BLEND_WIPER, 3=DRUM_OUT, 4=AGND, 5=MVOL_TOP, 6=V_SUM"))

# --- 2. Co-Planar Knobs & Beat LED (Bourns PTV09A-4 taper: 1=CCW, 2=Wiper, 3=CW) ---
add_text("CO-PLANAR POTS & BEAT LED (UNIFORM Z-HEIGHT)", 16.0, 102.0, 1.8)
place_pot("Bass/Drum Blend Pot (Panel)", "50kB", 36.0, 122.0, "BASS_OUT", "BLEND_WIPER", "DRUM_OUT")
place_pot("Output Volume Pot (Panel)", "10kA", 76.0, 122.0, "AGND", "V_SUM", "MVOL_TOP")
place_pot("Tempo Pot (Panel)", "10kB", 116.0, 122.0, "DGND", "ADC_TEMPO", "+3.3V_DIG")

# LED D1 (placed before matrix diodes -> track RefDes cleanly; we'll place matrix first or name LED explicitly as D18?
# Wait: sequential D1..D17 for matrix and D18 for Beat LED keeps RefDes intuitive!)

# --- 3. Rhythm Selector Switch SW1 (Knitter-Switch MFP 1620 MBB Even/Odd ADC Ladder) ---
add_text("RHYTHM SELECTOR: KNITTER MFP 1620 (6-POS MBB SHORTING EVEN/ODD ADC LADDER, D6)", 16.0, 152.0, 1.8)

sw1_ref = next_ref("SW")
place_sym("MT40_UI_Local:Knitter_MFP1620", sw1_ref, "Knitter_MFP1620", 48.0, 178.0, pins=["1", "2", "3", "4", "5", "6", "7"], footprint="MT40:SW_Slide_Knitter_MFP1620")
wire_pins(
    "MT40_UI_Local:Knitter_MFP1620",
    1,
    48.0,
    178.0,
    {"1": "DGND", "2": "ADC_RHYTHM", "3": "MFP_P3", "4": "MFP_P4", "5": "MFP_P5", "6": "MFP_P6", "7": "MFP_P7"},
)
bom_records.append((sw1_ref, "Knitter MFP 1620 (30 33 68)", "MT40:SW_Slide_Knitter_MFP1620", "6-Pos MBB Rhythm Slide Switch (D6)", "1=DGND, 2=ADC_RHYTHM, 3..7=Ladder"))

place_r("Rhythm ADC Pull-Up (0.1%)", "33k", 86.0, 166.0, "+3.3V_DIG", "ADC_RHYTHM")
place_r("MFP1620 Pin 3 -> DGND (Samba 0.564V)", "6.8k", 104.0, 166.0, "MFP_P3", "DGND")
place_r("MFP1620 Pin 4 -> ADC (Swing 1.113V)", "10k", 122.0, 166.0, "MFP_P4", "ADC_RHYTHM")
place_r("MFP1620 Pin 5 -> DGND (Sl.Rock 1.625V)", "22k", 140.0, 166.0, "MFP_P5", "DGND")
place_r("MFP1620 Pin 6 -> ADC (Pops 2.232V)", "47k", 158.0, 166.0, "MFP_P6", "ADC_RHYTHM")
place_r("MFP1620 Pin 7 -> DGND (Rock 2.756V)", "120k", 176.0, 166.0, "MFP_P7", "DGND")

# --- 4. 5x4 Diode Matrix (15 MT-40 Bass Keys + Start/Stop + Synchro/Fill-In) ---
add_text("17-KEY 5x4 DIODE MATRIX (15 MT-40 BASS KEYS F1..G2 + START/STOP + SYNCHRO/FILL-IN)", 210.0, 48.0, 1.8)

MATRIX_KEYS = [
    # Row 0 (F1 .. A1)
    ("F1", "MAT_R0", "MAT_C0"),
    ("F#1", "MAT_R0", "MAT_C1"),
    ("G1", "MAT_R0", "MAT_C2"),
    ("G#1", "MAT_R0", "MAT_C3"),
    ("A1", "MAT_R0", "MAT_C4"),
    # Row 1 (A#1 .. D2)
    ("A#1", "MAT_R1", "MAT_C0"),
    ("B1", "MAT_R1", "MAT_C1"),
    ("C2", "MAT_R1", "MAT_C2"),
    ("C#2", "MAT_R1", "MAT_C3"),
    ("D2", "MAT_R1", "MAT_C4"),
    # Row 2 (D#2 .. G2)
    ("D#2", "MAT_R2", "MAT_C0"),
    ("E2", "MAT_R2", "MAT_C1"),
    ("F2", "MAT_R2", "MAT_C2"),
    ("F#2", "MAT_R2", "MAT_C3"),
    ("G2", "MAT_R2", "MAT_C4"),
    # Row 3 (Rhythm Transport Buttons)
    ("START_STOP", "MAT_R3", "MAT_C0"),
    ("SYNCHRO_FILL", "MAT_R3", "MAT_C1"),
]

for idx, (key_name, row_net, col_net) in enumerate(MATRIX_KEYS):
    col_slot = idx % 5
    row_slot = idx // 5
    kx = 224.0 + col_slot * 44.0
    ky = 68.0 + row_slot * 36.0
    sw_ref = next_ref("SW")
    node_net = f"KEY_{key_name}".replace("#", "S")
    place_sym("Switch:SW_Push", sw_ref, f"B3F-4050 ({key_name})", kx, ky, pins=["1", "2"], footprint="Button_Switch_THT:SW_SPST_Omron_B3F-40xx")
    wire_pins("Switch:SW_Push", 1, kx, ky, {"1": row_net, "2": node_net})
    bom_records.append((sw_ref, f"Omron B3F-4050 ({key_name})", "Button_Switch_THT:SW_SPST_Omron_B3F-40xx", f"Matrix Key {key_name}", f"1={row_net}, 2={node_net}"))

    d_ref = next_ref("D")
    dx, dy = kx + 20.0, ky
    place_sym("Device:D", d_ref, "1N4148W", dx, dy, pins=["1", "2"], footprint="Diode_SMD:D_SOD-123")
    # Pin 2 = Anode <- switch node, Pin 1 = Cathode -> column
    wire_pins("Device:D", 1, dx, dy, {"2": node_net, "1": col_net})
    bom_records.append((d_ref, "1N4148W", "Diode_SMD:D_SOD-123", f"Anti-Ghost Diode ({key_name})", f"A={node_net}, K={col_net}"))

# Beat LED (D18)
d18_ref = next_ref("D")
place_sym("Device:LED", d18_ref, "LED_Red_3mm", 156.0, 122.0, pins=["1", "2"], footprint="LED_THT:LED_D3.0mm")
wire_pins("Device:LED", 1, 156.0, 122.0, {"2": "BEAT_LED_CONN", "1": "DGND"})
bom_records.append((d18_ref, "LED_Red_3mm", "LED_THT:LED_D3.0mm", "Tempo Beat Indicator LED", "A=BEAT_LED_CONN, K=DGND"))

# 4x M3 Corner Mounting Holes
for mx, my, cname in [
    (24.0, 212.0, "Top-Left M3 (8, 8)"),
    (44.0, 212.0, "Top-Right M3 (216, 8)"),
    (64.0, 212.0, "Bottom-Left M3 (8, 128)"),
    (84.0, 212.0, "Bottom-Right M3 (216, 128)"),
]:
    h_ref = next_ref("H")
    place_sym("Mechanical:MountingHole", h_ref, "M3_3.2mm", mx, my, pins=[], footprint="MountingHole:MountingHole_3.2mm_M3", in_bom="no", on_board="yes")
    bom_records.append((h_ref, "M3_3.2mm", "MountingHole:MountingHole_3.2mm_M3", f"Panel Standoff Hole {cname}", "Non-plated"))

# Emit .kicad_sch and REFDES_MAP.md
sch_content = (
    f'(kicad_sch\n'
    f'\t(version 20250610)\n'
    f'\t(generator "eeschema")\n'
    f'\t(generator_version "10.0")\n'
    f'\t(uuid "{ROOT_UUID}")\n'
    f'\t(paper "A3")\n'
    f'\t(title_block\n'
    f'\t\t(title "Seadubs MT-40 Top-Panel UI PCB (Rev 1)")\n'
    f'\t\t(rev "1.0")\n'
    f'\t\t(comment 1 "D6: Knitter MFP 1620 MBB Even/Odd ADC ladder; No LCD; Uniform Z-height")\n'
    f'\t\t(comment 2 "Co-planar RV1/RV2/RV3 pots, 17-key 5x4 diode matrix, strictly isolated AGND/DGND")\n'
    f'\t)\n'
    f'{LIB_SYMBOLS_BLOCK}\n'
    + "\n".join(elements)
    + f'\n\t(sheet_instances\n\t\t(path "/"\n\t\t\t(page "1")\n\t\t)\n\t)\n'
    f'\t(embedded_fonts no)\n'
    f')\n'
)

OUT_SCH.write_text(sch_content, encoding="utf-8")

map_lines = [
    "# Top-Panel UI Board Reference Designator Map (`MT40_UI_Panel.kicad_sch`)",
    "",
    "| RefDes | Value / MPN | Footprint | Circuit Role | Connected Nets |",
    "| :--- | :--- | :--- | :--- | :--- |",
]
for ref, val, fp, role, nets in bom_records:
    map_lines.append(f"| `{ref}` | `{val}` | `{fp}` | {role} | `{nets}` |")
OUT_REFMAP.write_text("\n".join(map_lines) + "\n", encoding="utf-8")

print(f"Generated {OUT_SCH} ({len(bom_records)} parts incl. mounting holes)")
print(f"Generated {OUT_REFMAP}")
