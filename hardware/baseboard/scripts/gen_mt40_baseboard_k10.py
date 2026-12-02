"""Generate native KiCad 10 Rev 1 MT40_Baseboard.kicad_sch from vetted symbols.

Applies all locked Phase 0 Kaizen decisions (D1, D3, D4, D7, M2, M3, M4):
  - D1: AC-coupled U1B summing mixer (BASS_OUT & DRUM_OUT via RHYTHM VOL + 10uF >=25V);
        AC-coupled + V_REF-biased NJM4556A dual-mono headphone amplifier.
  - D3: L78M12 (500 mA DPAK) analog regulator fed by MT3608 (~15.0V via 240k/10k) + LC Pi-filter.
  - D4: USB-C #1 for Power In + Firmware Flashing (USBLC6-2SC6 + CH340K unified 3.3V + auto-reset);
        rectangular USB-A MIDI Host receptacle (SY6280AAC 523mA R_ISET=13k + 100uF + USBLC6-2SC6).
  - D7 / M3 / M4: MMA CA-033 TRS MIDI Out (Ring=33R, Tip=10R); 6N137 MIDI In with VE tied to +5V_MAIN;
        NJM4556A 220uF + 15R + 10k bleed; PAM8302A 1.0uF X7R input caps + isolated HP detect /SD mute;
        non-V 3.3V ESP32-S3-WROOM-1; 0R star-ground tie between DGND and AGND.

All built-in symbols are extracted dynamically from KiCad 10.0.5's .kicad_sym libraries.
SY6280AAC is authored 1:1 from docs/datasheets/Silergy_SY6280.pdf (p. 2 SOT23-5 pinout).

Also generates hardware/baseboard/REFDES_MAP.md mapping sequential KiCad refdes.
"""

from __future__ import annotations

import json
import math
import pathlib
import re
import uuid

KICAD_SYM_DIR = pathlib.Path(r"C:\Program Files\KiCad\10.0\share\kicad\symbols")
OUT_DIR = pathlib.Path(__file__).resolve().parent.parent
OUT_SCH = OUT_DIR / "MT40_Baseboard.kicad_sch"
OUT_REFMAP = OUT_DIR / "REFDES_MAP.md"
UUID_LOCK_PATH = pathlib.Path(__file__).resolve().parent / "symbol_uuids.json"
UUID_LOCK = json.loads(UUID_LOCK_PATH.read_text(encoding="utf-8"))

ROOT_UUID = UUID_LOCK["root_uuid"]


def sym_uid(ref: str, unit: int) -> str:
    return UUID_LOCK["symbols"].get(f"{ref}:{unit}") or str(
        uuid.uuid5(uuid.NAMESPACE_DNS, f"mt40.baseboard.{ref}.{unit}")
    )


def uid() -> str:
    return str(uuid.uuid4())


# ==============================================================================
# 1. VETTED KICAD 10 SYMBOL EXTRACTOR & FLATTENER
# ==============================================================================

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
            px, py, pnum = float(pm.group(1)), float(pm.group(2)), pm.group(3)
            pin_coords.setdefault(unit_num, {})[pnum] = (px, py)
    return pin_coords


def load_vetted_symbol(
    lib_name: str, sym_name: str, sym_dir: pathlib.Path = KICAD_SYM_DIR
) -> tuple[str, dict[int, dict[str, tuple[float, float]]]]:
    lib_file = sym_dir / f"{lib_name}.kicad_sym"
    raw = _extract_raw_symbol(lib_file, sym_name)
    m_ext = re.search(r'\(extends\s+"([^"]+)"\)', raw)

    if m_ext:
        base_name = m_ext.group(1)
        base_raw = _extract_raw_symbol(lib_file, base_name)
        base_children = _split_top_children(base_raw)
        der_children = _split_top_children(raw)

        der_props: dict[str, str] = {}
        for ch in der_children:
            pm = re.match(r'\(property\s+"([^"]+)"', ch)
            if pm:
                der_props[pm.group(1)] = ch

        merged: list[str] = []
        seen_props: set[str] = set()
        for ch in base_children:
            pm = re.match(r'\(property\s+"([^"]+)"', ch)
            if pm:
                pname = pm.group(1)
                seen_props.add(pname)
                merged.append(der_props.get(pname, ch))
            elif ch.startswith("(symbol "):
                renamed = re.sub(
                    rf'\(symbol\s+"{re.escape(base_name)}_',
                    f'(symbol "{sym_name}_',
                    ch,
                    count=1,
                )
                merged.append(renamed)
            else:
                merged.append(ch)
        for pname, ch in der_props.items():
            if pname not in seen_props:
                merged.append(ch)

        sexp = f'(symbol "{lib_name}:{sym_name}"\n\t\t' + "\n\t\t".join(merged) + "\n\t)"
    else:
        sexp = re.sub(
            rf'^\(symbol\s+"{re.escape(sym_name)}"',
            f'(symbol "{lib_name}:{sym_name}"',
            raw,
            count=1,
        )

    return sexp, _parse_pins(sexp)


# PDF-verified local symbol for SY6280AAC (docs/datasheets/Silergy_SY6280.pdf p. 2, SOT23-5)
SY6280AAC_SEXP = """(symbol "MT40_Local:SY6280AAC"
\t\t(pin_names (offset 1.016))
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(property "Reference" "U" (at 0 6.35 0) (effects (font (size 1.27 1.27))))
\t\t(property "Value" "SY6280AAC" (at 0 -6.35 0) (effects (font (size 1.27 1.27))))
\t\t(property "Footprint" "Package_TO_SOT_SMD:SOT-23-5" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
\t\t(property "Datasheet" "docs/datasheets/Silergy_SY6280.pdf" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
\t\t(symbol "SY6280AAC_0_1"
\t\t\t(rectangle (start -5.08 5.08) (end 5.08 -5.08) (stroke (width 0.254) (type default)) (fill (type background)))
\t\t)
\t\t(symbol "SY6280AAC_1_1"
\t\t\t(pin power_in line (at -7.62 2.54 0) (length 2.54) (name "IN" (effects (font (size 1.27 1.27)))) (number "5" (effects (font (size 1.27 1.27)))))
\t\t\t(pin input line (at -7.62 0 0) (length 2.54) (name "EN" (effects (font (size 1.27 1.27)))) (number "4" (effects (font (size 1.27 1.27)))))
\t\t\t(pin passive line (at -7.62 -2.54 0) (length 2.54) (name "ISET" (effects (font (size 1.27 1.27)))) (number "3" (effects (font (size 1.27 1.27)))))
\t\t\t(pin power_out line (at 7.62 2.54 180) (length 2.54) (name "OUT" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
\t\t\t(pin power_in line (at 0 -7.62 90) (length 2.54) (name "GND" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))
\t\t)
\t)"""


VETTED_SPECS = [
    ("Device", "R"),
    ("Device", "R_Potentiometer"),
    ("Device", "C"),
    ("Device", "C_Polarized"),
    ("Device", "L"),
    ("Device", "D"),
    ("Device", "D_Schottky"),
    ("Device", "D_TVS"),
    ("Device", "Polyfuse"),
    ("Device", "LED"),
    ("Switch", "SW_Push"),
    ("Transistor_BJT", "Q_NPN_BEC"),
    ("RF_Module", "ESP32-S3-WROOM-1"),
    ("Regulator_Switching", "MT3608"),
    ("Regulator_Linear", "AMS1117-3.3"),
    ("Regulator_Linear", "L7812"),
    ("Power_Protection", "USBLC6-2SC6"),
    ("Interface_USB", "CH340K"),
    ("Isolator", "6N137"),
    ("Amplifier_Operational", "TL072"),
    ("Amplifier_Operational", "NJM4556A"),
    ("Amplifier_Audio", "PAM8302AAD"),
    ("Connector", "USB_C_Receptacle_USB2.0_16P"),
    ("Connector", "USB_A"),
    ("Connector_Audio", "AudioJack3"),
    ("Connector_Audio", "AudioJack2_Switch"),
    ("Connector_Generic", "Conn_02x08_Odd_Even"),
    ("Connector_Generic", "Conn_01x02"),
    ("Connector_Generic", "Conn_01x04"),
    ("Connector_Generic", "Conn_01x06"),
    ("Connector_Generic", "Conn_01x08"),
    ("power", "PWR_FLAG"),
]

LIB_DATA: dict[str, tuple[str, dict[int, dict[str, tuple[float, float]]]]] = {}
for _lib, _sym in VETTED_SPECS:
    LIB_DATA[f"{_lib}:{_sym}"] = load_vetted_symbol(_lib, _sym)
LIB_DATA["MT40_Local:SY6280AAC"] = (SY6280AAC_SEXP, _parse_pins(SY6280AAC_SEXP))
LIB_DATA["MT40_Local:AudioJack3_IsolatedSPDT"] = load_vetted_symbol(
    "MT40_Local", "AudioJack3_IsolatedSPDT", OUT_DIR
)

LIB_SYMBOLS_BLOCK = (
    "\t(lib_symbols\n\t\t"
    + "\n\t\t".join(
        [LIB_DATA[f"{l}:{s}"][0] for l, s in VETTED_SPECS]
        + [SY6280AAC_SEXP, LIB_DATA["MT40_Local:AudioJack3_IsolatedSPDT"][0]]
    )
    + "\n\t)"
)


# ==============================================================================
# 2. SCHEMATIC BUILDER HELPERS & REFDES TRACKER
# ==============================================================================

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


def add_no_connect(x: float, y: float) -> None:
    x, y = snap(x), snap(y)
    elements.append(f'\t(no_connect (at {x:.4f} {y:.4f}) (uuid "{uid()}"))')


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
    exclude_sim: str = "no",
    in_bom: str = "yes",
    on_board: str = "yes",
    extra_props: dict[str, str] | None = None,
    ref_offset: tuple[float, float] = (2.54, -2.54),
    val_offset: tuple[float, float] = (2.54, 2.54),
) -> None:
    x, y = snap(x), snap(y)
    pin_lines = "\n".join(f'\t\t(pin "{p}" (uuid "{uid()}"))' for p in (pins or ["1", "2"]))
    fp_line = (
        f'\t\t(property "Footprint" "{footprint}" (at {x:.4f} {y:.4f} 0) '
        f'(effects (font (size 1.27 1.27)) (hide yes)))'
        if footprint
        else ""
    )
    extras = ""
    if extra_props:
        for k, v in extra_props.items():
            extras += (
                f'\n\t\t(property "{k}" "{v}" (at {x:.4f} {y:.4f} 0) '
                f'(effects (font (size 1.27 1.27)) (hide yes)))'
            )
    elements.append(
        f'\t(symbol\n'
        f'\t\t(lib_id "{lib_id}")\n'
        f'\t\t(at {x:.4f} {y:.4f} {rot})\n'
        f'\t\t(unit {unit})\n'
        f'\t\t(exclude_from_sim {exclude_sim})\n'
        f'\t\t(in_bom {in_bom})\n'
        f'\t\t(on_board {on_board})\n'
        f'\t\t(dnp no)\n'
        f'\t\t(fields_autoplaced yes)\n'
        f'\t\t(uuid "{sym_uid(ref, unit)}")\n'
        f'\t\t(property "Reference" "{ref}" (at {x + ref_offset[0]:.4f} {y + ref_offset[1]:.4f} 0) (effects (font (size 1.27 1.27))))\n'
        f'\t\t(property "Value" "{val}" (at {x + val_offset[0]:.4f} {y + val_offset[1]:.4f} 0) (effects (font (size 1.27 1.27))))\n'
        f'{fp_line}{extras}\n'
        f'{pin_lines}\n'
        f'\t\t(instances\n'
        f'\t\t\t(project "MT40_Baseboard"\n'
        f'\t\t\t\t(path "/{ROOT_UUID}" (reference "{ref}") (unit {unit}))\n'
        f'\t\t\t)\n'
        f'\t\t)\n'
        f'\t)'
    )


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


def place_c(
    role: str,
    val: str,
    x: float,
    y: float,
    net1: str,
    net2: str,
    dielectric: str = "X7R",
    rot: int = 0,
    fp_override: str | None = None,
    ref_override: str | None = None,
) -> str:
    ref = ref_override or next_ref("C")
    if fp_override:
        fp = fp_override
    elif "22uF" in val:
        fp = "Capacitor_SMD:C_1210_3225Metric"
    elif dielectric == "100u":
        fp = "Capacitor_SMD:C_1206_3216Metric"
    else:
        fp = "Capacitor_SMD:C_0805_2012Metric"
    place_sym(
        "Device:C",
        ref,
        val,
        x,
        y,
        rot=rot,
        pins=["1", "2"],
        footprint=fp,
        extra_props={"Dielectric": dielectric},
    )
    p1x, p1y = pin_world_pos("Device:C", 1, "1", x, y, rot)
    p2x, p2y = pin_world_pos("Device:C", 1, "2", x, y, rot)
    add_label(net1, p1x, p1y)
    add_label(net2, p2x, p2y)
    bom_records.append((ref, f"{val} ({dielectric})", fp, role, f"{net1} <-> {net2}"))
    return ref


def place_c_pol(
    role: str,
    val: str,
    x: float,
    y: float,
    pos_net: str,
    neg_net: str,
    rot: int = 0,
    fp_override: str | None = None,
    rating: str = ">=25V",
) -> str:
    ref = next_ref("C")
    if fp_override:
        fp = fp_override
    elif val == "220uF":
        fp = "Capacitor_SMD:CP_Elec_8x10"
    elif val == "100uF":
        fp = "Capacitor_SMD:CP_Elec_6.3x7.7"
    else:
        fp = "Capacitor_SMD:CP_Elec_5x5.4"
    place_sym(
        "Device:C_Polarized",
        ref,
        val,
        x,
        y,
        rot=rot,
        pins=["1", "2"],
        footprint=fp,
        extra_props={"Rating": rating},
    )
    p1x, p1y = pin_world_pos("Device:C_Polarized", 1, "1", x, y, rot)
    p2x, p2y = pin_world_pos("Device:C_Polarized", 1, "2", x, y, rot)
    add_label(pos_net, p1x, p1y)
    add_label(neg_net, p2x, p2y)
    bom_records.append((ref, f"{val} {rating} Pol", fp, role, f"(+)={pos_net} / (-)={neg_net}"))
    return ref


def place_l(role: str, val: str, x: float, y: float, net1: str, net2: str, rot: int = 0) -> str:
    ref = next_ref("L")
    fp = "Inductor_SMD:L_Sunlord_SWPA6045S"
    place_sym("Device:L", ref, val, x, y, rot=rot, pins=["1", "2"], footprint=fp)
    p1x, p1y = pin_world_pos("Device:L", 1, "1", x, y, rot)
    p2x, p2y = pin_world_pos("Device:L", 1, "2", x, y, rot)
    add_label(net1, p1x, p1y)
    add_label(net2, p2x, p2y)
    bom_records.append((ref, val, fp, role, f"{net1} <-> {net2}"))
    return ref


def place_pot(role: str, val: str, x: float, y: float, net1: str, net2: str, net3: str) -> str:
    ref = next_ref("RV")
    fp = "Potentiometer_THT:Potentiometer_Alpha_RD901F-40-00D_Single_Vertical"
    place_sym("Device:R_Potentiometer", ref, val, x, y, rot=0, pins=["1", "2", "3"], footprint=fp)
    for p, n in [("1", net1), ("2", net2), ("3", net3)]:
        px, py = pin_world_pos("Device:R_Potentiometer", 1, p, x, y, 0)
        add_label(n, px, py)
    bom_records.append((ref, val, fp, role, f"1={net1}, 2={net2}, 3={net3}"))
    return ref


def place_npn(role: str, x: float, y: float, b_net: str, c_net: str, e_net: str) -> str:
    ref = next_ref("Q")
    fp = "Package_TO_SOT_SMD:SOT-23"
    place_sym("Transistor_BJT:Q_NPN_BEC", ref, "MMBT3904", x, y, rot=0, pins=["1", "2", "3"], footprint=fp)
    for p, n in [("1", b_net), ("2", e_net), ("3", c_net)]:
        px, py = pin_world_pos("Transistor_BJT:Q_NPN_BEC", 1, p, x, y, 0)
        add_label(n, px, py)
    bom_records.append((ref, "MMBT3904", fp, role, f"B={b_net}, C={c_net}, E={e_net}"))
    return ref


def place_pwr_flag(net: str, x: float, y: float) -> None:
    ref = next_ref("#FLG")
    place_sym("power:PWR_FLAG", ref, "PWR_FLAG", x, y, rot=0, pins=["1"], in_bom="no", on_board="no")
    px, py = pin_world_pos("power:PWR_FLAG", 1, "1", x, y, 0)
    add_label(net, px, py)


def wire_pins(lib_id: str, unit: int, x0: float, y0: float, mapping: dict[str, str | None], rot: int = 0) -> None:
    for pnum, net in mapping.items():
        px, py = pin_world_pos(lib_id, unit, pnum, x0, y0, rot)
        if net is None:
            add_no_connect(px, py)
        else:
            add_label(net, px, py)


# ==============================================================================
# 3. CIRCUIT TOPOLOGY (REV 1 BASEBOARD)
# ==============================================================================

add_text("MT40 ESP32-S3 Baseboard (Rev 1 - D1/D3/D4/D7 Verified)", 20.0, 20.0, 2.8)
add_text("POWER & FLASH USB-C #1 -> +5V_MAIN / +3.3V_DIG / +12V_ANA (78M12)", 20.0, 32.0, 2.0)

# Power Flags (all power rails not already driven by a power_out pin)
place_pwr_flag("DGND", 22.0, 50.0)
place_pwr_flag("AGND", 36.0, 50.0)
place_pwr_flag("+5V_MAIN", 50.0, 50.0)
place_pwr_flag("+15V_FILT", 64.0, 50.0)
place_pwr_flag("VBUS_USBC", 78.0, 50.0)

# Reserve J1 for the 16-pin IDC bridge to match Voice Card J1
ref_counters["J"] = 1

# Star-ground 0 ohm tie between DGND and AGND
place_r("Star ground tie DGND <-> AGND", "0R", 112.0, 48.0, "DGND", "AGND")

# --- USB-C #1 (J2): Power In + CH340K Flashing ---
j2_ref = next_ref("J")
place_sym(
    "Connector:USB_C_Receptacle_USB2.0_16P",
    j2_ref,
    "USB-C_16P_PWR_FLASH",
    38.0,
    92.0,
    pins=["A1", "A4", "A5", "A6", "A7", "A8", "A9", "A12", "B1", "B4", "B5", "B6", "B7", "B8", "B9", "B12", "SH"],
    footprint="Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal",
)
# Stacked pins (A1/A12/B1/B12 all at (0,-22.86); A4/A9/B4/B9 all at (15.24,15.24)) -> label once per coordinate!
wire_pins(
    "Connector:USB_C_Receptacle_USB2.0_16P",
    1,
    38.0,
    92.0,
    {
        "A1": "DGND",
        "A4": "VBUS_USBC",
        "A5": "USBC_CC1",
        "B5": "USBC_CC2",
        "A6": "USB_FL_DP_CON",
        "B6": "USB_FL_DP_CON",
        "A7": "USB_FL_DN_CON",
        "B7": "USB_FL_DN_CON",
        "A8": None,
        "B8": None,
        "SH": "DGND",
    },
)
bom_records.append((j2_ref, "USB_C_Receptacle_USB2.0_16P", "Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal", "USB-C #1 Power In + CH340K Flash (D4)", "VBUS_USBC, USB_FL_DP/DN"))

place_r("USB-C CC1 Sink Rd", "5.1k", 75.0, 72.0, "USBC_CC1", "DGND")
place_r("USB-C CC2 Sink Rd", "5.1k", 75.0, 82.0, "USBC_CC2", "DGND")

# F1 Polyfuse (1.5A) + D1 SMBJ5.0A TVS
f1_ref = next_ref("F")
place_sym("Device:Polyfuse", f1_ref, "1.5A", 95.0, 74.0, rot=90, pins=["1", "2"], footprint="Fuse:Fuse_1206_3216Metric")
wire_pins("Device:Polyfuse", 1, 95.0, 74.0, {"1": "VBUS_USBC", "2": "+5V_MAIN"}, rot=90)
bom_records.append((f1_ref, "Polyfuse 1.5A", "Fuse:Fuse_1206_3216Metric", "+5V_MAIN Input Fuse", "VBUS_USBC -> +5V_MAIN"))

d1_ref = next_ref("D")
place_sym("Device:D_TVS", d1_ref, "SMBJ5.0A", 112.0, 74.0, rot=90, pins=["1", "2"], footprint="Diode_SMD:D_SMB")
wire_pins("Device:D_TVS", 1, 112.0, 74.0, {"1": "+5V_MAIN", "2": "DGND"}, rot=90)
bom_records.append((d1_ref, "SMBJ5.0A", "Diode_SMD:D_SMB", "+5V_MAIN TVS Clamp", "+5V_MAIN <-> DGND"))

# U5 USBLC6-2SC6 (USB-C #1 ESD)
u5_ref = next_ref("U")
place_sym("Power_Protection:USBLC6-2SC6", u5_ref, "USBLC6-2SC6", 85.0, 108.0, pins=["1", "2", "3", "4", "5", "6"], footprint="Package_TO_SOT_SMD:SOT-23-6")
wire_pins("Power_Protection:USBLC6-2SC6", 1, 85.0, 108.0, {"1": "USB_FL_DP_CON", "6": "USB_FL_DP", "3": "USB_FL_DN_CON", "4": "USB_FL_DN", "2": "DGND", "5": "+5V_MAIN"})
bom_records.append((u5_ref, "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6", "USB-C #1 ESD Protection", "USB_FL_DP/DN"))
place_c("U5 VBUS ESD decoupling", "100nF", 104.0, 108.0, "+5V_MAIN", "DGND", "X7R")

# U6 CH340K (Unified 3.3V mode: VCC = V3 = +3.3V_DIG, internal TXD/RXD anti-backflow diodes)
u6_ref = next_ref("U")
place_sym("Interface_USB:CH340K", u6_ref, "CH340K", 136.0, 108.0, pins=["1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11"], footprint="Package_SO:SSOP-10-1EP_3.9x4.9mm_P1mm_EP2.1x3.3mm")
# Pins 3 & 11 stacked at (0, -15.24) -> label Pin 3 once
wire_pins(
    "Interface_USB:CH340K",
    1,
    136.0,
    108.0,
    {
        "1": "USB_FL_DP",
        "2": "USB_FL_DN",
        "3": "DGND",
        "4": "CH_DTR",
        "5": None,
        "6": "CH_RTS",
        "7": "+3.3V_DIG",
        "8": "CH_TXD_RAW",
        "9": "CH_RXD_RAW",
        "10": "+3.3V_DIG",
    },
)
bom_records.append((u6_ref, "CH340K", "Package_SO:SSOP-10-1EP_3.9x4.9mm_P1mm_EP2.1x3.3mm", "USB-to-UART Flashing Bridge (3.3V mode)", "USB_FL -> UART0"))
place_c("CH340K VCC/V3 decoupling", "100nF", 156.0, 92.0, "+3.3V_DIG", "DGND", "X7R")
place_r("UART TX series protection", "1k", 162.0, 102.0, "CH_TXD_RAW", "ESP_RXD0")
place_r("UART RX series protection", "1k", 162.0, 112.0, "CH_RXD_RAW", "ESP_TXD0")

# Auto-reset transistors Q1, Q2 (MMBT3904)
place_r("Auto-reset Q1 base R", "10k", 162.0, 122.0, "CH_RTS", "Q1_B")
place_r("Auto-reset Q2 base R", "10k", 162.0, 132.0, "CH_DTR", "Q2_B")
place_npn("Auto-reset EN (Q1)", 186.0, 122.0, "Q1_B", "ESP_EN", "CH_DTR")
place_npn("Auto-reset IO0/BOOT (Q2)", 186.0, 134.0, "Q2_B", "ESP_IO0", "CH_RTS")

# U2 AMS1117-3.3 (+5V_MAIN -> +3.3V_DIG)
u2_ref = next_ref("U")
place_sym("Regulator_Linear:AMS1117-3.3", u2_ref, "AMS1117-3.3", 136.0, 74.0, pins=["1", "2", "3"], footprint="Package_TO_SOT_SMD:SOT-223-3_TabPin2")
wire_pins("Regulator_Linear:AMS1117-3.3", 1, 136.0, 74.0, {"1": "DGND", "2": "+3.3V_DIG", "3": "+5V_MAIN"})
bom_records.append((u2_ref, "AMS1117-3.3", "Package_TO_SOT_SMD:SOT-223-3_TabPin2", "3.3V Digital LDO", "+5V_MAIN -> +3.3V_DIG"))
place_c("AMS1117 Input Bulk", "10uF", 154.0, 70.0, "+5V_MAIN", "DGND", "X7R >=10V")
place_c("AMS1117 Output Stability Cap", "22uF", 168.0, 70.0, "+3.3V_DIG", "DGND", "Tantalum/X7R")
place_c("AMS1117 Output HF Decoupling", "100nF", 182.0, 70.0, "+3.3V_DIG", "DGND", "X7R")

# U3 MT3608 Boost -> L2 Pi-Filter -> U4 L78M12 (D3 upgrade -> +12V_ANA)
place_c("MT3608 Input Cap", "22uF", 204.0, 62.0, "+5V_MAIN", "DGND", "X7R >=16V")
place_l("MT3608 Boost Inductor", "22uH", 220.0, 62.0, "+5V_MAIN", "BOOST_SW", rot=90)
u3_ref = next_ref("U")
place_sym("Regulator_Switching:MT3608", u3_ref, "MT3608", 236.0, 76.0, pins=["1", "2", "3", "4", "5", "6"], footprint="Package_TO_SOT_SMD:SOT-23-6")
wire_pins("Regulator_Switching:MT3608", 1, 236.0, 76.0, {"1": "BOOST_SW", "2": "DGND", "3": "BOOST_FB", "4": "+5V_MAIN", "5": "+5V_MAIN", "6": None})
bom_records.append((u3_ref, "MT3608", "Package_TO_SOT_SMD:SOT-23-6", "Boost Converter (+15V pre-LDO)", "+5V_MAIN -> +15V_PRE"))

d2_ref = next_ref("D")
place_sym("Device:D_Schottky", d2_ref, "SS34", 262.0, 62.0, rot=180, pins=["1", "2"], footprint="Diode_SMD:D_SMC")
wire_pins("Device:D_Schottky", 1, 262.0, 62.0, {"2": "BOOST_SW", "1": "+15V_RAW"}, rot=180)
bom_records.append((d2_ref, "SS34 (40V Schottky)", "Diode_SMD:D_SMC", "MT3608 Boost Rectifier", "BOOST_SW -> +15V_RAW"))

place_r("MT3608 FB Top (15.0V set)", "240k 1%", 256.0, 82.0, "+15V_RAW", "BOOST_FB")
place_r("MT3608 FB Bot", "10k 1%", 256.0, 92.0, "BOOST_FB", "DGND")
place_c("MT3608 Output Bulk A", "10uF", 276.0, 68.0, "+15V_RAW", "DGND", "X7R 50V", fp_override="Capacitor_SMD:C_1210_3225Metric")
place_c("MT3608 Output Bulk B (Parallel)", "10uF", 276.0, 82.0, "+15V_RAW", "DGND", "X7R 50V", fp_override="Capacitor_SMD:C_1210_3225Metric", ref_override="C36")
place_l("Analog Pi-Filter Choke", "22uH", 292.0, 62.0, "+15V_RAW", "+15V_FILT", rot=90)
place_c_pol("Pi-Filter Bulk 50V", "100uF", 306.0, 74.0, "+15V_FILT", "AGND", fp_override="Capacitor_SMD:CP_Elec_8x10", rating="50V")

u4_ref = next_ref("U")
place_sym("Regulator_Linear:L7812", u4_ref, "L78M12CDT-TR (500mA)", 328.0, 72.0, pins=["1", "2", "3"], footprint="Package_TO_SOT_SMD:TO-252-2")
wire_pins("Regulator_Linear:L7812", 1, 328.0, 72.0, {"1": "+15V_FILT", "2": "AGND", "3": "+12V_ANA"})
bom_records.append((u4_ref, "L78M12CDT-TR", "Package_TO_SOT_SMD:TO-252-2", "500 mA Analog +12V Regulator (D3)", "+15V_FILT -> +12V_ANA"))
place_c("L78M12 Input Bypass", "330nF", 346.0, 62.0, "+15V_FILT", "AGND", "X7R 50V")
place_c("L78M12 Output HF Bypass", "100nF", 346.0, 74.0, "+12V_ANA", "AGND", "X7R >=25V")
place_c_pol("L78M12 Output Bulk >=25V", "100uF", 360.0, 74.0, "+12V_ANA", "AGND")

# --- ZONE 2: USB-A MIDI Host (D4) ---
add_text("USB-A MIDI HOST (D4): SY6280AAC (523mA, R_ISET=13k) + USBLC6-2SC6", 20.0, 152.0, 2.0)

u8_ref = next_ref("U")
place_sym("MT40_Local:SY6280AAC", u8_ref, "SY6280AAC", 48.0, 174.0, pins=["1", "2", "3", "4", "5"], footprint="Package_TO_SOT_SMD:SOT-23-5")
wire_pins(
    "MT40_Local:SY6280AAC",
    1,
    48.0,
    174.0,
    {"5": "+5V_MAIN", "4": "HOST_VBUS_EN", "3": "HOST_ISET", "1": "+5V_HOST_VBUS", "2": "DGND"},
)
bom_records.append((u8_ref, "SY6280AAC", "Package_TO_SOT_SMD:SOT-23-5", "USB Host 523mA Power Switch (D4)", "+5V_MAIN -> +5V_HOST_VBUS"))
place_c("SY6280 IN Decoupling", "10uF", 24.0, 170.0, "+5V_MAIN", "DGND", "X7R >=10V")
place_r("SY6280 EN Pulldown (Safe Boot)", "10k", 24.0, 182.0, "HOST_VBUS_EN", "DGND")
place_r("SY6280 Current Limit (523mA)", "13k 1%", 70.0, 186.0, "HOST_ISET", "DGND")
place_c_pol("USB Host VBUS Bulk >=25V", "100uF", 72.0, 166.0, "+5V_HOST_VBUS", "DGND")

u7_ref = next_ref("U")
place_sym("Power_Protection:USBLC6-2SC6", u7_ref, "USBLC6-2SC6", 104.0, 176.0, pins=["1", "2", "3", "4", "5", "6"], footprint="Package_TO_SOT_SMD:SOT-23-6")
wire_pins("Power_Protection:USBLC6-2SC6", 1, 104.0, 176.0, {"1": "USB_HOST_DP", "6": "USB_HOST_DP_CON", "3": "USB_HOST_DN", "4": "USB_HOST_DN_CON", "2": "DGND", "5": "+5V_HOST_VBUS"})
bom_records.append((u7_ref, "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6", "USB-A Host ESD Protection", "USB_HOST_DP/DN"))

j3_ref = next_ref("J")
place_sym("Connector:USB_A", j3_ref, "USB_A_HOST", 142.0, 176.0, pins=["1", "2", "3", "4", "SH"], footprint="Connector_USB:USB_A_Wuerth_614004134726_Horizontal")
wire_pins("Connector:USB_A", 1, 142.0, 176.0, {"1": "+5V_HOST_VBUS", "2": "USB_HOST_DN_CON", "3": "USB_HOST_DP_CON", "4": "DGND", "SH": "DGND"})
bom_records.append((j3_ref, "Wuerth 614004134726 (USB-A Host)", "Connector_USB:USB_A_Wuerth_614004134726_Horizontal", "USB-A MIDI Host Receptacle (D4)", "+5V_HOST_VBUS, USB_HOST_DP/DN"))

# --- ZONE 3: ESP32-S3-WROOM-1, TRS MIDI (6N137 & CA-033), 16-pin IDC (J1), UI Headers ---
add_text("MCU, TRS MIDI (CA-033 + 6N137), 16-PIN VOICE IDC (J1) & UI HEADERS", 20.0, 206.0, 2.0)

u1_ref = next_ref("U")
place_sym(
    "RF_Module:ESP32-S3-WROOM-1",
    u1_ref,
    "ESP32-S3-WROOM-1-N16R8",
    68.0,
    256.0,
    pins=[str(i) for i in range(1, 42)],
    footprint="RF_Module:ESP32-S3-WROOM-1",
    extra_props={"Variant": "Non-V 3.3V VDD_SPI Only"},
)
# Stacked GND pins 1, 40, 41 all at (0,-27.94) -> label pin 1 once
wire_pins(
    "RF_Module:ESP32-S3-WROOM-1",
    1,
    68.0,
    256.0,
    {
        "1": "DGND",
        "2": "+3.3V_DIG",
        "3": "ESP_EN",
        "4": "BASS_PITCH",
        "5": "BASS_TRIG",
        "6": "BASS_DECAY",
        "7": "TRIG_KICK",
        "8": "TRIG_SNARE",
        "9": "TRIG_HAT",
        "10": "TRIG_CYMBAL",
        "11": "BEAT_LED",
        "12": "MAT_R0",
        "13": "USB_HOST_DN",
        "14": "USB_HOST_DP",
        "15": None,          # IO3
        "16": None,          # IO46
        "17": "MAT_R1",
        "18": "MAT_R2",
        "19": "MAT_R3",
        "20": "MAT_C0",
        "21": "MAT_C1",
        "22": "MAT_C2",
        "23": "HOST_VBUS_EN",
        "24": "MAT_C3",
        "25": "MAT_C4",
        "26": None,          # IO45
        "27": "ESP_IO0",
        "28": None,          # IO35 (PSRAM reserved)
        "29": None,          # IO36 (PSRAM reserved)
        "30": None,          # IO37 (PSRAM reserved)
        "31": "MIDI_TX",     # IO38
        "32": "MIDI_RX",     # IO39
        "33": None,          # IO40
        "34": None,          # IO41
        "35": None,          # IO42
        "36": "ESP_RXD0",
        "37": "ESP_TXD0",
        "38": "ADC_RHYTHM",  # IO2
        "39": "ADC_TEMPO",   # IO1
    },
)
bom_records.append((u1_ref, "ESP32-S3-WROOM-1-N16R8", "RF_Module:ESP32-S3-WROOM-1", "Main MCU (3.3V VDD_SPI non-V)", "All GPIOs, USB, UART0/1, Matrix"))

place_c("ESP32 Bulk Decoupling", "22uF", 104.0, 224.0, "+3.3V_DIG", "DGND", "X7R >=10V")
place_c("ESP32 HF Decoupling", "100nF", 104.0, 234.0, "+3.3V_DIG", "DGND", "X7R")
place_r("ESP32 EN Pull-up", "10k", 24.0, 224.0, "+3.3V_DIG", "ESP_EN")
place_c("ESP32 EN RC Delay", "1uF", 24.0, 234.0, "ESP_EN", "DGND", "X7R 50V")
place_r("ESP32 IO0 Pull-up", "10k", 24.0, 244.0, "+3.3V_DIG", "ESP_IO0")

sw1_ref = next_ref("SW")
place_sym("Switch:SW_Push", sw1_ref, "RESET", 24.0, 260.0, pins=["1", "2"], footprint="Button_Switch_SMD:SW_SPST_TL3342")
wire_pins("Switch:SW_Push", 1, 24.0, 260.0, {"1": "ESP_EN", "2": "DGND"})
bom_records.append((sw1_ref, "SW_Push (RESET)", "Button_Switch_SMD:SW_SPST_TL3342", "ESP32 Reset Pushbutton", "ESP_EN <-> DGND"))

sw2_ref = next_ref("SW")
place_sym("Switch:SW_Push", sw2_ref, "BOOT", 24.0, 272.0, pins=["1", "2"], footprint="Button_Switch_SMD:SW_SPST_TL3342")
wire_pins("Switch:SW_Push", 1, 24.0, 272.0, {"1": "ESP_IO0", "2": "DGND"})
bom_records.append((sw2_ref, "SW_Push (BOOT)", "Button_Switch_SMD:SW_SPST_TL3342", "ESP32 Bootloader Pushbutton", "ESP_IO0 <-> DGND"))

# J1 16-pin IDC Bridge (pin-for-pin match with Voice Card J1)
j1_ref = "J1"
place_sym(
    "Connector_Generic:Conn_02x08_Odd_Even",
    j1_ref,
    "VOICE_CARD_IDC",
    136.0,
    256.0,
    pins=[str(i) for i in range(1, 17)],
    footprint="Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical",
)
wire_pins(
    "Connector_Generic:Conn_02x08_Odd_Even",
    1,
    136.0,
    256.0,
    {
        "1": "+12V_ANA",
        "2": "+12V_ANA",
        "3": "AGND",
        "4": "AGND",
        "5": "+5V_MAIN",
        "6": "BASS_PITCH",
        "7": "BASS_TRIG",
        "8": "BASS_DECAY",
        "9": "TRIG_KICK",
        "10": "TRIG_SNARE",
        "11": "TRIG_HAT",
        "12": "TRIG_CYMBAL",
        "13": "BASS_OUT",
        "14": "DRUM_OUT",
        "15": "AGND",
        "16": "AGND",
    },
)
bom_records.append((j1_ref, "IDC_2x08_Shrouded", "Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical", "16-pin Ribbon Bridge to Voice Card", "Pins 1..16 verified 1:1"))

# TRS MIDI In (J4 + D3 + U9 6N137) & TRS MIDI Out (J5 + MMA CA-033)
j8_ref = next_ref("J")
place_sym("Connector_Audio:AudioJack3", j8_ref, "TRS_MIDI_IN_TYPE_A", 174.0, 228.0, pins=["R", "S", "T"], footprint="Connector_Audio:Jack_3.5mm_CUI_SJ1-3523N_Horizontal")
wire_pins("Connector_Audio:AudioJack3", 1, 174.0, 228.0, {"R": "MIDI_IN_R", "T": "MIDI_LED_K", "S": None})
bom_records.append((j8_ref, "Same Sky SJ1-3523N (MIDI In)", "Connector_Audio:Jack_3.5mm_CUI_SJ1-3523N_Horizontal", "TRS Type-A MIDI Input", "R, T isolated; S NC"))

place_r("MIDI In Current Limit", "220R", 192.0, 226.0, "MIDI_IN_R", "MIDI_LED_A")
d3_ref = next_ref("D")
place_sym("Device:D", d3_ref, "1N4148W", 204.0, 236.0, pins=["1", "2"], footprint="Diode_SMD:D_SOD-123")
wire_pins("Device:D", 1, 204.0, 236.0, {"1": "MIDI_LED_A", "2": "MIDI_LED_K"})
bom_records.append((d3_ref, "1N4148W", "Diode_SMD:D_SOD-123", "6N137 Reverse Protection Diode", "K=MIDI_LED_A, A=MIDI_LED_K"))

u9_ref = next_ref("U")
place_sym("Isolator:6N137", u9_ref, "6N137", 230.0, 230.0, pins=["1", "2", "3", "4", "5", "6", "7", "8"], footprint="Package_DIP:DIP-8_W7.62mm")
wire_pins(
    "Isolator:6N137",
    1,
    230.0,
    230.0,
    {"1": None, "2": "MIDI_LED_A", "3": "MIDI_LED_K", "4": None, "5": "DGND", "6": "MIDI_RX", "7": "+5V_MAIN", "8": "+5V_MAIN"},
)
bom_records.append((u9_ref, "6N137", "Package_DIP:DIP-8_W7.62mm", "MIDI In High-Speed Optocoupler (VE=+5V_MAIN)", "VO=MIDI_RX"))
place_c("6N137 VCC Decoupling", "100nF", 248.0, 220.0, "+5V_MAIN", "DGND", "X7R")
place_r("6N137 Open-Drain Pull-up", "1k", 248.0, 234.0, "+3.3V_DIG", "MIDI_RX")

j9_ref = next_ref("J")
place_sym("Connector_Audio:AudioJack3", j9_ref, "TRS_MIDI_OUT_TYPE_A", 174.0, 260.0, pins=["R", "S", "T"], footprint="Connector_Audio:Jack_3.5mm_CUI_SJ1-3523N_Horizontal")
wire_pins("Connector_Audio:AudioJack3", 1, 174.0, 260.0, {"R": "MIDI_OUT_R", "T": "MIDI_OUT_T", "S": "DGND"})
bom_records.append((j9_ref, "Same Sky SJ1-3523N (MIDI Out)", "Connector_Audio:Jack_3.5mm_CUI_SJ1-3523N_Horizontal", "TRS Type-A MIDI Output (MMA CA-033)", "R=33R->3V3, T=10R->TX"))
place_r("MIDI Out Ring Source (CA-033)", "33R", 200.0, 258.0, "+3.3V_DIG", "MIDI_OUT_R")
place_r("MIDI Out Tip Sink (CA-033)", "10R", 200.0, 268.0, "MIDI_TX", "MIDI_OUT_T")

# Modular UI Panel Headers (J4 Tempo/Beat, J5 Rhythm Slider, J6/J7 5x4 Matrix)
j4_ref = next_ref("J")
place_sym("Connector_Generic:Conn_01x04", j4_ref, "UI_TEMPO_LED", 122.0, 294.0, pins=["1", "2", "3", "4"], footprint="Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical")
wire_pins("Connector_Generic:Conn_01x04", 1, 122.0, 294.0, {"1": "+3.3V_DIG", "2": "ADC_TEMPO", "3": "BEAT_LED_CONN", "4": "DGND"})
bom_records.append((j4_ref, "UI Header 1x04 (Tempo + Beat LED)", "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", "UI Panel Tempo Pot + LED Header", "3V3, ADC_TEMPO, BEAT_LED_CONN, DGND"))
place_r("Beat LED Current Limit", "330R", 142.0, 294.0, "BEAT_LED", "BEAT_LED_CONN")
place_c("Tempo ADC Filter Cap", "100nF", 158.0, 294.0, "ADC_TEMPO", "DGND", "X7R")

j5_ref = next_ref("J")
place_sym("Connector_Generic:Conn_01x04", j5_ref, "UI_RHYTHM_SW", 184.0, 294.0, pins=["1", "2", "3", "4"], footprint="Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical")
wire_pins("Connector_Generic:Conn_01x04", 1, 184.0, 294.0, {"1": "+3.3V_DIG", "2": "ADC_RHYTHM", "3": "DGND", "4": "MAT_C4"})
bom_records.append((j5_ref, "UI Header 1x04 (Rhythm Sel + Col4)", "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", "UI Panel Rhythm Selector & Matrix C4", "3V3, ADC_RHYTHM, DGND, MAT_C4"))
place_c("Rhythm ADC Filter Cap", "100nF", 204.0, 294.0, "ADC_RHYTHM", "DGND", "X7R")

j6_ref = next_ref("J")
place_sym("Connector_Generic:Conn_01x08", j6_ref, "UI_MATRIX_R0_C3", 232.0, 288.0, pins=["1", "2", "3", "4", "5", "6", "7", "8"], footprint="Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical")
wire_pins("Connector_Generic:Conn_01x08", 1, 232.0, 288.0, {"1": "MAT_R0", "2": "MAT_R1", "3": "MAT_R2", "4": "MAT_R3", "5": "MAT_C0", "6": "MAT_C1", "7": "MAT_C2", "8": "MAT_C3"})
bom_records.append((j6_ref, "UI Header 1x08 (5x4 Matrix R0..R3, C0..C3)", "Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical", "UI Panel Key Matrix Header", "MAT_R0..3, MAT_C0..3"))

# --- ZONE 4: Analog Summing Mixer, 1/4" Line Out, NJM4556A HP, PAM8302A Speaker ---
add_text("ANALOG OUTPUT STAGE (D1/D7): V_REF (+6V), AC SUMMING MIXER, LINE OUT, NJM4556A HP & PAM8302A SPK", 268.0, 128.0, 2.0)

# U10 TL072 (+12V_ANA / AGND) — Unit 1 = VREF Buffer, Unit 2 = Inverting Summer, Unit 3 = Power
place_r("VREF Top Divider", "10k 1%", 274.0, 152.0, "+12V_ANA", "VREF_DIV")
place_r("VREF Bot Divider", "10k 1%", 274.0, 164.0, "VREF_DIV", "AGND")
place_c_pol("VREF Filter Cap >=25V", "10uF", 292.0, 154.0, "VREF_DIV", "AGND")
place_c("VREF HF Filter Cap", "100nF", 306.0, 154.0, "VREF_DIV", "AGND", "X7R >=25V")

u10_ref = next_ref("U")
place_sym("Amplifier_Operational:TL072", u10_ref, "TL072", 328.0, 156.0, unit=1, pins=["1", "2", "3"], footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm")
wire_pins("Amplifier_Operational:TL072", 1, 328.0, 156.0, {"3": "VREF_DIV", "2": "V_REF", "1": "V_REF"})

place_sym("Amplifier_Operational:TL072", u10_ref, "TL072", 328.0, 186.0, unit=2, pins=["5", "6", "7"], footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm")
wire_pins("Amplifier_Operational:TL072", 2, 328.0, 186.0, {"5": "BLEND_BIAS", "6": "U1B_OUT", "7": "U1B_OUT"})

place_sym("Amplifier_Operational:TL072", u10_ref, "TL072", 328.0, 214.0, unit=3, pins=["4", "8"], footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm")
wire_pins("Amplifier_Operational:TL072", 3, 328.0, 214.0, {"8": "+12V_ANA", "4": "AGND"})
bom_records.append((u10_ref, "TL072CDR", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "V_REF (+6V) & Non-Inv Blend Unity Buffer", "50kB crossfade + unity buffer verified in ngspice"))

place_c("TL072 Local Bypass HF", "100nF", 350.0, 214.0, "+12V_ANA", "AGND", "X7R >=25V")
place_c_pol("TL072 Local Bulk >=25V", "10uF", 364.0, 214.0, "+12V_ANA", "AGND")

# Bass & Drum AC-coupled into 50kB passive crossfade BLEND pot (RV1 on UI Panel) -> U10B unity buffer
place_r("BASS_OUT Bleed", "100k", 274.0, 184.0, "BASS_OUT", "AGND")
ref_counters["C"] = ref_counters.get("C", 0) + 1  # Keep C25..C36 RefDes/UUID lock after retiring C24
ref_counters["R"] = ref_counters.get("R", 0) + 1  # Keep R23..R37 RefDes/UUID lock after retiring R22

place_r("DRUM_OUT Bleed", "100k", 274.0, 200.0, "DRUM_OUT", "AGND")
place_r("BLEND_WIPER Anti-Float Bleed", "1M", 288.0, 204.0, "BLEND_WIPER", "AGND")
place_c_pol("Blend Buffer Input Coupling >=25V", "10uF", 304.0, 204.0, "BLEND_BIAS", "BLEND_WIPER", rot=270)
place_r("Blend Non-Inv Bias to V_REF", "100k 1%", 320.0, 204.0, "BLEND_BIAS", "V_REF")
ref_counters["R"] = ref_counters.get("R", 0) + 1  # Keep R27..R37 RefDes/UUID lock after retiring R26

# Post-mixer AC coupling + bleed (OUTPUT pot RV2 relocated to Top-Panel UI PCB via J12)
place_c_pol("Mixer Out Coupling >=25V", "10uF", 374.0, 186.0, "U1B_OUT", "MVOL_TOP", rot=270)
place_r("Mixer Out Bleed", "100k", 390.0, 186.0, "MVOL_TOP", "AGND")

# 1/4" Line Out (J9 — Neutrik NMJ4HCD2 Mono TS Switched Jack)
place_r("Line Out Series R", "1k", 434.0, 162.0, "V_SUM", "LINE_OUT_TIP")
place_r("Line Out Bleed", "100k", 450.0, 162.0, "LINE_OUT_TIP", "AGND")
j10_ref = next_ref("J")
place_sym("Connector_Audio:AudioJack2_Switch", j10_ref, "LINE_OUT_1_4_MONO", 472.0, 162.0, pins=["S", "SN", "T", "TN"], footprint="Connector_Audio:Jack_6.35mm_Neutrik_NMJ4HCD2_Horizontal")
wire_pins("Connector_Audio:AudioJack2_Switch", 1, 472.0, 162.0, {"T": "LINE_OUT_TIP", "TN": "AGND", "S": "AGND", "SN": None})
bom_records.append((j10_ref, "Neutrik NMJ4HCD2 (1/4in Mono TS)", "Connector_Audio:Jack_6.35mm_Neutrik_NMJ4HCD2_Horizontal", "1/4in Mono Line Output", "T=LINE_OUT_TIP, TN/S=AGND, SN=NC"))

# U11 NJM4556A Dual-Mono Headphone Amp (AC-coupled + V_REF biased, 220uF + 15R + 10k bleed)
place_c_pol("HP Input Coupling >=25V", "10uF", 386.0, 228.0, "HP_IN_BIAS", "V_SUM", rot=270)
place_r("HP Bias to V_REF", "100k", 404.0, 228.0, "HP_IN_BIAS", "V_REF")

u11_ref = next_ref("U")
place_sym("Amplifier_Operational:NJM4556A", u11_ref, "NJM4556A", 428.0, 222.0, unit=1, pins=["1", "2", "3"], footprint="Package_DIP:DIP-8_W7.62mm")
wire_pins("Amplifier_Operational:NJM4556A", 1, 428.0, 222.0, {"3": "HP_IN_BIAS", "2": "HP_L_AMP", "1": "HP_L_AMP"})

place_sym("Amplifier_Operational:NJM4556A", u11_ref, "NJM4556A", 428.0, 246.0, unit=2, pins=["5", "6", "7"], footprint="Package_DIP:DIP-8_W7.62mm")
wire_pins("Amplifier_Operational:NJM4556A", 2, 428.0, 246.0, {"5": "HP_IN_BIAS", "6": "HP_R_AMP", "7": "HP_R_AMP"})

place_sym("Amplifier_Operational:NJM4556A", u11_ref, "NJM4556A", 428.0, 268.0, unit=3, pins=["4", "8"], footprint="Package_DIP:DIP-8_W7.62mm")
wire_pins("Amplifier_Operational:NJM4556A", 3, 428.0, 268.0, {"8": "+12V_ANA", "4": "AGND"})
bom_records.append((u11_ref, "NJM4556AD", "Package_DIP:DIP-8_W7.62mm", "Dual-Mono Headphone Amp (DIP-8 700mW thermal margin)", "D1/D7 fix verified in ngspice"))
place_c("NJM4556A Bypass HF", "100nF", 450.0, 268.0, "+12V_ANA", "AGND", "X7R >=25V")
place_c_pol("NJM4556A Bulk >=25V", "10uF", 464.0, 268.0, "+12V_ANA", "AGND")

place_c_pol("HP Left Out Coupling >=25V", "220uF", 454.0, 222.0, "HP_L_AMP", "HP_L_CAP", rot=270)
place_r("HP Left Build-out R (D7)", "15R", 470.0, 222.0, "HP_L_CAP", "HP_L_JACK")
place_r("HP Left Anti-Pop Bleed (D7)", "10k", 484.0, 222.0, "HP_L_JACK", "AGND")

place_c_pol("HP Right Out Coupling >=25V", "220uF", 454.0, 244.0, "HP_R_AMP", "HP_R_CAP", rot=270)
place_r("HP Right Build-out R (D7)", "15R", 470.0, 244.0, "HP_R_CAP", "HP_R_JACK")
place_r("HP Right Anti-Pop Bleed (D7)", "10k", 484.0, 244.0, "HP_R_JACK", "AGND")

# Single unified 3.5mm Stereo HP Jack w/ Isolated SPDT Detect (Same Sky SJ-3566AN -> 4-5 closes on plug)
j11_ref = next_ref("J")
place_sym("MT40_Local:AudioJack3_IsolatedSPDT", j11_ref, "SJ-3566AN", 506.0, 234.0, pins=["1", "2", "3", "4", "5", "6"], footprint="MT40:Jack_3.5mm_SameSky_SJ-3566AN")
wire_pins("MT40_Local:AudioJack3_IsolatedSPDT", 1, 506.0, 234.0, {"1": "AGND", "2": "HP_L_JACK", "3": "HP_R_JACK", "4": "SPK_SD_N", "5": "DGND", "6": None})
bom_records.append((j11_ref, "Same Sky SJ-3566AN (HP + Isolated SPDT)", "MT40:Jack_3.5mm_SameSky_SJ-3566AN", "Dual-Mono HP Output + Isolated Speaker Auto-Mute", "1=AGND, 2=HP_L, 3=HP_R, 4=SPK_SD_N, 5=DGND, 6=NC"))

# U12 PAM8302A Speaker Amp (1.0uF X7R input caps, 22k/10k divider, 10uF+1uF VDD bypass)
place_r("Speaker Divider Top", "22k", 386.0, 294.0, "V_SUM", "SPK_DIV")
place_r("Speaker Divider Bot", "10k", 386.0, 304.0, "SPK_DIV", "AGND")
place_c("PAM8302 IN+ Coupling (M3/D7)", "1.0uF", 404.0, 294.0, "SPK_DIV", "PAM_INP", "X7R 50V")
place_c("PAM8302 IN- Coupling (M3/D7)", "1.0uF", 404.0, 304.0, "AGND", "PAM_INM", "X7R 50V")
place_r("PAM8302 ~SD Pull-Up (Default On)", "100k", 404.0, 314.0, "+5V_MAIN", "SPK_SD_N")

u12_ref = next_ref("U")
place_sym("Amplifier_Audio:PAM8302AAD", u12_ref, "PAM8302AAD", 434.0, 304.0, pins=["1", "2", "3", "4", "5", "6", "7", "8"], footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm")
wire_pins(
    "Amplifier_Audio:PAM8302AAD",
    1,
    434.0,
    304.0,
    {"1": "SPK_SD_N", "2": None, "3": "PAM_INP", "4": "PAM_INM", "5": "SPK_OUT_P", "6": "+5V_MAIN", "7": "DGND", "8": "SPK_OUT_N"},
)
bom_records.append((u12_ref, "PAM8302AADCR", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "2.5W Class-D 50mm Speaker Amp (1.0uF inputs)", "M3/D7 fix verified"))
place_c("PAM8302 VDD Bulk", "10uF", 460.0, 290.0, "+5V_MAIN", "DGND", "X7R >=10V")
place_c("PAM8302 VDD HF Decoupling", "1.0uF", 474.0, 290.0, "+5V_MAIN", "DGND", "X7R 50V")

j12_ref = next_ref("J")
place_sym("Connector_Generic:Conn_01x02", j12_ref, "SPK_50MM_8OHM", 474.0, 308.0, pins=["1", "2"], footprint="Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical")
wire_pins("Connector_Generic:Conn_01x02", 1, 474.0, 308.0, {"1": "SPK_OUT_P", "2": "SPK_OUT_N"})
bom_records.append((j12_ref, "JST-PH 2-pin Speaker Header", "Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical", "50mm Internal Speaker Connector", "1=SPK_OUT_P, 2=SPK_OUT_N"))

# Shielded 6-pin UI Panel Analog Blend/Output Header (J12 -> UI Panel J4: RV1 50kB Blend & RV2 10kA Output)
j13_ref = next_ref("J")
place_sym("Connector_Generic:Conn_01x06", j13_ref, "UI_ANALOG_VOLS", 406.0, 186.0, pins=["1", "2", "3", "4", "5", "6"], footprint="Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical")
wire_pins("Connector_Generic:Conn_01x06", 1, 406.0, 186.0, {"1": "BASS_OUT", "2": "BLEND_WIPER", "3": "DRUM_OUT", "4": "AGND", "5": "MVOL_TOP", "6": "V_SUM"})
bom_records.append((j13_ref, "UI Header 1x06 (Analog Blend + Output)", "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical", "UI Panel Co-Planar Blend/Output Pots Header", "1=BASS_OUT, 2=BLEND_WIPER, 3=DRUM_OUT, 4=AGND, 5=MVOL_TOP, 6=V_SUM"))

# ==============================================================================
# 4. EMIT .kicad_sch AND REFDES_MAP.md
# ==============================================================================

sch_content = (
    f'(kicad_sch\n'
    f'\t(version 20250610)\n'
    f'\t(generator "eeschema")\n'
    f'\t(generator_version "10.0")\n'
    f'\t(uuid "{ROOT_UUID}")\n'
    f'\t(paper "A2")\n'
    f'\t(title_block\n'
    f'\t\t(title "Seadubs MT-40 ESP32-S3 Baseboard (Rev 1)")\n'
    f'\t\t(rev "1.0")\n'
    f'\t\t(comment 1 "D1: AC-coupled U1B & NJM4556A; D3: L78M12; D4: USB-C Flash + USB-A Host")\n'
    f'\t\t(comment 2 "D7: CA-033 MIDI Out, PAM8302A 1.0uF, NJM4556A 220uF+15R+10k, non-V ESP32-S3")\n'
    f'\t)\n'
    f'{LIB_SYMBOLS_BLOCK}\n'
    + "\n".join(elements)
    + f'\n\t(sheet_instances\n\t\t(path "/"\n\t\t\t(page "1")\n\t\t)\n\t)\n'
    f'\t(embedded_fonts no)\n'
    f')\n'
)

OUT_SCH.write_text(sch_content, encoding="utf-8")

map_lines = [
    "# ESP32-S3 Baseboard Reference Designator Map (`MT40_Baseboard.kicad_sch`)",
    "",
    "| RefDes | Value / MPN | Footprint | Circuit Role | Connected Nets |",
    "| :--- | :--- | :--- | :--- | :--- |",
]
for ref, val, fp, role, nets in bom_records:
    map_lines.append(f"| `{ref}` | `{val}` | `{fp}` | {role} | `{nets}` |")
OUT_REFMAP.write_text("\n".join(map_lines) + "\n", encoding="utf-8")

print(f"Generated {OUT_SCH} ({len(bom_records)} BOM components)")
print(f"Generated {OUT_REFMAP}")
