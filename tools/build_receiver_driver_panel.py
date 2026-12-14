#!/usr/bin/env python3
"""Copy four unchanged receiver layouts and a quad driver onto a routed panel.

Uses KiCad's Python. Every copy has separate nets and unique assembly refs.
Routed apertures, tabs, NPTH perforations, tooling holes and fiducials are
actual manufacturing geometry, not just fabrication notes.
"""
import json,xml.etree.ElementTree as ET
from pathlib import Path
import pcbnew as k

ROOT=Path(__file__).resolve().parents[1];DEST=ROOT/'panel'
OX,OY=50.,50.;W,H=72.8,70.;BW,BH=10.16,22.86
TOP=(H-BH)/2;BOTTOM=TOP+BH
FP=Path('/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints')
def v(x,y):return k.VECTOR2I(k.FromMM(x),k.FromMM(y))
def coord(p):return [k.ToMM(p.x),k.ToMM(p.y)]
def duplicate(a):
 try:raw=a.Duplicate(False)
 except TypeError:raw=a.Duplicate()
 return getattr(k,"Cast_to_"+a.GetClass())(raw)
instances=json.loads((DEST/'instances.json').read_text())
xml=ET.parse(ROOT/'build/carrier/panel.xml').getroot()
expected={(n.attrib['ref'],n.attrib['pin']):net.attrib['name'] for net in xml.find('nets') for n in net.findall('node')}
board=k.BOARD();board.SetCopperLayerCount(2);board.GetTitleBlock().SetRevision("D")
settings=board.GetDesignSettings();settings.m_CopperEdgeClearance=k.FromMM(.25);settings.m_MinClearance=k.FromMM(.15)
settings.SetBoardThickness(k.FromMM(1));settings.SetAuxOrigin(v(OX,OY+H))
settings.m_TentViasFront=True;settings.m_TentViasBack=True
nets={}
for name in sorted({a for a in expected.values()}):
 net=k.NETINFO_ITEM(board,name);board.Add(net);nets[name]=net

manifest={'panel_mm':[W,H],'board_mm':[BW,BH],'gap_mm':2,'tab_width_mm':4.2,'mouse_bite_drill_mm':.5,'mouse_bite_pitch_mm':.8,'mouse_bite_offset_outside_board_mm':.6,'rail_minimum_mm':5,'pcb_thickness_mm':1,'instances':[],'fiducials':[],'tooling_holes':[],'mouse_bites':[],'route_apertures':[],'components':[]}
parts={};references={};assembly_sources={}
for index,inst in enumerate(instances['instances']):
 ident=inst['id'];source=ROOT/('carrier/ReceiverCarrier16.kicad_pcb' if ident.startswith('RX') else 'driver/DriverCarrier16.kicad_pcb')
 src=k.LoadBoard(str(source));left=7+index*(BW+2);delta=v(OX+left-100,OY+TOP-50)
 selection=json.loads((ROOT/('carrier' if ident.startswith('RX') else 'driver')/'assembly/parts.json').read_text())
 net_names={};net_geometry=[];source_fps={f.GetReference():f for f in src.GetFootprints()}
 for ref,fp in source_fps.items():
  for p in fp.Pads():
   name=p.GetNetname();key=inst['reference_map'][ref],p.GetNumber()
   assert key in expected,key
   if name in net_names:assert net_names[name]==expected[key]
   net_names[name]=expected[key]
 for ref,fp in source_fps.items():
  target=inst['reference_map'][ref];copy=duplicate(fp);board.Add(copy);copy.SetReference(target)
  copy.SetPath(k.KIID_PATH('/'+instances['schematic_uuid']+'/'+inst['symbol_uuid_map'][ref]))
  copy.Move(delta)
  for pad in copy.Pads():pad.SetNet(nets[expected[target,pad.GetNumber()]])
  if ref in selection['references']:
   code=selection['references'][ref];references[target]=code;parts[code]=selection['parts'][code]
   assembly_sources[target]={'carrier':ident,'original_reference':ref}
  manifest['components'].append({'ref':target,'original_ref':ref,'carrier':ident,'value':copy.GetValue(),'x_mm':k.ToMM(copy.GetPosition().x)-OX,'y_mm':k.ToMM(copy.GetPosition().y)-OY,'angle_deg':copy.GetOrientationDegrees(),'smt':not copy.IsExcludedFromBOM()})
 for tr in src.GetTracks():
  copy=duplicate(tr);board.Add(copy);copy.SetNet(nets[net_names[tr.GetNetname()]]);copy.Move(delta)
 for zone in src.Zones():
  copy=duplicate(zone);board.Add(copy);copy.SetNet(nets[net_names[zone.GetNetname()]]);copy.Move(delta)
 for drawing in src.GetDrawings():
  if drawing.GetLayer()==k.Edge_Cuts:continue
  copy=duplicate(drawing);board.Add(copy);copy.Move(delta)
 manifest['instances'].append({'id':ident,'source_pcb':str(source.relative_to(ROOT)),'x_mm':left,'y_mm':TOP,'reference_map':inst['reference_map'],'net_map':net_names})

def outline(points):
 for a,b in zip(points,points[1:]+points[:1]):
  shape=k.PCB_SHAPE();shape.SetShape(k.SHAPE_T_SEGMENT);shape.SetStart(v(OX+a[0],OY+a[1]));shape.SetEnd(v(OX+b[0],OY+b[1]));shape.SetWidth(k.FromMM(.05));shape.SetLayer(k.Edge_Cuts);board.Add(shape)
outline([(0,0),(W,0),(W,H),(0,H)])
# Six apertures around five islands, leaving one tab at each short end.
centers=[m['x_mm']+BW/2 for m in manifest['instances']];half=2.1;t,b=TOP,BOTTOM
holes=[[(5,t-2),(centers[0]-half,t-2),(centers[0]-half,t),(7,t),(7,b),(centers[0]-half,b),(centers[0]-half,b+2),(5,b+2)]]
for i in range(4):
 a,c=centers[i],centers[i+1];right=manifest['instances'][i]['x_mm']+BW;left=manifest['instances'][i+1]['x_mm']
 holes.append([(a+half,t-2),(c-half,t-2),(c-half,t),(left,t),(left,b),(c-half,b),(c-half,b+2),(a+half,b+2),(a+half,b),(right,b),(right,t),(a+half,t)])
a=centers[-1];right=manifest['instances'][-1]['x_mm']+BW
holes.append([(a+half,t-2),(W-5,t-2),(W-5,b+2),(a+half,b+2),(a+half,b),(right,b),(right,t),(a+half,t)])
for points in holes:outline(points)
manifest['route_apertures']=holes

def mechanical(ref,holes):
 fp=k.FOOTPRINT(board);fp.SetReference(ref);fp.SetValue(ref);fp.SetBoardOnly(True);fp.SetExcludedFromBOM(True);fp.SetExcludedFromPosFiles(True)
 fp.Reference().SetVisible(False);fp.Value().SetVisible(False);board.Add(fp)
 layers=k.LSET()
 for l in (k.F_Cu,k.B_Cu,k.F_Mask,k.B_Mask):layers.AddLayer(l)
 for i,(x,y,d) in enumerate(holes,1):
  pad=k.PAD(fp);pad.SetNumber(str(i));pad.SetAttribute(k.PAD_ATTRIB_NPTH);pad.SetShape(k.PAD_SHAPE_CIRCLE);pad.SetSize(v(d,d));pad.SetDrillSize(v(d,d));pad.SetLayerSet(layers);pad.SetPosition(v(OX+x,OY+y));fp.Add(pad)
 return fp
for i,c in enumerate(centers,1):
 for suffix,y in [('T',TOP-.6),('B',BOTTOM+.6)]:
  positions=[(c+j*.8,y,.5) for j in (-2,-1,0,1,2)];mechanical(f'MB{i}{suffix}',positions)
  manifest['mouse_bites'].extend([list(p) for p in positions])
tooling=[(3.85,10,2),(W-3.85,10,2),(3.85,H-10,2)]
mechanical('TOOL',tooling);manifest['tooling_holes']=[list(a) for a in tooling]
for i,(x,y) in enumerate([(3.85,3.85),(W-3.85,3.85),(3.85,H-3.85)],1):
 fp=k.FootprintLoad(str(FP/'Fiducial.pretty'),'Fiducial_1mm_Mask3mm');assert fp
 fp.SetReference('FID'+str(i));fp.SetBoardOnly(True);fp.SetExcludedFromBOM(True);fp.SetExcludedFromPosFiles(True)
 fp.Reference().SetVisible(False);fp.Value().SetVisible(False);board.Add(fp);fp.SetPosition(v(OX+x,OY+y));manifest['fiducials'].append([x,y])
def text(value,x,y,size=1,layer=k.F_SilkS):
 tx=k.PCB_TEXT(board);tx.SetText(value);tx.SetPosition(v(OX+x,OY+y));tx.SetTextSize(v(size,size));tx.SetTextThickness(k.FromMM(.15));tx.SetLayer(layer);board.Add(tx)
text('UNIBUS RX x4 + DRIVER x4 / REV D',W/2,7,1.2)
text('TOP-SIDE ASSEMBLY / 1.0 mm / TWO LAYERS',W/2,12,1)
for inst in manifest['instances']:text(inst['id'],inst['x_mm']+BW/2,TOP-4,1)
text('CUT TABS WITH BOARD SUPPORTED; TRIM STUBS FLUSH',W/2,BOTTOM+7,.9)
text('J1xx / J501: CONTACTS FITTED MANUALLY',W/2,H-12,1)
text('PIN 16 +3V3 (DRIVER: RESERVED NC) / PIN 8 GND',W/2,H-7,.9)
output=DEST/'ReceiverDriverPanel.kicad_pcb';k.SaveBoard(str(output),board)
# SaveBoard initializes default project net classes; restore the actual source
# carrier's 0.15 mm fabrication constraints after that initialization.
project=json.loads((ROOT/'carrier/ReceiverCarrier16.kicad_pro').read_text())
project['meta']['filename']='ReceiverDriverPanel.kicad_pro'
output.with_suffix('.kicad_pro').write_text(json.dumps(project,indent=2)+'\n')
(DEST/'layout.json').write_text(json.dumps(manifest,indent=2)+'\n')
selection={'revision':'D','checked_date':'2026-11-28','minimum_orderable_selected':10000,'minimum_orderable_exceptions':json.loads((ROOT/'carrier/assembly/parts.json').read_text())['minimum_orderable_exceptions'],'references':references,'parts':parts,'assembly_sources':assembly_sources,'manual_assembly':'Five sets of 16 individual carrier contacts; mechanical holes and fiducials excluded from BOM/CPL.'}
(DEST/'assembly/parts.json').write_text(json.dumps(selection,indent=2)+'\n')
print('Panel saved:',W,'x',H,'mm;',len(references),'top SMT placements; 4 receivers + 1 quad driver.')
