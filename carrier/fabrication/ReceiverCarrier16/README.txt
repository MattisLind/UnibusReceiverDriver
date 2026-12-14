ReceiverCarrier16 revision D — receiver-only prototype, 2026-12-14

Two layers; 22.86 x 10.16 mm; 1.0 mm FR-4; nominal 35 um copper.
SMT assembly on FRONT only; F.Paste is the only paste layer.
Tented vias: 0.30 mm drill. Carrier contacts: sixteen 0.80 mm plated holes.
Minimum track/clearance: 0.15/0.15 mm. Copper/edge clearance: 0.25 mm.
Gerbers, drills and positions share the bottom-left board datum.

Pin 1 BUS IN; pin 11 RX OUT (3.3 V logic); pin 16 +3.3 V; pin 8 GND.
Other pins isolated. This board contains a receiver and no bus driver.

Assembly inputs: JLCPCB_BOM.csv and JLCPCB_CPL.csv in ../../assembly.
Exact LCSC part numbers are specified; do not infer a generic equivalent.
The CPL includes supplier-zero rotation corrections for Q1-Q3, U1 and U2.
Check the assumed U1 rotation in the supplier preview.
All 18 SMT placements are top-side. J1 is manual carrier-contact assembly,
not a DIP IC; choose contacts to suit the actual socket and 0.8 mm PCB holes.

DRC: 0 violations, 0 unconnected, 0 schematic parity issues. ERC: 0 violations.
Electrical timing and bus-loading/powered-off behaviour need prototype checks.
See ../../docs/PartsReview.md for selected parts, stock snapshot and orientation review.
