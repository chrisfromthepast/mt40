# MT40 Hardware & PCB Verification Rules

These rules apply unconditionally across `C:\Users\Chris Williams\Documents\GitHub\Mt40` for all agents, scripts, and contributors.

## 1. Never Author IC Pinouts or Footprints from Memory
- **NEVER** type IC pin assignments (`pin 1..N`), symbol definitions, or footprint pads from memory or AI summaries into Python scripts, netlists, or `.kicad_sym`/`.kicad_mod` files.
- Every IC symbol and footprint MUST come from KiCad's vetted built-in libraries, SnapEDA/UltraLibrarian, or LCSC/EasyEDA, **OR** be cross-checked pin-for-pin (`1..N`) directly against the manufacturer's official datasheet PDF saved under `docs/datasheets/`.

## 2. Schematic-First Workflow Only
- **NEVER** generate a `.kicad_sch` to match an existing `.kicad_pcb`, and **NEVER** patch electrical signal/power nets, pad numbers, or pinouts directly inside `.kicad_pcb` using scripts or regexes.
- All electrical changes MUST flow strictly: **Schematic -> ERC -> Forward-Annotate (`Update PCB from Schematic`) -> PCB Layout**.

## 3. Mandatory Signed Polarity Audit
- For every polarized capacitor and diode, verify **signed voltage** `V(Pad 1) - V(Pad 2) > 0` across all operating and fault conditions (`+14.5V`, `+12V_ANA`, `+5V_MAIN`, `+3.3V_DIG`, and AC-coupled audio nodes biased at `+6V V_REF`).
- Check coupling caps between `+6V V_REF`-biased op-amps and `GND`-referenced pots/loads (`C_BOUT`, `C_DOUT`, headphone outputs): Pad 1 (`+`) MUST face the higher DC node (`+6V V_REF`), and Pad 2 (`-`) MUST face `GND`.

## 4. Pre-Routing & Pre-Fab BOM, Fit, Rotation & Stock Gate
- Validate the draft BOM on JLCPCB/LCSC/DigiKey **before** finalizing routing, and re-verify before generating fabrication zips:
  - **Live availability & lifecycle:** Reject `EOL`, `NRND`, or `0`-stock parts unless the user explicitly approves an alternative or hand sourcing.
  - **Voltage & dielectric derating:** Confirm `>= 2×` voltage margin over peak steady voltage + transients. Keep small-case Class-II ceramics (`X5R`/`Y5V`) out of series audio signal paths; use `C0G/NP0` or film for filter/resonator caps (`C_K1`, `C_K2`, `C3`, `C4`).
  - **Mechanical & pin fit:** Verify real component package `Ø × H`, lead span, and mounting tab offsets directly from manufacturer PDFs (critical for the `MFP 1620` / `PTA2043` combo footprint).
  - **Pick-and-Place (`CPL`):** Verify CPL rotations against JLCPCB's visual 3D preview and actual `0°` tape-and-reel reference.

## 5. Signal Chain Headroom, In-KiCad SPICE Simulation & Rail Isolation
- Compute and tabulate `Vpp`, `Vrms`, `dBu`, phase polarity, and DC bias at every analog stage before tapeout.
- Run KiCad's built-in `ngspice` simulator directly on the real `.kicad_sch` (with verified `Sim.Pins` mappings):
  - **Transient (`.tran`) sweeps** verifying Bass long/short envelopes, Sallen-Key filter response, Bridged-T kick frequency/decay, noise drum gating, and Summing/Headphone/Speaker headroom.
  - **DC operating point (`.op`) checks** across all rails, virtual ground (`V_REF`), diodes, and polarized capacitors.
- Keep `+12V_ANA` / `AGND` cleanly separated from noisy digital/boost currents (`+5V_MAIN`, `MT3608`, `PAM8302A`, `ESP32-S3` `+3.3V_DIG` / `DGND`) with a single controlled star-ground tie.
- Verify every `ESP32-S3-WROOM-1` pin against the official Espressif datasheet (confirming a **non-`V` 3.3V `VDD_SPI` module** so `GPIO47/48` operate at `3.3V`, not `1.8V`).

## 6. KiCad ERC/DRC Is Not Electrical Verification
- **NEVER** declare a board verified or production-ready from KiCad ERC/DRC (`0` errors) alone.
- Before any fabrication export, complete and sign off: (a) raw PDF pin-by-pin (`1..N`) check for every IC, (b) signed polarity table, (c) live BOM/derating/fit/CPL check, and (d) real-schematic `ngspice` `.tran` + `.op` verification. Explicitly mark anything unverified as **UNVERIFIED**.

## 7. Respect User Part Choices
- **NEVER** silently substitute user-chosen chips (`CD4050B`, `78L12`, `MFP 1620`, `PTA2043`, `PAM8302A`, `NJM4556A`, `MT3608`, `SY6280AAC`). Flag electrical, thermal, or supply-chain defects clearly in [docs/DESIGN_AUDIT.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/DESIGN_AUDIT.md) and [PLAN.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/PLAN.md) so the user decides.

## 8. Initial Concept & Approved Reference Design Are Sacrosanct
- **NEVER** silently alter enclosure construction, key/button sizes or uniformity, panel ergonomics, branding, or industrial design from the user's original concept or approved reference mockups. If a mechanical or PCB constraint seems to conflict with an approved visual/ergonomic element, stop and propose options rather than inventing silent changes.
- Archive every user-uploaded design reference under `docs/reference/` before generating derivative drawings or renders.
- **NEVER** run `Remove-Item`, `rm`, or `del` on workspace files inside the repository; use the out-of-repo scratch directory for temporary scripts and intermediate files.

## 9. Inclusive Terminology & Clean Panel Text
- **NEVER** use the words `master` or `slave` anywhere in silkscreen, schematics, BOMs, code, comments, or documentation. Use **`OUTPUT`** for the output level knob and `controller`/`host` / `peripheral`/`target` for serial buses.
- Do **NOT** print micro-text labels inside narrow orange section divider bars (`RHYTHM`, `VOLUME`) or bass key note names on FR4 panels.
