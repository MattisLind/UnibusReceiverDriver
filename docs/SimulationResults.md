# Discrete receiver simulation results

ngspice 47, run on 2026-11-28. The single-sheet quad schematic now uses
**BC817-25** for all twelve transistors. See the [selection report](TransistorSelection.md)
for all six requested candidates and the DS8640 comparison. These are model
estimates, not hardware measurements or guaranteed maximum delays.

## Selected circuit and nominal timing

Each channel uses an NPN differential pair with a **180 Ω tail resistor**,
**680 Ω collector resistor**, 100 Ω bus/reference resistors, a BAT54-family
base-to-collector Schottky clamp and an emitter follower with a 1 kΩ pull-down.
A TI SN74LVC04A inverter provides the output and feeds the reference-side
base through 6.8 kΩ. Bus low gives output high.

The model is the installed LTspice NXP-tagged BC817-25 family model. Nominal
conditions are 3.3 V, 25 °C, an ideal 1.47684 V reference, a 0.2–3.3 V bus
pulse with 2 ns edges and 400 ns period, 15 pF output load, 2 pF extra
collector capacitance and 1 pF extra reference-base capacitance. Junction
capacitances are included in the transistor/diode models as well.

Measured from bus 1.5 V to output 1.65 V:

- Bus rising / output falling, tPHL: **16.70 ns**.
- Bus falling / output rising, tPLH: **20.41 ns**.
- Settled inverter input: **0.566 V low / 2.664 V high**.
- Output extremes after settling: **0.0014 / 3.295 V**.

The standalone [ngspice testbench](../simulation/nominal.cir) agrees with the
runner's waveform interpolation. The nominal pulse has ten output transitions
for five input periods, without extra crossings.

For the separate **DS8640 delay benchmark**, a 0–3 V input and 1.5 V output
measurement level give **12.33 / 18.01 ns**. National's maximum delays are
30 / 35 ns at 25 °C and 5 V. The comparison includes 15 pF capacitance but
**does not reproduce its fan-out-of-ten DC load**; our logic supply is 3.3 V.
[National DS8640 datasheet](https://media.digikey.com/pdf/Data%20Sheets/National%20Semiconductor%20PDFs/DS7640,%20DS8640.pdf).

![Nominal transient](../simulation/results/transient.png)

## Hysteresis and output recrossings

At a quasi-static ramp of 0.0025 V/µs:

| Feedback | Rising bus trip | Falling bus trip | Width |
| --- | --- | --- | --- |
| 6.8 kΩ | 1.52509 V | 1.47480 V | 50.29 mV |
| Disconnected | 1.49757 V | 1.49715 V | 0.42 mV |

The reference divider centers the simulated thresholds near 1.5 V. Residual
width without feedback includes finite-ramp delay. At 0.1 V/µs, the apparent
width grows to 66.78 mV, including propagation lag.

Very slow feedback-connected ramps produce four extra crossings, with a
maximum first-to-final span of **1.93 ns**. The trip-point
measurements use the final crossing in each transition group. Fast pulses
also recross in the 3.0 V supply and zero-added-collector-capacitance cases:
20 output edges instead of the expected ten. The corresponding rising-input
transitions finally settle after 16.63 ns and 14.11 ns respectively, but
include short glitches. Neither case counts as clean pulse reproduction.

The runner associates each response with its own input half-cycle and records
both first and final crossing delays. It retains recrossing counts and minimum
pulse widths, so a glitch cannot be mistaken for a negative propagation delay.
These results do not establish glitch-free Schmitt operation. Verify slow
ramps, supply variation and realistic layout capacitance on the prototype.

![Simulated hysteresis](../simulation/results/hysteresis.png)

## Sensitivity sweep

Each row changes one assumption from the nominal circuit. Temperatures
change the discrete models while TI's inverter remains typical. Threshold
sensitivity cases deliberately change a copy of TI's model; they are not
manufacturer-supplied process corners.

| Case | tPHL, ns | tPLH, ns |
| --- | --- | --- |
| 3.3 V nominal | 16.70 | 20.41 |
| Bus 1.4–1.6 V | 44.39 | 41.10 |
| 5 V analogue / 3.3 V logic | 3.51 | 60.94 |
| −20 °C discrete models | 20.51 | 20.49 |
| 70 °C discrete models | 8.47 | 20.14 |
| 10 pF added collector capacitance | 21.04 | 22.29 |
| Gate trip assumption 0.8 V | 2.83 | 34.94 |
| Gate trip assumption 2.0 V | 28.11 | 17.04 |

Small-overdrive delays exceed the DS8640 full-swing delay targets. The 5 V
analogue experiment also fails: its inverter input low is about 1.17 V,
above TI's 0.8 V maximum logic-low level, and its high-going delay is about
61 ns. **Use the selected resistor values at 3.3 V.** J2 is a test connector;
a working 5 V version requires resistor redesign. U1 must remain at 3.3 V,
and R28 must be removed before applying any external analogue supply.
[TI SN74LVC04A datasheet](https://www.ti.com/lit/ds/symlink/sn74lvc04a.pdf).

The full 28-case [numerical summary](../simulation/results/summary.csv) also
covers gain mismatch, input offset, reference changes, output load and supply
variation. These are exploratory one-factor runs, not simultaneous worst-case
corners or resistor-tolerance qualification.

## Repeated pulses

Five input periods are simulated per frequency; these are observations,
not a frequency rating. All pulse widths below include any short recrossings.

| Frequency | Minimum low pulse | Minimum high pulse | Clean ten-edge response |
| --- | --- | --- | --- |
| 5 MHz | 103.89 ns | 96.11 ns | Yes |
| 10 MHz | 52.61 ns | 47.39 ns | Yes |
| 20 MHz | 11.22 ns | 1.34 ns | No |
| 25 MHz | 5.56 ns | 0.17 ns | No |

At 20 and 25 MHz, extra crossings and short pulses prevent a clean response.
The short measured delays there reflect pulse history, not improved speed.
Downstream pulse-width requirements and exact hardware need separate checks.

## Current and shared reference

The analogue stage draws **3.72 mA per low-bus channel**
and **17.17 mA per 3.3 V high-bus channel**. The ideal reference
separately supplies **0.775 mA per low-bus channel**. Four high inputs
imply roughly **77 mA including the reference feed**, before additional logic
and switching current. The resistive tail makes current increase with bus voltage.

The physical shared reference is TLV431AIDBZR with a 220 Ω feed and a
1.91 kΩ / 10 kΩ divider. Its nominal unloaded calculation is
`1.24 × (1 + 1.91 / 10) = 1.47684 V`, neglecting reference-pin current and
regulation error. Nominal feed is 8.29 mA; after the 0.124 mA divider and
four low-bus channel loads, about **5.06 mA** remains for the shunt.
[TI TLV431 datasheet](https://www.ti.com/lit/ds/symlink/tlv431.pdf).

This is a static budget. An ideal reference does not verify real shunt
startup, stability or four-channel interaction during simultaneous switching.

## Reproduction and remaining limits

Run `build/sim-venv/bin/python simulation/run.py` and
`build/sim-venv/bin/python simulation/compare_transistors.py`.
Generated decks, copied models, logs and raw waveforms remain in `build/spice/`.

- [Model provenance](../simulation/models/README.md).
- [Machine-readable sweep](../simulation/results/summary.json).
- [Candidate comparison](../simulation/results/transistor_comparison.csv).
- [Transient PDF](../simulation/results/transient.pdf) and [hysteresis PDF](../simulation/results/hysteresis.pdf).
- [Schematic PDF](DiscreteReceiver.pdf) and [ERC report](receiver-erc.rpt).

The exact manufacturer/lot, bus source impedance and input current, full bus
swing and overshoot, power-off behaviour, actual parasitics and shared-reference
coupling remain unqualified. No full DS8640 electrical equivalence is claimed.
Only TI SN74LVC04A is simulated; 74AC04 has not been checked. The separate
[single-channel DIP-16 carrier](../carrier/README.md) uses SN74LVC1G04 and
has its own PCB. These results do not qualify that inverter or its layout.
