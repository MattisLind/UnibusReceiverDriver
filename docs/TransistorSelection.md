# Surface-mount transistor selection

**Select BC817-25 for the prototype**, the first item in the requested list.
Use it for all three transistors per receiver channel, twelve in total.
The selection requires tuning the circuit; it is not a passing substitution
with the original resistor values. The native schematic and SPICE defaults
now agree on these values:

| Item | Selected value |
| --- | --- |
| Transistors | BC817-25, SOT-23, pins 1 base / 2 emitter / 3 collector |
| Collector resistor | 680 Ω, previously 1.5 kΩ |
| Tail resistor | 180 Ω, previously 220 Ω |
| Reference divider upper/lower | 1.91 kΩ / 10 kΩ, nominal 1.47684 V |
| Input/reference base resistors | 100 Ω each |
| Output feedback | 6.8 kΩ |
| Follower pull-down | 1 kΩ |
| Supply / inverter | 3.3 V / TI SN74LVC04A |

The [Nexperia BC817 datasheet](https://assets.nexperia.com/documents/data-sheet/BC817_SER.pdf)
confirms the surface-mount package, pinout and gain grades. The simulation
uses an installed LTspice BC817-25 family model tagged NXP, not a qualified
model of every current BC817 manufacturer. Keep the manufacturer and gain
grade controlled when purchasing prototype parts.

## Speed target and result

The National DS8640 specifies at 25 °C and nominal 5 V supply:

| Output transition | DS8640 typical | DS8640 maximum | Selected circuit model |
| --- | --- | --- | --- |
| High to low, tPHL | 15 ns | 30 ns | 12.33 ns |
| Low to high, tPLH | 23 ns | 35 ns | 18.01 ns |

DS8640 test notes specify a 0–3 V input, measurement from input 1.5 V to
output 1.5 V, 15 pF total output capacitance and fan-out of ten.
[National DS8640 datasheet, page 2](https://media.digikey.com/pdf/Data%20Sheets/National%20Semiconductor%20PDFs/DS7640,%20DS8640.pdf).

For the discrete receiver comparison, supplies are 3.3 V, input edges are
2 ns, output capacitance is 15 pF, and the same 1.5 V measurement levels are
used. **The fan-out-of-ten DC load is not reproduced.** This establishes a
comparable delay target for a CMOS-loaded receiver, not complete electrical
equivalence to DS8640 or guaranteed hardware maximum delays.

One-at-a-time checks give 18.32 / 17.98 ns at 0 °C and 9.61 / 17.89 ns at
70 °C. Raising the model's assumed inverter trip to 2.0 V gives
27.73 / 14.95 ns. Temperature changes only the discrete models; the TI
inverter remains typical. These are not simultaneous production corners.

With the normal project pulse of 0.2–3.3 V and output measured at 1.65 V,
delays are 16.70 / 20.41 ns. Quasi-static bus trips are approximately
1.525 V rising and 1.475 V falling, about 50 mV hysteresis.

## All requested candidates, in order

| Requested part | Assessment |
| --- | --- |
| **BC817** | **First choice as BC817-25**, with the tuning above. Original circuit model: 35.52 / 18.48 ns, missing the 30 ns low-going target. Tuned circuit model: 12.33 / 18.01 ns. |
| **BC546** | NPN, but TO-92 through-hole: excluded by the surface-mount requirement. BC546B family model gives 23.67 / 10.81 ns with the original circuit. [onsemi datasheet](https://www.onsemi.com/pdf/datasheet/bc546-d.pdf). |
| **2N2907** | PNP; it cannot replace the NPNs in this topology. A complementary circuit would need redesign. The 2N2907A family sheet also shows TO-18. [onsemi datasheet](https://www.onsemi.com/download/data-sheet/pdf/2n2907a-d.pdf). |
| **PNT523T503E0-2** | PRISEMI NPN in SOT-523; electrically plausible. No exact usable transient model found, so receiver delay is unverified. Its frequency-response figure alone cannot establish propagation delay. [Manufacturer datasheet hosted by LCSC](https://datasheet.lcsc.com/datasheet/pdf/4ceb00f524894322a8038c8203aebec5.pdf?productCode=C110719). |
| **LMBT3904TT1G** | LRC NPN in SC-89, requiring a different footprint. Electrically plausible; exact-part receiver speed remains unverified. Generic 2N3904 results cannot qualify it. [LRC datasheet](https://www.lrc.cn/Upload/PDF/Product/SWBJ/LMBT3904TT1G.pdf). |
| **MMBT2369A** | Fast NPN in SOT-23, a plausible fallback. A 2N2369 family model gives 22.26 / 8.82 ns in the original circuit, not exact MMBT2369A qualification. It comes later in the requested list. [onsemi datasheet](https://www.onsemi.com/download/data-sheet/pdf/mmbt2369a-d.pdf). |

All original-circuit comparisons use 1.5 kΩ collector, 220 Ω tail and
1.45576 V reference. The available Rohm-tagged BC817-16 model gives
50.59 / 41.89 ns there: this demonstrates why the name BC817 alone is
insufficient to qualify arbitrary substitutions. Manufacturer and grade
both differ; it is not a worst-case corner of the selected BC817-25.

## Reproduction and practical limits

Run `build/sim-venv/bin/python simulation/compare_transistors.py` for the
[14-case comparison](../simulation/results/transistor_comparison.csv).
The [main simulation report](SimulationResults.md) covers the selected
circuit's wider sensitivity sweep and model provenance.

The tuned circuit meets the delay target in the nominal model, but some
supply/parasitic sensitivity cases produce brief output recrossings. Slow
ramps also show short recrossings. Small overdrive gives longer delays.
Those findings prevent treating this as a fully qualified receiver.
The selected 3.3 V resistor set also cannot be used unchanged at 5 V: the
simulated inverter input low is about 1.17 V and the high-going output delay
is about 61 ns. The schematic marks J2 as a test supply connection only.

Input loading at the full bus swing, overshoot, power-off behaviour, and
simultaneous switching through the real shared reference remain unqualified.
The circuit has a resistive tail and base-current input, so this speed
comparison must not be read as proof of DS8640 bus-loading compatibility.
Confirm timings and clean transitions with the exact purchased parts before
freezing a PCB or asserting maximum-delay compliance.
