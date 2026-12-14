# 2N7002 open-drain driver SPICE results

ngspice 47, run **2026-11-28**. **Typical family-model estimates, not exact
manufacturer qualification.** No schematic, PCB, production BOM or panel files
were changed. The requested PCB work remains paused.

The original driver is a 2N7002 with source grounded, drain to the bus,
direct 3.3 V logic control and a 10 kΩ gate-to-source pull-down. A high input
asserts the bus low; a low input releases it. There is no on-board bus pull-up.

## Load and model

The main test represents two UNIBUS terminators, each **178 Ω to +5 V and
383 Ω to ground**, plus an external lumped bus capacitance. These values are
documented in DEC's [PDP-11 Bus Handbook](https://bitsavers.org/pdf/dec/pdp11/handbooks/PDP-11_Bus_Handbook_1979.pdf).
Their combined DC equivalent is **3.4135 V through 60.761 Ω**. A zero-volt
output would sink about 56.18 mA from this termination alone. Receiver loads
and terminator/supply tolerances can increase the required sink current;
70 mA is explored separately, not claimed as a complete bus specification.

Unless varied, the test uses 25 °C, a 0–3.3 V command with 2 ns source edges,
**25 Ω source resistance representing the logic output**, and 200 pF external
bus capacitance. The source resistance is a simulation assumption, not an
added series resistor in the original circuit. The 10 kΩ pull-down causes
about 0.33 mA static logic-output load. MOSFET nonlinear capacitances are
included in addition to the external capacitance.

The [model](../simulation/driver/models/2N7002-family.lib) is the historical
Fairchild-tagged 2N7002 VDMOS model from the installed LTspice `standard.mos`.
Its electrical parameters are preserved; only descriptive `mfg`, `Vds`, `Ron`
and `Qg` catalogue fields are omitted. ngspice recognizes the VDMOS model
without compatibility warnings. Its hash and simulator identification are in
[provenance.json](../simulation/driver/results/provenance.json).

This model is **not** an exact CJ C8545 or JSMSEMI C916396 model. Both actual
supplier datasheets have a 2.5 V maximum threshold, but threshold is measured
at only 250 µA; neither guarantees adequate sink performance at 3.3 V gate
drive. The model uses Vto=1.6 V. A threshold shift and weaker transconductance
are explored explicitly below; these are sensitivity experiments, not vendor
production corners. Its temperature parameters are also incomplete, so the
85 °C run is a sensitivity, not a worst-case temperature qualification.

This is a **lumped load simulation**, not a transmission-line simulation.
It does not predict cable reflections, connector/PCB inductance, shared-ground
bounce, four-channel simultaneous switching, termination supply impedance or
ESD/overshoot survival. No extracted layout parasitics are included.

## Nominal results

Delays are measured from the ideal command's 50% crossing to **50% of the
settled bus swing**. Rise/fall times use 10–90% of that swing.

| External bus capacitance | Bus-low voltage | Sink current | Assert delay | Release delay | Release rise time |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 50 pF | 0.198 V | 52.91 mA | 6.84 ns | 9.88 ns | 15.19 ns |
| 200 pF | 0.198 V | 52.91 mA | 8.81 ns | 16.45 ns | 34.31 ns |
| 500 pF | 0.198 V | 52.91 mA | 12.06 ns | 29.28 ns | 73.86 ns |
| 1000 pF | 0.198 V | 52.91 mA | 16.83 ns | 50.46 ns | 140.38 ns |

At 200 pF the bus crosses **below 0.7 V after 13.87 ns**, and on release
crosses **above 1.5 V after 13.70 ns**, relative to the corresponding command
midpoints. Static MOSFET dissipation is about **10.5 mW** per channel in the
asserted state. The model predicts a brief approximately 3.57 V bus maximum
on assertion and 0.072 V minimum during driven release due to capacitive gate
coupling; these are not predictions of actual cable ringing.

![Simulated assertion, driven release and high-impedance release](../simulation/driver/results/driver-transients.png)

![Delay versus external lumped bus capacitance](../simulation/driver/results/load-sweep.png)

## Control strength, supply and release behavior

At the same 200 pF load, changing the command-high voltage to 3.0 V raises
the nominal bus low to **0.237 V**, with assertion/release delays of
**10.89 / 16.01 ns**. At 2.7 V the bus low is **0.307 V**, with
**14.62 / 15.46 ns** delays. These remain typical-model results.

Increasing the assumed logic source resistance from 10 Ω to 100 Ω changes
assertion delay from **6.10 ns to 20.62 ns**. Release delay changes from
15.66 ns to 20.42 ns. The driving logic's current capability and minimum
VOH therefore matter as well as the nominal 3.3 V supply.

If the input becomes **high impedance after being high**, the 10 kΩ
pull-down discharges the gate. At 200 pF, the bus reaches 50% of its swing
after about **1.045 µs** and crosses 1.5 V after **0.923 µs**. Thus the
pull-down provides an eventual default release, not a fast disable function.
At startup with no prior gate charge, it holds the device off; actual
power-sequencing transients and coupled gate charge still need measurement.

A weaker external pull-up releases more slowly. With 1 kΩ to 3.3 V and
200 pF, simulated release delay is **245 ns** and 10–90% rise time is
**554 ns**, despite a 0.012 V bus low. Pull-up/termination and bus capacitance
largely determine release speed once the MOSFET switches off.

## Sink margin and limits

A separate DC drain-voltage sweep gives these nominal bus voltages at
**70 mA**:

| Command high, with 25 Ω source and 10 kΩ pull-down | Model bus voltage at 70 mA |
| ---: | ---: |
| 2.7 V | 0.471 V |
| 3.0 V | 0.332 V |
| 3.3 V | 0.269 V |
| 3.6 V | 0.231 V |

Shifting only the model Vto to **2.5 V** at 3.3 V control raises the loaded
bus low to **0.530 V** and assertion delay to **27.95 ns**. Combining
Vto=2.5 V with Kp reduced from 0.17 to 0.08 A/V² and a 3.0 V command
leaves the bus at **2.833 V**, sinking only **9.55 mA**: it **fails to assert
a valid low**. This illustrates the gap left by an unguaranteed 3.3 V
on-resistance; it is not an assertion about the incidence of such parts.

Transient capacitor-discharge current also exceeds the steady current.
The 1000 pF case reaches approximately **142 mA briefly**, above the
115 mA continuous rating in the selected low-cost 2N7002 datasheets. The
simulation does not establish a permissible pulsed-current or safe-operating
area rating for that exact device. Check pulse ratings, real drive waveform
and heating when qualifying a large bus load.

Keep the **2N7002 baseline for a prototype**, but do not call it a guaranteed
UNIBUS driver at 3.3 V based on these simulations. Measure the exact purchased
part at minimum logic VOH, maximum sink current and temperature; check
assertion/release under the actual termination and cable load. C8545 is a
well-stocked Basic assembly candidate; C916396 is cheaper per component but
Extended. Neither supplier's 5 V / 10 V RDS(on) specification establishes a
3.3 V guarantee.

- [CJ C8545 datasheet](https://datasheet.lcsc.com/datasheet/pdf/a141b8bd86b14475955ac8c4d3eea0a8.pdf?productCode=C8545)
- [JSMSEMI C916396 datasheet](https://datasheet.lcsc.com/datasheet/pdf/fb893faa5e47d98c997506ffec3ddbd5.pdf?productCode=C916396)

## Reproduce and inspect

```sh
build/sim-venv/bin/python simulation/driver/run.py
```

The runner performs **17 transient and 5 DC runs**. It checks that every
transient completes and that settled drain current agrees with termination
KCL; ngspice logs are checked for errors and unsupported parameters.
Generated test decks, models, full waveforms and logs are retained in
`build/spice-driver/`. Representative CSV waveforms, both plots in PNG/PDF,
[summary.csv](../simulation/driver/results/summary.csv),
[summary.json](../simulation/driver/results/summary.json) and provenance are
retained in `simulation/driver/results/` (representative waveform CSVs are
gzip-compressed). The raw DC curves are under
`build/spice-driver/dc_*/curve.txt`.

A [standalone nominal deck](../simulation/driver/nominal.cir) is also provided.
Run `ngspice -b nominal.cir` from `simulation/driver/`; its text waveform
output is `results/nominal-standalone.txt`.
