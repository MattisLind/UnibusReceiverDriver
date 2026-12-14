# Component cost and substitution review

Checked **2026-11-28**, USD. **PCB work is paused at the user's request.**
The user selected **FUXINSEMI BAT54WS / C3040452 for D1**. This decision is
recorded here; the native schematic, PCB, production BOM/CPL and fabrication
archives still describe revision B and have not been changed. Apply the new
purchasing identities together when that work resumes. No routing change is
needed for the selected diode's SOD-323 package.

The [dated source snapshot](ComponentCostReview.json) records exact identities,
price tiers, source hashes and separate LCSC/JLC inventories. Figures below
use the published **100-piece pricing tier**, before promotional discounts,
assembly charges, Extended setup fees, shipping and taxes. They are unit prices,
not a quotation for assembling a panel. Check the required purchase multiples
and assembly inventory at order time.

| Function | Candidate | Package | Unit USD at 100-piece tier | LCSC stock | JLC orderable / class | Assessment |
| --- | --- | --- | ---: | ---: | --- | --- |
| D1 clamp, **selected** | [FUXINSEMI BAT54WS, C3040452](https://www.lcsc.com/product-detail/C3040452.html) | SOD-323 | 0.0128 | 68,200 | 67,262 / Extended | Appropriate prototype replacement; package matches |
| Reference | [TECH PUBLIC TPZTLV431AFTA, C48586730](https://www.lcsc.com/product-detail/C48586730.html) | SOT-23 | 0.0636 | 1,910 | 1,644 / Extended | Reasonable prototype candidate; check regulation/startup on hardware |
| Single inverter | [AOTE SN74LVC1G04DBVR(AT), C54973433](https://www.lcsc.com/product-detail/C54973433.html) | SOT-23-5 | 0.0377 | 7,160 | 7,169 / Extended | Correct supply and pinout; typical timing only |
| Driver, preferred for Basic assembly | [JSCJ 2N7002, C8545](https://www.lcsc.com/product-detail/C8545.html) | SOT-23 | 0.0153 | 4,967,450 | 5,427,074 / **Basic** | Retain 2N7002 baseline; qualify exact part at minimum gate-high voltage |
| Driver, lower bare-part price | [JSMSEMI 2N7002, C916396](https://www.lcsc.com/product-detail/C916396.html) | SOT-23 | 0.0112 | 997,050 | 998,826 / Extended | Saves 0.0041 per FET; extra assembly setup may outweigh that |

LCSC and JLC quantities are separate snapshots, which explains their differences.
The reference stock is thousands rather than tens, but is the smallest stock
among these candidates and should be rechecked before a larger run. The old
export scripts require 10,000 orderable as a conservative screening rule; the
reference and inverter do **not** meet that existing rule. They have not silently
been added to the production BOM or passed off as satisfying it.

At the same 100-piece tier, the existing TI reference C56765 is $0.1017,
the TI inverter C7827 is $0.0513 and the Diodes clamp C124205 is $0.0869.
Those three line items total **$0.2399 per receiver** versus **$0.1141** for
the proposed three substitutes, approximately **52% less**. The remaining
receiver components and assembly costs are not included in this comparison.

## Selected BAT54WS

The [FUXINSEMI datasheet, version 2.1](https://datasheet.lcsc.com/datasheet/pdf/e1cb8654e3c1892905e5735e2c2fdc32.pdf?productCode=C3040452)
specifies a single Schottky diode in SOD-323, marking L9, 200 mA continuous
forward current, 30 V reverse breakdown and 21 V DC blocking rating. Its
maximum forward drops are 0.32 V at 1 mA and 0.40 V at 10 mA. It specifies
10 pF maximum terminal capacitance at 1 V / 1 MHz, 5 ns reverse recovery
under its stated 10 mA test and 2 µA maximum leakage at 25 V. These ratings
are suitable for the receiver's base-to-collector clamp at milliamp currents.

The body dimensions are 1.6–1.8 mm by 1.2–1.4 mm and the lead span is
2.5–2.75 mm, consistent with the existing SOD-323 footprint. Keep the cathode
on COL and the anode on BREF. Verify supplier tape polarity when regenerating
assembly files. This is a reasonable prototype substitution; the earlier
Vishay-tagged BAT54 family simulation is not an exact FUXINSEMI model or a
guarantee of receiver speed. Verify hysteresis and propagation delay on the
assembled receiver.

Other suggested diodes were checked:

| LCSC code | Identity / package | Finding |
| --- | --- | --- |
| C55258619 | ALJ BAT54A, SOT-23 | Dual common-anode; requires a different footprint |
| C7502705 | R+O BAT54W, SOD-123 | Single diode, but requires a different footprint |
| C2926171 | FOSAN BAT54, SOT-23 | Single diode, but requires a different footprint |
| C55125707 | TDD BAT54HT1G, SOD-323 | JLC lists 8,475 orderable, Extended, $0.0072 at 1–499; exact LCSC page and TDD datasheet unavailable during review, so capacitance/recovery/polarity were not verified |
| C7502694 | R+O BAT54WS, SOD-323 | Documented 10 pF / 6 ns alternative; lower stock than selected FUXINSEMI |

The [TDD JLC listing](https://jlcpcb.com/partdetail/TDD-BAT54HT1G/C55125707)
is not an onsemi datasheet: sharing the BAT54HT1G name does not establish
identical capacitance or switching behavior. FUXINSEMI was selected because
its exact supplier datasheet and substantial inventory could be checked.

## Reference and inverter candidates

The [TECH PUBLIC datasheet](https://datasheet.lcsc.com/datasheet/pdf/66a33604c42169ae22a2daeefd871b8c.pdf?productCode=C48586730)
gives a 1.24 V nominal reference, ±0.5% initial tolerance, 0.1–100 mA
operating cathode current and the existing pin assignment: **1 REF, 2 cathode,
3 anode**. It can operate at the present approximately 1.477 V setpoint;
the ordinary 2.495 V TL431 cannot. Its maximum reference input current of
4 µA can add about **7.64 mV** through the 1.91 kΩ upper divider resistor.
The existing 220 Ω feed supplies about 8.3 mA before divider and analogue
loading. Check cathode-current margin, actual threshold, startup and stability
with the purchased part. The current design has no capacitor across the shunt.

The [AOTE datasheet, B1, 2026-04-07](https://datasheet.lcsc.com/datasheet/pdf/751b2ee913782d7ec0099af7024f037f.pdf?productCode=C54973433)
supports 3.3 V operation, with **1 NC, 2 A, 3 GND, 4 Y, 5 VCC**. At
3.3 V ±0.3 V it lists **4.2 ns typical** propagation delay with 50 pF / 500 Ω
test loading, but no maximum propagation delay. It specifies VIH ≥2.2 V,
VIL ≤0.8 V and an input transition limit of 10 ns/V at this supply. This is
reasonable for a prototype; it does not establish DS8640-like guaranteed
receiver timing. The earlier TI hex-inverter SPICE model does not qualify
this AOTE part. Test clean switching on slow bus ramps as well as delay.

## ALJ BC817 candidate C22400355

[C22400355](https://www.lcsc.com/product-detail/C22400355.html) is an **ALJ
BC817**, an NPN in SOT-23 with **1 base, 2 emitter, 3 collector**, matching
the existing footprints. It is listed as generic BC817 rather than the
currently specified BC817-25 gain grade. Its quoted LCSC price is **$0.0117
at 50+**, or **$0.0090 at 500+**; JLC classifies it as Extended.

The [exact ALJ datasheet, B May 2023](https://datasheet.lcsc.com/datasheet/pdf/8759e598b4d60406afac6ee4409b8360.pdf?productCode=C22400355)
specifies 45 V VCEO, 500 mA DC collector current, gain 100–600 at 100 mA /
1 V, minimum fT of 100 MHz at 10 mA / 5 V, and **10 pF typical collector
capacitance at 10 V / 1 MHz**. The [Nexperia BC817 series datasheet](https://assets.nexperia.com/documents/data-sheet/BC817_SER.pdf)
gives **3 pF typical** at the same reverse voltage and frequency, and
BC817-25 has gain 160–400 at 100 mA / 1 V. The ALJ part's broader gain range
and higher stated capacitance mean the earlier NXP-tagged BC817-25 model
cannot establish its timing. Higher node capacitance can slow this receiver;
no exact ALJ transient model was found, so it has not been assigned invented
SPICE timings or declared a DS8640-speed replacement.

Availability is also unresolved: the live LCSC detail response showed **0
stock**, and the live [JLC listing](https://jlcpcb.com/partdetail/ALJ-BC817/C22400355)
showed **2,428 displayed but 0 orderable**. An older cached LCSC web result
showed 151,350, so it should not be used as evidence of current availability.
**Do not select C22400355 for the assembly BOM on these checks.** Retain
Nexperia BC817-25 C39828 pending a stocked alternative with suitable
electrical evidence or prototype measurements. No transistor assignment was
changed.

## FOSAN BC817-40 candidate C2926190

**C2926190 is a reasonable low-cost prototype candidate**, with substantially
more stock than the ALJ candidate. [LCSC](https://www.lcsc.com/product-detail/C2926190.html)
lists **155,450** and **$0.0129 at 50+ / $0.0100 at 500+**, before discounts.
[JLC](https://jlcpcb.com/partdetail/FOSAN-BC81740/C2926190) lists **155,637
displayed / 155,549 orderable**, Extended. Checked 2026-11-28; these are
separate inventory snapshots, not reservations.

It is **FOSAN BC817-40, SOT-23**, with supplier-library pinout **1 B, 2 E,
3 C**, matching the existing layout. The [FOSAN datasheet](https://datasheet.lcsc.com/datasheet/pdf/45ebd77d8051829028458b711ecc0def.pdf?productCode=C2926190)
specifies 45 V VCEO, 500 mA collector current and gain **250–600 at
VCE=1 V / IC=100 mA**. This is the **-40** grade, rather than the current
Nexperia **-25** grade (160–400 under that gain test). It specifies fT
**100 MHz minimum at 5 V / 10 mA**, and collector capacitance **10 pF
typical at VCB=10 V / 1 MHz**, versus Nexperia's 3 pF typical at the same
capacitance test conditions.

To investigate timing margin, [a reproducible sensitivity study](../simulation/bc81740_sensitivity.py)
uses the existing NXP-tagged **BC817-40 family model**, ideal reference,
TI SN74LVC04A model and current resistors. It adds constant capacitances
across base and collector of each of the three transistors. The family
model implies about 3.56 pF depletion capacitance at 10 V; adding 6.5 pF
approximately reaches the FOSAN datasheet's 10 pF value at that one bias.
This does not reproduce its capacitance curve, charge storage or exact gain.
These are simulation assumptions, **not extra fitted capacitors**.

Conditions follow the earlier DS8640 delay comparison: 3.3 V, 25 °C,
0–3 V bus, 2 ns source edges, 15 pF output load, input/output measured at
1.5 V; fan-out-of-ten DC loading is not included.

| Exploratory model case | tPHL | tPLH | Within 30 / 35 ns delay benchmark? |
| --- | ---: | ---: | --- |
| Existing BC817-25 family model | 12.33 ns | 18.01 ns | Yes |
| BC817-40 family model | 16.49 ns | 17.28 ns | Yes |
| BC817-40 plus 6.5 pF B-C per transistor | **23.79 ns** | **21.17 ns** | **Yes** |
| BC817-40 plus 12 pF B-C per transistor | 29.02 ns | 24.51 ns | Yes, narrow tPHL margin |

All four SPICE runs completed with ten output transitions for five input
periods, no missing responses and no extra output crossings. Results and
model/include hashes are in [bc81740_capacitance.json](../simulation/results/bc81740_capacitance.json).
The unchanged baseline reproduces the earlier 12.33 / 18.01 ns result.

**Recommendation:** C2926190 is worth trying on the prototype without a
layout change. The study suggests useful timing margin despite the larger
capacitance, but does **not** qualify exact FOSAN parts or a simultaneous
FOSAN/AOTE/FUXINSEMI substitution. No exact usable FOSAN transient model was
found. Verify receiver delay, hysteresis, clean switching and device spread
with the actual parts before declaring DS8640-like speed. The purchasing
candidate is recorded; transistor assignments and production files remain
unchanged while PCB work is paused.

```sh
build/sim-venv/bin/python simulation/bc81740_sensitivity.py
```

## Driver

The [driver SPICE report](DriverSimulationResults.md) explores the original
2N7002 circuit with direct 3.3 V control and a 10 kΩ gate-source pull-down.
The inexpensive CJ and JSMSEMI datasheets specify on-resistance at **5 V
and 10 V**, not 3.3 V. Typical family-model results are encouraging; they do
not qualify either exact purchased part at 3.3 V. A high-impedance input
eventually releases the bus, but takes much longer than actively driving low.

The requested four-receiver plus quad-driver breakaway panel remains pending
while PCB work is paused. No panel, new carrier or revised fabrication
package has been generated in this review.
