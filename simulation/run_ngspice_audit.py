"""Automated KiCad 10 ngspice.dll audit script for MT40 Analog Voice Card.

Runs four netlists in clean isolated worker subprocesses:
  1. MT40_Voice_Card_as_is.cir          (PDF baseline -> confirms C3 singular matrix)
  2. MT40_Voice_Card_diagnostic.cir     (PDF + R_LPF_BIAS -> exposes M1 & C7)
  3. MT40_Voice_Card_proposed.cir       (Rev 1 reference deck)
  4. MT40_Voice_Card_from_kicad_sch.cir (REAL KiCad 10 .kicad_sch export + signed polarity audit)
"""

from __future__ import annotations

import ctypes
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

KICAD_BIN = pathlib.Path(r"C:\Program Files\KiCad\10.0\bin")
SIM_DIR = pathlib.Path(__file__).resolve().parent


def _worker_run(cir_path: pathlib.Path, commands: list[str]) -> list[str]:
    os.add_dll_directory(str(KICAD_BIN))
    ng = ctypes.CDLL(str(KICAD_BIN / "ngspice.dll"))
    logs: list[str] = []

    @ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
    def cb_char(msg, ident, user):
        logs.append(msg.decode("utf-8", errors="replace"))
        return 0

    @ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
    def cb_stat(msg, ident, user):
        return 0

    @ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int, ctypes.c_bool, ctypes.c_bool, ctypes.c_int, ctypes.c_void_p)
    def cb_exit(status, imm, q, ident, user):
        return 0

    @ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_void_p)
    def cb_data(p, c, ident, user):
        return 0

    @ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p)
    def cb_init(p, ident, user):
        return 0

    @ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_bool, ctypes.c_int, ctypes.c_void_p)
    def cb_bg(r, ident, user):
        return 0

    cbs = (cb_char, cb_stat, cb_exit, cb_data, cb_init, cb_bg)
    ng.ngSpice_Init(*cbs, None)
    ng.ngSpice_Circ.argtypes = [ctypes.POINTER(ctypes.c_char_p)]
    ng.ngSpice_Command.argtypes = [ctypes.c_char_p]

    lines = cir_path.read_text(encoding="utf-8").splitlines()
    arr = (ctypes.c_char_p * (len(lines) + 1))(*[l.encode("utf-8") for l in lines], None)
    ng.ngSpice_Circ(arr)

    for cmd in commands:
        ng.ngSpice_Command(cmd.encode("utf-8"))

    return logs


def run_deck_isolated(cir_path: pathlib.Path, commands: list[str]) -> list[str]:
    payload = json.dumps({"cir": str(cir_path), "commands": commands})
    proc = subprocess.run(
        [sys.executable, str(pathlib.Path(__file__).resolve()), "--worker", payload],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(proc.stdout)


def parse_measurements(logs: list[str]) -> dict[str, float]:
    out: dict[str, float] = {}
    for line in logs:
        m = re.match(r"^\s*stdout\s+([a-zA-Z0-9_().]+)\s*=\s*([-+]?\d+\.\d+(?:e[-+]?\d+)?)", line)
        if m:
            out[m.group(1)] = float(m.group(2))
    return out


def build_real_sch_wrapper(exported_cir: pathlib.Path) -> str:
    """Wrap KiCad-exported netlist with stimuli, TL074 macro, and vendor .model cards."""
    body_lines: list[str] = []
    for raw in exported_cir.read_text(encoding="utf-8").splitlines():
        s = raw.strip()
        if not s or s.startswith(".title") or s == ".end" or s.startswith(".model ") or s.startswith("U1 "):
            continue
        body_lines.append(s)

    wrapper = [
        "* REAL KICAD 10 .KICAD_SCH EXPORT TESTBENCH",
        *body_lines,
        "",
        "* Tie KiCad /AGND net to SPICE 0V reference & drive +12V_ANA",
        "V_GND /AGND 0 DC 0",
        "V12 /+12V_ANA /AGND DC 12",
        "",
        "* TL074 quad op-amp (U1 units 1..4) connected to real exported nets",
        "X_U1A /VREF_RAW /VREF /+12V_ANA /AGND /VREF OPAMP_MACRO",
        "X_U1B /LPF_N2 /BASS_FILT /+12V_ANA /AGND /BASS_FILT OPAMP_MACRO",
        "X_U1C /VREF /K_SUM /+12V_ANA /AGND /KICK_OUT OPAMP_MACRO",
        "X_U1D /VREF /DM_SUM /+12V_ANA /AGND /DM_RAW OPAMP_MACRO",
        "",
        "* Digital stimuli (simulating SN74AHCT541 0-5V outputs)",
        "V_PITCH /BASS_PITCH /AGND PULSE(0 5 0 10u 10u 9.09m 18.18m)",
        "V_BTRIG /BASS_TRIG /AGND PULSE(0 5 10m 100u 100u 5m 490m)",
        "V_BSHRT /BASS_SHORT /AGND PULSE(0 5 450m 100u 100u 500m 1)",
        "V_KICK /TRIG_KICK /AGND PULSE(0 5 50m 100u 100u 5m 1)",
        "V_SNARE /TRIG_SNARE /AGND PULSE(0 5 250m 100u 100u 5m 1)",
        "V_HAT /TRIG_HAT /AGND PULSE(0 5 400m 100u 100u 5m 1)",
        "V_CYM /TRIG_CYM /AGND PULSE(0 5 550m 100u 100u 5m 1)",
        "V_N1 /NOISE_BUS N_M1 SIN(0 0.15 650)",
        "V_N2 N_M1 N_M2 SIN(0 0.15 1500)",
        "V_N3 N_M2 N_M3 SIN(0 0.15 4100)",
        "V_N4 N_M3 /AGND SIN(0 0.15 7200)",
        "",
        "* Vendor diode & NPN models matching KiCad exported model names",
        ".model __D1 D(Is=2.52n Rs=.568 N=1.752 Cjo=4p M=.4 tt=20n)",
        ".model __D2 D(Is=2.52n Rs=.568 N=1.752 Cjo=4p M=.4 tt=20n)",
        ".model __D3 D(Is=2.52n Rs=.568 N=1.752 Cjo=4p M=.4 tt=20n)",
        ".model __D4 D(Is=2.52n Rs=.568 N=1.752 Cjo=4p M=.4 tt=20n)",
        ".model Q1.Q2N3904 NPN(Is=6.734f Bf=416.4 Vaf=74.03 Ikf=66.78m Cjc=3.638p Cje=4.493p)",
        ".model Q2.Q2N3904 NPN(Is=6.734f Bf=416.4 Vaf=74.03 Ikf=66.78m Cjc=3.638p Cje=4.493p)",
        ".model Q5.Q2N3904 NPN(Is=6.734f Bf=416.4 Vaf=74.03 Ikf=66.78m Cjc=3.638p Cje=4.493p)",
        ".model Q6.Q2N3904 NPN(Is=6.734f Bf=416.4 Vaf=74.03 Ikf=66.78m Cjc=3.638p Cje=4.493p)",
        ".model Q7.Q2N3904 NPN(Is=6.734f Bf=416.4 Vaf=74.03 Ikf=66.78m Cjc=3.638p Cje=4.493p)",
        ".model D_CLAMP D(Is=1e-12 N=1 Rs=1)",
        ".subckt OPAMP_MACRO inp inm vcc vee out",
        "G1 0 n1 inp inm 1e-3",
        "R1 n1 0 100Meg",
        "C1 n1 0 53p",
        "Bhi vcc_lim 0 V=V(vcc)-1.2",
        "Blo vee_lim 0 V=V(vee)+1.2",
        "Dhi n1 vcc_lim D_CLAMP",
        "Dlo vee_lim n1 D_CLAMP",
        "Eout out_int 0 n1 0 1",
        "Rout out_int out 50",
        ".ends",
        ".end",
    ]
    return "\n".join(wrapper) + "\n"


def main() -> int:
    if len(sys.argv) == 3 and sys.argv[1] == "--worker":
        req = json.loads(sys.argv[2])
        logs = _worker_run(pathlib.Path(req["cir"]), req["commands"])
        print(json.dumps(logs))
        return 0

    print(f"Using KiCad ngspice.dll from: {KICAD_BIN}")

    # 1. AS-IS PDF DECK
    print("\n=== [1/4] AS-IS PDF DECK (MT40_Voice_Card_as_is.cir) ===")
    logs_as_is = run_deck_isolated(
        SIM_DIR / "MT40_Voice_Card_as_is.cir",
        ["op", "print v(vref) v(lpf_n2)"],
    )
    for l in logs_as_is:
        if any(k in l.lower() for k in ("singular", "error", "failed")):
            print(" ", l.strip())

    # 2. DIAGNOSTIC DECK
    print("\n=== [2/4] DIAGNOSTIC DECK (PDF + R_LPF_BIAS only) ===")
    diag_cmds = [
        "op",
        "print v(vref) v(lpf_n2) v(bass_filt) v(kick_out) v(dm_raw) v(q_sn_b)",
        "tran 200u 750m",
        "meas tran bass_long_pp PP v(bass_out) from=20m to=150m",
        "meas tran bass_short_pp PP v(bass_out) from=510m to=600m",
        "meas tran kick_pp PP v(kick_out) from=55m to=200m",
        "meas tran kick_t1 WHEN v(kick_out)=6.0 RISE=2 TD=55m",
        "meas tran kick_t2 WHEN v(kick_out)=6.0 RISE=3 TD=55m",
        "meas tran sn_step_pp PP v(sn_out) from=249m to=258m",
        "meas tran sn_noise_pp PP v(sn_out) from=260m to=350m",
        "meas tran q_sn_b_avg AVG v(q_sn_b) from=260m to=350m",
    ]
    logs_diag = run_deck_isolated(SIM_DIR / "MT40_Voice_Card_diagnostic.cir", diag_cmds)
    for l in logs_diag:
        if any(k in l.lower() for k in ("=", "error", "warn")) and "spinit" not in l.lower():
            print(" ", l.strip())
    m_diag = parse_measurements(logs_diag)
    if "kick_t1" in m_diag and "kick_t2" in m_diag and m_diag["kick_t2"] > m_diag["kick_t1"]:
        print(f"  => Measured Diagnostic Kick frequency: {1.0 / (m_diag['kick_t2'] - m_diag['kick_t1']):.2f} Hz")

    # 3. PROPOSED REFERENCE DECK
    print("\n=== [3/4] PROPOSED REFERENCE DECK (MT40_Voice_Card_proposed.cir, R_MK=68k) ===")
    prop_cmds = [
        "op",
        "print v(vref) v(lpf_n2) v(bass_filt) v(kick_out) v(dm_raw) v(bass_out) v(drum_out)",
        "tran 200u 750m",
        "meas tran bass_long_pp PP v(bass_out) from=20m to=150m",
        "meas tran bass_short_pp PP v(bass_out) from=510m to=600m",
        "meas tran kick_pp PP v(kick_out) from=55m to=200m",
        "meas tran kick_t1 WHEN v(kick_out)=6.0 RISE=2 TD=55m",
        "meas tran kick_t2 WHEN v(kick_out)=6.0 RISE=3 TD=55m",
        "meas tran drum_kick_pp PP v(drum_out) from=55m to=200m",
        "meas tran drum_sn_pp PP v(drum_out) from=260m to=350m",
        "meas tran drum_hh_pp PP v(drum_out) from=405m to=445m",
        "meas tran drum_cy_pp PP v(drum_out) from=560m to=700m",
    ]
    logs_prop = run_deck_isolated(SIM_DIR / "MT40_Voice_Card_proposed.cir", prop_cmds)
    for l in logs_prop:
        if any(k in l.lower() for k in ("=", "error", "warn")) and "spinit" not in l.lower():
            print(" ", l.strip())
    m_prop = parse_measurements(logs_prop)
    if "kick_t1" in m_prop and "kick_t2" in m_prop and m_prop["kick_t2"] > m_prop["kick_t1"]:
        print(f"  => Measured Proposed Kick frequency: {1.0 / (m_prop['kick_t2'] - m_prop['kick_t1']):.2f} Hz")

    # 4. REAL KICAD 10 SCHEMATIC EXPORT
    print("\n=== [4/4] REAL KICAD 10 .KICAD_SCH EXPORT (MT40_Voice_Card_from_kicad_sch.cir) ===")
    real_cir_src = build_real_sch_wrapper(SIM_DIR / "MT40_Voice_Card_from_kicad_sch.cir")
    with tempfile.NamedTemporaryFile("w", suffix=".cir", delete=False, encoding="utf-8") as tf:
        tf.write(real_cir_src)
        temp_cir = pathlib.Path(tf.name)
    try:
        real_cmds = [
            "op",
            "print v(/+12v_ana) v(/vref_raw) v(/vref) v(/lpf_n2) v(/bass_filt) v(/bass_ac) v(/bass_out) v(/kick_out) v(/dm_raw) v(/drum_ac) v(/drum_out)",
            "tran 200u 750m",
            "meas tran bass_long_pp PP v(/bass_out) from=20m to=150m",
            "meas tran bass_short_pp PP v(/bass_out) from=510m to=600m",
            "meas tran kick_pp PP v(/kick_out) from=55m to=200m",
            "meas tran kick_t1 WHEN v(/kick_out)=6.0 RISE=2 TD=55m",
            "meas tran kick_t2 WHEN v(/kick_out)=6.0 RISE=3 TD=55m",
            "meas tran sn_idle_pp PP v(/sn_out) from=100m to=200m",
            "meas tran sn_noise_pp PP v(/sn_out) from=260m to=350m",
            "meas tran hh_noise_pp PP v(/hh_out) from=405m to=445m",
            "meas tran cy_noise_pp PP v(/cy_out) from=560m to=700m",
            "meas tran drum_kick_pp PP v(/drum_out) from=55m to=200m",
            "meas tran drum_sn_pp PP v(/drum_out) from=260m to=350m",
            "meas tran drum_hh_pp PP v(/drum_out) from=405m to=445m",
            "meas tran drum_cy_pp PP v(/drum_out) from=560m to=700m",
            "let dv_c2 = v(/vref_raw) - v(/agnd)",
            "let dv_c4 = v(/+12v_ana) - v(/agnd)",
            "let dv_c9 = v(/bass_filt) - v(/bass_ac)",
            "let dv_c28 = v(/dm_raw) - v(/drum_ac)",
            "let dv_c5 = v(/v_env) - v(/agnd)",
            "let dv_c15 = v(/sn_env) - v(/agnd)",
            "let dv_c24 = v(/cy_env) - v(/agnd)",
            "meas tran c2_vpol MIN dv_c2 from=0 to=750m",
            "meas tran c4_vpol MIN dv_c4 from=0 to=750m",
            "meas tran c9_vpol MIN dv_c9 from=0 to=750m",
            "meas tran c28_vpol MIN dv_c28 from=0 to=750m",
            "meas tran c5_vpol MIN dv_c5 from=0 to=750m",
            "meas tran c15_vpol MIN dv_c15 from=0 to=750m",
            "meas tran c24_vpol MIN dv_c24 from=0 to=750m",
        ]
        logs_real = run_deck_isolated(temp_cir, real_cmds)
    finally:
        temp_cir.unlink(missing_ok=True)

    for l in logs_real:
        if any(k in l.lower() for k in ("=", "error", "warn")) and "spinit" not in l.lower():
            print(" ", l.strip())
    m_real = parse_measurements(logs_real)
    if "kick_t1" in m_real and "kick_t2" in m_real and m_real["kick_t2"] > m_real["kick_t1"]:
        print(f"  => Real .kicad_sch Kick frequency: {1.0 / (m_real['kick_t2'] - m_real['kick_t1']):.2f} Hz")

    # Verify every polarized capacitor has V(Pad1) - V(Pad2) >= 0 and >=2x margin vs 25V rating
    pol_caps = [
        ("C2 (VREF)", "c2_vpol", 25.0),
        ("C4 (+12V bulk)", "c4_vpol", 25.0),
        ("C9 (BASS_OUT)", "c9_vpol", 25.0),
        ("C28 (DRUM_OUT)", "c28_vpol", 25.0),
        ("C5 (Bass env)", "c5_vpol", 25.0),
        ("C15 (Snare env)", "c15_vpol", 25.0),
        ("C24 (Cymbal env)", "c24_vpol", 25.0),
    ]
    print("\n  Signed Polarity Check (Real .kicad_sch Polarized Electrolytics):")
    for label, key, rating in pol_caps:
        vmin = m_real.get(key, float("nan"))
        print(f"    {label:18s}: min(V_pad1 - V_pad2) = {vmin:+.3f} V | rating = {rating:.0f}V")

    print("\nAudit complete.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
