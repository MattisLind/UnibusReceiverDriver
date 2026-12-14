#!/usr/bin/env python3
"""Native single-sheet quad 2N7002 driver, 300 mil DIP-16 carrier."""
from kicad_helpers import *

DEST=ROOT/'driver'
NAME='DriverCarrier16'
NS=uuid.UUID('ad975783-0a82-47a4-b161-5aceb903b013')
def uid(s):return str(uuid.uuid5(NS,s))
selection=json.loads((DEST/'assembly/parts.json').read_text())
PINOUT={2:'IN1',15:'BUS1',3:'IN2',14:'BUS2',5:'IN3',12:'BUS3',7:'IN4',10:'BUS4',8:'GND'}
libs={lib+':'+name:load_symbol(lib,name) for lib,name in [('Transistor_FET','2N7002'),('Device','R'),('Connector_Generic','Conn_02x08_Counter_Clockwise'),('power','GND'),('power','PWR_FLAG')]}
cache=[]
for key,s in libs.items():
 a=parse(dump(s));a[1]=q(key);cache.append(dump(a))
sheet=uid('sheet');items=[];counter=0
def wire(a,b):
 global counter
 counter+=1;items.append(f'(wire (pts (xy {n(a[0])} {n(a[1])}) (xy {n(b[0])} {n(b[1])})) (stroke (width 0) (type default)) (uuid "{uid(str(counter))}"))')
def label(s,x,y):items.append(f'(label {q(s)} (at {n(x)} {n(y)} 0) {effects(1,"left bottom")} (uuid "{uid(f"label-{s}-{x}-{y}")}"))')
def text(s,x,y,size=1.27):items.append(f'(text {q(s)} (at {n(x)} {n(y)} 0) {effects(size,"left")} (uuid "{uid(f"text-{x}-{y}")}"))')
def inst(lib,ref,val,x,y,fp='',angle=0,hidden=False):
 fields={};code=selection['references'].get(ref)
 if code:
  p=selection['parts'][code];val=p['value'];fields={'Manufacturer':p['manufacturer'],'MPN':p['mpn'],'LCSC Part #':code,'LCSC PN':code,'JLCPCB Part #':code,'JLCPCB Library Type':p['library_type'],'Datasheet':p['datasheet']}
 if ref=='J1':fields={'Assembly':'MANUAL - carrier contacts, not an IC'}
 items.append(f'''(symbol (lib_id {q(lib)}) (at {n(x)} {n(y)} {angle}) (unit 1) (in_bom {'no' if ref=='J1' else 'yes'}) (on_board yes) (dnp no) (uuid "{uid(ref)}")
 {prop('Reference',ref,x+5.08,y-2.54,hide=hidden,justify='left')}
 {prop('Value',val,x+5.08,y+2.54,hide=hidden,justify='left')}
 {prop('Footprint',fp,x,y,hide=True)}
 {' '.join(prop(k,v,x,y,hide=True) for k,v in fields.items())}
 (instances (project "{NAME}" (path "/{sheet}" (reference "{ref}") (unit 1)))))''')
for i,(x,y) in enumerate([(35.56,55.88),(124.46,55.88),(35.56,121.92),(124.46,121.92)],1):
 text(f'CHANNEL {i}',x-15.24,y-20.32,1.524)
 inst('Transistor_FET:2N7002',f'Q{i}','2N7002',x,y,'Package_TO_SOT_SMD:SOT-23')
 wire((x-17.78,y),(x-5.08,y));label(f'IN{i}',x-17.78,y)
 inst('Device:R',f'R{i}','10k',x-12.7,y+12.7,'Resistor_SMD:R_0402_1005Metric')
 wire((x-12.7,y),(x-12.7,y+8.89))
 items.append(f'(junction (at {n(x-12.7)} {n(y)}) (diameter 0) (color 0 0 0 0) (uuid "{uid(f"dot-{i}")}"))')
 wire((x-12.7,y+16.51),(x-12.7,y+22.86));label('GND',x-12.7,y+22.86)
 wire((x+2.54,y+5.08),(x+2.54,y+22.86));label('GND',x+2.54,y+22.86)
 wire((x+2.54,y-5.08),(x+2.54,y-12.7));label(f'BUS{i}',x+2.54,y-12.7)
 text('High IN asserts BUS low.',x-15.24,y+30.48,1)
inst('Connector_Generic:Conn_02x08_Counter_Clockwise','J1','DIP16_CARRIER',228.6,88.9,'Carrier:DIP16_Carrier_P7.62mm')
for side in ('left','right'):
 for i in range(8):
  pin=1+i if side=='left' else 16-i;x=223.52 if side=='left' else 236.22;y=81.28+i*2.54
  if pin in PINOUT:
   ex=x-10.16 if side=='left' else x+10.16;wire((x,y),(ex,y));label(PINOUT[pin],ex,y)
  else:items.append(f'(no_connect (at {n(x)} {n(y)}) (uuid "{uid(f"nc-{pin}")}"))')
inst('power:GND','#PWR01','GND',203.2,43.18,hidden=True)
inst('power:PWR_FLAG','#FLG01','PWR_FLAG',203.2,43.18,hidden=True)
text('QUAD OPEN-DRAIN DRIVER / 3.3 V LOGIC',20.32,19.05,1.8)
text('Four 2N7002 MOSFETs. No bus pull-ups: external termination sets released level.',20.32,26.67,1.1)
text('Pin 8 = GND. Pin 16 reserved for +3.3 V; unconnected on this unpowered driver.',20.32,175.26,1.1)
text('3.3 V sink performance is a prototype qualification item; see driver SPICE report.',20.32,182.88,1.1)
text('Gate pull-downs give default release. Drive IN low for fast release; floating release is slower.',20.32,190.5,1.1)
source=f'''(kicad_sch (version 20250114) (generator "eeschema") (generator_version "10.0") (uuid "{sheet}") (paper "A4")
(title_block (title "Quad 2N7002 open-drain driver / DIP-16 carrier") (date "2026-11-28") (rev "C") (comment 1 "Two layers; top-side SMT; individual socket contacts"))
(lib_symbols {' '.join(cache)}) {' '.join(items)} (sheet_instances (path "/" (page "1"))) (embedded_fonts no))'''
(DEST/(NAME+'.kicad_sch')).write_text(dump(parse(source))+'\n')
(DEST/'sym-lib-table').write_text('(sym_lib_table (version 7)\n'+'\n'.join(f'(lib (name "{a}") (type "KiCad") (uri "${{KICAD10_SYMBOL_DIR}}/{a}.kicad_sym") (options "") (descr ""))' for a in ['Transistor_FET','Device','Connector_Generic','power'])+'\n)')
(DEST/'fp-lib-table').write_text((ROOT/'carrier/fp-lib-table').read_text())
print('Created driver/DriverCarrier16.kicad_sch')
