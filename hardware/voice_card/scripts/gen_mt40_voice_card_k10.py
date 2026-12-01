"""Generate native KiCad 10 Rev 1 MT40_Analog_Voice_Card.kicad_sch from vetted symbols.

Applies locked Phase 0 Kaizen decisions (D2, D5, D7):
  - D2: 74xx:74AHCT541 (TSSOP-20) buffering all 7 IDC logic lines (including BASS_PITCH).
  - D5: R_LPF_BIAS = 100k (fixes C3); Kick 68nF C0G (~59.2 Hz) + R_MK = 68k;
        biased CE noise VCAs + AC-coupled 2-pole HP/BP filters; R_N1 = 68k avalanche;
        local decoupling on TL074 and 74AHCT541.
  - D7: Polarized >=25V electrolytics (Device:C_Polarized) oriented + to higher DC node;
        C0G/NP0 ceramics on filter/resonator caps.

Also generates hardware/voice_card/REFDES_MAP.md mapping sequential KiCad refdes
(R1..Rn, C1..Cn, D1..D4, Q1..Q7, U1..U2, J1) to circuit roles.
"""

from __future__ import annotations

import json
import math
import pathlib
import re
import sys
import uuid

KICAD_SYM_DIR = pathlib.Path(r"C:\Program Files\KiCad\10.0\share\kicad\symbols")
OUT_DIR = pathlib.Path(__file__).resolve().parent.parent
OUT_SCH = OUT_DIR / "MT40_Analog_Voice_Card.kicad_sch"
OUT_REFMAP = OUT_DIR / "REFDES_MAP.md"
UUID_LOCK_PATH = pathlib.Path(__file__).resolve().parent / "symbol_uuids.json"
UUID_LOCK = json.loads(UUID_LOCK_PATH.read_text(encoding="utf-8"))

ROOT_UUID = UUID_LOCK["root_uuid"]


def sym_uid(ref: str, unit: int) -> str:
    return UUID_LOCK["symbols"].get(f"{ref}:{unit}") or str(
        uuid.uuid5(uuid.NAMESPACE_DNS, f"mt40.voice_card.{ref}.{unit}")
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


def load_vetted_symbol(lib_name: str, sym_name: str) -> tuple[str, dict[int, dict[str, tuple[float, float]]]]:
    lib_file = KICAD_SYM_DIR / f"{lib_name}.kicad_sym"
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

    return sexp, pin_coords


VETTED_SPECS = [
    ("Device", "R"),
    ("Device", "C"),
    ("Device", "C_Polarized"),
    ("Device", "D"),
    ("Transistor_BJT", "Q_NPN_BEC"),
    ("Amplifier_Operational", "TL074"),
    ("74xx", "74AHCT541"),
    ("Connector_Generic", "Conn_02x08_Odd_Even"),
    ("power", "PWR_FLAG"),
]

LIB_DATA: dict[str, tuple[str, dict[int, dict[str, tuple[float, float]]]]] = {}
for _lib, _sym in VETTED_SPECS:
    LIB_DATA[f"{_lib}:{_sym}"] = load_vetted_symbol(_lib, _sym)

LIB_SYMBOLS_BLOCK = (
    "\t(lib_symbols\n\t\t"
    + "\n\t\t".join(LIB_DATA[f"{l}:{s}"][0] for l, s in VETTED_SPECS)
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


def pin_world_pos(lib_id: str, unit: int, pin_num: str, x0: float, y0: float, rot: int) -> tuple[float, float]:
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
    elements.append(
        f'\t(label "{name}"\n'
        f'\t\t(at {x:.4f} {y:.4f} {rot})\n'
        f'\t\t(fields_autoplaced yes)\n'
        f'\t\t(effects (font (size 1.27 1.27)))\n'
        f'\t\t(uuid "{uid()}")\n'
        f'\t)'
    )


def add_no_connect(x: float, y: float) -> None:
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
        f'\t\t\t(project "MT40_Analog_Voice_Card"\n'
        f'\t\t\t\t(path "/{ROOT_UUID}" (reference "{ref}") (unit {unit}))\n'
        f'\t\t\t)\n'
        f'\t\t)\n'
        f'\t)'
    )


def place_r(role: str, val: str, x: float, y: float, net1: str, net2: str, rot: int = 0, exclude_sim: str = "no") -> str:
    ref = next_ref("R")
    fp = "Resistor_SMD:R_0805_2012Metric"
    place_sym("Device:R", ref, val, x, y, rot=rot, pins=["1", "2"], footprint=fp, exclude_sim=exclude_sim)
    p1x, p1y = pin_world_pos("Device:R", 1, "1", x, y, rot)
    p2x, p2y = pin_world_pos("Device:R", 1, "2", x, y, rot)
    add_label(net1, p1x, p1y, 180 if rot == 90 else 0)
    add_label(net2, p2x, p2y, 0)
    bom_records.append((ref, val, fp, role, f"{net1} <-> {net2}"))
    return ref


def place_c(
    role: str,
    val: str,
    x: float,
    y: float,
    net1: str,
    net2: str,
    rot: int = 0,
    polarized: bool = False,
    spice_val: str | None = None,
    exclude_sim: str = "no",
    fp: str | None = None,
    ref_override: str | None = None,
) -> str:
    ref = ref_override or next_ref("C")
    lib_id = "Device:C_Polarized" if polarized else "Device:C"
    if fp is None:
        if polarized:
            # Nichicon UWT: 10u/25V (35V UWT1V100MCL1GB) = Ø5x5.4mm; 1u/25V (50V UWT1H010MCL1GB) & 2.2u/25V (50V UWT1H2R2MCL1GB) = Ø4x5.4mm
            if val.startswith("10u"):
                fp = "Capacitor_SMD:CP_Elec_5x5.4"
            else:
                fp = "Capacitor_SMD:CP_Elec_4x5.4"
        else:
            fp = "Capacitor_SMD:C_0805_2012Metric"
    extra = None
    if spice_val:
        extra = {"Sim.Device": "C", "Sim.Params": f"c={spice_val}"}
    elif polarized:
        # Strip rating suffix like "10u/25V" -> "10u" for SPICE
        extra = {"Sim.Device": "C", "Sim.Params": f"c={val.split('/')[0]}"}
    place_sym(lib_id, ref, val, x, y, rot=rot, pins=["1", "2"], footprint=fp, exclude_sim=exclude_sim, extra_props=extra)
    p1x, p1y = pin_world_pos(lib_id, 1, "1", x, y, rot)
    p2x, p2y = pin_world_pos(lib_id, 1, "2", x, y, rot)
    add_label(net1, p1x, p1y, 180 if rot == 90 else 0)
    add_label(net2, p2x, p2y, 0)
    pol_note = f"+:{net1} / -:{net2}" if polarized else f"{net1} <-> {net2}"
    bom_records.append((ref, val, fp, role, pol_note))
    return ref


def place_d(role: str, val: str, x: float, y: float, net_a: str, net_k: str, exclude_sim: str = "no") -> str:
    ref = next_ref("D")
    fp = "Diode_SMD:D_SOD-123"
    place_sym(
        "Device:D",
        ref,
        val,
        x,
        y,
        rot=180,
        pins=["1", "2"],
        footprint=fp,
        exclude_sim=exclude_sim,
        extra_props={"Sim.Device": "D", "Sim.Pins": "2=A 1=K"},
    )
    pkx, pky = pin_world_pos("Device:D", 1, "1", x, y, 180)
    pax, pay = pin_world_pos("Device:D", 1, "2", x, y, 180)
    add_label(net_a, pax, pay, 180)
    add_label(net_k, pkx, pky, 0)
    bom_records.append((ref, val, fp, role, f"A:{net_a} -> K:{net_k}"))
    return ref


def place_q(role: str, val: str, x: float, y: float, net_b: str, net_e: str, net_c: str | None, exclude_sim: str = "no") -> str:
    ref = next_ref("Q")
    fp = "Package_TO_SOT_SMD:SOT-23"
    place_sym(
        "Transistor_BJT:Q_NPN_BEC",
        ref,
        val,
        x,
        y,
        rot=0,
        pins=["1", "2", "3"],
        footprint=fp,
        exclude_sim=exclude_sim,
        extra_props={"Sim.Device": "NPN", "Sim.Type": "GUMMELPOON", "Sim.Name": "Q2N3904", "Sim.Pins": "3=C 1=B 2=E"},
    )
    pbx, pby = pin_world_pos("Transistor_BJT:Q_NPN_BEC", 1, "1", x, y, 0)
    pex, pey = pin_world_pos("Transistor_BJT:Q_NPN_BEC", 1, "2", x, y, 0)
    pcx, pcy = pin_world_pos("Transistor_BJT:Q_NPN_BEC", 1, "3", x, y, 0)
    add_label(net_b, pbx, pby, 180)
    add_label(net_e, pex, pey, 0)
    if net_c is None:
        add_no_connect(pcx, pcy)
    else:
        add_label(net_c, pcx, pcy, 0)
    bom_records.append((ref, val, fp, role, f"B:{net_b}, E:{net_e}, C:{net_c or 'NC'}"))
    return ref


def place_opamp(role: str, unit: int, x: float, y: float, net_p: str, net_m: str, net_out: str) -> None:
    pin_map = {1: ("3", "2", "1"), 2: ("5", "6", "7"), 3: ("10", "9", "8"), 4: ("12", "13", "14")}
    p_p, p_m, p_o = pin_map[unit]
    place_sym(
        "Amplifier_Operational:TL074",
        "U1",
        "TL074",
        x,
        y,
        unit=unit,
        pins=[p_p, p_m, p_o],
        footprint="Package_SO:SOIC-14_3.9x8.7mm_P1.27mm",
    )
    px, py = pin_world_pos("Amplifier_Operational:TL074", unit, p_p, x, y, 0)
    mx, my = pin_world_pos("Amplifier_Operational:TL074", unit, p_m, x, y, 0)
    ox, oy = pin_world_pos("Amplifier_Operational:TL074", unit, p_o, x, y, 0)
    add_label(net_p, px, py, 180)
    add_label(net_m, mx, my, 180)
    add_label(net_out, ox, oy, 0)
    bom_records.append((f"U1 (unit {unit})", "TL074", "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm", role, f"+:{net_p}, -:{net_m}, OUT:{net_out}"))


# ==============================================================================
# 3. PLACE REV 1 CIRCUIT BLOCKS ON A3 SHEET (420 x 297 mm)
# ==============================================================================

add_text(
    "SEADUBS MT-40 ANALOG VOICE CARD — REV 1 AUDITED (D2: SN74AHCT541, D5: R_LPF_BIAS + 68nF Kick + Biased Noise VCAs, D7: C0G/25V Caps)",
    12.70,
    12.70,
    size=1.5,
)

# --- BLOCK 1: 16-PIN IDC BRIDGE & SN74AHCT541 BUFFER ---
add_text("1. 16-PIN IDC BRIDGE & SN74AHCT541 BUFFER (Excluded from SPICE)", 20.32, 25.40)
place_sym(
    "Connector_Generic:Conn_02x08_Odd_Even",
    "J1",
    "IDC_16P",
    38.10,
    55.88,
    pins=[str(i) for i in range(1, 17)],
    footprint="Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical",
    exclude_sim="yes",
    ref_offset=(0.0, -12.70),
    val_offset=(0.0, 15.24),
)
bom_records.append(("J1", "IDC_16P", "Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical", "16-Pin IDC Bridge", "Baseboard interconnect"))

idc_nets = [
    ("+12V_ANA", "+12V_ANA"),
    ("AGND", "AGND"),
    ("+5V", "BASS_PITCH_RAW"),
    ("BASS_TRIG_RAW", "BASS_DECAY_RAW"),
    ("KICK_RAW", "SNARE_RAW"),
    ("HAT_RAW", "CYM_RAW"),
    ("BASS_OUT", "DRUM_OUT"),
    ("AGND", "AGND"),
]
for idx, (nl, nr) in enumerate(idc_nets):
    ox, oy = pin_world_pos("Connector_Generic:Conn_02x08_Odd_Even", 1, str(2 * idx + 1), 38.10, 55.88, 0)
    ex, ey = pin_world_pos("Connector_Generic:Conn_02x08_Odd_Even", 1, str(2 * idx + 2), 38.10, 55.88, 0)
    add_label(nl, ox, oy, 180)
    add_label(nr, ex, ey, 0)

for idx, (pwr_net, px, py) in enumerate([("+12V_ANA", 20.32, 40.64), ("+5V", 20.32, 45.72), ("AGND", 20.32, 50.80)], start=1):
    place_sym("power:PWR_FLAG", f"#FLG0{idx}", "PWR_FLAG", px, py, pins=["1"], exclude_sim="yes", in_bom="no", on_board="no")
    add_label(pwr_net, px, py, 0)

# U2: SN74AHCT541 (TSSOP-20) — 8-channel 3.3V-to-5V TTL-input buffer (TI SN74AHCT541.pdf Table 3-1)
u2_x, u2_y = 86.36, 58.42
u2_fp = "Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm"
place_sym(
    "74xx:74AHCT541",
    "U2",
    "SN74AHCT541",
    u2_x,
    u2_y,
    unit=1,
    pins=[str(i) for i in range(1, 21)],
    footprint=u2_fp,
    exclude_sim="yes",
    ref_offset=(0.0, -24.13),
    val_offset=(0.0, 24.13),
)
bom_records.append(("U2", "SN74AHCT541", u2_fp, "3.3V->5V Octal Buffer (VIH>=2.0V)", "Buffers 7 IDC lines; A8->AGND, Y8->NC"))

u2_nets = {
    "1": ("AGND", 180),           # OE1
    "2": ("BASS_PITCH_RAW", 180), # A1 -> Y1
    "3": ("BASS_TRIG_RAW", 180),  # A2 -> Y2
    "4": ("BASS_DECAY_RAW", 180), # A3 -> Y3
    "5": ("KICK_RAW", 180),       # A4 -> Y4
    "6": ("SNARE_RAW", 180),      # A5 -> Y5
    "7": ("HAT_RAW", 180),        # A6 -> Y6
    "8": ("CYM_RAW", 180),        # A7 -> Y7
    "9": ("AGND", 180),           # A8 unused -> GND (TI Sec 7.2.1)
    "10": ("AGND", 270),          # GND
    "11": (None, 0),              # Y8 unused -> NC
    "12": ("TRIG_CYM", 0),        # Y7
    "13": ("TRIG_HAT", 0),        # Y6
    "14": ("TRIG_SNARE", 0),      # Y5
    "15": ("TRIG_KICK", 0),       # Y4
    "16": ("BASS_SHORT", 0),      # Y3
    "17": ("BASS_TRIG", 0),       # Y2
    "18": ("BASS_PITCH", 0),      # Y1
    "19": ("AGND", 180),          # OE2
    "20": ("+5V", 90),            # VCC
}
for pnum, (net_name, lrot) in u2_nets.items():
    px, py = pin_world_pos("74xx:74AHCT541", 1, pnum, u2_x, u2_y, 0)
    if net_name is None:
        add_no_connect(px, py)
    else:
        add_label(net_name, px, py, lrot)

place_c("U2 +5V decoupling", "100n", 111.76, 48.26, "+5V", "AGND", exclude_sim="yes")

# --- BLOCK 2: POWER, DECOUPLING & V_REF (+6.0V) ---
add_text("2. V_REF (+6.0V) & TL074 POWER / DECOUPLING", 132.08, 25.40)
place_r("VREF top divider", "10k", 137.16, 43.18, "+12V_ANA", "VREF_RAW")
place_r("VREF bottom divider", "10k", 137.16, 58.42, "VREF_RAW", "AGND")
place_c("VREF filter cap (+ to VREF_RAW)", "10u/25V", 152.40, 58.42, "VREF_RAW", "AGND", polarized=True)
place_opamp("VREF virtual ground buffer", 1, 177.80, 50.80, "VREF_RAW", "VREF", "VREF")
place_sym(
    "Amplifier_Operational:TL074",
    "U1",
    "TL074",
    203.20,
    50.80,
    unit=5,
    pins=["4", "11"],
    footprint="Package_SO:SOIC-14_3.9x8.7mm_P1.27mm",
)
vpx, vpy = pin_world_pos("Amplifier_Operational:TL074", 5, "4", 203.20, 50.80, 0)
vmx, vmy = pin_world_pos("Amplifier_Operational:TL074", 5, "11", 203.20, 50.80, 0)
add_label("+12V_ANA", vpx, vpy, 90)
add_label("AGND", vmx, vmy, 270)
place_c("U1 +12V_ANA HF decoupling", "100n", 218.44, 50.80, "+12V_ANA", "AGND")
place_c("U1 +12V_ANA bulk cap (+ to +12V_ANA)", "10u/25V", 231.14, 50.80, "+12V_ANA", "AGND", polarized=True)

# --- BLOCK 3: ANALOG BASS VOICE ---
add_text("3. MT-40 ANALOG BASS VOICE (Dual-Decay + Q1 VCA + R_LPF_BIAS + 232Hz Sallen-Key LPF)", 246.38, 25.40)
place_d("Bass env diode", "1N4148", 256.54, 43.18, "BASS_TRIG", "B_ENV_IN")
place_r("Bass env charge", "1k", 274.32, 43.18, "B_ENV_IN", "V_ENV", rot=90)
place_c("Bass env cap (+ to V_ENV)", "2.2u/25V", 289.56, 55.88, "V_ENV", "AGND", polarized=True)
place_r("Bass long decay", "220k", 302.26, 55.88, "V_ENV", "AGND")
place_r("Bass short decay", "47k", 314.96, 48.26, "V_ENV", "Q2_C")
place_r("Bass short gate R", "10k", 302.26, 68.58, "BASS_SHORT", "Q2_B", rot=90)
place_q("Bass short clamp NPN", "MMBT3904", 320.04, 68.58, "Q2_B", "AGND", "Q2_C")

place_r("Bass VCA pullup", "10k", 337.82, 48.26, "V_ENV", "Q1_C")
place_r("Bass pitch base R", "47k", 325.12, 81.28, "BASS_PITCH", "Q1_B", rot=90)
place_q("Bass VCA NPN", "MMBT3904", 342.90, 68.58, "Q1_B", "AGND", "Q1_C")
place_c("Bass VCA AC coupling A (C0G)", "100n", 355.60, 58.42, "Q1_C", "LPF_IN", rot=90, fp="Capacitor_SMD:C_1206_3216Metric")
place_c("Bass VCA AC coupling B (C0G, parallel 200nF)", "100n", 355.60, 48.26, "Q1_C", "LPF_IN", rot=90, fp="Capacitor_SMD:C_1206_3216Metric", ref_override="C29")

# Sallen-Key LPF (U1B) + R_LPF_BIAS fix (C3)
place_r("Bass LPF DC bias to VREF (C3 fix)", "100k", 254.00, 109.22, "LPF_IN", "VREF")
place_r("Bass LPF R1", "10k", 269.24, 96.52, "LPF_IN", "LPF_N1", rot=90)
place_r("Bass LPF R2", "10k", 289.56, 96.52, "LPF_N1", "LPF_N2", rot=90)
place_c("Bass LPF C1 (C0G)", "100n", 279.40, 83.82, "LPF_N1", "BASS_FILT", rot=90, fp="Capacitor_SMD:C_1206_3216Metric")
place_c("Bass LPF C2 (C0G)", "47n", 299.72, 109.22, "LPF_N2", "VREF", fp="Capacitor_SMD:C_1206_3216Metric")
place_opamp("Bass Sallen-Key LPF", 2, 325.12, 99.06, "LPF_N2", "BASS_FILT", "BASS_FILT")
place_c("Bass out DC block (+ to BASS_FILT)", "10u/25V", 350.52, 99.06, "BASS_FILT", "BASS_AC", rot=90, polarized=True)
place_r("Bass out series R", "1k", 368.30, 99.06, "BASS_AC", "BASS_OUT", rot=90)
place_r("Bass out DC bleed", "100k", 383.54, 109.22, "BASS_OUT", "AGND")

# --- BLOCK 4: TWIN-T KICK RESONATOR (~59.2 Hz, M1 fixed) ---
add_text("4. BRIDGED-T KICK RESONATOR (~59.2 Hz via 68nF C0G, U1C)", 20.32, 114.30)
place_c("Kick trig diff cap (C0G)", "10n", 33.02, 134.62, "TRIG_KICK", "K_IN", rot=90)
place_r("Kick trig series R", "10k", 50.80, 134.62, "K_IN", "K_SUM", rot=90)
place_c("Kick tank C1 (C0G, M1 fix)", "68n", 71.12, 127.00, "K_SUM", "K_MID", rot=90, fp="Capacitor_SMD:C_1206_3216Metric")
place_c("Kick tank C2 (C0G, M1 fix)", "68n", 91.44, 127.00, "K_MID", "KICK_OUT", rot=90, fp="Capacitor_SMD:C_1206_3216Metric")
place_r("Kick tank R_T", "3.3k", 81.28, 142.24, "K_MID", "VREF")
place_r("Kick tank R_F", "470k", 81.28, 116.84, "K_SUM", "KICK_OUT", rot=90)
place_opamp("Bridged-T Kick Resonator", 3, 116.84, 134.62, "VREF", "K_SUM", "KICK_OUT")

# --- BLOCK 5: AVALANCHE NOISE GENERATOR ---
add_text("5. AVALANCHE WHITE NOISE GENERATOR (R_N1=68k ~50uA; Exclude Q3/Q4 in SPICE)", 20.32, 175.26)
place_r("Avalanche bias (~50uA)", "68k", 33.02, 193.04, "+12V_ANA", "N_AVAL", exclude_sim="yes")
place_q("Avalanche diode NPN (C=NC)", "MMBT3904", 50.80, 198.12, "AGND", "N_AVAL", None, exclude_sim="yes")
place_c("Avalanche AC coupling (C0G)", "100n", 68.58, 198.12, "N_AVAL", "Q4_B", rot=90, exclude_sim="yes", fp="Capacitor_SMD:C_1206_3216Metric")
place_r("Noise buffer base top", "220k", 83.82, 187.96, "+12V_ANA", "Q4_B", exclude_sim="yes")
place_r("Noise buffer base bot", "33k", 83.82, 208.28, "Q4_B", "AGND", exclude_sim="yes")
place_q("Noise CE buffer NPN", "MMBT3904", 106.68, 198.12, "Q4_B", "Q4_E", "Q4_C", exclude_sim="yes")
place_r("Noise buffer collector R", "10k", 121.92, 187.96, "+12V_ANA", "Q4_C", exclude_sim="yes")
place_r("Noise buffer emitter R", "1k", 121.92, 208.28, "Q4_E", "AGND", exclude_sim="yes")
place_c("NOISE_BUS AC coupling (C0G)", "100n", 139.70, 193.04, "Q4_C", "NOISE_BUS", rot=90, exclude_sim="yes", fp="Capacitor_SMD:C_1206_3216Metric")

# --- BLOCK 6: SNARE, HI-HAT & CYMBAL (Biased CE Noise VCAs + 2-Pole Filters, C7 fixed) ---
def place_noise_voice(title: str, y0: float, pfx: str, c_env: str, r_dec: str, trig_net: str, filter_fn, env_pol: bool = True) -> None:
    add_text(title, 160.02, y0 - 11.43, size=1.5)
    place_d(f"{pfx} env diode", "1N4148", 167.64, y0, trig_net, f"{pfx}_E1")
    place_r(f"{pfx} env attack", "2.2k", 182.88, y0, f"{pfx}_E1", f"{pfx}_ENV", rot=90)
    place_c(f"{pfx} env cap", c_env, 195.58, y0 + 10.16, f"{pfx}_ENV", "AGND", polarized=env_pol)
    place_r(f"{pfx} env decay", r_dec, 208.28, y0 + 10.16, f"{pfx}_ENV", "AGND")
    place_r(f"{pfx} VCA env-to-base bias", "220k", 220.98, y0 + 2.54, f"{pfx}_ENV", f"Q_{pfx}_B")
    place_r(f"{pfx} VCA base-to-GND bias", "100k", 220.98, y0 + 17.78, f"Q_{pfx}_B", "AGND")
    place_c(f"{pfx} noise input cap (C0G)", "100n", 236.22, y0 + 22.86, "NOISE_BUS", f"{pfx}_B1", rot=90, fp="Capacitor_SMD:C_1206_3216Metric")
    place_r(f"{pfx} noise input R", "10k", 251.46, y0 + 22.86, f"{pfx}_B1", f"Q_{pfx}_B", rot=90)
    place_r(f"{pfx} VCA collector load", "10k", 271.78, y0 - 2.54, "+12V_ANA", f"Q_{pfx}_C")
    place_r(f"{pfx} VCA emitter degen", "470", 271.78, y0 + 25.40, f"Q_{pfx}_E", "AGND")
    place_q(f"{pfx} VCA NPN", "MMBT3904", 269.24, y0 + 12.70, f"Q_{pfx}_B", f"Q_{pfx}_E", f"Q_{pfx}_C")
    filter_fn(y0)


def snare_flt(y0: float) -> None:
    place_c("Snare HPF C1 (C0G)", "4.7n", 287.02, y0 + 7.62, "Q_SN_C", "SN_M1", rot=90)
    place_r("Snare HPF R1", "15k", 299.72, y0 + 17.78, "SN_M1", "AGND")
    place_c("Snare HPF C2 (AC iso, C0G)", "4.7n", 312.42, y0 + 7.62, "SN_M1", "SN_M2", rot=90)
    place_r("Snare LPF R2", "4.7k", 327.66, y0 + 7.62, "SN_M2", "SN_OUT", rot=90)
    place_c("Snare LPF C3 (C0G)", "10n", 340.36, y0 + 17.78, "SN_OUT", "AGND")


def hat_flt(y0: float) -> None:
    place_c("Hi-Hat HPF C1 (C0G)", "2.2n", 287.02, y0 + 7.62, "Q_HH_C", "HH_MID", rot=90)
    place_r("Hi-Hat HPF R1", "4.7k", 299.72, y0 + 17.78, "HH_MID", "AGND")
    place_c("Hi-Hat HPF C2 (C0G)", "2.2n", 312.42, y0 + 7.62, "HH_MID", "HH_OUT", rot=90)


def cym_flt(y0: float) -> None:
    place_c("Cymbal HPF C1 (C0G)", "3.3n", 287.02, y0 + 7.62, "Q_CY_C", "CY_MID", rot=90)
    place_r("Cymbal HPF R1", "6.8k", 299.72, y0 + 17.78, "CY_MID", "AGND")
    place_c("Cymbal HPF C2 (C0G)", "3.3n", 312.42, y0 + 7.62, "CY_MID", "CY_OUT", rot=90)


place_noise_voice("6A. SNARE (~120ms, Biased VCA + BPF)", 137.16, "SN", "1u/25V", "120k", "TRIG_SNARE", snare_flt, env_pol=True)
place_noise_voice("6B. HI-HAT (~40ms, Biased VCA + 2P HPF)", 190.50, "HH", "470n", "82k", "TRIG_HAT", hat_flt, env_pol=False)
place_noise_voice("6C. CYMBAL (~400ms, Biased VCA + 2P HPF)", 243.84, "CY", "2.2u/25V", "180k", "TRIG_CYM", cym_flt, env_pol=True)

# --- BLOCK 7: DRUM SUB-MIXER ---
add_text("7. DRUM SUB-MIXER (U1D -> DRUM_OUT, R_MK=68k)", 353.06, 134.62)
place_r("Drum mix Kick (balanced)", "68k", 360.68, 149.86, "KICK_OUT", "DM_SUM", rot=90)
place_r("Drum mix Snare", "33k", 360.68, 160.02, "SN_OUT", "DM_SUM", rot=90)
place_r("Drum mix Hi-Hat", "47k", 360.68, 170.18, "HH_OUT", "DM_SUM", rot=90)
place_r("Drum mix Cymbal", "56k", 360.68, 180.34, "CY_OUT", "DM_SUM", rot=90)
place_r("Drum mix feedback", "22k", 386.08, 149.86, "DM_SUM", "DM_RAW", rot=90)
place_opamp("Drum Sub-Mixer", 4, 386.08, 167.64, "VREF", "DM_SUM", "DM_RAW")
place_c("Drum out DC block (+ to DM_RAW)", "10u/25V", 403.86, 167.64, "DM_RAW", "DRUM_AC", rot=90, polarized=True)
place_r("Drum out series R", "1k", 403.86, 182.88, "DRUM_AC", "DRUM_OUT", rot=90)
place_r("Drum out DC bleed", "100k", 411.48, 195.58, "DRUM_OUT", "AGND")

# ==============================================================================
# 4. WRITE NATIVE KICAD 10.0.5 .KICAD_SCH & REFDES MAP
# ==============================================================================

sch_content = f"""(kicad_sch
\t(version 20250610)
\t(generator "eeschema")
\t(generator_version "10.0")
\t(uuid "{ROOT_UUID}")
\t(paper "A3")
\t(title_block
\t\t(title "Seadubs MT-40 Analog Voice Card (Rev 1 Audited)")
\t\t(rev "1.0")
\t\t(comment 1 "Locked Phase 0 decisions D2/D5/D7 from PLAN.md")
\t)
{LIB_SYMBOLS_BLOCK}
{chr(10).join(elements)}
\t(sheet_instances
\t\t(path "/"
\t\t\t(page "1")
\t\t)
\t)
\t(embedded_fonts no)
)
"""

OUT_SCH.write_text(sch_content, encoding="utf-8")

map_lines = [
    "# MT40 Analog Voice Card (Rev 1) — Reference Designator Map",
    "",
    "Auto-generated by [gen_mt40_voice_card_k10.py](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/voice_card/scripts/gen_mt40_voice_card_k10.py).",
    "",
    "| RefDes | Value | Footprint | Circuit Role | Connections / Polarity |",
    "| :--- | :--- | :--- | :--- | :--- |",
]
for ref, val, fp, role, conn in bom_records:
    map_lines.append(f"| `{ref}` | `{val}` | `{fp}` | {role} | `{conn}` |")
OUT_REFMAP.write_text("\n".join(map_lines) + "\n", encoding="utf-8")

print(f"Generated Rev 1 KiCad 10 schematic: {OUT_SCH} ({len(bom_records)} placements)")
print(f"Generated refdes map: {OUT_REFMAP}")
sys.exit(0)
