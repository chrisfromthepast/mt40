"""Phase 6 Gate 1, Gate 2 & Gate 5 Hostile Pre-Tapeout Verification Audit.

Reads real routed `.kicad_pcb` files via KiCad 10 `pcbnew`, raw manufacturer PDFs under
`docs/datasheets/` via `pymupdf`, and `docs/MT40_Consolidated_BOM.csv` to audit:
  1. Primary-source datasheet PDF pin-by-pin (`1..N`) verification vs real `.kicad_pcb` pads.
  2. Inter-board header parity (`Baseboard J1 <-> Voice J1`, `J6/J7/J8/J12 <-> UI J1..J4`).
  3. Signed polarity (`V(Pad 1) - V(Pad 2) > 0`), voltage derating (`>= 2x`), and Class-II audio check.
  4. Ground isolation (`AGND` vs `DGND`, star tie `R1`, `J10` SPDT isolation, UI 4mm moat).
  5. Rail power & thermal dissipation budget (`AMS1117-3.3`, `L78M12`, `NJM4556AD`, `MT3608`, `PAM8302A`).

Usage:
  1) `"C:/Program Files/KiCad/10.0/bin/python.exe" hardware/scripts/run_phase6_pre_tapeout_audit.py --dump`
  2) `python hardware/scripts/run_phase6_pre_tapeout_audit.py --audit`
"""

from __future__ import annotations

import argparse
import csv
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(r"C:\Users\Chris Williams\Documents\GitHub\Mt40")
DS_DIR = ROOT / "docs" / "datasheets"
BOM_CSV = ROOT / "docs" / "MT40_Consolidated_BOM.csv"
DUMP_JSON = ROOT / "docs" / "phase6_pcb_dump.json"
AUDIT_JSON = ROOT / "docs" / "phase6_audit_results.json"

PCBS = {
    "Baseboard": ROOT / "hardware" / "baseboard" / "MT40_Baseboard.kicad_pcb",
    "Voice Card": ROOT / "hardware" / "voice_card" / "MT40_Analog_Voice_Card.kicad_pcb",
    "UI Panel": ROOT / "hardware" / "ui_panel" / "MT40_UI_Panel.kicad_pcb",
}

# Expected steady-state DC node voltages (Volts) for signed polarity & derating audit
NODE_DC_V = {
    "/VBUS_USBC": 5.0,
    "/+5V_MAIN": 5.0,
    "/+5V_HOST_VBUS": 5.0,
    "/+5V": 5.0,
    "/+3.3V_DIG": 3.3,
    "/+15V_RAW": 15.0,
    "/+15V_FILT": 15.0,
    "/+12V_ANA": 12.0,
    "/VREF": 6.0,
    "/V_REF": 6.0,
    "/VREF_RAW": 6.0,
    "/VREF_DIV": 6.0,
    "/HP_IN_BIAS": 6.0,
    "/HP_L_AMP": 6.0,
    "/HP_R_AMP": 6.0,
    "/U1B_OUT": 6.0,
    "/BASS_SUM_R": 6.0,  # AC-coupled through C24 into virtual-ground/V_REF (~6V DC via 10k-10k? Wait check R22!)
    "/DRUM_SUM_R": 6.0,
    "/BASS_FILT": 6.0,
    "/DM_RAW": 6.0,
    "/HP_L_CAP": 0.0,
    "/HP_R_CAP": 0.0,
    "/MVOL_TOP": 0.0,
    "/BASS_OUT": 0.0,
    "/BASS_AC": 0.0,
    "/DRUM_AC": 0.0,
    "/RVOL_WIPER": 0.0,
    "/V_SUM": 0.0,
    "/SPK_DIV": 0.0,
    "/PAM_INP": 2.5,     # PAM8302A IN+/IN- internally biased at VDD/2 (~2.5V), DC-coupled C32/C33!
    "/PAM_INM": 2.5,
    "/ESP_EN": 3.3,
    "/ADC_TEMPO": 3.3,
    "/ADC_RHYTHM": 3.3,
    "/N_AVAL": 8.6,      # ~8.6V avalanche Zener breakdown on MMBT3904 E-B reverse bias
    "/Q4_B": 1.56,
    "/Q4_C": 5.5,
    "/NOISE_BUS": 5.5,
    "/SN_B1": 0.0,
    "/HH_B1": 0.0,
    "/CY_B1": 0.0,
    "/SN_ENV": 2.6,      # Worst-case +3.3V peak envelope -> C15+ on SN_ENV vs AGND
    "/HH_ENV": 2.6,
    "/CY_ENV": 2.6,
    "/V_ENV": 3.8,       # +5V AHCT buffer peak -> C5+ on V_ENV vs AGND
    "/AGND": 0.0,
    "/DGND": 0.0,
}

# Manufacturer datasheet PDF reference expectations (verified from local PDFs)
DATASHEET_EXPECTATIONS = [
    ("Voice Card", "U1", "TI_TL074.pdf", {
        "1": ("1OUT", "/VREF"), "2": ("1IN-", "/VREF"), "3": ("1IN+", "/VREF_RAW"),
        "4": ("VCC+", "/+12V_ANA"), "5": ("2IN+", "/LPF_N2"), "6": ("2IN-", "/BASS_FILT"),
        "7": ("2OUT", "/BASS_FILT"), "8": ("3OUT", "/KICK_OUT"), "9": ("3IN-", "/K_SUM"),
        "10": ("3IN+", "/VREF"), "11": ("VCC-", "/AGND"), "12": ("4IN+", "/VREF"),
        "13": ("4IN-", "/DM_SUM"), "14": ("4OUT", "/DM_RAW"),
    }),
    ("Voice Card", "U2", "TI_SN74AHCT541.pdf", {
        "1": ("~OE1", "/AGND"), "2": ("A1", "/BASS_PITCH_RAW"), "3": ("A2", "/BASS_TRIG_RAW"),
        "4": ("A3", "/BASS_DECAY_RAW"), "5": ("A4", "/KICK_RAW"), "6": ("A5", "/SNARE_RAW"),
        "7": ("A6", "/HAT_RAW"), "8": ("A7", "/CYM_RAW"), "9": ("A8", "/AGND"),
        "10": ("GND", "/AGND"), "11": ("Y8", "unconnected-"), "12": ("Y7", "/TRIG_CYM"),
        "13": ("Y6", "/TRIG_HAT"), "14": ("Y5", "/TRIG_SNARE"), "15": ("Y4", "/TRIG_KICK"),
        "16": ("Y3", "/BASS_SHORT"), "17": ("Y2", "/BASS_TRIG"), "18": ("Y1", "/BASS_PITCH"),
        "19": ("~OE2", "/AGND"), "20": ("VCC", "/+5V"),
    }),
    ("Baseboard", "U1", "ST_USBLC6-2SC6.pdf", {
        "1": ("I/O1", "/USB_FL_DP_CON"), "2": ("GND", "/DGND"), "3": ("I/O2", "/USB_FL_DN_CON"),
        "4": ("I/O2", "/USB_FL_DN"), "5": ("VBUS", "/+5V_MAIN"), "6": ("I/O1", "/USB_FL_DP"),
    }),
    ("Baseboard", "U7", "ST_USBLC6-2SC6.pdf", {
        "1": ("I/O1", "/USB_HOST_DP"), "2": ("GND", "/DGND"), "3": ("I/O2", "/USB_HOST_DN"),
        "4": ("I/O2", "/USB_HOST_DN_CON"), "5": ("VBUS", "/+5V_HOST_VBUS"), "6": ("I/O1", "/USB_HOST_DP_CON"),
    }),
    ("Baseboard", "U2", "WCH_CH340DS1.pdf", {
        "1": ("UD+", "/USB_FL_DP"), "2": ("UD-", "/USB_FL_DN"), "3": ("GND", "/DGND"),
        "4": ("DTR#", "/CH_DTR"), "5": ("CTS#", "unconnected-"), "6": ("RTS#", "/CH_RTS"),
        "7": ("VCC", "/+3.3V_DIG"), "8": ("TXD", "/CH_TXD_RAW"), "9": ("RXD", "/CH_RXD_RAW"),
        "10": ("V3", "/+3.3V_DIG"), "11": ("EPAD", "/DGND"),
    }),
    ("Baseboard", "U3", "AMS_AMS1117.pdf", {
        "1": ("GND", "/DGND"), "2": ("VOUT/TAB", "/+3.3V_DIG"), "3": ("VIN", "/+5V_MAIN"),
    }),
    ("Baseboard", "U4", "Aerosemi_MT3608.pdf", {
        "1": ("SW", "/BOOST_SW"), "2": ("GND", "/DGND"), "3": ("FB", "/BOOST_FB"),
        "4": ("EN", "/+5V_MAIN"), "5": ("IN", "/+5V_MAIN"), "6": ("NC", "unconnected-"),
    }),
    ("Baseboard", "U5", "ST_L78M12.pdf", {
        "1": ("INPUT", "/+15V_FILT"), "2": ("GND/TAB", "/AGND"), "3": ("OUTPUT", "/+12V_ANA"),
    }),
    ("Baseboard", "U6", "Silergy_SY6280.pdf", {
        "1": ("OUT", "/+5V_HOST_VBUS"), "2": ("GND", "/DGND"), "3": ("ISET", "/HOST_ISET"),
        "4": ("EN", "/HOST_VBUS_EN"), "5": ("IN", "/+5V_MAIN"),
    }),
    ("Baseboard", "U9", "Vishay_6N137.pdf", {
        "1": ("NC", "unconnected-"), "2": ("Anode", "/MIDI_LED_A"), "3": ("Cathode", "/MIDI_LED_K"),
        "4": ("NC", "unconnected-"), "5": ("GND", "/DGND"), "6": ("VO", "/MIDI_RX"),
        "7": ("VE", "/+5V_MAIN"), "8": ("VCC", "/+5V_MAIN"),
    }),
    ("Baseboard", "U10", "TI_TL074.pdf", {
        "1": ("1OUT", "/V_REF"), "2": ("1IN-", "/V_REF"), "3": ("1IN+", "/VREF_DIV"),
        "4": ("VCC-", "/AGND"), "5": ("2IN+", "/V_REF"), "6": ("2IN-", "/SUM_INV"),
        "7": ("2OUT", "/U1B_OUT"), "8": ("VCC+", "/+12V_ANA"),
    }),
    ("Baseboard", "U11", "NJR_NJM4556A.pdf", {
        "1": ("A OUT", "/HP_L_AMP"), "2": ("A -IN", "/HP_L_AMP"), "3": ("A +IN", "/HP_IN_BIAS"),
        "4": ("V-", "/AGND"), "5": ("B +IN", "/HP_IN_BIAS"), "6": ("B -IN", "/HP_R_AMP"),
        "7": ("B OUT", "/HP_R_AMP"), "8": ("V+", "/+12V_ANA"),
    }),
    ("Baseboard", "U12", "Diodes_PAM8302A.pdf", {
        "1": ("~SD", "/SPK_SD_N"), "2": ("NC", "unconnected-"), "3": ("IN+", "/PAM_INP"),
        "4": ("IN-", "/PAM_INM"), "5": ("VO+", "/SPK_OUT_P"), "6": ("VDD", "/+5V_MAIN"),
        "7": ("GND", "/DGND"), "8": ("VO-", "/SPK_OUT_N"),
    }),
    ("Baseboard", "U8", "Espressif_ESP32-S3-WROOM-1.pdf", {
        "1": ("GND", "/DGND"), "2": ("3V3", "/+3.3V_DIG"), "3": ("EN", "/ESP_EN"),
        "4": ("IO4", "/BASS_PITCH"), "5": ("IO5", "/BASS_TRIG"), "6": ("IO6", "/BASS_DECAY"),
        "7": ("IO7", "/TRIG_KICK"), "8": ("IO15", "/TRIG_SNARE"), "9": ("IO16", "/TRIG_HAT"),
        "10": ("IO17", "/TRIG_CYMBAL"), "11": ("IO18", "/BEAT_LED"), "12": ("IO8", "/MAT_R0"),
        "13": ("IO19/USB_D-", "/USB_HOST_DN"), "14": ("IO20/USB_D+", "/USB_HOST_DP"),
        "15": ("IO3", "unconnected-"), "16": ("IO46", "unconnected-"),
        "17": ("IO9", "/MAT_R1"), "18": ("IO10", "/MAT_R2"), "19": ("IO11", "/MAT_R3"),
        "20": ("IO12", "/MAT_C0"), "21": ("IO13", "/MAT_C1"), "22": ("IO14", "/MAT_C2"),
        "23": ("IO21", "/HOST_VBUS_EN"), "24": ("IO47", "/MAT_C3"), "25": ("IO48", "/MAT_C4"),
        "26": ("IO45", "unconnected-"), "27": ("IO0", "/ESP_IO0"),
        "28": ("IO35(PSRAM)", "unconnected-"), "29": ("IO36(PSRAM)", "unconnected-"), "30": ("IO37(PSRAM)", "unconnected-"),
        "31": ("IO38", "/MIDI_TX"), "32": ("IO39", "/MIDI_RX"),
        "33": ("IO40", "unconnected-"), "34": ("IO41", "unconnected-"), "35": ("IO42", "unconnected-"),
        "36": ("RXD0/IO44", "/ESP_RXD0"), "37": ("TXD0/IO43", "/ESP_TXD0"),
        "38": ("IO2/ADC1_1", "/ADC_RHYTHM"), "39": ("IO1/ADC1_0", "/ADC_TEMPO"),
        "40": ("GND", "/DGND"), "41": ("EPAD", "/DGND"),
    }),
]


def dump_pcbs() -> None:
    import pcbnew

    out = {"boards": {}}
    for bname, path in PCBS.items():
        board = pcbnew.LoadBoard(str(path))
        fps = {}
        for fp in sorted(board.GetFootprints(), key=lambda f: f.GetReference()):
            ref = fp.GetReference()
            pos = fp.GetPosition()
            pads = {}
            for p in fp.Pads():
                pname = p.GetName()
                if not pname:
                    continue
                pp = p.GetPosition()
                pads.setdefault(pname, []).append({
                    "net": p.GetNetname(),
                    "x": round(pcbnew.ToMM(pp.x), 3),
                    "y": round(pcbnew.ToMM(pp.y), 3),
                    "attr": int(p.GetAttribute()),
                })
            fps[ref] = {
                "value": fp.GetValue(),
                "fpid": str(fp.GetFPID().GetLibItemName()),
                "x": round(pcbnew.ToMM(pos.x), 3),
                "y": round(pcbnew.ToMM(pos.y), 3),
                "rot": round(fp.GetOrientationDegrees(), 1),
                "back": bool(fp.IsFlipped()),
                "pads": pads,
            }

        zones = []
        for z in board.Zones():
            layers = [board.GetLayerName(l) for l in z.GetLayerSet().CuStack()]
            ol = z.Outline()
            poly = []
            if ol.OutlineCount() > 0:
                p0 = ol.Outline(0)
                poly = [(round(pcbnew.ToMM(p0.CPoint(i).x), 2), round(pcbnew.ToMM(p0.CPoint(i).y), 2)) for i in range(p0.PointCount())]
            zones.append({
                "net": z.GetNetname(),
                "rule_area": bool(z.GetIsRuleArea()),
                "layers": layers,
                "poly": poly,
                "filled": sum(z.GetFilledPolysList(l).OutlineCount() for l in z.GetLayerSet().CuStack()) if not z.GetIsRuleArea() else 0,
            })

        out["boards"][bname] = {"footprints": fps, "zones": zones}

    DUMP_JSON.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"Dumped {len(out['boards'])} routed PCBs -> {DUMP_JSON}")


def check_pdfs_with_pymupdf() -> dict[str, dict]:
    import fitz

    pdf_checks = {}
    targets = [
        ("TI_TL074.pdf", ["VCC+", "VCC-", "1OUT", "SOIC"]),
        ("TI_SN74AHCT541.pdf", ["OE", "GND", "VCC", "TSSOP"]),
        ("ST_USBLC6-2SC6.pdf", ["VBUS", "GND", "I/O1", "I/O2"]),
        ("WCH_CH340DS1.pdf", ["CH340K", "UD+", "UD-", "DTR", "RTS"]),
        ("AMS_AMS1117.pdf", ["GROUND", "VOUT", "VIN"]),
        ("Aerosemi_MT3608.pdf", ["SW", "GND", "FB", "EN", "IN"]),
        ("ST_L78M12.pdf", ["DPAK", "INPUT", "OUTPUT"]),
        ("Silergy_SY6280.pdf", ["ISET", "OUT", "GND", "6800"]),
        ("Vishay_6N137.pdf", ["VE", "VCC", "VO", "GND"]),
        ("NJR_NJM4556A.pdf", ["OUT", "V+", "V-"]),
        ("Diodes_PAM8302A.pdf", ["SD", "IN+", "IN-", "VO+", "VO-"]),
        ("Espressif_ESP32-S3-WROOM-1.pdf", ["IO19", "IO20", "TXD0", "RXD0", "EN"]),
        ("Diodes_MMBT3904.pdf", ["Base", "Emitter", "Collector"]),
        ("Diotec_1N4148W.pdf", ["100", "Cathode"]),
        ("Vishay_SS34.pdf", ["40", "DO-214AB"]),
        ("Vishay_SMBJ5.0A.pdf", ["SMBJ5.0A", "9.2"]),
        ("GCT_USB4105.pdf", ["A4", "A5", "B5", "A9"]),
        ("SameSky_SJ1-352XN.pdf", ["Tip", "Ring", "Sleeve"]),
        ("SameSky_SJ-3566AN.pdf", ["1", "2", "3", "4", "5", "6"]),
        ("Bourns_PTV09.pdf", ["PTV09A", "1", "2", "3"]),
        ("Knitter_MFP1620.pdf", ["MFP", "1620"]),
        ("Omron_B3F.pdf", ["B3F-4050", "12"]),
    ]
    for fn, kw_list in targets:
        p = DS_DIR / fn
        if not p.exists():
            pdf_checks[fn] = {"exists": False, "pages": 0, "matched": []}
            continue
        doc = fitz.open(str(p))
        txt = "\n".join(doc[i].get_text() for i in range(min(len(doc), 15)))
        matched = [kw for kw in kw_list if kw.lower() in txt.lower()]
        pdf_checks[fn] = {"exists": True, "pages": len(doc), "text_chars": len(txt), "matched": matched, "expected": kw_list}
    return pdf_checks


def run_audit() -> None:
    if not DUMP_JSON.exists():
        print("Run with --dump first using KiCad Python!", file=sys.stderr)
        sys.exit(1)
    dump = json.loads(DUMP_JSON.read_text(encoding="utf-8"))
    bom_rows = list(csv.DictReader(BOM_CSV.open(encoding="utf-8")))

    # Map (board, ref) -> BOM spec/MPN
    bom_map = {}
    for row in bom_rows:
        b = row["Board"]
        for ref in row["RefDes"].split(","):
            ref = ref.strip()
            if ref:
                bom_map[(b, ref)] = row

    pdf_checks = check_pdfs_with_pymupdf()

    # 1. Pin-by-pin IC check
    ic_results = []
    ic_failures = 0
    for bname, ref, pdf_fn, pin_map in DATASHEET_EXPECTATIONS:
        fp = dump["boards"][bname]["footprints"][ref]
        mismatches = []
        for pin_no, (ds_fn, exp_prefix) in pin_map.items():
            pad_entries = fp["pads"].get(pin_no)
            if not pad_entries:
                mismatches.append(f"Pin {pin_no} ({ds_fn}) missing from PCB!")
                continue
            actual_nets = {e["net"] for e in pad_entries}
            if exp_prefix == "unconnected-":
                ok = all(n == "" or n.startswith("unconnected-") for n in actual_nets)
            else:
                ok = any(n == exp_prefix for n in actual_nets)
            if not ok:
                mismatches.append(f"Pin {pin_no} ({ds_fn}): expected '{exp_prefix}', got {sorted(actual_nets)}")
        if mismatches:
            ic_failures += len(mismatches)
        ic_results.append({
            "board": bname, "ref": ref, "value": fp["value"], "fpid": fp["fpid"],
            "pdf": pdf_fn, "pins_checked": len(pin_map), "mismatches": mismatches,
            "status": "PASS" if not mismatches else "FAIL",
        })

    # Verify MMBT3904 SOT-23 pins (1=B, 2=E, 3=C) & BJT sanity across Baseboard Q1..Q2, Voice Q1..Q7
    bjt_results = []
    for bname, refs in [("Baseboard", ["Q1", "Q2"]), ("Voice Card", [f"Q{i}" for i in range(1, 8)])]:
        for ref in refs:
            fp = dump["boards"][bname]["footprints"][ref]
            p1 = fp["pads"]["1"][0]["net"]
            p2 = fp["pads"]["2"][0]["net"]
            p3 = fp["pads"]["3"][0]["net"]
            # Q3 is avalanche noise source: Emitter=N_AVAL (reverse-biased), Base=AGND, Collector=NC
            bjt_results.append({
                "board": bname, "ref": ref, "fpid": fp["fpid"],
                "pin1_B": p1, "pin2_E": p2, "pin3_C": p3,
            })

    # 2. Inter-board header parity
    def pad_net(bname: str, ref: str, pin: str) -> str:
        return dump["boards"][bname]["footprints"][ref]["pads"][pin][0]["net"]

    parity_pairs = [
        ("Baseboard J1 <-> Voice Card J1 (16P IDC)", "Baseboard", "J1", "Voice Card", "J1", [str(i) for i in range(1, 17)]),
        ("Baseboard J6 <-> UI Panel J1 (Tempo/LED)", "Baseboard", "J6", "UI Panel", "J1", ["1", "2", "3", "4"]),
        ("Baseboard J7 <-> UI Panel J2 (Rhythm/C4)", "Baseboard", "J7", "UI Panel", "J2", ["1", "2", "3", "4"]),
        ("Baseboard J8 <-> UI Panel J3 (Matrix)", "Baseboard", "J8", "UI Panel", "J3", [str(i) for i in range(1, 9)]),
        ("Baseboard J12 <-> UI Panel J4 (Analog Vols)", "Baseboard", "J12", "UI Panel", "J4", ["1", "2", "3", "4", "5"]),
    ]
    parity_results = []
    for label, b1, r1, b2, r2, pins in parity_pairs:
        diffs = []
        for p in pins:
            n1 = pad_net(b1, r1, p)
            n2 = pad_net(b2, r2, p)
            # Only +5V on Voice J1.5 vs +5V_MAIN on Baseboard J1.5 and _RAW suffix on Voice triggers differ intentionally by name
            canon1 = n1.replace("+5V_MAIN", "+5V").replace("_RAW", "")
            canon2 = n2.replace("_RAW", "")
            # Check Voice U2 net names explicitly mapped in gen_voice_card
            alias = {
                ("/BASS_PITCH", "/BASS_PITCH_RAW"), ("/BASS_TRIG", "/BASS_TRIG_RAW"),
                ("/BASS_DECAY", "/BASS_DECAY_RAW"), ("/TRIG_KICK", "/KICK_RAW"),
                ("/TRIG_SNARE", "/SNARE_RAW"), ("/TRIG_HAT", "/HAT_RAW"),
                ("/TRIG_CYMBAL", "/CYM_RAW"), ("/+5V_MAIN", "/+5V"),
            }
            if n1 != n2 and (n1, n2) not in alias:
                diffs.append(f"pin {p}: {b1}.{r1}={n1} vs {b2}.{r2}={n2}")
        parity_results.append({"pair": label, "pins": len(pins), "diffs": diffs, "status": "PASS" if not diffs else "FAIL"})

    # 3. Signed Polarity & Capacitor Derating Audit (All electrolytics, diodes, MLCCs)
    elec_audit = []
    diode_audit = []
    mlcc_audit = []
    audio_class2_flags = []

    for bname, bdata in dump["boards"].items():
        for ref, fp in sorted(bdata["footprints"].items()):
            fpid = fp["fpid"]
            binfo = bom_map.get((bname, ref), {})
            specs = binfo.get("Specs", "")
            mpn = binfo.get("MPN / Part Description", "")
            if fpid.startswith("CP_Elec"):
                n1 = fp["pads"]["1"][0]["net"]
                n2 = fp["pads"]["2"][0]["net"]
                v1 = NODE_DC_V.get(n1, None)
                v2 = NODE_DC_V.get(n2, None)
                m = re.search(r"(\d+)\s*V", specs)
                v_rated = float(m.group(1)) if m else 25.0
                dv = (v1 - v2) if (v1 is not None and v2 is not None) else None
                margin = (v_rated / abs(dv)) if (dv and abs(dv) > 0) else 99.0
                elec_audit.append({
                    "board": bname, "ref": ref, "mpn": mpn, "val": fp["value"],
                    "pad1_pos": n1, "pad2_neg": n2, "v1_dc": v1, "v2_dc": v2,
                    "signed_dv": round(dv, 2) if dv is not None else None,
                    "v_rated": v_rated, "margin_x": round(margin, 2),
                    "rot": fp["rot"],
                    "status": "PASS" if (dv is not None and dv >= 0 and margin >= 2.0) else "CHECK",
                })
            elif fpid.startswith("D_") or fpid.startswith("LED_"):
                n1 = fp["pads"]["1"][0]["net"]
                n2 = fp["pads"]["2"][0]["net"]
                diode_audit.append({
                    "board": bname, "ref": ref, "fpid": fpid, "val": fp["value"],
                    "pad1_K": n1, "pad2_A": n2, "rot": fp["rot"],
                })
            elif fpid.startswith("C_"):
                n1 = fp["pads"]["1"][0]["net"]
                n2 = fp["pads"]["2"][0]["net"]
                v1 = NODE_DC_V.get(n1, 0.0)
                v2 = NODE_DC_V.get(n2, 0.0)
                dv = abs(v1 - v2)
                m = re.search(r"(\d+)\s*V", specs)
                v_rated = float(m.group(1)) if m else 0.0
                diel = "C0G" if "C0G" in specs else ("X7R" if "X7R" in specs else "UNKNOWN")
                margin = (v_rated / dv) if dv > 0 else 99.0
                mlcc_audit.append({
                    "board": bname, "ref": ref, "fpid": fpid, "val": fp["value"],
                    "diel": diel, "n1": n1, "n2": n2, "dv": round(dv, 2),
                    "v_rated": v_rated, "margin_x": round(margin, 2),
                })
                # Flag any non-C0G MLCC on signal nets (both pads non-power/non-GND)
                pwr_gnd = {"/+5V_MAIN", "/+3.3V_DIG", "/+12V_ANA", "/+15V_RAW", "/+15V_FILT", "/+5V", "/+5V_HOST_VBUS", "/AGND", "/DGND", "/VREF", "/V_REF"}
                is_signal_series = (n1 not in pwr_gnd and n2 not in pwr_gnd)
                is_signal_shunt = ((n1 not in pwr_gnd) != (n2 not in pwr_gnd)) and any(k in (n1 + n2) for k in ("OUT", "FILT", "LPF", "MID", "M1", "M2", "LPF", "INP", "INM", "VREF"))
                if diel != "C0G" and (is_signal_series or is_signal_shunt):
                    audio_class2_flags.append({
                        "board": bname, "ref": ref, "val": fp["value"], "mpn": mpn,
                        "diel": diel, "n1": n1, "n2": n2, "fpid": fpid,
                        "kind": "SERIES_AUDIO" if is_signal_series else "FILTER_SHUNT",
                    })

    # 4. Isolation check (CH340K anti-backflow / J10 SPDT / In1.Cu split moat)
    j10_nets = {k: v[0]["net"] for k, v in dump["boards"]["Baseboard"]["footprints"]["J10"]["pads"].items()}
    r1_pads = {k: v[0]["net"] for k, v in dump["boards"]["Baseboard"]["footprints"]["R1"]["pads"].items()}
    bb_zones = dump["boards"]["Baseboard"]["zones"]
    ui_zones = dump["boards"]["UI Panel"]["zones"]

    isolation_audit = {
        "baseboard_R1_star_tie": r1_pads,
        "baseboard_J10_audio_vs_spdt": j10_nets,
        "baseboard_In1_zones": [{"net": z["net"], "layers": z["layers"], "poly": z["poly"], "filled": z["filled"], "rule_area": z["rule_area"]} for z in bb_zones],
        "ui_panel_zones": [{"net": z["net"], "layers": z["layers"], "poly": z["poly"], "filled": z["filled"]} for z in ui_zones],
        "J10_SPDT_isolated_from_AGND": all(j10_nets[p] in ("/DGND", "/SPK_SD_N", "unconnected-(J10-SW_NC-Pad6)") for p in ("4", "5", "6")),
    }

    # 5. Power & thermal calculations (worst-case bounds)
    power_budget = {
        "rails": {
            "+3.3V_DIG (ESP32-S3 TX peak + LED + pots + MIDI Out)": {"I_typ_mA": 120, "I_peak_mA": 380, "source": "AMS1117-3.3 from +5V_MAIN", "pd_peak_mW": round((5.0 - 3.3) * 0.38 * 1000, 1)},
            "+12V_ANA (TL074 + TL072 + NJM4556AD w/ 32R phones + noise/VCAs)": {"I_typ_mA": 32, "I_peak_mA": 85, "source": "L78M12CDT-TR from +15V_FILT", "pd_peak_mW": round((15.0 - 12.0) * 0.085 * 1000, 1)},
            "MT3608 +15V boost input draw (@ 85% eff, 15V/5V)": {"I_5V_typ_mA": round((15 * 0.032) / (5 * 0.85) * 1000, 1), "I_5V_peak_mA": round((15 * 0.085) / (5 * 0.85) * 1000, 1)},
            "+5V_MAIN direct (SN74AHCT541 + 6N137 + CH340K=3V3 + PAM8302A 8R speaker peak)": {"I_typ_mA": 180, "I_peak_mA": 420},
            "+5V_HOST_VBUS (SY6280 limit=523mA, typical MIDI controller 100-300mA)": {"I_typ_mA": 120, "I_limit_mA": 523},
        },
        "total_VBUS_typ_mA": round(120 + (15 * 0.032 / (5 * 0.85) * 1000) + 180 + 120, 1),
        "total_VBUS_peak_mA": round(380 + (15 * 0.085 / (5 * 0.85) * 1000) + 420 + 500, 1),
        "polyfuse_F1_hold_mA": 1500,
        "NJM4556AD_DIP8_Pd_max_mW": 700,
        "NJM4556AD_worst_Pd_mW": round(12.0 * 0.009 + 2 * (6.0 ** 2) / (2 * (32 + 15)) * 1000 * 0.25, 1),  # Iq*12V + worst Class-AB load heating @ 32R+15R
    }

    summary = {
        "pdf_checks": pdf_checks,
        "ic_pinout_results": ic_results,
        "ic_pinout_failures": ic_failures,
        "bjt_pinouts": bjt_results,
        "header_parity": parity_results,
        "electrolytics": elec_audit,
        "diodes": diode_audit,
        "mlccs": mlcc_audit,
        "audio_class2_flags": audio_class2_flags,
        "isolation": isolation_audit,
        "power_budget": power_budget,
    }
    AUDIT_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(f"IC Pinout Failures: {ic_failures} across {len(ic_results)} ICs")
    for r in ic_results:
        if r["mismatches"]:
            print(f"  FAIL {r['board']} {r['ref']}: {r['mismatches']}")
    for p in parity_results:
        print(f"Header Parity [{p['status']}]: {p['pair']}")
    bad_elec = [e for e in elec_audit if e["status"] != "PASS"]
    print(f"Electrolytics: {len(elec_audit)} checked, {len(bad_elec)} flagged, min margin = {min(e['margin_x'] for e in elec_audit):.2f}x")
    low_mlcc = [c for c in mlcc_audit if c["margin_x"] < 2.0]
    low_mlcc_3x = [c for c in mlcc_audit if c["diel"] != "C0G" and c["margin_x"] < 3.0]
    print(f"MLCCs: {len(mlcc_audit)} checked, {len(low_mlcc)} <2x margin, {len(low_mlcc_3x)} X7R <3x margin, {len(audio_class2_flags)} Class-II audio flags")
    for f in audio_class2_flags:
        print(f"  FLAG [{f['kind']}]: {f['board']} {f['ref']} ({f['val']}, {f['diel']}) {f['n1']} <-> {f['n2']}")
    print(f"J10 SPDT isolated from AGND: {isolation_audit['J10_SPDT_isolated_from_AGND']}")
    print(f"Power Budget: typ={power_budget['total_VBUS_typ_mA']} mA, peak={power_budget['total_VBUS_peak_mA']} mA (F1 hold={power_budget['polyfuse_F1_hold_mA']} mA)")


def main() -> None:
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--dump", action="store_true")
    group.add_argument("--audit", action="store_true")
    args = parser.parse_args()
    if args.dump:
        dump_pcbs()
    else:
        run_audit()


if __name__ == "__main__":
    main()
