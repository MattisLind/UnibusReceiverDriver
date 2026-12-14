#!/usr/bin/env python3
"""Flatten four isolated receivers and a quad driver onto one A1 schematic.

Power symbols become board-local named labels so KiCad does not demand
electrical connections across the mechanical breakaway tabs.
"""
from kicad_helpers import *

DEST=ROOT/'panel';DEST.mkdir(exist_ok=True)
for p in ['assembly','docs','fabrication']: (DEST/p).mkdir(exist_ok=True)
NAME='ReceiverDriverPanel'
NS=uuid.UUID('bc27856c-719b-4aaa-8efb-29fb6483018f')
def uid(s):return str(uuid.uuid5(NS,s))
def child(n,key):return next((a for a in n if isinstance(a,list) and a[0]==key),None)
def uq(s):return json.loads(s) if s.startswith('"') else s
rootuuid=uid('sheet');libs={};items=[];instances=[]

for index,(kind,dx,dy,source) in enumerate([
 ('RX1',0,0,'carrier/ReceiverCarrier16.kicad_sch'),
 ('RX2',287.02,0,'carrier/ReceiverCarrier16.kicad_sch'),
 ('RX3',0,205.74,'carrier/ReceiverCarrier16.kicad_sch'),
 ('RX4',287.02,205.74,'carrier/ReceiverCarrier16.kicad_sch'),
 ('DRV',574.04,0,'driver/DriverCarrier16.kicad_sch')],1):
 sch=parse((ROOT/source).read_text());source_symbols=child(sch,'lib_symbols')
 for a in source_symbols[1:]:
  key=uq(a[1])
  if key in libs:assert dump(libs[key])==dump(a),key
  libs[key]=a
 mapping={};uuidmap={}
 for a in sch[1:]:
  if not isinstance(a,list) or a[0]!='symbol':continue
  ref=next(uq(p[2]) for p in a if isinstance(p,list) and p[0]=='property' and uq(p[1])=='Reference')
  m=re.match(r'([#A-Za-z]+)(\d+)$',ref);assert m,ref
  mapping[ref]=m[1]+str(index*100+int(m[2]))
  uuidmap[ref]=uid(kind+'-'+uq(child(a,'uuid')[1]))
 def rename_net(s):return kind+'_'+s.replace('+','').replace('/','_')
 def transform(node):
  if not isinstance(node,list):return
  if node[0] in ('at','xy'):
   node[1]=n(float(node[1])+dx);node[2]=n(float(node[2])+dy)
  elif node[0]=='uuid':node[1]=q(uid(kind+'-'+uq(node[1])))
  elif node[0]=='property' and uq(node[1])=='Reference':node[2]=q(mapping[uq(node[2])])
  elif node[0]=='reference':node[1]=q(mapping[uq(node[1])])
  elif node[0]=='project':node[1]=q(NAME)
  elif node[0]=='path':node[1]=q('/'+rootuuid)
  elif node[0]=='label':node[1]=q(rename_net(uq(node[1])))
  for a in node[1:]:
   if isinstance(a,list):transform(a)
 for original in sch[1:]:
  if not isinstance(original,list) or original[0] not in ('symbol','wire','junction','label','text','no_connect'):continue
  a=parse(dump(original))
  if a[0]=='symbol' and uq(child(a,'lib_id')[1]) in ('power:GND','power:+3V3'):
   at=child(a,'at');value=uq(child(a,'lib_id')[1]).split(':')[1]
   a=parse(f'(label {q(value)} (at {at[1]} {at[2]} 0) {effects(1,"left bottom")} (uuid {child(a,"uuid")[1]}))')
  transform(a);items.append(a)
 caption=f'{kind} / independent '+('receiver' if kind.startswith('RX') else 'quad driver')
 items.append(parse(f'(text {q(caption)} (at {n(dx+20.32)} {n(dy+7.62)} 0) {effects(1.8,"left",bold=True)} (uuid "{uid(kind+"caption")}"))'))
 instances.append({'id':kind,'source_schematic':source,'reference_map':{k:v for k,v in mapping.items() if not k.startswith('#')},'symbol_uuid_map':{k:v for k,v in uuidmap.items() if not k.startswith('#')}})

tree=['kicad_sch',['version','20250114'],['generator',q('eeschema')],['generator_version',q('10.0')],['uuid',q(rootuuid)],['paper',q('A1')],
 ['title_block',['title',q('Four independent receiver carriers + one quad-driver carrier')],['date',q('2026-12-14')],['rev',q('D')],['comment','1',q('Nexperia BC817-25 retained; all boards electrically isolated')]],
 ['lib_symbols',*libs.values()],*items,['sheet_instances',['path',q('/'),['page',q('1')]]],['embedded_fonts','no']]
(DEST/(NAME+'.kicad_sch')).write_text(dump(tree)+'\n')
(DEST/'instances.json').write_text(json.dumps({'schematic_uuid':rootuuid,'instances':instances},indent=2)+'\n')
(DEST/'sym-lib-table').write_text((ROOT/'carrier/sym-lib-table').read_text().replace('${KIPRJMOD}/symbols/','${KIPRJMOD}/../carrier/symbols/').replace('(sym_lib_table (version 7)','(sym_lib_table (version 7)\n(lib (name "Transistor_FET") (type "KiCad") (uri "${KICAD10_SYMBOL_DIR}/Transistor_FET.kicad_sym") (options "") (descr ""))'))
(DEST/'fp-lib-table').write_text((ROOT/'carrier/fp-lib-table').read_text().replace('${KIPRJMOD}/footprints/','${KIPRJMOD}/../carrier/footprints/'))
p=json.loads((ROOT/'carrier/ReceiverCarrier16.kicad_pro').read_text());p['meta']['filename']=NAME+'.kicad_pro'
(DEST/(NAME+'.kicad_pro')).write_text(json.dumps(p,indent=2)+'\n')
print('Created panel schematic: four receivers + quad driver; no shared power nets.')
