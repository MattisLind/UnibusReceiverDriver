# Four receivers and one quad-driver breakaway panel

Revision D, 2026-12-14. Panel: 72.8 × 70 mm, two copper layers, 1.0 mm FR-4.
Four independent single-receiver DIP-16 carriers and one quad-driver DIP-16
carrier; each carrier is 10.16 × 22.86 mm with 7.62 mm pin-row spacing.
All 80 SMT components are on top. Socket contacts are fitted manually.

Each RX1D receiver uses a 120 Ω bus resistor, 200 Ω tail and 1 kΩ / 5.1 kΩ divider for a nominal 1.483 V reference. The reference-side base resistor stays at 100 Ω.

Receiver placement, pads, tracks and vias are preserved. Nexperia BC817-25
C39828 is retained. Selected substitutes are FUXINSEMI BAT54WS C3040452,
TECH PUBLIC TPZTLV431AFTA C48586730 and AOTE SN74LVC1G04DBVR(AT) C54973433.
The driver uses Basic JSCJ 2N7002 C8545 and four 10 kohm pull-downs.

- [Native project](ReceiverDriverPanel.kicad_pro)
- [Schematic PDF](docs/ReceiverDriverPanel-schematic.pdf)
- [Copper layer drawings](docs/ReceiverDriverPanel-copper.pdf)
- [BOM](assembly/JLCPCB_BOM.csv) and [placement file](assembly/JLCPCB_CPL.csv)
- [Validation](docs/validation.json)
- [Review package](fabrication/ReceiverDriverPanel-review-package.zip)

## Assembly and separation

Use the Gerbers, BOM and CPL supplied together in the review package.
CPL coordinates use the panel bottom-left datum, positive Y upward.
The five circuits are electrically isolated, including their supplies and grounds.
The panel has six routed apertures, ten perforated tabs, fifty 0.5 mm mouse-bite
holes, three 2 mm tooling holes and three 1 mm fiducials. The routing gaps are
2 mm. Support the carriers when cutting the tabs; trim residual tabs flush.
Mouse-bite rows sit 0.6 mm outside the nominal carrier ends to preserve copper.

Receiver pinout: 1 BUS input, 11 logic output, 8 GND, 16 +3.3 V.
Driver input/bus pin pairs: 2/15, 3/14, 5/12, 7/10. Pin 8 is GND;
pin 16 is reserved for +3.3 V but electrically unconnected on the driver.
Other contacts are isolated. Neither carrier is a pin-compatible DS8640 replacement.

## Checks and remaining qualification

Receiver, driver and panel pass native ERC, DRC, connectivity and schematic
parity checks. Independent checks verify copied routing, isolated circuits,
Nexperia identities and 80 SMT placements. See docs/validation.json.

**Check AOTE inverter rotation in JLCPCB's assembly preview.** Its exact
supplier library was unavailable; the CPL uses a 180-degree supplier-zero
correction based on the standard SOT-23-5 convention. Other available polarized
supplier footprints were checked by lead axis. See assembly/rotation-review.csv.

This is a prototype review package. Manufacturer DFM acceptance of the routed
tabs and assembly preview remain external checks; no order has been submitted.
The low-cost inverter has typical timing only. Exact-part receiver speed and
2N7002 sink performance at minimum 3.3 V logic-high voltage need hardware
qualification. See ../docs/DriverSimulationResults.md and ../docs/ComponentCostReview.md.
Stock snapshots are dated per line in assembly/BOM.csv. Check the four expected loading fees at checkout. The 200 Ω tail is rated 62.5 mW. At 3.3 V bus high the model predicts 34.4 mW steady at 25 °C. Verify temperature and bus excursions on hardware.
