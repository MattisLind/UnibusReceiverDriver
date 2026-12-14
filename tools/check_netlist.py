#!/usr/bin/env python3
"""Check the exported schematic against the simulated channel topology."""
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
xml = ET.parse(sys.argv[1] if len(sys.argv) > 1 else ROOT / 'build/discrete-receiver.xml').getroot()
components = {c.attrib['ref']: c for c in xml.find('components')}
pin_net = {(node.attrib['ref'], node.attrib['pin']): net.attrib['name']
           for net in xml.find('nets') for node in net.findall('node')}


def same(*pins):
    names = [pin_net[(ref, str(pin))] for ref, pin in pins]
    assert len(set(names)) == 1, (pins, names)


def value(ref, expected):
    assert components[ref].findtext('value') == expected, (ref, expected)


assert len(xml.findall('design/sheet')) == 1
assert len(components) == 51, len(components)
distinct_domains = [('J1', '1'), ('J1', '2'), ('J2', '1'), ('U2', '2'), ('U2', '1')]
for channel, input_pin, output_pin in [(1, 1, 2), (2, 3, 4), (3, 5, 6), (4, 9, 8)]:
    qb, qr, qf = (f'Q{3 * channel - 2}', f'Q{3 * channel - 1}', f'Q{3 * channel}')
    base = 6 * (channel - 1)
    ri, rt, rc, rr, rp, rf = (f'R{base + i}' for i in range(1, 7))
    diode = f'D{channel}'
    for ref in (qb, qr, qf):
        value(ref, 'BC817-25')
    for ref, expected in [(ri, '100'), (rt, '180'), (rc, '680'),
                          (rr, '100'), (rp, '1k'), (rf, '6.8k')]:
        value(ref, expected)
    value(diode, 'BAT54WS')
    same((ri, 1), ('J1', 2 * channel + 1))
    same((ri, 2), (qb, 1))
    same((qb, 2), (qr, 2), (rt, 1))
    same((qb, 3), (qf, 3), (rc, 1), ('R28', 2), ('J2', 1), ('C2', 1))
    same((qr, 3), (qf, 1), (rc, 2), (diode, 1))
    same((qr, 1), (rr, 1), (rf, 1), (diode, 2))
    same((rr, 2), ('U2', 2))
    same((qf, 2), (rp, 1), ('U1', input_pin))
    same((rf, 2), ('U1', output_pin), ('J1', 2 * channel + 2))
    same((rt, 2), (rp, 2), ('J1', 2))
    distinct_domains.extend([(ri, '1'), (qb, '1'), (qb, '2'), (qr, '3'),
                             (qr, '1'), (qf, '2'), ('U1', str(output_pin))])

assert len({pin_net[pin] for pin in distinct_domains}) == len(distinct_domains), 'Unexpected merged nets'

same(('U1', 14), ('J1', 1), ('R28', 1), ('R25', 1), ('C1', 1), ('C3', 1))
same(('U1', 7), ('U1', 11), ('U1', 13), ('U2', 3), ('J1', 2), ('J2', 2),
     ('C1', 2), ('C2', 2), ('C3', 2), ('R27', 2))
same(('U2', 1), ('R26', 2), ('R27', 1))
same(('U2', 2), ('R25', 2), ('R26', 1))
for ref, expected in [('R25', '220'), ('R26', '1.91k'), ('R27', '10k'), ('R28', '0')]:
    value(ref, expected)

# Confirm the SPICE defaults remain the values on the sheet.
spice = (ROOT / 'simulation/receiver.inc').read_text()
for param, expected in [('RIN', '100'), ('RREF', '100'), ('RFB', '6.8k'),
                        ('RCOL', '680'), ('RTAIL', '180'), ('RPULL', '1k')]:
    assert re.search(r'\b' + param + '=' + re.escape(expected) + r'\b', spice)

fp_root = Path('/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints')
for ref, component in components.items():
    footprint = component.findtext('footprint')
    if ref in ('J1', 'J2'):
        assert not footprint  # Prototype connector selection is still open.
        continue
    assert footprint, ref
    library, name = footprint.split(':')
    path = fp_root / (library + '.pretty') / (name + '.kicad_mod')
    assert path.exists(), (ref, path)
    pads = set(re.findall(r'\(pad\s+"(\d+)"', path.read_text()))
    expected = set(map(str, range(1, 15))) if ref == 'U1' else (
        {'1', '2', '3'} if ref.startswith('Q') or ref == 'U2' else {'1', '2'})
    assert pads == expected, (ref, pads, expected)
print('PASS: all four channels match the SPICE topology and default values.')
print('PASS: positive feedback, clamp polarity, transistor pins, shared reference and spare gates.')
print('PASS: 51 components, one sheet, assigned footprint files and pad numbers.')
