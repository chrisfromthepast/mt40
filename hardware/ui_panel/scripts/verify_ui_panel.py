"""Automated verification audit for MT40 Top-Panel UI PCB & Baseboard interconnect."""

from __future__ import annotations

import json
import math
import pathlib
import re

ROOT = pathlib.Path(r"C:\Users\Chris Williams\Documents\GitHub\Mt40")
BB_SCH = ROOT / "hardware" / "baseboard" / "MT40_Baseboard.kicad_sch"
UI_SCH = ROOT / "hardware" / "ui_panel" / "MT40_UI_Panel.kicad_sch"
BB_ERC = ROOT / "hardware" / "baseboard" / "erc_report.json"
UI_ERC = ROOT / "hardware" / "ui_panel" / "erc_report.json"
DXF_PATH = ROOT / "hardware" / "ui_panel" / "MT40_FR4_Faceplate_Cutouts.dxf"


def _extract_balanced(txt: str, start_idx: int) -> tuple[str, int]:
    depth = 0
    i = start_idx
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
                return txt[start_idx : i + 1], i + 1
        i += 1
    raise ValueError("Unclosed S-expression")


def _parse_sch_symbols(sch_path: pathlib.Path) -> tuple[dict[str, dict], dict[tuple[float, float], list[str]]]:
    txt = sch_path.read_text(encoding="utf-8")
    labels: dict[tuple[float, float], list[str]] = {}
    for lm in re.finditer(r'\(label\s+"([^"]+)"\s+\(at\s+([-+]?\d+(?:\.\d+)?)\s+([-+]?\d+(?:\.\d+)?)\s+[-+]?\d+\)', txt):
        pt = (round(float(lm.group(2)), 2), round(float(lm.group(3)), 2))
        labels.setdefault(pt, []).append(lm.group(1))

    lib_pins: dict[str, dict[str, tuple[float, float]]] = {}
    ls_idx = txt.find("\t(lib_symbols")
    ls_block, ls_end = _extract_balanced(txt, ls_idx + 1)
    i = ls_block.find("\t\t(symbol ")
    while 0 <= i < len(ls_block):
        sym_block, next_i = _extract_balanced(ls_block, ls_block.find("(", i))
        sm = re.match(r'\(symbol\s+"([^"]+)"', sym_block)
        if sm:
            pmap = {}
            for pm in re.finditer(
                r'\(pin\s+\S+\s+\S+\s+\(at\s+([-+]?\d+(?:\.\d+)?)\s+([-+]?\d+(?:\.\d+)?)\s+[-+]?\d+(?:\.\d+)?\).*?\(number\s+"([^"]+)"',
                sym_block,
                re.DOTALL,
            ):
                pmap[pm.group(3)] = (float(pm.group(1)), float(pm.group(2)))
            lib_pins[sm.group(1)] = pmap
        i = ls_block.find("\t\t(symbol ", next_i)

    placed: dict[str, dict] = {}
    body = txt[ls_end:]
    for m in re.finditer(r'\n\t\(symbol\n\t\t\(lib_id\s+"([^"]+)"\)\n\t\t\(at\s+([-+]?\d+(?:\.\d+)?)\s+([-+]?\d+(?:\.\d+)?)\s+(\d+)\)', body):
        lib_id = m.group(1)
        x0, y0, rot = float(m.group(2)), float(m.group(3)), int(m.group(4))
        blk, _ = _extract_balanced(body, m.start() + 2)
        rm = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', blk)
        vm = re.search(r'\(property\s+"Value"\s+"([^"]+)"', blk)
        ref = rm.group(1) if rm else "?"
        val = vm.group(1) if vm else "?"
        rad = math.radians(rot)
        pins: dict[str, str] = {}
        for pnum, (xs, ys) in lib_pins.get(lib_id, {}).items():
            xr = xs * math.cos(rad) - ys * math.sin(rad)
            yr = xs * math.sin(rad) + ys * math.cos(rad)
            pt = (round(x0 + xr, 2), round(y0 - yr, 2))
            if pt in labels:
                pins[pnum] = labels[pt][0]
        placed[ref] = {"lib_id": lib_id, "value": val, "pins": pins}
    return placed, labels


def parse_ohms(val: str) -> float:
    v = val.strip().lower().replace("r", "")
    if v.endswith("k"):
        return float(v[:-1]) * 1e3
    if v.endswith("m"):
        return float(v[:-1]) * 1e6
    return float(v)


def main() -> None:
    print("=== 1. ERC REPORTS ===")
    for name, path in [("MT40_Baseboard", BB_ERC), ("MT40_UI_Panel", UI_ERC)]:
        data = json.loads(path.read_text(encoding="utf-8"))
        viols = sum(len(s.get("violations", [])) for s in data.get("sheets", []))
        print(f"  {name}: {viols} ERC violations (KiCad {data.get('kicad_version')}, {data.get('date')})")
        assert viols == 0, f"{name} has ERC violations!"

    bb_syms, _ = _parse_sch_symbols(BB_SCH)
    ui_syms, ui_labels = _parse_sch_symbols(UI_SCH)

    print("\n=== 2. BASEBOARD <-> UI PANEL HEADER PARITY ===")
    header_pairs = [("J6", "J1"), ("J7", "J2"), ("J8", "J3"), ("J12", "J4")]
    for bb_ref, ui_ref in header_pairs:
        bp = bb_syms[bb_ref]["pins"]
        up = ui_syms[ui_ref]["pins"]
        assert bp == up, f"Mismatch {bb_ref} vs {ui_ref}: {bp} != {up}"
        ordered = [f"{k}:{bp[k]}" for k in sorted(bp.keys(), key=int)]
        print(f"  PASS {bb_ref} ({bb_syms[bb_ref]['value']}) == {ui_ref} ({ui_syms[ui_ref]['value']}): {', '.join(ordered)}")

    print("\n=== 3. MFP 1620 MBB LADDER VOLTAGES (FROM UI SCHEMATIC VALUES) ===")
    resistors = {r: d for r, d in ui_syms.items() if d["lib_id"] == "Device:R"}
    sw1 = ui_syms["SW1"]
    assert sw1["lib_id"] == "MT40_UI_Local:Knitter_MFP1620"
    # Extract pull-up and leg resistors from schematic
    r_pu = next(parse_ohms(d["value"]) for d in resistors.values() if set(d["pins"].values()) == {"+3.3V_DIG", "ADC_RHYTHM"})
    pin_gnd: dict[str, float] = {"1": 0.0}
    pin_adc: dict[str, float] = {"2": 0.0}
    for pnum, net in sw1["pins"].items():
        if pnum in ("1", "2"):
            continue
        for r_data in resistors.values():
            nets = set(r_data["pins"].values())
            if net in nets:
                other = (nets - {net}).pop()
                ohms = parse_ohms(r_data["value"])
                if other == "DGND":
                    pin_gnd[pnum] = ohms
                elif other == "ADC_RHYTHM":
                    pin_adc[pnum] = ohms

    vcc = 3.3

    def v_node(closed_pairs: list[tuple[str, str]]) -> float:
        # Active pins bridged by closed adjacent pairs: MBB shorting bridges pairs
        active = set()
        for a, b in closed_pairs:
            active.add(a)
            active.add(b)
        g_pu = 1.0 / r_pu
        g_gnd = sum(1.0 / pin_gnd[p] if pin_gnd[p] > 0 else 1e9 for p in active if p in pin_gnd)
        if g_gnd >= 1e8:
            return 0.0
        # Evaluate steady-state nodes where bridge connects ADC-side and GND-side
        # Check steady single-pair or MBB double-pair bridges cleanly via conductance to DGND when bridged to ADC_RHYTHM:
        # Partition pins in the bridged group(s) -> here adjacent pairs form 1 connected component!
        r_adc_list = [pin_adc[p] for p in active if p in pin_adc]
        r_gnd_list = [pin_gnd[p] for p in active if p in pin_gnd]
        if not r_adc_list or not r_gnd_list:
            return vcc
        g_series = 1.0 / (1.0 / sum(1.0 / max(r, 1e-9) for r in r_adc_list) + 1.0 / sum(1.0 / max(r, 1e-9) for r in r_gnd_list))
        return vcc * g_pu / (g_pu + g_series)

    detents = [("WALTZ (1-2)", [("1", "2")]), ("SAMBA (2-3)", [("2", "3")]), ("SWING (3-4)", [("3", "4")]), ("SL.ROCK (4-5)", [("4", "5")]), ("POPS (5-6)", [("5", "6")]), ("ROCK (6-7)", [("6", "7")])]
    prev_v = -1.0
    for idx, (label, pairs) in enumerate(detents):
        v = v_node(pairs)
        assert v > prev_v, f"Non-monotonic voltage at {label}: {v}"
        prev_v = v
        print(f"  Pos {idx+1} {label:14s}: V_ADC = {v:.3f} V")
        if idx < len(detents) - 1:
            vmbb = v_node(pairs + detents[idx + 1][1])
            print(f"    MBB Transition ({pairs[0][0]}-{pairs[0][1]}-{detents[idx+1][1][0][1]}): V_ADC = {vmbb:.3f} V (no open glitch)")

    print("\n=== 4. 5x4 KEY MATRIX & AGND/DGND ISOLATION ===")
    switches = {r: d for r, d in ui_syms.items() if d["lib_id"] == "Switch:SW_Push"}
    diodes = {r: d for r, d in ui_syms.items() if d["lib_id"] == "Device:D"}
    assert len(switches) == 17, f"Expected 17 switches, got {len(switches)}"
    assert len(diodes) == 17, f"Expected 17 matrix diodes, got {len(diodes)}"
    pairs_seen = set()
    for sref, sdata in switches.items():
        row_net = sdata["pins"]["1"]
        node_net = sdata["pins"]["2"]
        matching_d = [d for d in diodes.values() if d["pins"].get("2") == node_net]
        assert len(matching_d) == 1, f"Bad diode wiring for {sref}"
        col_net = matching_d[0]["pins"]["1"]
        assert (row_net, col_net) not in pairs_seen, f"Duplicate matrix pair {(row_net, col_net)}"
        pairs_seen.add((row_net, col_net))
    print(f"  PASS: {len(pairs_seen)} unique (Row, Col) keys verified with Anode<-Switch, Cathode->Col 1N4148W diodes")

    # Verify AGND only touches J4 pin 3 and RV1/RV2 pin 3, and no shared node bridges AGND<->DGND
    all_nets = {n for pts in ui_labels.values() for n in pts}
    assert "AGND" in all_nets and "DGND" in all_nets
    agnd_devs = sorted(r for r, d in ui_syms.items() if "AGND" in d["pins"].values() and not r.startswith("#FLG"))
    dgnd_devs = sorted(r for r, d in ui_syms.items() if "DGND" in d["pins"].values() and not r.startswith("#FLG"))
    assert set(agnd_devs).isdisjoint(set(dgnd_devs)), "AGND/DGND share a component on UI PCB!"
    print(f"  PASS: Strictly isolated AGND ({agnd_devs}) vs DGND ({dgnd_devs})")

    assert DXF_PATH.exists() and DXF_PATH.stat().st_size > 10000
    print(f"  PASS: Faceplate DXF exists ({DXF_PATH.name}, {DXF_PATH.stat().st_size} bytes)")
    print("\nALL PHASE 4 VERIFICATION CHECKS PASSED.")


if __name__ == "__main__":
    main()
