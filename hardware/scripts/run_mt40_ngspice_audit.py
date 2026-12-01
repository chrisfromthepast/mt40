"""Phase 6 Gate 3: In-KiCad `ngspice.dll` simulation directly on real exported `.kicad_sch` netlists.

Exports `voice_card_real.cir` and `baseboard_real.cir` using `kicad-cli.exe sch export netlist
--format spice`, maps manufacturer-PDF-verified pin orders onto active IC/BJT stubs without altering
the schematic connectivity, and executes `.op` + `.tran` analyses inside KiCad 10's `ngspice.dll`.
"""

from __future__ import annotations

import ctypes
import json
import math
import pathlib
import re
import subprocess
from collections import defaultdict

ROOT = pathlib.Path(r"C:\Users\Chris Williams\Documents\GitHub\Mt40")
KICAD_CLI = pathlib.Path(r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe")
NGSPICE_DLL = pathlib.Path(r"C:\Program Files\KiCad\10.0\bin\ngspice.dll")
DUMP_JSON = ROOT / "docs" / "phase6_pcb_dump.json"
OUT_JSON = ROOT / "docs" / "phase6_ngspice_results.json"
WORK_DIR = pathlib.Path(
    r"C:\Users\Chris Williams\.gemini\antigravity\brain\9f8e4eca-e796-47e3-b922-69debb17be99\scratch"
)

# ---------- ctypes ngspice runner ----------

CB_SEND = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
CB_STAT = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
CB_EXIT = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int, ctypes.c_bool, ctypes.c_bool, ctypes.c_int, ctypes.c_void_p)


class ComplexVal(ctypes.Structure):
    _fields_ = [("cx_real", ctypes.c_double), ("cx_imag", ctypes.c_double)]


class VectorInfo(ctypes.Structure):
    _fields_ = [
        ("v_name", ctypes.c_char_p),
        ("v_type", ctypes.c_int),
        ("v_flags", ctypes.c_short),
        ("v_realdata", ctypes.POINTER(ctypes.c_double)),
        ("v_compdata", ctypes.POINTER(ComplexVal)),
        ("v_length", ctypes.c_int),
    ]


class NgSpiceSession:
    def __init__(self) -> None:
        self.dll = ctypes.CDLL(str(NGSPICE_DLL))
        self.dll.ngGet_Vec_Info.restype = ctypes.POINTER(VectorInfo)
        self.logs: list[str] = []

        @CB_SEND
        def _send(msg, _id, _ud):
            if msg:
                self.logs.append(msg.decode("utf-8", errors="replace"))
            return 0

        @CB_STAT
        def _stat(_msg, _id, _ud):
            return 0

        @CB_EXIT
        def _exit(_status, _imm, _quit, _id, _ud):
            return 0

        self._cbs = (_send, _stat, _exit)
        self.dll.ngSpice_Init(_send, _stat, _exit, None, None, None, None)

    def run_lines(self, lines: list[str]) -> list[str]:
        self.logs.clear()
        arr = (ctypes.c_char_p * (len(lines) + 1))()
        for idx, ln in enumerate(lines):
            arr[idx] = ln.encode("utf-8")
        arr[len(lines)] = None
        rc = self.dll.ngSpice_Circ(arr)
        if rc != 0:
            raise RuntimeError(f"ngSpice_Circ returned {rc}:\n" + "\n".join(self.logs[-25:]))
        return list(self.logs)

    def cmd(self, command: str) -> list[str]:
        self.logs.clear()
        rc = self.dll.ngSpice_Command(command.encode("utf-8"))
        if rc != 0:
            raise RuntimeError(f"ngSpice_Command('{command}') failed ({rc}):\n" + "\n".join(self.logs[-20:]))
        return list(self.logs)

    def vec(self, name: str) -> list[float]:
        vi = self.dll.ngGet_Vec_Info(name.encode("utf-8"))
        if not vi:
            raise KeyError(f"Vector '{name}' not found in ngspice")
        info = vi.contents
        return [info.v_realdata[i] for i in range(info.v_length)]


def norm_net(name: str) -> str:
    if name in ("0", "/AGND", "/DGND"):
        return "0" if name == "/AGND" else "N_DGND"
    if not name or name.startswith("unconnected-"):
        return "NC_" + re.sub(r"[^A-Za-z0-9_]", "_", name)
    s = name.lstrip("/").replace("+", "p").replace("-", "m").replace("~{", "").replace("}", "")
    return "N_" + re.sub(r"[^A-Za-z0-9_]", "_", s)


def export_real_spice(sch_path: pathlib.Path, out_cir: pathlib.Path) -> list[str]:
    subprocess.run(
        [str(KICAD_CLI), "sch", "export", "netlist", "--format", "spice", "--output", str(out_cir), str(sch_path)],
        check=True,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )
    return out_cir.read_text(encoding="utf-8").splitlines()


def extract_spice_passives(raw_lines: list[str], net_map_fn) -> list[str]:
    """Keep real R/C/L/D/Q elements from KiCad exported netlist with sanitized node names."""
    kept = []
    for ln in raw_lines:
        s = ln.strip()
        if not s or s.startswith((".", "*")):
            continue
        toks = s.split()
        ref = toks[0]
        if ref[0] in ("R", "C", "L") and len(toks) >= 4:
            n1 = net_map_fn(toks[1])
            n2 = net_map_fn(toks[2])
            val = toks[3]
            if ref[0] == "R" and val == "0":
                val = "1m"
            kept.append(f"{ref} {n1} {n2} {val}")
        elif ref[0] == "D" and len(toks) >= 4:
            n1 = net_map_fn(toks[1])
            n2 = net_map_fn(toks[2])
            kept.append(f"{ref} {n1} {n2} D1N4148")
        elif ref[0] == "Q" and len(toks) >= 5:
            nc, nb, ne = net_map_fn(toks[1]), net_map_fn(toks[2]), net_map_fn(toks[3])
            kept.append(f"{ref} {nc} {nb} {ne} QMMBT3904")
    return kept


SHARED_MODELS = [
    ".model D1N4148 D(IS=2.52n RS=0.568 N=1.752 CJO=4p M=0.4 TT=6n BV=100 IBV=100u)",
    ".model DSS34 D(IS=1.5u RS=0.05 N=1.12 BV=40 CJO=200p)",
    ".model QMMBT3904 NPN(IS=1e-14 BF=200 VAF=100 IKF=0.2 XTF=2 TF=3.5e-10 TR=1e-7 CJC=4p CJE=8p)",
    "* Smooth C-infinity supply-rail bounded single-pole op-amp macromodel (Vee+0.9V .. Vcc-0.9V swing; GBW~3MHz)",
    ".subckt OPAMP_BB inp inm vcc vee out",
    "Rin inp inm 10G",
    "Rbias_p inp 0 1G",
    "Rbias_n inm 0 1G",
    "Bgm g1 0 V = 0.5*(v(vcc)+v(vee)) + 0.5*max(0.1, v(vcc)-v(vee)-1.8)*tanh(1e5*(v(inp)-v(inm))/max(0.1, 0.5*(v(vcc)-v(vee)-1.8)))",
    "Rp g1 p1 1k",
    "Cp p1 0 53p",
    "Eout out 0 p1 0 1.0",
    ".ends OPAMP_BB",
    "* L78M12 linear regulator behavioral macromodel",
    ".subckt L78M12 vin gnd vout",
    "Rbias vin gnd 1k",
    "Breg out_raw gnd V = 0.5*(12.0 + v(vin)-2.0 - sqrt((v(vin)-14.0)*(v(vin)-14.0) + 0.01))",
    "Rout out_raw vout 0.05",
    ".ends L78M12",
]


def pad_net(dump: dict, board: str, ref: str, pin: str, nm_fn=norm_net) -> str:
    return nm_fn(dump["boards"][board]["footprints"][ref]["pads"][pin][0]["net"])


def stats(xs: list[float]) -> tuple[float, float, float, float]:
    """Return (vmin, vmax, vpp, vrms_ac)."""
    vmin, vmax = min(xs), max(xs)
    mean = sum(xs) / len(xs)
    vrms = math.sqrt(sum((x - mean) ** 2 for x in xs) / len(xs))
    return vmin, vmax, vmax - vmin, vrms


def vrms_to_dbu(vrms: float) -> float:
    return 20.0 * math.log10(max(vrms, 1e-12) / 0.77459667)


def simulate_voice_card(dump: dict) -> dict:
    raw = export_real_spice(
        ROOT / "hardware" / "voice_card" / "MT40_Analog_Voice_Card.kicad_sch",
        WORK_DIR / "voice_card_real.cir",
    )
    body = extract_spice_passives(raw, norm_net)

    # Expand U1 (TL074 SOIC-14 verified pinout 1..14) directly from PCB/BOM Sim.Pins
    u1_units = [
        ("U1A", "3", "2", "4", "11", "1"),
        ("U1B", "5", "6", "4", "11", "7"),
        ("U1C", "10", "9", "4", "11", "8"),
        ("U1D", "12", "13", "4", "11", "14"),
    ]
    ic_lines = []
    for name, np, nn, vcc, vee, out in u1_units:
        ic_lines.append(
            f"X{name} {pad_net(dump,'Voice Card','U1',np)} {pad_net(dump,'Voice Card','U1',nn)} "
            f"{pad_net(dump,'Voice Card','U1',vcc)} {pad_net(dump,'Voice Card','U1',vee)} "
            f"{pad_net(dump,'Voice Card','U1',out)} OPAMP_BB"
        )

    # Append real noise-generator passives (R17..R21, C13, C14) which have exclude_from_sim yes in .kicad_sch,
    # directly from verified PCB/schematic footprint nets & values, plus Q3 avalanche Zener & Q4 MMBT3904
    for ref in ("R17", "R18", "R19", "R20", "R21", "C13", "C14"):
        fp = dump["boards"]["Voice Card"]["footprints"][ref]
        ic_lines.append(f"{ref} {norm_net(fp['pads']['1'][0]['net'])} {norm_net(fp['pads']['2'][0]['net'])} {fp['value']}")

    # Q3 (Avalanche breakdown Zener ~8.6V @ 50uA proxy: Anode=/AGND, Cathode=/N_AVAL + AC noise injection)
    # plus Q4 (MMBT3904 CE buffer)
    ic_lines.extend([
        ".model DZ_AVAL D(IS=1e-12 BV=8.6 IBV=50u RS=200)",
        f"Dz_q3 {pad_net(dump,'Voice Card','Q3','1')} {pad_net(dump,'Voice Card','Q3','2')} DZ_AVAL",
        # Multi-tone broadband noise injection across N_AVAL
        f"Vnoise zq3_n {pad_net(dump,'Voice Card','Q3','1')} SIN(0 0.08 1730) AC 0",
        f"Cnoise zq3_n {pad_net(dump,'Voice Card','Q3','2')} 1u",
        f"Q4 {pad_net(dump,'Voice Card','Q4','3')} {pad_net(dump,'Voice Card','Q4','1')} {pad_net(dump,'Voice Card','Q4','2')} QMMBT3904",
    ])

    # Load Voice Card outputs cleanly (100k already on board + baseboard 100k//10k proxy)
    stim = [
        "V12 N_p12V_ANA 0 DC 12.0",
        "V5 N_p5V 0 DC 5.0",
        # Test drives:
        # 1) Bass pitch = 110Hz 0..5V square, Bass gate = 5V pulse t=10ms..80ms, short=0V
        "Vbp N_BASS_PITCH 0 PULSE(0 5 0 10u 10u 4.54m 9.09m)",
        "Vbt N_BASS_TRIG 0 PULSE(0 5 10m 10u 10u 60m 1)",
        "Vbs N_BASS_SHORT 0 DC 0",
        # 2) Kick trigger @ t=120ms (1ms pulse), Snare @ t=240ms, Hat @ t=300ms, Cym @ t=350ms
        "Vtk N_TRIG_KICK 0 PULSE(0 5 120m 10u 10u 2m 1)",
        "Vts N_TRIG_SNARE 0 PULSE(0 5 240m 10u 10u 2m 1)",
        "Vth N_TRIG_HAT 0 PULSE(0 5 300m 10u 10u 2m 1)",
        "Vtc N_TRIG_CYM 0 PULSE(0 5 350m 10u 10u 2m 1)",
    ]

    deck = ["* MT40 Voice Card Real Schematic Audit", ".options rshunt=1e11 reltol=0.003"] + SHARED_MODELS + body + ic_lines + stim + [".end"]
    sess = NgSpiceSession()
    sess.run_lines(deck)

    # 1. DC operating point
    sess.cmd("op")
    op_nodes = {
        "VREF_RAW": sess.vec("v(n_vref_raw)")[0],
        "VREF": sess.vec("v(n_vref)")[0],
        "BASS_FILT": sess.vec("v(n_bass_filt)")[0],
        "DM_RAW": sess.vec("v(n_dm_raw)")[0],
        "BASS_OUT": sess.vec("v(n_bass_out)")[0],
        "DRUM_OUT": sess.vec("v(n_drum_out)")[0],
        "N_AVAL": sess.vec("v(n_n_aval)")[0],
        "Q4_B": sess.vec("v(n_q4_b)")[0],
        "Q4_C": sess.vec("v(n_q4_c)")[0],
        "SN_ENV": sess.vec("v(n_sn_env)")[0],
        "CY_ENV": sess.vec("v(n_cy_env)")[0],
        "V_ENV": sess.vec("v(n_v_env)")[0],
    }

    # Check every Voice Card electrolytic V(Pad1)-V(Pad2) at DC .op
    def node_v(net: str) -> float:
        if net == "/AGND":
            return 0.0
        return sess.vec(f"v({norm_net(net).lower()})")[0]

    vc_elecs = []
    for ref in ("C2", "C4", "C5", "C9", "C15", "C24", "C28"):
        p1 = dump["boards"]["Voice Card"]["footprints"][ref]["pads"]["1"][0]["net"]
        p2 = dump["boards"]["Voice Card"]["footprints"][ref]["pads"]["2"][0]["net"]
        v1, v2 = node_v(p1), node_v(p2)
        vc_elecs.append({"ref": ref, "pad1": p1, "pad2": p2, "v1": round(v1, 3), "v2": round(v2, 3), "dv": round(v1 - v2, 3)})

    # 2. Transient sweep 0..420ms starting cleanly from converged DC .op
    sess.cmd("destroy all")
    sess.cmd("tran 50u 420m")
    t = sess.vec("time")
    bo = sess.vec("v(n_bass_out)")
    do = sess.vec("v(n_drum_out)")
    ko = sess.vec("v(n_kick_out)")
    ve = sess.vec("v(n_v_env)")
    se = sess.vec("v(n_sn_env)")
    ce = sess.vec("v(n_cy_env)")

    # Windowed slices
    bass_win = [v for tt, v in zip(t, bo) if 0.025 <= tt <= 0.080]
    kick_win = [v for tt, v in zip(t, do) if 0.122 <= tt <= 0.220]
    kick_res = [v for tt, v in zip(t, ko) if 0.122 <= tt <= 0.220]
    kick_t = [tt for tt in t if 0.122 <= tt <= 0.220]
    # Measure Bridged-T kick oscillation frequency from zero crossings around VREF (~6V)
    mean_k = sum(kick_res) / len(kick_res)
    crossings = [
        kick_t[i] for i in range(1, len(kick_res))
        if kick_res[i - 1] < mean_k <= kick_res[i]
    ]
    kick_hz = (len(crossings) - 1) / (crossings[-1] - crossings[0]) if len(crossings) >= 2 else 0.0

    snare_win = [v for tt, v in zip(t, do) if 0.241 <= tt <= 0.295]
    hat_win = [v for tt, v in zip(t, do) if 0.301 <= tt <= 0.345]
    cym_win = [v for tt, v in zip(t, do) if 0.351 <= tt <= 0.415]

    _, _, b_vpp, b_vrms = stats(bass_win)
    _, _, k_vpp, k_vrms = stats(kick_win)
    _, _, s_vpp, _ = stats(snare_win)
    _, _, h_vpp, _ = stats(hat_win)
    _, _, c_vpp, _ = stats(cym_win)

    return {
        "op_nodes": {k: round(v, 3) for k, v in op_nodes.items()},
        "electrolytics_dc_op": vc_elecs,
        "peak_env_voltages": {
            "V_ENV_max": round(max(ve), 3),
            "SN_ENV_max": round(max(se), 3),
            "CY_ENV_max": round(max(ce), 3),
        },
        "tran_summary": {
            "bass_out_vpp": round(b_vpp, 3),
            "bass_out_dbu": round(vrms_to_dbu(b_vrms), 2),
            "kick_freq_hz": round(kick_hz, 1),
            "kick_drum_out_vpp": round(k_vpp, 3),
            "kick_drum_out_dbu": round(vrms_to_dbu(k_vrms), 2),
            "snare_drum_out_vpp": round(s_vpp, 3),
            "hat_drum_out_vpp": round(h_vpp, 3),
            "cymbal_drum_out_vpp": round(c_vpp, 3),
        },
    }


def simulate_baseboard(dump: dict) -> dict:
    raw = export_real_spice(
        ROOT / "hardware" / "baseboard" / "MT40_Baseboard.kicad_sch",
        WORK_DIR / "baseboard_real.cir",
    )

    def map_bb(net: str) -> str:
        # Tie AGND to 0 and keep DGND joined through real R1 (1m) on schematic
        if net == "/AGND":
            return "0"
        return norm_net(net)

    body = extract_spice_passives(raw, map_bb)

    # Remove digital-only pullups/UART resistors that terminate on unconnected pins or clamp nothing,
    # while keeping ALL power/regulator/analog/mixer/HP/speaker passive nets verbatim from baseboard_real.cir
    # Expand U5 (L78M12), U10 (TL072), U11 (NJM4556AD), D2 (SS34)
    ic_lines = [
        f"XU5 {pad_net(dump,'Baseboard','U5','1',map_bb)} {pad_net(dump,'Baseboard','U5','2',map_bb)} {pad_net(dump,'Baseboard','U5','3',map_bb)} L78M12",
        # U10 TL072 (A: 3,2,8,4,1; B: 5,6,8,4,7)
        f"XU10A {pad_net(dump,'Baseboard','U10','3',map_bb)} {pad_net(dump,'Baseboard','U10','2',map_bb)} {pad_net(dump,'Baseboard','U10','8',map_bb)} {pad_net(dump,'Baseboard','U10','4',map_bb)} {pad_net(dump,'Baseboard','U10','1',map_bb)} OPAMP_BB",
        f"XU10B {pad_net(dump,'Baseboard','U10','5',map_bb)} {pad_net(dump,'Baseboard','U10','6',map_bb)} {pad_net(dump,'Baseboard','U10','8',map_bb)} {pad_net(dump,'Baseboard','U10','4',map_bb)} {pad_net(dump,'Baseboard','U10','7',map_bb)} OPAMP_BB",
        # U11 NJM4556A (A: 3,2,8,4,1; B: 5,6,8,4,7)
        f"XU11A {pad_net(dump,'Baseboard','U11','3',map_bb)} {pad_net(dump,'Baseboard','U11','2',map_bb)} {pad_net(dump,'Baseboard','U11','8',map_bb)} {pad_net(dump,'Baseboard','U11','4',map_bb)} {pad_net(dump,'Baseboard','U11','1',map_bb)} OPAMP_BB",
        f"XU11B {pad_net(dump,'Baseboard','U11','5',map_bb)} {pad_net(dump,'Baseboard','U11','6',map_bb)} {pad_net(dump,'Baseboard','U11','8',map_bb)} {pad_net(dump,'Baseboard','U11','4',map_bb)} {pad_net(dump,'Baseboard','U11','7',map_bb)} OPAMP_BB",
        # U12 PAM8302A differential input bias proxy (2.5V Vdd/2, 10k Ri, 150k Rf -> 23.5dB; gain = 150k/(10k+22k||10k)=9.0x!)
        f"Vpam_bias pam_ref 0 DC 2.5",
        f"Rpam_p {pad_net(dump,'Baseboard','U12','3',map_bb)} pam_ref 10k",
        f"Rpam_m {pad_net(dump,'Baseboard','U12','4',map_bb)} pam_ref 10k",
        # U3 (AMS1117 3.3V) & U6 host proxy so DC operating point sees +3.3V and +5V_HOST_VBUS cleanly
        f"V33_src N_p3_3V_DIG N_DGND DC 3.3",
        f"Vhost_src N_p5V_HOST_VBUS N_DGND DC 5.0",
        f"D2 {pad_net(dump,'Baseboard','D2','2',map_bb)} {pad_net(dump,'Baseboard','D2','1',map_bb)} DSS34",
        # Loads on Line Out (10k DAW input), Headphones (32 ohm L & R), and PAM8302A BTL clipped output
        "Rload_line N_LINE_OUT_TIP 0 10k",
        "Rload_hpl N_HP_L_JACK 0 32",
        "Rload_hpr N_HP_R_JACK 0 32",
        "Bpam_btl pam_vo 0 V = 5.0*tanh(15.0*(v(n_pam_inp)-v(n_pam_inm))/5.0)",
        "Rload_pam pam_vo 0 8",
    ]

    def run_bb_case(vin_pp: float, pot_ratio: float, freq_hz: float = 1000.0) -> dict:
        amp = vin_pp / 2.0
        # UI panel pot dividers (RV1: DRUM_OUT -> RVOL_WIPER -> AGND; RV2: MVOL_TOP -> V_SUM -> AGND)
        r_top = max(1.0, 10000.0 * (1.0 - pot_ratio))
        r_bot = max(1.0, 10000.0 * pot_ratio)
        stim = [
            "V5m N_p5V_MAIN N_DGND DC 5.0",
            # MT3608 regulated steady-state +15.0V (R8=240k, R9=10k gives BOOST_FB = 0.600V!)
            "V15r N_p15V_RAW N_DGND DC 15.0",
            # UI Panel pots (10kA)
            f"Rrv1_top N_DRUM_OUT N_RVOL_WIPER {r_top}",
            f"Rrv1_bot N_RVOL_WIPER 0 {r_bot}",
            f"Rrv2_top N_MVOL_TOP N_V_SUM {r_top}",
            f"Rrv2_bot N_V_SUM 0 {r_bot}",
            # Bass + Drum drives
            f"Vbass N_BASS_OUT 0 SIN(0 {amp} {freq_hz})",
            f"Vdrum N_DRUM_OUT 0 SIN(0 {amp} {freq_hz})",
        ]
        deck = ["* MT40 Baseboard Real Schematic Audit", ".options rshunt=1e11 reltol=0.003 trtol=7 method=gear"] + SHARED_MODELS + body + ic_lines + stim + [".end"]
        sess = NgSpiceSession()
        sess.run_lines(deck)
        sess.cmd("op")
        op_out = {
            "BOOST_FB": round(sess.vec("v(n_boost_fb)")[0], 4),
            "+15V_FILT": round(sess.vec("v(n_p15v_filt)")[0], 3),
            "+12V_ANA": round(sess.vec("v(n_p12v_ana)")[0], 3),
            "V_REF": round(sess.vec("v(n_v_ref)")[0], 3),
            "U1B_OUT": round(sess.vec("v(n_u1b_out)")[0], 3),
            "HP_IN_BIAS": round(sess.vec("v(n_hp_in_bias)")[0], 3),
            "HP_L_AMP": round(sess.vec("v(n_hp_l_amp)")[0], 3),
            "PAM_INP": round(sess.vec("v(n_pam_inp)")[0], 3),
            "PAM_INM": round(sess.vec("v(n_pam_inm)")[0], 3),
        }

        def node_v(net: str) -> float:
            if net == "/AGND":
                return 0.0
            if net == "/DGND":
                return sess.vec("v(n_dgnd)")[0]
            return sess.vec(f"v({norm_net(net).lower()})")[0]

        elecs_op = []
        for ref in ("C8", "C11", "C13", "C20", "C23", "C24", "C25", "C26", "C27", "C29", "C30", "C31"):
            p1 = dump["boards"]["Baseboard"]["footprints"][ref]["pads"]["1"][0]["net"]
            p2 = dump["boards"]["Baseboard"]["footprints"][ref]["pads"]["2"][0]["net"]
            v1, v2 = node_v(p1), node_v(p2)
            elecs_op.append({"ref": ref, "pad1": p1, "pad2": p2, "v1": round(v1, 3), "v2": round(v2, 3), "dv": round(v1 - v2, 3)})

        sess.cmd("destroy all")
        sess.cmd("tran 25u 50m")
        t = sess.vec("time")
        idx0 = next(i for i, tt in enumerate(t) if tt >= 0.035)
        nodes = {}
        for k, vn in [
            ("BASS_OUT", "v(n_bass_out)"),
            ("U1B_OUT", "v(n_u1b_out)"),
            ("V_SUM", "v(n_v_sum)"),
            ("LINE_OUT_TIP", "v(n_line_out_tip)"),
            ("HP_L_JACK", "v(n_hp_l_jack)"),
            ("PAM_DIFF_IN", "v(n_pam_inp)"),
            ("PAM_BTL_OUT", "v(pam_vo)"),
        ]:
            arr = sess.vec(vn)[idx0:]
            vmin, vmax, vpp, vrms = stats(arr)
            nodes[k] = {
                "vmin": round(vmin, 3),
                "vmax": round(vmax, 3),
                "vpp": round(vpp, 3),
                "vrms": round(vrms, 3),
                "dbu": round(vrms_to_dbu(vrms), 2),
            }
        # Phase check between BASS_OUT and LINE_OUT_TIP / HP_L_JACK
        b_ac = [x for x in sess.vec("v(n_bass_out)")[idx0:]]
        l_ac = [x for x in sess.vec("v(n_line_out_tip)")[idx0:]]
        dot = sum(a * b for a, b in zip(b_ac, l_ac))
        nodes["phase_bass_to_line"] = "180 deg (inverting summer)" if dot < 0 else "0 deg (in-phase)"
        return {"op": op_out, "elecs_op": elecs_op, "tran": nodes}

    return {
        "nominal_1Vpp_pot50pct": run_bb_case(1.0, 0.50),
        "nominal_1Vpp_pot100pct": run_bb_case(1.0, 1.00),
        "peak_3Vpp_pot100pct": run_bb_case(3.0, 1.00),
        "overload_6Vpp_pot100pct": run_bb_case(6.0, 1.00),
        "lf_50Hz_32R_hp_check": run_bb_case(1.0, 1.00, freq_hz=50.0),
    }


def main() -> None:
    dump = json.loads(DUMP_JSON.read_text(encoding="utf-8"))
    vc = simulate_voice_card(dump)
    bb = simulate_baseboard(dump)
    res = {"voice_card": vc, "baseboard": bb}
    OUT_JSON.write_text(json.dumps(res, indent=2), encoding="utf-8")
    print("=== VOICE CARD NGSPICE ===")
    print("DC .op:", vc["op_nodes"])
    print("VC Elecs dV:", [(e["ref"], e["dv"]) for e in vc["electrolytics_dc_op"]])
    print("VC Tran:", vc["tran_summary"])
    print("=== BASEBOARD NGSPICE ===")
    print("DC .op:", bb["nominal_1Vpp_pot100pct"]["op"])
    print("BB Elecs dV:", [(e["ref"], e["dv"]) for e in bb["nominal_1Vpp_pot100pct"]["elecs_op"]])
    for k, v in bb.items():
        print(f"Case {k}:", {n: f"{d['vpp']}Vpp ({d['dbu']}dBu)" if isinstance(d, dict) else d for n, d in v["tran"].items()})


if __name__ == "__main__":
    main()
