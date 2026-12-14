#!/usr/bin/env python3
"""Regenerate the discrete quad receiver schematic; overwrites manual edits."""
from kicad_helpers import *
import os
NAME='UnibusReceiverDriver'
NAMESPACE=uuid.UUID('68b2cf85-4245-4f8b-9e2a-900418b9c37e')
LIBRARY='DiscreteReceiver'
CMP='SN74LVC04APW'
REF='TLV431AIDBZR'
CMP_FP='Package_SO:TSSOP-14_4.4x5mm_P0.65mm'
SOT='Package_TO_SOT_SMD:SOT-23'
RFP='Resistor_SMD:R_0603_1608Metric'
CFP='Capacitor_SMD:C_0603_1608Metric'
units=[]
for unit,a,y in [(1,1,2),(2,3,4),(3,5,6),(4,9,8),(5,11,10),(6,13,12)]:
 units.append(f'''(symbol "{CMP}_{unit}_1"
 {poly([(-3.81,3.81),(-3.81,-3.81),(3.81,0),(-3.81,3.81)],fill='background')}
 (circle (center 4.445 0) (radius .635) (stroke (width .254) (type default)) (fill (type background)))
 {pin(str(a),'A',-6.35,0,0)} {pin(str(y),'Y',7.62,0,180,'output')})''')
units.append(f'''(symbol "{CMP}_7_1"
(rectangle (start -3.81 3.81) (end 3.81 -3.81) (stroke (width .254) (type default)) (fill (type background)))
{pin('14','VCC',0,6.35,270,'power_in')} {pin('7','GND',0,-6.35,90,'power_in')})''')
logic=parse(f'''(symbol "{CMP}" (pin_names (offset .508)) (exclude_from_sim no) (in_bom yes) (on_board yes)
{prop('Reference','U',0,6.35)} {prop('Value',CMP,0,-6.35)} {prop('Footprint',CMP_FP,hide=True)}
{prop('Datasheet','https://www.ti.com/lit/ds/symlink/sn74lvc04a.pdf',hide=True)}
{prop('Description','TI hex LVC inverter; use 3.3 V supply; 5.5 V tolerant inputs',hide=True)}
{' '.join(units)})''')
reference=parse(f'''(symbol "{REF}" (pin_names (offset 0) (hide yes)) (exclude_from_sim no) (in_bom yes) (on_board yes)
{prop('Reference','U',5.08,2.54)} {prop('Value',REF,5.08,0)} {prop('Footprint',SOT,hide=True)}
{prop('Datasheet','https://www.ti.com/lit/ds/symlink/tlv431.pdf',hide=True)}
(symbol "{REF}_0_1"
{poly([(-1.27,-1.27),(1.27,-1.27),(0,1.27),(-1.27,-1.27)])}
{poly([(-1.27,.635),(-1.27,1.27),(1.27,1.27),(1.27,1.905)])}
{poly([(0,1.27),(0,2.54)],0)} {poly([(0,-1.27),(0,-2.54)],0)} {poly([(-2.54,0),(-.635,0)],0)})
(symbol "{REF}_1_1" {pin('1','REF',-5.08,0,0)} {pin('2','K',0,5.08,270,'passive')} {pin('3','A',0,-5.08,90,'passive')}))''')
libs={f'{LIBRARY}:{CMP}':logic,f'{LIBRARY}:{REF}':reference}
for lib,name in [('Device','R'),('Device','C'),('Device','D_Schottky'),('Transistor_BJT','BC817'),('power','+3V3'),('power','GND'),('power','PWR_FLAG'),('Connector_Generic','Conn_01x10'),('Connector_Generic','Conn_01x02')]:libs[lib+':'+name]=load_symbol(lib,name)
(ROOT/'symbols/DiscreteReceiver.kicad_sym').write_text(dump(['kicad_symbol_lib',['version','20241209'],['generator','kicad_symbol_editor'],logic,reference])+'\n')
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
 f=fields or {};body=[f'(lib_id {q(lib)})',f'(at {n(x)} {n(y)} {angle})',f'(unit {unit})','(in_bom yes)','(on_board yes)','(dnp no)',f'(uuid "{uid(ref+"unit"+str(unit))}")']
 if mirror:body.append('(mirror y)')
 for key,val in [('Reference',ref),('Value',value),('Footprint',fp)]:
  a=f.get(key,{});body.append(prop(key,val,a.get('x',x),a.get('y',y),a.get('angle',0),a.get('hide',key=='Footprint'),a.get('justify',''),a.get('size',1.0)))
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
text('DISCRETE QUAD RECEIVER / LONG-TAILED PAIRS + 74LVC04',20.32,19.05,2.54,True)
text('3.3 V default / approximately 1.5 V bus threshold / positive feedback to reference-side base',20.32,26.67)
for ch,x,y in [(1,20.32,50.8),(2,223.52,50.8),(3,20.32,139.7),(4,223.52,139.7)]:
 text(f'CHANNEL {ch}',x,y-15.24,1.524,True)
 def w(a,b):wire((x+a[0],y+a[1]),(x+b[0],y+b[1]))
 def r(*pts):route(*[(x+a,y+b) for a,b in pts])
 def l(name,a,b):label(name,x+a,y+b)
 q1,q2,q3=[f'Q{3*ch-2}',f'Q{3*ch-1}',f'Q{3*ch}'];rn=6*(ch-1)
 npn(q1,x+35.56,y+25.4);npn(q2,x+66.04,y+25.4,True);npn(q3,x+111.76,y+10.16)
 resistor(f'R{rn+1}','100',x+12.7,y+25.4,True);w((0,25.4),(8.89,25.4));w((16.51,25.4),(30.48,25.4));l(f'BUS{ch}',0,25.4)
 w((38.1,20.32),(38.1,15.24));l('VANA',38.1,15.24)
 r((38.1,30.48),(38.1,36.83),(50.8,36.83),(63.5,36.83),(63.5,30.48));dot(x+50.8,y+36.83)
 resistor(f'R{rn+2}','180',x+50.8,y+45.72);w((50.8,36.83),(50.8,41.91));w((50.8,49.53),(50.8,55.88));power('GND',x+50.8,y+55.88)
 resistor(f'R{rn+3}','680',x+63.5,y-2.54);w((63.5,-6.35),(63.5,-10.16));l('VANA',63.5,-10.16);w((63.5,1.27),(63.5,10.16));w((63.5,10.16),(63.5,20.32))
 w((63.5,10.16),(73.66,10.16));w((73.66,10.16),(106.68,10.16));dot(x+63.5,y+10.16);dot(x+73.66,y+10.16);l(f'COL{ch}',88.9,10.16)
 resistor(f'R{rn+4}','100',x+82.55,y+25.4,True);w((71.12,25.4),(73.66,25.4));w((73.66,25.4),(78.74,25.4));w((86.36,25.4),(99.06,25.4));l('VREF_1V477',99.06,25.4);dot(x+73.66,y+25.4)
 instance('Device:D_Schottky',f'D{ch}','BAT54WS',x+73.66,y+17.78,angle=270,fp='Diode_SMD:D_SOD-323',fields={'Reference':{'x':x+78.74,'y':y+15.24,'angle':90,'justify':'left'},'Value':{'x':x+78.74,'y':y+17.78,'angle':90,'justify':'left'}})
 w((73.66,10.16),(73.66,13.97));w((73.66,21.59),(73.66,25.4));l(f'BREF{ch}',73.66,30.48)
 w((114.3,5.08),(114.3,0));l('VANA',114.3,0)
 w((114.3,15.24),(120.65,15.24));w((120.65,15.24),(140.97,15.24));dot(x+120.65,y+15.24);l(f'GATE{ch}',123.19,15.24)
 resistor(f'R{rn+5}','1k',x+120.65,y+30.48);w((120.65,15.24),(120.65,26.67));w((120.65,34.29),(120.65,40.64));power('GND',x+120.65,y+40.64)
 instance(f'{LIBRARY}:{CMP}','U1',CMP,x+147.32,y+15.24,unit=ch,fp=CMP_FP,fields={'Reference':{'x':x+147.32,'y':y+8.89},'Value':{'x':x+147.32,'y':y+22.86}})
 w((154.94,15.24),(157.48,15.24));w((157.48,15.24),(162.56,15.24));l(f'OUT{ch}',162.56,15.24);dot(x+157.48,y+15.24)
 resistor(f'R{rn+6}','6.8k',x+100.33,y+55.88,True)
 r((73.66,25.4),(73.66,55.88),(96.52,55.88));r((104.14,55.88),(157.48,55.88),(157.48,15.24))
 text(f'{q1}/{q2}/{q3}: BC817-25; {q1}/{q2} differential pair, {q3} emitter follower; D{ch} anti-saturation clamp.',x,y+68.58,1.0)
# Shared reference, independent analogue supply selection and package housekeeping.
text('SHARED REFERENCE / 1.477 V NOMINAL',20.32,228.6,1.524,True)
resistor('R25','220',40.64,243.84);power('+3V3',40.64,236.22);wire((40.64,236.22),(40.64,240.03));wire((40.64,247.65),(40.64,252.73));wire((40.64,252.73),(66.04,252.73));wire((66.04,252.73),(96.52,252.73));label('VREF_1V477',96.52,252.73);dot(66.04,252.73);dot(40.64,252.73)
resistor('R26','1.91k',40.64,260.35);wire((40.64,252.73),(40.64,256.54));wire((40.64,264.16),(40.64,267.97));wire((40.64,267.97),(60.96,267.97));dot(40.64,267.97)
resistor('R27','10k',40.64,275.59);wire((40.64,267.97),(40.64,271.78));wire((40.64,279.4),(40.64,281.94));wire((40.64,281.94),(66.04,281.94))
instance(f'{LIBRARY}:{REF}','U2',REF,66.04,267.97,fp=SOT,fields={'Reference':{'x':72.39,'y':264.16,'justify':'left'},'Value':{'x':72.39,'y':267.97,'justify':'left'}})
wire((66.04,252.73),(66.04,262.89));wire((66.04,273.05),(66.04,281.94));power('GND',66.04,281.94)
text('U1 SUPPLY / UNUSED GATES',299.72,213.36,1.524,True)
instance(f'{LIBRARY}:{CMP}','U1',CMP,320.04,231.14,unit=7,fp=CMP_FP,fields={'Reference':{'x':312.42,'y':231.14,'justify':'right'},'Value':{'hide':True}})
power('+3V3',320.04,219.71);wire((320.04,219.71),(320.04,224.79));wire((320.04,237.49),(320.04,243.84));power('GND',320.04,243.84)
for c,x,y,val in [('C1',337.82,232.41,'100n'),('C3',358.14,232.41,'1u')]:
 instance('Device:C',c,val,x,y,fp=CFP,fields={'Reference':{'x':x+3.81,'y':y-1.27,'justify':'left'},'Value':{'x':x+3.81,'y':y+1.27,'justify':'left'}});power('+3V3',x,y-7.62);wire((x,y-7.62),(x,y-3.81));wire((x,y+3.81),(x,y+7.62));power('GND',x,y+7.62)
for unit,x,y in [(5,388.62,223.52),(6,388.62,241.3)]:
 instance(f'{LIBRARY}:{CMP}','U1',CMP,x,y,unit=unit,fp=CMP_FP,fields={'Reference':{'x':x,'y':y-6.35},'Value':{'hide':True}});wire((x-6.35,y),(x-11.43,y));power('GND',x-11.43,y);nc(x+7.62,y)
text('SUPPLY SELECTION',137.16,228.6,1.524,True)
resistor('R28','0',154.94,243.84,True);power('+3V3',142.24,243.84);wire((142.24,243.84),(151.13,243.84));wire((158.75,243.84),(172.72,243.84));label('VANA',172.72,243.84)
instance('Connector_Generic:Conn_01x02','J2','ALT ANALOG SUPPLY',182.88,256.54,fields={'Reference':{'x':182.88,'y':248.92},'Value':{'x':182.88,'y':252.73}})
wire((177.8,256.54),(165.1,256.54));label('VANA',165.1,256.54);wire((177.8,259.08),(165.1,259.08));label('GND',165.1,259.08)
instance('Device:C','C2','100n',198.12,251.46,fp=CFP,fields={'Reference':{'x':201.93,'y':250.19,'justify':'left'},'Value':{'x':201.93,'y':252.73,'justify':'left'}});wire((198.12,247.65),(198.12,240.03));label('VANA',198.12,240.03);wire((198.12,255.27),(198.12,262.89));power('GND',198.12,262.89)
text('3.3 V: fit R28. 5 V requires resistor redesign.',137.16,269.24,1.0);text('J2 is for tests only; remove R28 before external supply.',137.16,273.05,1.0)
# Interface block in the open gap at right; actual pin positions from the library.
instance('Connector_Generic:Conn_01x10','J1','LOGIC / BUS / POWER',256.54,254.0,fields={'Reference':{'x':256.54,'y':236.22},'Value':{'x':256.54,'y':240.03}})
nets=['+3V3','GND','BUS1','OUT1','BUS2','OUT2','BUS3','OUT3','BUS4','OUT4']
for i,net in enumerate(nets):
 y=254.0-10.16+i*2.54;wire((251.46,y),(232.41,y));label(net,232.41,y)
power('+3V3',284.48,238.76);wire((284.48,238.76),(284.48,245.11));power('PWR_FLAG',284.48,245.11)
power('GND',284.48,260.35);wire((284.48,260.35),(284.48,254.0));power('PWR_FLAG',284.48,254.0)
text('All resistors 1%; no capacitor across U2. Simulated CPAR/CBASE/CLOAD are layout/load assumptions.',20.32,217.17,1.0)
text('Prototype: qualify exact transistor/diode, bus loading, unpowered behavior and analogue logic-input levels.',20.32,221.0,1.0)
source=f'''(kicad_sch (version 20250114) (generator "eeschema") (generator_version "10.0") (uuid "{sheet}") (paper "A3")
(title_block (title "Discrete quad receiver with regenerative feedback") (date "2026-11-28") (rev "B - SPICE prototype") (comment 1 "BC817-25 pairs + emitter followers + TI SN74LVC04A") (comment 2 "Simulated estimates; exact device and layout qualification pending"))
(lib_symbols {' '.join(cache)}) {' '.join(items)} (sheet_instances (path "/" (page "1"))) (embedded_fonts no))'''
(ROOT/(NAME+'.kicad_sch')).write_text(dump(parse(source))+'\n');(ROOT/(NAME+'.kicad_pro')).write_text(json.dumps({'meta':{'filename':NAME+'.kicad_pro','version':1}},indent=2)+'\n')
entries=[f'(lib (name "{LIBRARY}") (type "KiCad") (uri "${{KIPRJMOD}}/symbols/DiscreteReceiver.kicad_sym") (options "") (descr "Receiver logic and reference"))']
for lib in ['Device','Transistor_BJT','Connector_Generic','power']:entries.append(f'(lib (name "{lib}") (type "KiCad") (uri "${{KICAD10_SYMBOL_DIR}}/{lib}.kicad_sym") (options "") (descr "Standard KiCad library"))')
(ROOT/'sym-lib-table').write_text('(sym_lib_table (version 7)\n'+'\n'.join(entries)+'\n)\n')
entries=[f'(lib (name "{lib}") (type "KiCad") (uri "${{KICAD10_FOOTPRINT_DIR}}/{lib}.pretty") (options "") (descr "Standard footprint library"))' for lib in ['Package_SO','Package_TO_SOT_SMD','Resistor_SMD','Capacitor_SMD','Diode_SMD']]
(ROOT/'fp-lib-table').write_text('(fp_lib_table (version 7)\n'+'\n'.join(entries)+'\n)\n')
print('Created single-sheet discrete quad receiver schematic.')
