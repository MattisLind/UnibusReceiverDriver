# Revision D panel feeder fees

Revision D implements the four-fee version in the [panel](../../panel/README.md) and [receiver](../../carrier/README.md). Both options use the same footprints and placement coordinates as revision C. The five-fee CSV is for comparison only. Checked 2026-12-14.

[JLCPCB's Economic assembly pricing](https://jlcpcb.com/blog/reduce-pcb-assembly-cost-prototype)
waives loading fees for Basic and Preferred Extended parts. The [weekly economic parts list](https://lrks.github.io/jlcpcb-economic-parts/active.html)
marks C25130 and C25917 as Preferred, explaining the difference between eight Extended
BOM entries and six charged lines. The estimates use the quoted $3 per type and exclude
component prices and all other charges. Verify classifications in the order preview.

| Receiver position (x = 1 to 4) | Original, $18 | [Five fees, $15](panel-5-fees.csv) | [Four fees, $12](panel-4-fees.csv) |
|---|---|---|---|
| Rx01 bus input | 100 Ω | unchanged | [120 Ω C25079](https://jlcpcb.com/partdetail/0402WGF1200TCE/C25079) |
| Rx02 tail | 180 Ω C413069 | [200 Ω C25087](https://jlcpcb.com/partdetail/0402WGF2000TCE/C25087) | 200 Ω C25087 |
| Rx08 upper divider | 1.91 kΩ C36951 | unchanged | [1 kΩ C11702](https://jlcpcb.com/partdetail/C11702) |
| Rx09 lower divider | 10 kΩ | unchanged | [5.1 kΩ C25905](https://jlcpcb.com/partdetail/26648-0402WGF5101TCE/C25905) |

All substitutes are Basic 0402 1%. Rx04 stays 100 Ω and driver R501–R504 stay 10 kΩ.
The remaining four fees cover C3040452, C39828, C48586730 and C54973433.

## Receiver checks

[Project ngspice model](../../simulation/run.py), 3.3 V, 25 °C, 15 pF, 2 ns edges.
Pulse delays use 0.2–3.3 V input and 1.65 V output crossing. Trips use the last crossing
on each 0.0025 V/µs ramp. Analog current excludes the shunt feed and inverter.

| BOM | Ideal reference | Rising / falling trip | Hysteresis | tPHL / tPLH | High-bus analog current per receiver |
|---|---:|---:|---:|---:|---:|
| Original | 1.47684 V | 1.5251 / 1.4748 V | 50.3 mV | 16.70 / 20.41 ns | 17.17 mA |
| Five | 1.47684 V | 1.5208 / 1.4704 V | 50.4 mV | 15.99 / 21.61 ns | 15.74 mA |
| Four | 1.48314 V | 1.5275 / 1.4771 V | 50.4 mV | 10.71 / 21.56 ns | 15.73 mA |

The four-fee version with the original 100 Ω input produced ten extra output
crossings in five nominal periods. Changing just the bus-side resistor to 120 Ω
removed those extra crossings. All three tabulated versions produced ten transitions
in five nominal periods. With 0–3 V input and 1.5 V output measurement the four-fee
version gave 11.92 / 18.98 ns.

Separate pulse checks of the four-fee version at 3.0 and 3.6 V supply, −20 and 70 °C,
5 pF collector parasitic, 30 pF output load, 1.4–1.6 V input and ideal reference offsets
of ±5, ±10 and ±20 mV showed no missing or extra crossings. The original and five-fee
variants had extra crossings at 3.0 V, and the five-fee version also at +5 mV reference offset.
All three showed four extra crossings on the slow ramp. Check slow edges, threshold and
timing on hardware before adopting a variant. The simulation uses an ideal reference
and a TI logic model in place of the actual TECH PUBLIC and AOTE devices.
