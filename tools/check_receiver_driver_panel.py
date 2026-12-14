#!/usr/bin/env python3
"""Validate panel topology, unchanged copied layouts, metadata and isolation."""
import hashlib,json,xml.etree.ElementTree as ET
from pathlib import Path
import pcbnew as k

ROOT=Path(__file__).resolve().parents[1];DEST=ROOT/'panel'
b=k.LoadBoard(str(DEST/'ReceiverDriverPanel.kicad_pcb'));m=json.loads((DEST/'layout.json').read_text());s=json.loads((DEST/'assembly/parts.json').read_text())
xml=ET.parse(ROOT/'build/carrier/panel.xml').getroot();comps={c.attrib['ref']:c for c in xml.find('components')}
expected={(n.attrib['ref'],n.attrib['pin']):net.attrib['name'] for net in xml.find('nets') for n in net.findall('node')}
fps={f.GetReference():f for f in b.GetFootprints()};assert len(fps)==len(b.GetFootprints())
assert len(comps)==85 and len(s['references'])==80
assert b.GetCopperLayerCount()==2 and abs(k.ToMM(b.GetDesignSettings().GetBoardThickness())-1)<1e-6
for ref,comp in comps.items():
 f=fps[ref];assert f.GetValue()==comp.findtext('value'),ref
 assert f.GetLayer()==k.F_Cu,ref
 fields={a.attrib['name']:a.text or '' for a in comp.findall('fields/field')}
 if ref in s['references']:
  code=s['references'][ref];part=s['parts'][code]
  for key,value in [('LCSC Part #',code),('Manufacturer',part['manufacturer']),('MPN',part['mpn'])]:assert fields[key]==f.GetFieldText(key)==value,(ref,key)
 for p in f.Pads():assert p.GetNetname()==expected[ref,p.GetNumber()],(ref,p.GetNumber())
 if ref.startswith('J'):
  assert f.IsExcludedFromBOM() and f.IsExcludedFromPosFiles()
  pads={p.GetNumber():p for p in f.Pads()};assert len(pads)==16
  assert abs(k.ToMM(pads['16'].GetPosition().x-pads['1'].GetPosition().x)-7.62)<1e-6
  assert pads['8'].GetNetname().endswith('GND')
  assert all(abs(k.ToMM(p.GetDrillSize().x)-.8)<1e-6 for p in pads.values())
for i in range(1,5):
 assert fps[f'J{i}01'].Pads()
 assert next(p for p in fps[f'J{i}01'].Pads() if p.GetNumber()=='16').GetNetname()==f'/RX{i}_3V3'
 for q in range(1,4):assert s['references'][f'Q{i}0{q}']=='C39828'
for i in range(1,5):assert s['references'][f'Q50{i}']=='C8545' and s['references'][f'R50{i}']=='C25744'
# No electrical net may include pads on different carriers.
ownership={ref:inst['id'] for inst in m['instances'] for ref in inst['reference_map'].values()}
for net in xml.find('nets'):
 owners={ownership[n.attrib['ref']] for n in net.findall('node')};assert len(owners)==1,(net.attrib,owners)

def track_geometry(board,delta=(0,0),names=None):
 out=[]
 for t in board.GetTracks():
  if names is not None and t.GetNetname() not in names:continue
  a,z=t.GetStart(),t.GetEnd();net=t.GetNetname() if names is None else names[t.GetNetname()]
  out.append((t.GetClass(),a.x-delta[0],a.y-delta[1],z.x-delta[0],z.y-delta[1],t.GetLayer(),t.GetWidth(k.F_Cu) if isinstance(t,k.PCB_VIA) else t.GetWidth(),t.GetDrillValue() if isinstance(t,k.PCB_VIA) else 0,net))
 return sorted(out)
preserved=[]
for inst in m['instances']:
 src=k.LoadBoard(str(ROOT/inst['source_pcb']));reverse={v:k for k,v in inst['net_map'].items()}
 # Use an actual footprint to recover the exact integer translation.
 srcfp=next(f for f in src.GetFootprints() if f.GetReference()=='J1');dst=fps[inst['reference_map']['J1']]
 dx=dst.GetPosition().x-srcfp.GetPosition().x;dy=dst.GetPosition().y-srcfp.GetPosition().y
 assert track_geometry(src)==track_geometry(b,(dx,dy),reverse),inst['id']
 for f in src.GetFootprints():
  target=fps[inst['reference_map'][f.GetReference()]]
  assert target.GetPosition().x-f.GetPosition().x==dx and target.GetPosition().y-f.GetPosition().y==dy
  assert target.GetOrientationDegrees()==f.GetOrientationDegrees()
  assert target.GetFPID().GetUniStringLibId()==f.GetFPID().GetUniStringLibId()
 preserved.append(inst['id'])
# Current receiver versus the archived pre-panel board: resistor changes and reference net rename.
original=k.LoadBoard(str(ROOT/'build/carrier/receiver-before-panel.kicad_pcb'));current=k.LoadBoard(str(ROOT/'carrier/ReceiverCarrier16.kicad_pcb'))
renamed={t.GetNetname(): t.GetNetname().replace('/VREF_1V477','/VREF_1V483') for t in original.GetTracks()}
assert track_geometry(original,names=renamed)==track_geometry(current)
old={f.GetReference():f for f in original.GetFootprints()}
for f in current.GetFootprints():
 a=old[f.GetReference()];assert f.GetPosition()==a.GetPosition() and f.GetOrientationDegrees()==a.GetOrientationDegrees()
assert len(m['mouse_bites'])==50 and len(m['route_apertures'])==6 and len(m['fiducials'])==3
for project,name in [('carrier','ReceiverCarrier16'),('driver','DriverCarrier16'),('panel','ReceiverDriverPanel')]:
 r=json.loads((ROOT/project/'docs'/(name+'-drc.json')).read_text())
 assert not r['violations'] and not r['unconnected_items'] and not r.get('schematic_parity'),project
 assert 'Errors 0  Warnings 0' in (ROOT/project/'docs'/(name+'-erc.rpt')).read_text(),project
report={'pass':True,'four_receivers':True,'nexperia_retained':True,'quad_driver':True,'smt_placements':80,'electrically_isolated_carriers':5,'copied_layouts_preserved':preserved,'original_receiver_copper_preserved':True,'mouse_bite_holes':50,'tooling_holes':3,'fiducials':3,'panel_mm':m['panel_mm'],'native_erc_drc_parity':'zero violations for receiver, driver and panel'}
(DEST/'docs/validation.json').write_text(json.dumps(report,indent=2)+'\n')
print('PASS: 80 top-side SMT parts; 5 isolated DIP-16 carriers; Nexperia retained.')
print('PASS: receiver copper/placement unchanged; all panel tracks are exact translated source copies.')
print('PASS: native schematic/PCB pad parity and ERC/DRC for receiver, driver and panel.')
