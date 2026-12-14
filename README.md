# Discrete four channel bus receiver

**Production design** — [Revision D panel](panel/README.md) and [single receiver](carrier/README.md) use the [four-fee resistor selection](docs/fee-options/README.md). The root quad schematic and baseline simulations below describe the earlier shared-reference test circuit.

The project has been restarted around NPN long-tailed pairs and a **TI
SN74LVC04A** hex inverter. The previous comparator schematic, driver board,
receiver carrier, panel and fabrication files have been removed. This revision
contains a new single-sheet quad receiver schematic and runnable SPICE tests.

- Open [UnibusReceiverDriver.kicad_pro](UnibusReceiverDriver.kicad_pro) in KiCad 10.
- [Single-channel DIP-16 carrier: PCB, schematic and assembly files](carrier/README.md)
- [Quad schematic PDF](docs/DiscreteReceiver.pdf)
- [Transistor selection and DS8640 timing comparison](docs/TransistorSelection.md)
- [Simulation results and limitations](docs/SimulationResults.md)
- [2N7002 driver SPICE results](docs/DriverSimulationResults.md)
- [Component cost review and selected C3040452 diode](docs/ComponentCostReview.md) (historical review)
- [Transient waveforms](simulation/results/transient.png)
- [Hysteresis curves](simulation/results/hysteresis.png)

- [Four-receiver plus quad-driver panel and assembly package](panel/README.md)

## Circuit

Each channel uses two **BC817-25** transistors as a differential pair. Their
emitters share a **180 Ω tail resistor**. The bus drives one base through
100 Ω; the other base receives the shared reference through 100 Ω.
The reference-side collector has a 680 Ω pull-up and a BAT54WS Schottky
clamp from base to collector to limit saturation.

A third BC817-25 forms an emitter follower with a 1 kΩ pull-down. It shifts
the collector signal down by approximately one base-emitter voltage before
driving one inverter of U1. This provides a suitable low input level for
the LVC gate. **Bus low gives output high.**

Each output feeds its own reference-side base through **6.8 kΩ**. A rising
bus turns the reference-side transistor off, raises its collector, and drives
the inverter output low. The feedback then lowers that transistor's base
voltage, reinforcing the transition. The four feedback nodes remain separate.

The shared reference uses **TLV431AIDBZR**, a 220 Ω feed resistor, and a
1.91 kΩ / 10 kΩ divider. The calculated unloaded setpoint is
`1.24 × (1 + 1.91 / 10) = 1.47684 V`, neglecting reference-pin current and
regulation errors. The lower reference compensates the differential stage
and buffer trip point to center the simulated bus thresholds near 1.5 V.
The feed resistor provides roughly 8.3 mA at nominal supply. No capacitor
is fitted directly across the shunt.
[TI reference datasheet](https://www.ti.com/lit/ds/symlink/tlv431.pdf).

U1 uses four gates; its two spare inputs are grounded and their outputs are
unconnected. C1 bypasses U1, C2 bypasses the analogue supply, and C3 is bulk
supply capacitance. Resistors have provisional 0603 footprints. The
transistors use SOT-23 and D1–D4 use **SOD-323 BAT54WS**, with pin 1 cathode
and pin 2 anode.
[Vishay BAT54WS datasheet](https://www.vishay.com/docs/86465/bat54ws.pdf).

## Supplies and interfaces

**3.3 V is the default supply for everything.** Fit the zero-ohm R28 link.
J2 remains an analogue-stage test connector. **The selected resistor values
are for 3.3 V**: the 5 V simulation has an inadequate logic-low margin and
misses the delay target. A 5 V variant needs resistor redesign. Always
remove R28 before feeding J2; U1 and the reference remain at 3.3 V.
The TI LVC device accepts inputs up to 5.5 V and has specified input levels
of 0.8 V maximum low and 2.0 V minimum high at a 2.7–3.6 V supply.
[TI SN74LVC04A datasheet](https://www.ti.com/lit/ds/symlink/sn74lvc04a.pdf).

| Connector | Pin | Signal |
| --- | --- | --- |
| J1 | 1 | +3V3 |
| J1 | 2 | GND |
| J1 | 3, 4 | BUS1, OUT1 |
| J1 | 5, 6 | BUS2, OUT2 |
| J1 | 7, 8 | BUS3, OUT3 |
| J1 | 9, 10 | BUS4, OUT4 |
| J2 | 1, 2 | VANA, GND; optional separate analogue supply |

These are generic prototype connectors; footprints are unassigned. The
previous DIP carrier pinout and PCB dimensions do not constrain this draft.
The simulation covers the TI **SN74LVC04A**; a 74AC04 or another manufacturer's
LVC04 requires its own input-level and model check.

## SPICE results

At 3.3 V, 25 °C, a 0.2–3.3 V bus pulse with 2 ns edges, and a 15 pF output
load, the simulated delays are **16.7 ns bus rising/output falling** and
**20.4 ns bus falling/output rising**. Quasi-static trips are about
**1.525 V rising and 1.475 V falling**, giving **50 mV hysteresis**.

BC817-25 is the first part in the requested list to meet the DS8640 delay
targets in the tuned circuit model. With a 0–3 V bus pulse and a 1.5 V output
measurement threshold, the comparison gives **12.3 ns to low / 18.0 ns to
high**, against DS8640 maximum delays of **30 ns / 35 ns** at 25 °C. The
comparison uses a capacitive load, without the DS8640 fan-out-of-ten DC load;
it does not establish full DS8640 equivalence.
[National DS8640 datasheet](https://media.digikey.com/pdf/Data%20Sheets/National%20Semiconductor%20PDFs/DS7640,%20DS8640.pdf).

These are estimates using the installed LTspice NXP-tagged BC817-25 family
model and TI's typical behavioural logic model, not exact-part timing guarantees. The reference is ideal in SPICE. Brief recrossings
appear during very slow transitions and in some supply/parasitic sensitivity cases; see the results report before treating
the circuit as a glitch-free Schmitt receiver. No hardware speed or maximum
operating frequency has been established.

The resistive tail draws increasing current as the bus rises. At a 3.3 V
bus high, the simulated analogue stage draws about **17.2 mA per channel**.
Four high inputs therefore draw roughly **77 mA including the reference
feed**, before additional logic/switching current. This is a material power
tradeoff of the current prototype.

## Reproduce and verify

Install ngspice and create a Python plotting environment:

```sh
python3 -m venv build/sim-venv
build/sim-venv/bin/python -m pip install -r simulation/requirements.txt
build/sim-venv/bin/python simulation/run.py
build/sim-venv/bin/python simulation/compare_transistors.py
```

The runner enables ngspice's PSpice compatibility in each generated work
directory. Raw decks, waveforms and logs are under `build/spice/`. The model
files and [model provenance](simulation/models/README.md) are included.
[Numerical summaries](simulation/results/summary.csv) include supply,
temperature, load, capacitance, transistor gain, mismatch, reference, logic
threshold and pulse-frequency sensitivity runs.

For a quick editable one-channel experiment, run `ngspice -b nominal.cir`
from `simulation/` after creating `build/`. The supplied local `.spiceinit`
enables PSpice compatibility. This prints both propagation delays and saves
the waveform to `build/nominal-waveform.txt`.

The schematic passes ERC with **zero errors and zero warnings**
([report](docs/receiver-erc.rpt)). Export and verify its connectivity with:

```sh
mkdir -p build
kicad-cli sch export netlist --format kicadxml --output build/discrete-receiver.xml UnibusReceiverDriver.kicad_sch
python3 tools/check_netlist.py build/discrete-receiver.xml
```

[tools/create_schematic.py](tools/create_schematic.py) regenerates the sheet
and overwrites manual edits. Keep the native schematic as the working design.

Before a PCB revision, qualify exact transistor and diode parts, input loading
and transients, power-off behaviour, the real shared reference during
simultaneous switching, and the slow-ramp recrossings on a prototype.
The [single-channel carrier](carrier/README.md) has a separate two-layer PCB;
its single-gate inverter and layout require their own electrical qualification.
