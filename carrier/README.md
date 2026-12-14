# Single receiver on a 16-pin carrier

A routed prototype of one BC817-25 receiver, with a local TLV431A reference
and AOTE SN74LVC1G04DBVR(AT) single inverter. Revision D specifies exact LCSC
part numbers in the native schematic and PCB; the labels identify BUS IN,
RX OUT and RX ONLY. All eighteen SMT parts are on the
front. Sixteen carrier contacts project below the PCB to mate with a socket.
The existing quad schematic is retained in the project root.

- Open [ReceiverCarrier16.kicad_pro](ReceiverCarrier16.kicad_pro).
- [Schematic PDF](docs/ReceiverCarrier16-schematic.pdf).
- [Layout preview](docs/ReceiverCarrier16-layout.png).
- [Assembly drawing](docs/ReceiverCarrier16-assembly.pdf).
- [Layer plots](docs/ReceiverCarrier16-copper.pdf).
- [Prototype Gerbers and drill files](fabrication/ReceiverCarrier16-prototype-Gerbers.zip).
- [JLCPCB assembly BOM](assembly/JLCPCB_BOM.csv) and [corrected CPL](assembly/JLCPCB_CPL.csv).
- [Purchasing and assembly review](docs/PartsReview.md), including stock and Basic/Extended status.
- [Full JLCPCB review package](fabrication/ReceiverCarrier16-JLCPCB-review-package.zip).
- [Engineering BOM](assembly/BOM.csv) and [dated exact part map](assembly/parts.json).
- [Design rule report](docs/ReceiverCarrier16-drc.rpt) and [electrical rule report](docs/ReceiverCarrier16-erc.rpt).

## Mechanical format and pinout

| Item | Value |
| --- | --- |
| Pin rows | 7.62 mm / 300 mil apart |
| Pin pitch | 2.54 mm / 100 mil |
| Board outline | 10.16 mm wide × 22.86 mm long |
| PCB | Two copper layers, 1.0 mm FR-4, nominal 35 µm copper |
| Contact holes | 0.80 mm, plated; 1.45 mm copper pads |
| Track / clearance rules | 0.15 mm / 0.15 mm |
| Vias | 0.60 mm pad / 0.30 mm drill, tented |
| Assembly | Top-side SMT; through-hole socket contacts |

The outline overhangs the end pin centers by 2.54 mm at each end. Check the
22.86 mm length against adjacent parts in the intended socket location.
Select round contact strips or discrete carrier pins with a PCB tail that
fits the 0.8 mm hole and a mating pin suited to the actual socket. Do not
assume a standard square 0.64 mm header is suitable for a machined IC socket.
The carrier footprint describes individual contacts, not a solid DIP package.

Top-view numbering is counter-clockwise, with pin 1 at the marked end:

| Pin | Function |
| --- | --- |
| 1 | BUS input |
| 8 | GND |
| 11 | OUT, 3.3 V push-pull; high when BUS is low |
| 16 | +3.3 V |
| 2–7, 9–10, 12–15 | Unconnected, isolated pads |

This is a new pin assignment, not a DS8640 drop-in replacement.

## Circuit and assembly

Q1/Q2 are the BC817-25 differential pair; Q3 is the emitter follower.
R1 is 120 Ω on the bus input. R4 is 100 Ω on the reference side.
The collector load is 680 Ω, the tail is 200 Ω and feedback is 6.8 kΩ.
U2 has a 220 Ω feed and a 1 kΩ / 5.1 kΩ divider for a nominal 1.48314 V
reference. There is no capacitor across U2. C1 and C2 are 100 nF
bypasses and C3 adds 1 µF bulk capacitance.

U1 is AOTE SN74LVC1G04DBVR(AT) in SOT-23-5. Check pin 1 in the assembly preview.
U2 is TECH PUBLIC TPZTLV431AFTA with 1 REF, 2 cathode and 3 anode.
Q1–Q3 are Nexperia BC817-25,215 and D1 is FUXINSEMI BAT54WS in SOD-323.
All resistors are 0402, 1%, 62.5 mW. R2 dissipates an estimated 34.4 mW
at a steady 3.3 V input at 25 °C. Check thermal margin for the actual bus
voltage, duty cycle and ambient temperature before deployment.

Position CSV coordinates use the bottom-left board datum, with positive Y upward.
The JLCPCB CPL includes the documented supplier-zero rotation corrections.
J1 is manual and excluded from the SMT BOM and CPL.
The assembly drawing identifies parts that are too small to label clearly
on the physical silkscreen. The bottom carries connector legends.

The bottom copper includes a GND pour, alongside routed connections.
The PCB is for **3.3 V only**; no alternate 5 V supply connection is fitted.

## Qualification

KiCad reports **zero design-rule violations, zero unconnected items and
zero schematic-parity issues**. ERC also reports zero violations. Separate
footprint/pad and carrier geometry checks pass for all nineteen footprints. Mechanical and routing
checks do not qualify receiver electrical performance.

The [revision D simulation](../docs/fee-options/README.md) models the new values. U1 is
now a single inverter rather than the hex SN74LVC04A used in that study.
The old timing numbers are not a timing guarantee for this carrier. Verify
propagation delay, hysteresis and clean transitions with the purchased parts,
the real reference and actual PCB parasitics. Bus loading, overshoot and
power-off behaviour also remain prototype measurements. The resistive tail
and reference feed imply roughly 24 mA steady supply demand with BUS at
3.3 V, before additional logic switching current.

## Regeneration

The generated native files remain editable in KiCad. Generator scripts
will overwrite manual edits; keep a copy before running them.

```sh
python3 tools/create_carrier_schematic.py
kicad-cli sch export netlist --format kicadxml --output build/carrier/receiver.xml carrier/ReceiverCarrier16.kicad_sch
# On macOS, use KiCad's Python for the board generator and checker.
KICAD_PYTHON=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
"$KICAD_PYTHON" tools/build_receiver_carrier.py
kicad-cli pcb drc --refill-zones --save-board --schematic-parity --exit-code-violations carrier/ReceiverCarrier16.kicad_pcb
"$KICAD_PYTHON" tools/check_receiver_carrier.py
"$KICAD_PYTHON" tools/export_carrier_assembly.py
```
