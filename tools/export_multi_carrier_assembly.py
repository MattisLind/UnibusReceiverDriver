#!/usr/bin/env python3
"""Export exact-order-code BOMs and panel-global placement coordinates."""
import argparse,csv,json,math,re
from collections import defaultdict
from pathlib import Path
import pcbnew as k

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();parser.add_argument('project',choices=['driver','panel']);args=parser.parse_args()
dest=ROOT/args.project;name={'driver':'DriverCarrier16','panel':'ReceiverDriverPanel'}[args.project]
s=json.loads((dest/'assembly/parts.json').read_text());board=k.LoadBoard(str(dest/(name+'.kicad_pcb')))
origin=board.GetDesignSettings().GetAuxOrigin();fps={f.GetReference():f for f in board.GetFootprints()}
def natural(s):return re.sub(r'\d+',lambda m:m[0].zfill(5),s)
def axis(pads):
 left,right=(('1','2','3'),('4','5')) if len(pads)==5 else ((('1','2'),('3',)) if len(pads)==3 else (('1',),('2',)))
 return tuple(sum(pads[p][i] for p in left)/len(left)-sum(pads[p][i] for p in right)/len(right) for i in (0,1))
def write(file,header,rows):
 with (dest/'assembly'/file).open('w',newline='') as f:
  w=csv.writer(f);w.writerow(header);w.writerows(rows)
groups=defaultdict(list);positions=[];engineering=[];rotation=[]
for ref in sorted(s['references'],key=natural):
 code=s['references'][ref];p=s['parts'][code];fp=fps[ref];assert fp.GetLayer()==k.F_Cu and not fp.IsExcludedFromBOM()
 assert fp.GetFieldText('LCSC Part #')==code and fp.GetValue()==p['value'],ref
 assert fp.GetFieldText('Manufacturer')==p['manufacturer'] and fp.GetFieldText('MPN')==p['mpn'],ref
 floor=s.get('minimum_orderable_exceptions',{}).get(code,{}).get('minimum',s['minimum_orderable_selected'])
 assert p['orderable_qty']>=floor,code
 angle=(fp.GetOrientationDegrees()+p['cpl_rotation_offset_deg'])%360;basis=p.get('orientation_basis','Non-polarized passive')
 if 'orientation_reference' in p:
  vendor=p['orientation_reference']['zero_rotation_pads_mm_y_down'];actual={a.GetNumber():(k.ToMM(a.GetPosition().x-fp.GetPosition().x),k.ToMM(a.GetPosition().y-fp.GetPosition().y)) for a in fp.Pads()}
  a,b=axis(vendor),axis(actual);expected=math.degrees(math.atan2(-b[1],b[0])-math.atan2(-a[1],a[0]))%360
  assert abs((expected-angle+180)%360-180)<.1,(ref,expected,angle)
  basis=p['orientation_reference']['url']
 rotation.append([ref,code,fp.GetOrientationDegrees(),p['cpl_rotation_offset_deg'],angle,'REQUIRED: U1 supplier-zero assumed' if p.get('orientation_preview_required') else 'Lead-axis verified' if 'orientation_reference' in p else 'Non-polarized',basis])
 groups[code].append(ref);pos=fp.GetPosition()
 positions.append([ref,f'{k.ToMM(pos.x-origin.x):.6f}',f'{k.ToMM(origin.y-pos.y):.6f}','top',f'{angle:.6f}'])
 engineering.append([ref,fp.GetValue(),p['package'],p['manufacturer'],p['mpn'],code,p['library_type'],p['orderable_qty'],p.get('checked_date',s['checked_date']),'top'])
expected_count=80 if args.project=='panel' else 8
assert len(positions)==expected_count
for ref,fp in fps.items():
 if ref not in s['references']:assert fp.IsExcludedFromBOM() and fp.IsExcludedFromPosFiles(),ref
 if ref.startswith('J'):
  engineering.append([ref,'DIP16_CARRIER','16 individual contacts','','Manual socket contacts, 0.8 mm PCB holes','','Manual','','','contacts below PCB'])
write('JLCPCB_BOM.csv',['Comment','Designator','Footprint','LCSC Part #'],[[s['parts'][code]['mpn'],','.join(refs),s['parts'][code]['package'],code] for code,refs in sorted(groups.items())])
write('JLCPCB_CPL.csv',['Designator','Mid X','Mid Y','Layer','Rotation'],positions)
write('BOM.csv',['Reference','Value','Package','Manufacturer','MPN','LCSC Part #','JLCPCB Library Type','Orderable quantity at check','Stock checked','Side'],engineering)
write('rotation-review.csv',['Reference','LCSC Part #','KiCad angle','Supplier zero correction','CPL angle','Status','Basis'],rotation)
print(f'PASS: {args.project}, {len(groups)} exact order codes, {len(positions)} top placements. Manual contacts and panel mechanics excluded.')
