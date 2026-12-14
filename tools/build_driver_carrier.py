#!/usr/bin/env python3
"""Place and route the independent quad driver with the shared two-layer router."""
import json,xml.etree.ElementTree as ET
from pathlib import Path
from build_receiver_carrier import build,ROOT

DEST=ROOT/'driver';selection=json.loads((DEST/'assembly/parts.json').read_text())
def fields(fp):
 ref=fp.GetReference();code=selection['references'].get(ref)
 if code:
  p=selection['parts'][code];fp.SetValue(p['value'])
  for key,val in {'Manufacturer':p['manufacturer'],'MPN':p['mpn'],'LCSC Part #':code,'LCSC PN':code,'JLCPCB Part #':code,'JLCPCB Library Type':p['library_type'],'Datasheet':p['datasheet']}.items():
   fp.SetField(key,val);fp.GetField(key).SetVisible(False)
 else:
  fp.SetExcludedFromBOM(True);fp.SetExcludedFromPosFiles(True)
  fp.SetField('Assembly','MANUAL - carrier contacts, not an IC');fp.GetField('Assembly').SetVisible(False)
def silk(text):
 text('1',1.27,.7,.8);text('16',8.89,.7,.8);text('DRV4',5.08,.7,.8)
 text('8',.45,21.7,.8);text('9',9.71,21.7,.8);text('C',5.08,22.1,.8)
 for s,y in [('IN / BUS',2),('2 / 15',5),('3 / 14',9),('5 / 12',13),('7 / 10',17),('GND 8',20)]:text(s,5.08,y,.8,True)
placements={'J1':(0,0,0)}
for i,y in enumerate([4.6,8.7,12.8,16.9],1):
 placements[f'Q{i}']=(5.08,y,0);placements[f'R{i}']=(2.55,y,90)
pinout={'2':'IN1','15':'BUS1','3':'IN2','14':'BUS2','5':'IN3','12':'BUS3','7':'IN4','10':'BUS4','8':'GND','16':'Reserved +3V3 (NC)'}
if __name__=='__main__':
 failures=build(ET.parse(ROOT/'build/carrier/driver.xml').getroot(),config={'dest':DEST,'name':'DriverCarrier16','placements':placements,'apply_fields':fields,'silkscreen':silk,'pinout':pinout,'solid_ground':True})
 raise SystemExit(bool(failures))
