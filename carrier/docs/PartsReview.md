# Revision D receiver purchasing and assembly

Use the [Gerbers](../fabrication/ReceiverCarrier16-prototype-Gerbers.zip),
[14-line assembly BOM](../assembly/JLCPCB_BOM.csv) and [corrected CPL](../assembly/JLCPCB_CPL.csv)
together. All 18 SMT placements are on top. J1 is a manual set of sixteen contacts.
The [engineering BOM](../assembly/BOM.csv) records manufacturer, order codes,
classification, stock and observation dates. Inventory can change before ordering.

The RX1D marking identifies the 120 Ω input, 200 Ω tail and 1 kΩ / 5.1 kΩ
divider revision. R2 uses UNI-ROYAL C25087 rated 62.5 mW. For 3.3 V bus high,
the nominal simulation predicts 34.4 mW steady and 35.3 mW peak during
the pulse test at 25 °C. Recheck derating at higher temperatures and with
bus overshoot. This carrier is intended for 3.3 V operation.

**Check U1 pin 1 in the JLCPCB preview.** The 180° correction for the AOTE part
is assumed from the package convention. The other polarized parts were checked
against supplier pad axes. Confirm the D1 cathode and all pin 1 marks.

| References | Native KiCad angle | Supplier zero correction | JLCPCB CPL angle |
| --- | --- | --- | --- |
| Q1, Q2, Q3 | 0° | +180° | 180° |
| U1 | 0° | +180° | 180° |
| U2 | 90° | +180° | 270° |
| D1 | 0° | 0° | 0° |

The board passed KiCad ERC, DRC, connectivity and schematic parity checks.
Verify switching on slow ramps and timing with the actual AOTE gate, FUXINSEMI
diode and TECH PUBLIC shunt before relying on simulated performance.
