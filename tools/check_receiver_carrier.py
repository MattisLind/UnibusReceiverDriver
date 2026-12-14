#!/usr/bin/env python3
"""Check the actual single-receiver board against its exported schematic.

Run using KiCad's Python (pcbnew). KiCad DRC separately checks routed copper.
"""
from pathlib import Path
import json
import xml.etree.ElementTree as ET
import pcbnew as k
from carrier_parts import SELECTION, fields_for, minimum_for

ROOT = Path(__file__).resolve().parents[1]
xml = ET.parse(ROOT / 'build/carrier/receiver.xml').getroot()
components = {c.attrib['ref']: c for c in xml.find('components')}
expected = {(p.attrib['ref'], p.attrib['pin']): net.attrib['name']
            for net in xml.find('nets') for p in net.findall('node')}
board = k.LoadBoard(str(ROOT / 'carrier/ReceiverCarrier16.kicad_pcb'))
footprints = {f.GetReference(): f for f in board.GetFootprints()}
assert len(components) == 19 and set(components) == set(footprints)
assert board.GetCopperLayerCount() == 2
assert abs(k.ToMM(board.GetDesignSettings().GetBoardThickness()) - 1.0) < 1e-6

actual = {}
for ref, fp in footprints.items():
    assert fp.GetLayer() == k.F_Cu, ref
    assert fp.GetValue() == components[ref].findtext('value'), ref
    sch_fields = {field.attrib['name']: field.text or ''
                  for field in components[ref].findall('fields/field')}
    for field, expected_value in fields_for(ref).items():
        assert sch_fields.get(field) == expected_value, (ref, field, 'schematic')
        assert fp.GetFieldText(field) == expected_value, (ref, field, 'PCB')
    assert fp.GetFPID().GetLibItemName() == components[ref].findtext('footprint').split(':')[1], ref
    pads = {p.GetNumber(): p for p in fp.Pads()}
    for number, pad in pads.items():
        key = ref, number
        actual[key] = pad.GetNetname()
        assert pad.GetNetname() == expected.get(key, ''), (key, pad.GetNetname(), expected.get(key))
        if ref == 'J1':
            assert pad.GetAttribute() == k.PAD_ATTRIB_PTH
            assert abs(k.ToMM(pad.GetDrillSize().x) - .8) < 1e-6
        else:
            assert pad.GetAttribute() == k.PAD_ATTRIB_SMD
    if ref.startswith('Q'):
        assert fp.GetValue() == 'BC817-25' and set(pads) == {'1', '2', '3'}
    if ref == 'J1':
        assert fp.IsExcludedFromBOM() and fp.IsExcludedFromPosFiles()

assert len(SELECTION['references']) == 18
for code, part in SELECTION['parts'].items():
    assert part['orderable_qty'] >= minimum_for(code), code

def same(*keys):
    assert len({actual[key] for key in keys}) == 1, keys

same(('J1', '16'), ('U1', '5'), ('Q1', '3'), ('Q3', '3'), ('R3', '1'), ('R7', '1'))
same(('J1', '8'), ('U1', '3'), ('U2', '3'), ('R2', '2'), ('R5', '2'), ('R9', '2'))
same(('J1', '1'), ('R1', '1'))
same(('J1', '11'), ('U1', '4'), ('R6', '2'))
same(('Q1', '2'), ('Q2', '2'), ('R2', '1'))
same(('Q2', '1'), ('D1', '2'), ('R4', '1'), ('R6', '1'))
same(('Q2', '3'), ('D1', '1'), ('Q3', '1'), ('R3', '2'))
same(('Q3', '2'), ('U1', '2'), ('R5', '1'))
same(('U2', '1'), ('R8', '2'), ('R9', '1'))
same(('U2', '2'), ('R7', '2'), ('R8', '1'), ('R4', '2'))

contacts = {p.GetNumber(): p for p in footprints['J1'].Pads()}
assert set(contacts) == {str(i) for i in range(1, 17)}
for i in range(1, 9):
    left, right = contacts[str(i)].GetPosition(), contacts[str(17-i)].GetPosition()
    assert abs(k.ToMM(right.x-left.x) - 7.62) < 1e-6
    assert left.y == right.y
    if i < 8:
        next_pad = contacts[str(i+1)].GetPosition()
        assert abs(k.ToMM(next_pad.y-left.y) - 2.54) < 1e-6
for i in set(range(1, 17)) - {1, 8, 11, 16}:
    name = actual['J1', str(i)]
    assert name.startswith('unconnected-')
    assert sum(net == name for net in actual.values()) == 1

edges = [d for d in board.GetDrawings() if d.GetLayer() == k.Edge_Cuts]
assert len(edges) == 4
points = [p for edge in edges for p in (edge.GetStart(), edge.GetEnd())]
assert abs(k.ToMM(max(p.x for p in points)-min(p.x for p in points)) - 10.16) < 1e-6
assert abs(k.ToMM(max(p.y for p in points)-min(p.y for p in points)) - 22.86) < 1e-6
for track in board.GetTracks():
    assert track.GetLayer() in (k.F_Cu, k.B_Cu)
    if isinstance(track, k.PCB_VIA):
        assert abs(k.ToMM(track.GetWidth(k.F_Cu)) - .6) < 1e-6
        assert abs(k.ToMM(track.GetDrillValue()) - .3) < 1e-6
    else:
        assert k.ToMM(track.GetWidth()) >= .15 - 1e-6

report = ROOT / 'carrier/docs/ReceiverCarrier16-drc.json'
if report.exists():
    data = json.loads(report.read_text())
    assert not data['violations'] and not data['unconnected_items'] and not data.get('schematic_parity')
print('PASS: one receiver, 19 footprints, 18 top-side SMT components, two copper layers.')
print('PASS: all pads match the schematic; transistor, inverter, clamp and reference pinouts.')
print('PASS: 300 mil DIP-16 geometry, +3V3 pin 16, GND pin 8, unused pins isolated.')
print('PASS: exact manufacturer, MPN and LCSC codes match on schematic and PCB; J1 is manual.')
