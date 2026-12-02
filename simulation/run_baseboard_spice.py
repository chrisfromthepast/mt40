"""Run KiCad 10 ngspice.dll verification on MT40_Baseboard_Audio.cir (50kB BLEND + U10B Unity Buffer)."""

from __future__ import annotations

import ctypes
import json
import os
import pathlib
import subprocess
import sys

KICAD_BIN = pathlib.Path(r"C:\Program Files\KiCad\10.0\bin")
CIR_PATH = pathlib.Path(__file__).resolve().parent / "MT40_Baseboard_Audio.cir"


def _worker(cir_path: pathlib.Path, cmds: list[str]) -> list[str]:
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
    for c in cmds:
        ng.ngSpice_Command(c.encode("utf-8"))
    return logs


def run_case(label: str, r_bass: str, r_drum: str, v_bass_amp: str = "2.075", v_drum_amp: str = "1.675") -> list[str]:
    cmds = [
        f"alter r_blend_bass = {r_bass}",
        f"alter r_blend_drum = {r_drum}",
        f"alter @v_bass[sin] = [ 0 {v_bass_amp} 55 0 0 ]",
        f"alter @v_drum[sin] = [ 0 {v_drum_amp} 120 0 0 ]",
        "op",
        "print v(ana_12v) v(vref) v(blend_wiper) v(blend_bias) v(u1b_out) v(v_sum) v(hp_in_bias) v(hp_l_out) v(hp_l_jack)",
        "tran 50u 250m 150m",
        "meas tran u1b_min MIN v(u1b_out) from=150m to=250m",
        "meas tran u1b_max MAX v(u1b_out) from=150m to=250m",
        "meas tran u1b_pp PP v(u1b_out) from=150m to=250m",
        "meas tran line_pp PP v(line_out) from=150m to=250m",
        "meas tran hp_l_pp PP v(hp_l_jack) from=150m to=250m",
        "meas tran hp_r_pp PP v(hp_r_jack) from=150m to=250m",
        "meas tran hp_amp_min MIN v(hp_l_out) from=150m to=250m",
        "meas tran hp_amp_max MAX v(hp_l_out) from=150m to=250m",
        "let pam_diff = v(pam_inp) - v(pam_inm)",
        "meas tran pam_in_pp PP pam_diff from=150m to=250m",
        "let p_vref = v(vref_div)",
        "let p_blend_in = v(blend_bias) - v(blend_wiper)",
        "let p_sum_out = v(u1b_out) - v(mvol_top)",
        "let p_hp_in = v(hp_in_bias) - v(v_sum)",
        "let p_hp_l = v(hp_l_out) - v(hp_l_cap)",
        "let p_hp_r = v(hp_r_out) - v(hp_r_cap)",
        "meas tran pol_vref MIN p_vref from=150m to=250m",
        "meas tran pol_blend_in MIN p_blend_in from=150m to=250m",
        "meas tran pol_sum_out MIN p_sum_out from=150m to=250m",
        "meas tran pol_hp_in MIN p_hp_in from=150m to=250m",
        "meas tran pol_hp_l MIN p_hp_l from=150m to=250m",
        "meas tran pol_hp_r MIN p_hp_r from=150m to=250m",
    ]
    worker_py = (
        "import json, pathlib, sys; "
        f"sys.path.insert(0, {str(pathlib.Path(__file__).resolve().parent)!r}); "
        "import run_baseboard_spice as r; "
        f"logs = r._worker(pathlib.Path({str(CIR_PATH)!r}), {cmds!r}); "
        "print(json.dumps(logs))"
    )
    res = subprocess.run([sys.executable, "-c", worker_py], capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


def main() -> None:
    cases = [
        ("BLEND_0%_CCW (Bass Solo)", "1", "50k", "2.075", "1.675"),
        ("BLEND_50%_CENTER (50/50 Mix)", "25k", "25k", "2.075", "1.675"),
        ("BLEND_100%_CW (Drums Solo)", "50k", "1", "2.075", "1.675"),
        ("ISOLATION_0%_DRUM_BLEED_CHECK (V_bass=0)", "1", "50k", "0", "1.675"),
        ("ISOLATION_100%_BASS_BLEED_CHECK (V_drum=0)", "50k", "1", "2.075", "0"),
    ]
    for label, rb, rd, vb, vd in cases:
        print(f"\n=== {label} (R_bass={rb}, R_drum={rd}) ===")
        for line in run_case(label, rb, rd, vb, vd):
            s = line.strip()
            if s and not s.startswith(("stdout No.", "Doing", "Note:", "Reference", "Circuit:", "Date:")):
                print(" ", s)


if __name__ == "__main__":
    main()
