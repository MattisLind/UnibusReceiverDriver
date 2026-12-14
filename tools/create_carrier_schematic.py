#!/usr/bin/env python3
"""Create the single-channel 300 mil DIP-16 carrier schematic."""
from kicad_helpers import *
from carrier_parts import part_for, fields_for
ROOT=ROOT/'carrier'
NAME='ReceiverCarrier16'
NAMESPACE=uuid.UUID('15cf051a-65a7-49b8-94cf-6b792dbdf4da')
LIBRARY='Carrier16'
CMP='SN74LVC1G04DBVR'
REF='TLV431AIDBZR'
CMP_FP='Package_TO_SOT_SMD:SOT-23-5'
SOT='Package_TO_SOT_SMD:SOT-23'
RFP='Resistor_SMD:R_0402_1005Metric'
CFP='Capacitor_SMD:C_0402_1005Metric'
logic=parse(f'''(symbol "{CMP}" (pin_names (offset .508) (hide yes)) (exclude_from_sim no) (in_bom yes) (on_board yes)
{prop('Reference','U',0,6.35)} {prop('Value',CMP,0,-6.35)} {prop('Footprint',CMP_FP,hide=True)}
{prop('Datasheet','https://www.ti.com/lit/ds/symlink/sn74lvc1g04.pdf',hide=True)}
(symbol "{CMP}_0_1"
{poly([(-3.81,3.81),(-3.81,-3.81),(3.81,0),(-3.81,3.81)],fill='background')}
(circle (center 4.445 0) (radius .635) (stroke (width .254) (type default)) (fill (type background))))
(symbol "{CMP}_1_1"
{pin('2','A',-6.35,0,0)} {pin('4','Y',7.62,0,180,'output')}
{pin('5','VCC',0,7.62,270,'power_in')} {pin('3','GND',0,-7.62,90,'power_in')}
(pin no_connect line (at -2.54 5.08 270) (length 0) (hide yes) (name "NC" {effects()}) (number "1" {effects()}))))''')
reference=next(node for node in parse((ROOT.parent/'symbols/DiscreteReceiver.kicad_sym').read_text())[1:] if isinstance(node,list) and node[0]=='symbol' and json.loads(node[1])==REF)
libs={f'{LIBRARY}:{CMP}':logic,f'{LIBRARY}:{REF}':reference}
for lib,name in [('Device','R'),('Device','C'),('Device','D_Schottky'),('Transistor_BJT','BC817'),('power','+3V3'),('power','GND'),('power','PWR_FLAG'),('Connector_Generic','Conn_02x08_Counter_Clockwise')]:
 libs[lib+':'+name]=load_symbol(lib,name)
(ROOT/'symbols/Carrier16.kicad_sym').write_text(dump(['kicad_symbol_lib',['version','20241209'],['generator','kicad_symbol_editor'],logic,reference])+'\n')
cache=[]
for key,definition in libs.items():
 node=parse(dump(definition));node[1]=q(key);cache.append(dump(node))
items=[];counter=0;pwr=0;sheet=uid('discrete-sheet')
def add(s):items.append(s)
def wire(a,b):
 global counter
 if a==b:return
 assert a[0]==b[0] or a[1]==b[1],(a,b)
 counter+=1;add(f'(wire (pts (xy {n(a[0])} {n(a[1])}) (xy {n(b[0])} {n(b[1])})) (stroke (width 0) (type default)) (uuid "{uid("w"+str(counter))}"))')
def route(*pts):
 for a,b in zip(pts,pts[1:]):wire(a,b)
def dot(x,y):add(f'(junction (at {n(x)} {n(y)}) (diameter 0) (color 0 0 0 0) (uuid "{uid(f"dot-{x}-{y}")}"))')
def label(name,x,y,angle=0):add(f'(label {q(name)} (at {n(x)} {n(y)} {angle}) {effects(1.0,"left bottom")} (uuid "{uid(f"label-{name}-{x}-{y}")}"))')
def text(msg,x,y,size=1.27,bold=False):add(f'(text {q(msg)} (at {n(x)} {n(y)} 0) {effects(size,"left",bold=bold)} (uuid "{uid(f"text-{x}-{y}")}"))')
def nc(x,y):add(f'(no_connect (at {n(x)} {n(y)}) (uuid "{uid(f"nc-{x}-{y}")}"))')
def instance(lib,ref,value,x,y,unit=1,angle=0,mirror=False,fp='',fields=None):
 _,selected=part_for(ref)
 if selected:value=selected['value']
 f=fields or {};body=[f'(lib_id {q(lib)})',f'(at {n(x)} {n(y)} {angle})',f'(unit {unit})',f'(in_bom {"no" if ref=="J1" else "yes"})','(on_board yes)','(dnp no)',f'(uuid "{uid(ref+"unit"+str(unit))}")']
 if mirror:body.append('(mirror y)')
 for key,val in [('Reference',ref),('Value',value),('Footprint',fp)]:
  a=f.get(key,{});body.append(prop(key,val,a.get('x',x),a.get('y',y),a.get('angle',0),a.get('hide',key=='Footprint'),a.get('justify',''),a.get('size',1.0)))
 for key,val in fields_for(ref).items():body.append(prop(key,val,x,y,hide=True))
 for sub in libs[lib][2:]:
  if sub[0]!='symbol':continue
  u=int(json.loads(sub[1]).rsplit('_',2)[1])
  if u not in (0,unit):continue
  for child in sub[2:]:
   if child[0]=='pin':
    number=json.loads(next(a[1] for a in child if isinstance(a,list) and a[0]=='number'));body.append(f'(pin {q(number)} (uuid "{uid(f"pin-{ref}-{unit}-{number}")}"))')
 body.append(f'(instances (project "{NAME}" (path "/{sheet}" (reference "{ref}") (unit {unit}))))');add('(symbol '+' '.join(body)+')')
def power(name,x,y):
 global pwr
 pwr+=1;prefix='#FLG' if name=='PWR_FLAG' else '#PWR';vy=y+3.81 if name=='GND' else y-3.81
 instance('power:'+name,f'{prefix}{pwr:03d}',name,x,y,fields={'Reference':{'hide':True},'Value':{'x':x,'y':vy}})
def resistor(ref,val,x,y,horiz=False):
 f={'Reference':{'x':x,'y':y-3.81,'angle':90},'Value':{'x':x,'y':y+3.81,'angle':90}} if horiz else {'Reference':{'x':x+3.81,'y':y-1.27,'justify':'left'},'Value':{'x':x+3.81,'y':y+1.27,'justify':'left'}}
 instance('Device:R',ref,val,x,y,angle=90 if horiz else 0,fp=RFP,fields=f)
def npn(ref,x,y,mirror=False):
 instance('Transistor_BJT:BC817',ref,'BC817-25',x,y,mirror=mirror,fp=SOT,fields={'Reference':{'x':x+(-5.08 if mirror else 5.08),'y':y-1.27,'justify':'right' if mirror else 'left'},'Value':{'hide':True}})
for ch,x,y in [(1,20.32,50.8)]:
 text(f'CHANNEL {ch}',x,y-15.24,1.524,True)
 def w(a,b):wire((x+a[0],y+a[1]),(x+b[0],y+b[1]))
 def r(*pts):route(*[(x+a,y+b) for a,b in pts])
 def l(name,a,b):label(name,x+a,y+b)
 q1,q2,q3=[f'Q{3*ch-2}',f'Q{3*ch-1}',f'Q{3*ch}'];rn=6*(ch-1)
 npn(q1,x+35.56,y+25.4);npn(q2,x+66.04,y+25.4,True);npn(q3,x+111.76,y+10.16)
 resistor(f'R{rn+1}','120',x+12.7,y+25.4,True);w((0,25.4),(8.89,25.4));w((16.51,25.4),(30.48,25.4));l('BUS',0,25.4)
 w((38.1,20.32),(38.1,15.24));l('+3V3',38.1,15.24)
 r((38.1,30.48),(38.1,36.83),(50.8,36.83),(63.5,36.83),(63.5,30.48));dot(x+50.8,y+36.83)
 resistor(f'R{rn+2}','200',x+50.8,y+45.72);w((50.8,36.83),(50.8,41.91));w((50.8,49.53),(50.8,55.88));power('GND',x+50.8,y+55.88)
 resistor(f'R{rn+3}','680',x+63.5,y-2.54);w((63.5,-6.35),(63.5,-10.16));l('+3V3',63.5,-10.16);w((63.5,1.27),(63.5,10.16));w((63.5,10.16),(63.5,20.32))
 w((63.5,10.16),(73.66,10.16));w((73.66,10.16),(106.68,10.16));dot(x+63.5,y+10.16);dot(x+73.66,y+10.16);l(f'COL{ch}',88.9,10.16)
 resistor(f'R{rn+4}','100',x+82.55,y+25.4,True);w((71.12,25.4),(73.66,25.4));w((73.66,25.4),(78.74,25.4));w((86.36,25.4),(99.06,25.4));l('VREF_1V483',99.06,25.4);dot(x+73.66,y+25.4)
 instance('Device:D_Schottky',f'D{ch}','BAT54WS',x+73.66,y+17.78,angle=270,fp='Diode_SMD:D_SOD-323',fields={'Reference':{'x':x+78.74,'y':y+15.24,'angle':90,'justify':'left'},'Value':{'x':x+78.74,'y':y+17.78,'angle':90,'justify':'left'}})
 w((73.66,10.16),(73.66,13.97));w((73.66,21.59),(73.66,25.4));l(f'BREF{ch}',73.66,30.48)
 w((114.3,5.08),(114.3,0));l('+3V3',114.3,0)
 w((114.3,15.24),(120.65,15.24));w((120.65,15.24),(140.97,15.24));dot(x+120.65,y+15.24);l(f'GATE{ch}',123.19,15.24)
 resistor(f'R{rn+5}','1k',x+120.65,y+30.48);w((120.65,15.24),(120.65,26.67));w((120.65,34.29),(120.65,40.64));power('GND',x+120.65,y+40.64)
 instance(f'{LIBRARY}:{CMP}','U1',CMP,x+147.32,y+15.24,unit=1,fp=CMP_FP,fields={'Reference':{'x':x+162.56,'y':y+10.16},'Value':{'x':x+162.56,'y':y+22.86}})
 w((154.94,15.24),(157.48,15.24));w((157.48,15.24),(162.56,15.24));l('OUT',162.56,15.24);dot(x+157.48,y+15.24)
 resistor(f'R{rn+6}','6.8k',x+100.33,y+55.88,True)
 r((73.66,25.4),(73.66,55.88),(96.52,55.88));r((104.14,55.88),(157.48,55.88),(157.48,15.24))
 power('+3V3',x+147.32,y+7.62);power('GND',x+147.32,y+22.86)
 text(f'{q1}/{q2}/{q3}: BC817-25; {q1}/{q2} differential pair, {q3} emitter follower; D{ch} anti-saturation clamp.',x,y+68.58,1.0)
text('LOCAL REFERENCE / 1.483 V NOMINAL',20.32,142.24,1.524,True)
resistor('R7','220',40.64,157.48);power('+3V3',40.64,149.86);wire((40.64,149.86),(40.64,153.67));wire((40.64,161.29),(40.64,166.37));wire((40.64,166.37),(66.04,166.37));wire((66.04,166.37),(96.52,166.37));label('VREF_1V483',96.52,166.37);dot(66.04,166.37);dot(40.64,166.37)
resistor('R8','1k',40.64,173.99);wire((40.64,166.37),(40.64,170.18));wire((40.64,177.8),(40.64,181.61));wire((40.64,181.61),(60.96,181.61));dot(40.64,181.61)
resistor('R9','5.1k',40.64,189.23);wire((40.64,181.61),(40.64,185.42));wire((40.64,193.04),(40.64,195.58));wire((40.64,195.58),(66.04,195.58))
instance(f'{LIBRARY}:{REF}','U2',REF,66.04,181.61,fp=SOT,fields={'Reference':{'x':72.39,'y':177.8,'justify':'left'},'Value':{'x':72.39,'y':181.61,'justify':'left'}})
wire((66.04,166.37),(66.04,176.53));wire((66.04,186.69),(66.04,195.58));power('GND',66.04,195.58)

text('SUPPLY BYPASS',106.68,142.24,1.524,True)
for c,x,val in [('C1',111.76,'100n'),('C2',134.62,'100n'),('C3',157.48,'1u')]:
 instance('Device:C',c,val,x,165.1,fp=CFP,fields={'Reference':{'x':x+3.81,'y':163.83,'justify':'left'},'Value':{'x':x+3.81,'y':166.37,'justify':'left'}})
 power('+3V3',x,157.48);wire((x,157.48),(x,161.29));wire((x,168.91),(x,176.53));power('GND',x,176.53)
text('16-PIN / 300 mil CARRIER',195.58,83.82,1.524,True)
instance('Connector_Generic:Conn_02x08_Counter_Clockwise','J1','DIP16_CARRIER',228.6,102.87,fp='Carrier:DIP16_Carrier_P7.62mm',fields={'Reference':{'x':229.87,'y':88.9},'Value':{'x':229.87,'y':119.38}})
for side in ('left','right'):
 for i in range(8):
  p=1+i if side=='left' else 16-i
  x=223.52 if side=='left' else 236.22
  y=95.25+i*2.54
  net={1:'BUS',8:'GND',11:'OUT',16:'+3V3'}.get(p)
  if net:
   endx=x-10.16 if side=='left' else x+10.16
   wire((x,y),(endx,y));label(net,endx,y)
  else:nc(x,y)
power('+3V3',195.58,50.8);power('PWR_FLAG',195.58,50.8)
power('GND',213.36,50.8);power('PWR_FLAG',213.36,50.8)
text('Top-side SMT; two copper layers. 3.3 V only. Pin 16 = +3.3 V; pin 8 = GND.',20.32,19.05,1.27)
text('RECEIVER ONLY: pin 1 = BUS input; pin 11 = RX logic output (high when BUS low). No bus driver.',20.32,26.67,1.0)
text('R1-R9: 1%, 0402. C1/C2: 100 nF; C3: 1 uF. No capacitor directly across U2.',20.32,128.27,1.0)
source=f'''(kicad_sch (version 20250114) (generator "eeschema") (generator_version "10.0") (uuid "{sheet}") (paper "A4")
(title_block (title "Single discrete receiver / 300 mil DIP-16 carrier") (date "2026-12-14") (rev "D") (comment 1 "Receiver only; Nexperia BC817-25 retained") (comment 2 "Two layers; top-side SMT; J1 contacts assembled manually"))
(lib_symbols {' '.join(cache)}) {' '.join(items)} (sheet_instances (path "/" (page "1"))) (embedded_fonts no))'''
(ROOT/(NAME+'.kicad_sch')).write_text(dump(parse(source))+'\n')
entries=[f'(lib (name "Carrier16") (type "KiCad") (uri "${{KIPRJMOD}}/symbols/Carrier16.kicad_sym") (options "") (descr "Single receiver carrier"))']
for lib in ['Device','Transistor_BJT','Connector_Generic','power']:
 entries.append(f'(lib (name "{lib}") (type "KiCad") (uri "${{KICAD10_SYMBOL_DIR}}/{lib}.kicad_sym") (options "") (descr ""))')
(ROOT/'sym-lib-table').write_text('(sym_lib_table (version 7)\n'+'\n'.join(entries)+'\n)\n')
entries=[f'(lib (name "Carrier") (type "KiCad") (uri "${{KIPRJMOD}}/footprints/Carrier.pretty") (options "") (descr "Carrier contact pads"))']
for lib in ['Package_TO_SOT_SMD','Resistor_SMD','Capacitor_SMD','Diode_SMD']:
 entries.append(f'(lib (name "{lib}") (type "KiCad") (uri "${{KICAD10_FOOTPRINT_DIR}}/{lib}.pretty") (options "") (descr ""))')
(ROOT/'fp-lib-table').write_text('(fp_lib_table (version 7)\n'+'\n'.join(entries)+'\n)\n')
print('Created carrier/ReceiverCarrier16.kicad_sch')
