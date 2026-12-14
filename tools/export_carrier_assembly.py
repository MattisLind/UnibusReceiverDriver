#!/usr/bin/env python3
"""Export explicit LCSC identities and a JLCPCB-format, corrected CPL.

Run with KiCad's Python. Uses the dated selection snapshot; no purchasing,
account access, substitution, or network refresh occurs here.
"""
from pathlib import Path
from collections import defaultdict
import csv
import json
import math
import re
import pcbnew as k
from carrier_parts import ROOT, SELECTION, part_for, fields_for, minimum_for

DEST = ROOT / 'carrier/assembly'
board = k.LoadBoard(str(ROOT / 'carrier/ReceiverCarrier16.kicad_pcb'))
origin = board.GetDesignSettings().GetAuxOrigin()
fps = {fp.GetReference(): fp for fp in board.GetFootprints()}


def natural(s):
    return re.sub(r'\d+', lambda m: m[0].zfill(5), s)


def write(name, header, rows):
    with (DEST / name).open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(header)
        writer.writerows(rows)


def axis(pads):
    """Use the lead-row axis, independent of vendor pad pitch/land length."""
    if len(pads) == 5:
        left, right = ('1', '2', '3'), ('4', '5')
    elif len(pads) == 3:
        left, right = ('1', '2'), ('3',)
    else:
        left, right = ('1',), ('2',)
    return tuple(sum(pads[p][i] for p in left) / len(left) -
                 sum(pads[p][i] for p in right) / len(right) for i in (0, 1))


groups = defaultdict(list)
engineering, positions, raw_positions, rotations = [], [], [], []
for ref in sorted(SELECTION['references'], key=natural):
    code, part = part_for(ref)
    fp = fps[ref]
    assert fp.GetLayer() == k.F_Cu and not fp.IsExcludedFromBOM()
    assert fp.GetValue() == part['value']
    for field, expected in fields_for(ref).items():
        assert fp.GetFieldText(field) == expected, (ref, field)
    assert part['orderable_qty'] >= minimum_for(code)
    groups[code].append(ref)
    x = k.ToMM(fp.GetPosition().x - origin.x)
    y = k.ToMM(origin.y - fp.GetPosition().y)
    raw_rotation = fp.GetOrientationDegrees() % 360
    rotation = (raw_rotation + part['cpl_rotation_offset_deg']) % 360
    if 'orientation_reference' in part:
        vendor = part['orientation_reference']['zero_rotation_pads_mm_y_down']
        actual = {p.GetNumber(): (k.ToMM(p.GetPosition().x - fp.GetPosition().x),
                                  k.ToMM(p.GetPosition().y - fp.GetPosition().y))
                  for p in fp.Pads()}
        a, b = axis(vendor), axis(actual)
        # Both native coordinate systems have Y downward; CPL angles are CCW.
        angle = (math.degrees(math.atan2(-b[1], b[0]) - math.atan2(-a[1], a[0]))) % 360
        error = abs((angle - rotation + 180) % 360 - 180)
        assert error < .1, (ref, angle, rotation)
        rotations.append([ref, code, raw_rotation, part['cpl_rotation_offset_deg'],
                          rotation, part['orientation_reference']['footprint_uuid'],
                          part['orientation_reference']['url']])
    engineering.append([ref, fp.GetValue(), part['package'], part['manufacturer'],
                        part['mpn'], code, part['library_type'], part['orderable_qty'],
                        part.get('checked_date', SELECTION['checked_date']), 'top'])
    positions.append([ref, f'{x:.6f}', f'{y:.6f}', 'top', f'{rotation:.6f}'])
    raw_positions.append([ref, fp.GetValue(), fp.GetFPID().GetLibItemName(),
                          f'{x:.6f}', f'{y:.6f}', f'{raw_rotation:.6f}', 'top'])

assert set(groups) == set(SELECTION['parts'])
assert len(positions) == 18 and len({row[0] for row in positions}) == 18
assert fps['J1'].IsExcludedFromBOM() and fps['J1'].IsExcludedFromPosFiles()
engineering.append(['J1', 'DIP16_CARRIER', '16 individual contacts', '',
                    'MANUAL ASSEMBLY: contacts to suit the socket / 0.8 mm PCB holes',
                    '', 'Manual', '', '', 'contacts project below PCB'])
write('BOM.csv', ['Reference', 'Value', 'Package', 'Manufacturer', 'MPN',
                  'LCSC Part #', 'JLCPCB Library Type', 'Orderable quantity at check',
                  'Stock checked', 'Side'], engineering)
bom = []
for code, refs in sorted(groups.items(), key=lambda item: natural(item[1][0])):
    p = SELECTION['parts'][code]
    comment = p['mpn'] if p['value'] == p['mpn'] else f"{p['value']} / {p['mpn']}"
    bom.append([comment, ','.join(refs), p['package'], code])
write('JLCPCB_BOM.csv', ['Comment', 'Designator', 'Footprint', 'LCSC Part #'], bom)
write('JLCPCB_CPL.csv', ['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'], positions)
write('ReceiverCarrier16-top-pos.csv', ['Ref', 'Val', 'Package', 'PosX', 'PosY', 'Rot', 'Side'], raw_positions)
write('rotation-review.csv', ['Reference', 'LCSC Part #', 'KiCad angle',
                             'Supplier zero correction', 'CPL angle',
                             'Supplier footprint UUID', 'Reference URL'], rotations)
print(f'PASS: {len(bom)} exact BOM entries cover {len(positions)} top-side SMT placements.')
print('PASS: J1 excluded; stock floors and documented prototype exceptions pass.')
print('PASS: available supplier-library lead axes checked; U1 supplier-zero needs assembly preview.')
