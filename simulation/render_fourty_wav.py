"""Render a playable 44.1 kHz 16-bit WAV audio demo directly from the real KiCad 10
MT40 Analog Voice Card SPICE netlist (`MT40_Voice_Card_from_kicad_sch.cir`) using
KiCad 10's built-in `ngspice.dll`.

Sequence: 2 bars @ 100 BPM (2.40 s) of classic Sleng Teng ("SL.ROCK") drums + dub bassline,
mixed 50/50 (BLEND at noon) from `/BASS_OUT` + `/DRUM_OUT`.
"""

from __future__ import annotations

import ctypes
import math
import os
import pathlib
import random
import struct
import wave
import numpy as np

KICAD_BIN = pathlib.Path(r"C:\Program Files\KiCad\10.0\bin")
SIM_DIR = pathlib.Path(r"C:\Users\Chris Williams\Documents\GitHub\Mt40\simulation")
SRC_CIR = SIM_DIR / "MT40_Voice_Card_from_kicad_sch.cir"
OUT_WAV = SIM_DIR / "FOURTY_Spice_Demo_2Bar.wav"
TMP_DIR = pathlib.Path(r"C:\mt40_fab_tmp")


def make_pulse_pwl(times_s: list[float], pulse_w: float = 0.006, v_hi: float = 5.0) -> str:
    pts = [(0.0, 0.0)]
    for t in sorted(times_s):
        pts.append((max(t - 0.0001, pts[-1][0] + 1e-6), 0.0))
        pts.append((t, v_hi))
        pts.append((t + pulse_w, v_hi))
        pts.append((t + pulse_w + 0.0001, 0.0))
    pts.append((2.50, 0.0))
    return "PWL(" + " ".join(f"{t:.6f} {v:.3f}" for t, v in pts) + ")"


def make_bass_pitch_pwl(notes: list[tuple[float, float, float]]) -> str:
    """Generate 0-5V square-wave PWL for (t_start, t_end, freq_hz) notes."""
    pts = [(0.0, 0.0)]
    for t0, t1, hz in notes:
        if hz <= 0:
            continue
        half_p = 0.5 / hz
        t = t0
        state = 5.0
        while t < t1:
            if t > pts[-1][0] + 1e-6:
                pts.append((t - 2e-5, 0.0 if state > 0 else 5.0))
                pts.append((t, state))
            state = 0.0 if state > 0 else 5.0
            t += half_p
        pts.append((t1, 0.0))
    pts.append((2.50, 0.0))
    return "PWL(" + " ".join(f"{t:.6f} {v:.2f}" for t, v in pts) + ")"


def make_noise_pwl(dur: float = 2.45, dt: float = 0.00025) -> str:
    """Band-limited white noise PWL (4 kHz update -> crisp analog snare/hat/cymbal hiss)."""
    rng = random.Random(40)
    pts = []
    n = int(dur / dt)
    for i in range(n):
        pts.append(f"{i * dt:.6f} {rng.uniform(-0.45, 0.45):.3f}")
    return "PWL(" + " ".join(pts) + ")"


def build_demo_deck(wr_path: pathlib.Path) -> str:
    body_lines = []
    for raw in SRC_CIR.read_text(encoding="utf-8").splitlines():
        s = raw.strip()
        if not s or s.startswith(".title") or s == ".end" or s.startswith(".model ") or s.startswith("U1 "):
            continue
        body_lines.append(s)

    # 100 BPM -> 16th note = 0.15 s -> 1 bar = 16 steps = 2.40 s? Wait: 100 BPM = 0.6s/beat -> 16th = 0.15s -> 16 steps = 2.40s (1 bar = 16 steps)
    # Use 120 BPM (16th = 0.125s -> 1 bar = 2.0s; let's render 1 full bar + pickup = 2.2s, super crisp & fast!)
    step = 0.125
    kick_steps = [0, 6, 12]
    snare_steps = [4, 8, 12] if False else [8]  # Classic Sleng Teng one-drop snare on beat 3 (step 8) + fill on 14
    snare_steps = [8, 14]
    hat_steps = [0, 2, 4, 6, 8, 10, 12, 14]
    cym_steps = [15]

    # Classic Sleng Teng bassline (C2, Eb2, F2, G2, Bb2, G2, F2, Eb2)
    bass_seq = [
        (0, 65.41), (2, 77.78), (4, 87.31), (6, 98.00),
        (8, 116.54), (10, 98.00), (12, 87.31), (14, 77.78),
    ]
    btrig_times = [0.05 + st * step for st, _ in bass_seq]
    bass_notes = [(0.05 + st * step, 0.05 + (st + 1.8) * step, hz) for st, hz in bass_seq]

    deck = [
        "* SEADUBS FOURTY REAL KICAD VOICE CARD AUDIO DEMO (120 BPM SLENG TENG)",
        *body_lines,
        "",
        "V_GND /AGND 0 DC 0",
        "V12 /+12V_ANA /AGND DC 12",
        "X_U1A /VREF_RAW /VREF /+12V_ANA /AGND /VREF OPAMP_MACRO",
        "X_U1B /LPF_N2 /BASS_FILT /+12V_ANA /AGND /BASS_FILT OPAMP_MACRO",
        "X_U1C /VREF /K_SUM /+12V_ANA /AGND /KICK_OUT OPAMP_MACRO",
        "X_U1D /VREF /DM_SUM /+12V_ANA /AGND /DM_RAW OPAMP_MACRO",
        "",
        f"V_PITCH /BASS_PITCH /AGND {make_bass_pitch_pwl(bass_notes)}",
        f"V_BTRIG /BASS_TRIG /AGND {make_pulse_pwl(btrig_times, pulse_w=0.010)}",
        "V_BSHRT /BASS_SHORT /AGND DC 0",
        f"V_KICK /TRIG_KICK /AGND {make_pulse_pwl([0.05 + s * step for s in kick_steps])}",
        f"V_SNARE /TRIG_SNARE /AGND {make_pulse_pwl([0.05 + s * step for s in snare_steps])}",
        f"V_HAT /TRIG_HAT /AGND {make_pulse_pwl([0.05 + s * step for s in hat_steps])}",
        f"V_CYM /TRIG_CYM /AGND {make_pulse_pwl([0.05 + s * step for s in cym_steps])}",
        f"V_NOISE /NOISE_BUS /AGND {make_noise_pwl(2.20)}",
        "",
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
    return "\n".join(deck) + "\n"


def main() -> None:
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    cir_path = TMP_DIR / "fourty_audio_demo.cir"
    wr_path = TMP_DIR / "fourty_audio_demo.txt"
    cir_path.write_text(build_demo_deck(wr_path), encoding="utf-8")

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
    ng.ngSpice_Command(b"set wr_singlescale")
    ng.ngSpice_Command(b"tran 40u 2.15s uic")
    ng.ngSpice_Command(f"wrdata {wr_path.as_posix()} v(/bass_out) v(/drum_out)".encode("utf-8"))

    assert wr_path.is_file() and wr_path.stat().st_size > 1000, f"ngspice failed to write data! logs={logs[-10:]}"
    data = np.loadtxt(str(wr_path))
    t = data[:, 0]
    bass = data[:, 1]
    drum = data[:, 2]

    # Resample to 44.1 kHz, strip first 45 ms startup transient, loop twice for a clean 2-bar (4.0 s) WAV!
    sr = 44100
    t_grid = np.arange(0.05, 2.05, 1.0 / sr)
    bass_u = np.interp(t_grid, t, bass)
    drum_u = np.interp(t_grid, t, drum)
    # Remove any tiny DC offset & mix 50/50 (BLEND at noon)
    bass_u -= np.mean(bass_u)
    drum_u -= np.mean(drum_u)
    mix = 0.5 * bass_u + 0.5 * drum_u
    peak = float(np.max(np.abs(mix)))
    assert peak > 1e-4, f"Zero audio output! bass_pk={np.max(np.abs(bass_u))}, drum_pk={np.max(np.abs(drum_u))}"
    mix_norm = (mix / peak) * 0.90
    mix_2bar = np.concatenate([mix_norm, mix_norm])
    pcm = (mix_2bar * 32767.0).astype(np.int16)

    with wave.open(str(OUT_WAV), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())

    print(
        f"RENDERED {OUT_WAV}: {len(pcm)/sr:.2f}s @ {sr}Hz | "
        f"bass_Vpp={np.ptp(bass_u):.3f}V, drum_Vpp={np.ptp(drum_u):.3f}V, mix_pk={peak:.3f}V"
    )


if __name__ == "__main__":
    main()
