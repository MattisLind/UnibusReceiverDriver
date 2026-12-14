"""Exact purchasing identities for the carrier, shared by both generators."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
SELECTION = json.loads((ROOT / 'carrier/assembly/parts.json').read_text())


def minimum_for(code):
    return SELECTION.get('minimum_orderable_exceptions', {}).get(code, {}).get(
        'minimum', SELECTION['minimum_orderable_selected'])


def part_for(ref):
    code = SELECTION['references'].get(ref)
    return (code, SELECTION['parts'][code]) if code else (None, None)


def fields_for(ref):
    code, part = part_for(ref)
    if part:
        return {'Manufacturer': part['manufacturer'], 'MPN': part['mpn'],
                'LCSC Part #': code, 'LCSC PN': code, 'JLCPCB Part #': code,
                'JLCPCB Library Type': part['library_type'],
                'Datasheet': part['datasheet'] or ''}
    if ref == 'J1':
        return {'Assembly': 'MANUAL - carrier contacts, not an IC'}
    return {}


def apply_fields(footprint):
    ref = footprint.GetReference()
    _, part = part_for(ref)
    if part:
        footprint.SetValue(part['value'])
    for key, value in fields_for(ref).items():
        footprint.SetField(key, value)
        footprint.GetField(key).SetVisible(False)
    if ref == 'J1':
        footprint.SetExcludedFromBOM(True)
        footprint.SetExcludedFromPosFiles(True)
