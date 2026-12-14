#!/usr/bin/env python3
"""Build the top-side single receiver DIP-16 carrier and route two layers.

Run with KiCad's bundled Python. Overwrites generated PCB / project files.
Use --placement-only to inspect a floorplan before routing. No DRC waivers.
"""
import argparse, heapq, json, math
from pathlib import Path
import xml.etree.ElementTree as ET
import pcbnew as k
from carrier_parts import apply_fields
ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'carrier'
FP=Path('/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints')
STEP=.05; WIDTH=.15; CLEAR=.15
OX=100.; OY=50.; XMIN=0.; YMIN=0.; XMAX=10.16; YMAX=22.86
NX=round((XMAX-XMIN)/STEP)+1; NY=round((YMAX-YMIN)/STEP)+1; N=NX*NY
def v(x,y):return k.VECTOR2I(k.FromMM(x),k.FromMM(y))
def xy(idx):return idx%NX,idx//NX

def raster_rect(mask,x0,y0,x1,y1,r):
 for iy in range(max(0,int((y0-r-YMIN)/STEP)),min(NY,int((y1+r-YMIN)/STEP)+2)):
  y=YMIN+iy*STEP;dy=max(y0-y,0,y-y1)
  for ix in range(max(0,int((x0-r-XMIN)/STEP)),min(NX,int((x1+r-XMIN)/STEP)+2)):
   x=XMIN+ix*STEP;dx=max(x0-x,0,x-x1)
   if dx*dx+dy*dy <= r*r:mask[iy*NX+ix]=1

def raster_line(mask,a,b,r):
 x0,y0=a;x1,y1=b;d=(x1-x0)**2+(y1-y0)**2
 for iy in range(max(0,int((min(y0,y1)-r-YMIN)/STEP)),min(NY,int((max(y0,y1)+r-YMIN)/STEP)+2)):
  y=YMIN+iy*STEP
  for ix in range(max(0,int((min(x0,x1)-r-XMIN)/STEP)),min(NX,int((max(x0,x1)+r-XMIN)/STEP)+2)):
   x=XMIN+ix*STEP;t=max(0,min(1,((x-x0)*(x1-x0)+(y-y0)*(y1-y0))/d)) if d else 0
   if (x-x0-t*(x1-x0))**2+(y-y0-t*(y1-y0))**2<=r*r:mask[iy*NX+ix]=1

def route_astar(starts,goals,blocked,via_block,prefer_back=False):
 gx=[xy(a%N)[0] for a in goals];gy=[xy(a%N)[1] for a in goals]
 box=(min(gx),max(gx),min(gy),max(gy))
 def h(s):
  x,y=xy(s%N);dx=max(box[0]-x,0,x-box[1]);dy=max(box[2]-y,0,y-box[3]);return max(dx,dy)+.41421356*min(dx,dy)
 heap=[];dist={};prev={}
 for s in starts:dist[s]=0;heapq.heappush(heap,(h(s),0,s))
 while heap:
  _,d,s=heapq.heappop(heap)
  if d!=dist.get(s):continue
  if s in goals:
   path=[s]
   while s in prev:s=prev[s];path.append(s)
   return path[::-1]
  layer=s//N;i=s%N;x,y=xy(i)
  for dx,dy,cost in ((1,0,1),(-1,0,1),(0,1,1),(0,-1,1),(1,1,1.41421356),(1,-1,1.41421356),(-1,1,1.41421356),(-1,-1,1.41421356),(0,0,35)):
   if dx==dy==0:
    if via_block[i]:continue
    ns=(1-layer)*N+i
    if blocked[1-layer][i]:continue
   else:
    xx=x+dx;yy=y+dy
    if not (0<=xx<NX and 0<=yy<NY):continue
    ni=yy*NX+xx
    if blocked[layer][ni]:continue
    if dx and dy and (blocked[layer][y*NX+xx] or blocked[layer][yy*NX+x]):continue
    ns=layer*N+ni
   if prefer_back and ns//N==0 and (dx or dy):cost*=1.5
   nd=d+cost
   if nd<dist.get(ns,1e100):dist[ns]=nd;prev[ns]=s;heapq.heappush(heap,(nd+h(ns),nd,ns))
 return None

def build(xml,attempt=0,placement_only=False,config=None):
 config=config or {}
 dest=config.get('dest',DEST);board_name=config.get('name','ReceiverCarrier16')
 board=k.BOARD();board.SetCopperLayerCount(2);board.GetTitleBlock().SetRevision("D")
 settings=board.GetDesignSettings();settings.m_CopperEdgeClearance=k.FromMM(.25)
 settings.m_MinClearance=k.FromMM(CLEAR);settings.SetBoardThickness(k.FromMM(1.0))
 settings.m_TentViasFront=True;settings.m_TentViasBack=True
 settings.SetAuxOrigin(v(OX,OY+YMAX))
 comps={c.attrib['ref']:c for c in xml.find('components')}
 netmap={};nets={}
 for net in xml.find('nets'):
  name=net.attrib['name'];obj=k.NETINFO_ITEM(board,name);board.Add(obj);nets[name]=obj
  for p in net.findall('node'):netmap[p.attrib['ref'],p.attrib['pin']]=obj
 placements={
 'J1':(0,0,0),
 'Q1':(5.08,2.9,0),'Q2':(5.08,6.35,0),'D1':(5.08,9.0,0),
 'Q3':(5.08,11.7,0),'U1':(5.08,15.3,0),'U2':(5.08,19.3,0),
 'R1':(1.27,3.81,0),'R2':(1.27,6.35,0),'R4':(1.27,8.89,0),
 'C2':(1.27,11.43,0),'C3':(1.27,13.97,0),'R8':(1.27,16.51,0),'R9':(1.27,19.05,0),
 'R3':(8.89,6.35,0),'R6':(8.89,11.43,0),'R5':(8.89,16.51,0),
 'C1':(8.89,13.97,0),'R7':(8.89,19.05,0)}
 for ref,(x,y,angle) in list(placements.items()):
  if ref.startswith(('R','C')):placements[ref]=(2.55 if x<5 else 7.61,y,90)
 placements['C2']=(7.61,3.81,90)
 placements['C3']=(5.08,.65,0)
 placements['R8']=(7.61,22.0,180)
 placements['R9']=(2.55,22.0,0)
 placements['U2']=(5.08,19.3,90)
 if 'placements' in config:placements=config['placements']
 footprints={}
 for ref,comp in sorted(comps.items()):
  lib,fpname=comp.findtext('footprint').split(':')
  libpath=dest/'footprints/Carrier.pretty' if lib=='Carrier' else FP/f'{lib}.pretty'
  fp=k.FootprintLoad(str(libpath),fpname)
  assert fp,ref
  fp.SetReference(ref);fp.SetValue(comp.findtext('value'));fp.SetFPID(k.LIB_ID(lib,fpname));board.Add(fp)
  x,y,angle=placements[ref];fp.SetPosition(v(OX+x,OY+y));fp.SetOrientationDegrees(angle)
  import re
  sheet_uuid=re.search(r'\(uuid \"([^\"]+)',(dest/(board_name+'.kicad_sch')).read_text()).group(1)
  fp.SetPath(k.KIID_PATH('/'+sheet_uuid+'/'+comp.findtext('tstamps')))
  config.get('apply_fields',apply_fields)(fp)
  fp.Reference().SetVisible(False);fp.Value().SetVisible(False)
  # References are on F.Fab / the assembly drawing: the narrow packages
  # do not leave enough silk clearance for legible labels on their bodies.
  for pad in fp.Pads():
   if (ref,pad.GetNumber()) in netmap:pad.SetNet(netmap[ref,pad.GetNumber()])
  footprints[ref]=fp
 for a,b in [((0,0),(XMAX,0)),((XMAX,0),(XMAX,YMAX)),((XMAX,YMAX),(0,YMAX)),((0,YMAX),(0,0))]:
  edge=k.PCB_SHAPE();edge.SetShape(k.SHAPE_T_SEGMENT);edge.SetStart(v(OX+a[0],OY+a[1]));edge.SetEnd(v(OX+b[0],OY+b[1]));edge.SetLayer(k.Edge_Cuts);edge.SetWidth(k.FromMM(.05));board.Add(edge)
 def text(s,x,y,size=.65,back=False):
  t=k.PCB_TEXT(board);t.SetText(s);t.SetPosition(v(OX+x,OY+y));t.SetTextSize(v(size,size));t.SetTextThickness(k.FromMM(.10));t.SetLayer(k.B_SilkS if back else k.F_SilkS)
  if back:t.SetMirrored(True)
  board.Add(t)
 if 'silkscreen' in config:config['silkscreen'](text)
 else:
  text('1',1.27,.7,.8);text('16',8.89,.7,.8)
  text('8',.45,21.7,.8);text('9',9.71,21.7,.8);text('RX1D',5.08,22.1,.8)
  for value,y in [('BUS IN 1',5.6),('RX OUT\n11',8.0),('+3V3 16',10.4),('GND 8',12.8),('RX ONLY',15.4),('300mil',17.8)]:
   text(value,5.08,y,.8,True)
 # Geometry entries: (net, layers, type, data). Pads without a net are obstacles too.
 geom=[];pins={}
 for fp in footprints.values():
  for pad in fp.Pads():
   pos=pad.GetPosition();px=k.ToMM(pos.x)-OX;py=k.ToMM(pos.y)-OY
   bb=pad.GetBoundingBox();x0=k.ToMM(bb.GetX())-OX;y0=k.ToMM(bb.GetY())-OY;x1=x0+k.ToMM(bb.GetWidth());y1=y0+k.ToMM(bb.GetHeight())
   layers=[l for l in (0,1) if pad.IsOnLayer(k.F_Cu if l==0 else k.B_Cu)]
   net=pad.GetNetname();geom.append((net,layers,'rect',(x0,y0,x1,y1)))
   if net:
    ix=round((px-XMIN)/STEP);iy=round((py-YMIN)/STEP)
    pins.setdefault(net,[]).append([l*N+iy*NX+ix for l in layers])
 def masks(net):
  blocked=[bytearray(N),bytearray(N)];vb=bytearray(N)
  for iy in range(NY):
   for ix in range(NX):
    xx=XMIN+ix*STEP;yy=YMIN+iy*STEP;i=iy*NX+ix
    if xx<XMIN+.39 or xx>XMAX-.39 or yy<YMIN+.39 or yy>YMAX-.39:blocked[0][i]=blocked[1][i]=1
    if xx<XMIN+.59 or xx>XMAX-.59 or yy<YMIN+.59 or yy>YMAX-.59:vb[i]=1
  for other,layers,typ,data in geom:
   if other==net:continue
   for layer in layers:
    if typ=='rect':raster_rect(blocked[layer],*data,CLEAR+WIDTH/2+.04)
    else:raster_line(blocked[layer],*data,CLEAR+WIDTH+.04)
   if typ=='rect':raster_rect(vb,*data,CLEAR+.3+.04)
   else:raster_line(vb,*data,CLEAR+.3+WIDTH/2+.04)
  for fp in footprints.values():
   for pad in fp.Pads():
    if pad.GetAttribute()!=k.PAD_ATTRIB_SMD:continue
    bb=pad.GetBoundingBox();x0=k.ToMM(bb.GetX())-OX;y0=k.ToMM(bb.GetY())-OY
    raster_rect(vb,x0,y0,x0+k.ToMM(bb.GetWidth()),y0+k.ToMM(bb.GetHeight()),.25)
  return blocked,vb
 def statepos(s):
  x,y=xy(s%N);return XMIN+x*STEP,YMIN+y*STEP
 def addpath(path,net):
  # Emit maximal straight segments, retaining layer changes as real vias.
  start=path[0];last=start;direction=None
  def segment(a,b):
   if a==b:return
   aa=statepos(a);bb=statepos(b);tr=k.PCB_TRACK(board);tr.SetStart(v(OX+aa[0],OY+aa[1]));tr.SetEnd(v(OX+bb[0],OY+bb[1]));tr.SetLayer(k.F_Cu if a//N==0 else k.B_Cu);tr.SetWidth(k.FromMM(WIDTH));tr.SetNet(nets[net]);board.Add(tr);geom.append((net,[a//N],'line',(aa,bb)))
  for s in path[1:]:
   if s//N!=last//N:
    segment(start,last);xx,yy=statepos(s);via=k.PCB_VIA(board);via.SetPosition(v(OX+xx,OY+yy));via.SetWidth(k.FromMM(.6));via.SetDrill(k.FromMM(.3));via.SetViaType(k.VIATYPE_THROUGH);via.SetLayerPair(k.F_Cu,k.B_Cu);via.SetNet(nets[net]);board.Add(via);geom.append((net,[0,1],'rect',(xx-.3,yy-.3,xx+.3,yy+.3)));start=s;direction=None
   else:
    xx,yy=xy(s%N);lx,ly=xy(last%N);dd=(xx-lx,yy-ly)
    if direction is not None and dd!=direction:segment(start,last);start=last
    direction=dd
   last=s
  segment(start,last)
 if not placement_only:
  tasks=list(pins)
  # Escape the middle input of U1 and the reference network first, then
  # distribute supply/ground before the remaining analogue connections.
  priority={'/BREF1':0,'/COL1':1,'/GATE1':2,'/TAIL':3,'/OUT':4,'/BUS':5}
  tasks.sort(key=lambda name:({'/BREF1':0,'/GATE1':1,'/OUT':2,'Net-(U2-REF)':3,'/VREF_1V483':4,'GND':5,'+3V3':6}.get(name,7),priority.get(name,10),len(pins[name]),name))
  if attempt:
   import random
   rng=random.Random(attempt);rng.shuffle(tasks);tasks.sort(key=lambda name:{'/BREF1':0,'/GATE1':1,'/OUT':2,'Net-(U2-REF)':3,'/VREF_1V483':4,'GND':5,'+3V3':6}.get(name,7))
  failed=[]
  for net in tasks:
   groups=pins[net]
   if len(groups)<2:continue
   blocked,vb=masks(net);tree=set(groups[0]);remaining=groups[1:]
   while remaining:
    def metric(group):
     ax,ay=xy(group[0]%N)
     return min((ax-xy(s%N)[0])**2+(ay-xy(s%N)[1])**2 for s in tree)
    group=min(remaining,key=metric);remaining.remove(group)
    path=route_astar(group,tree,blocked,vb,net in ('GND','+3V3'))
    if path is None:failed.append(net);break
    addpath(path,net);tree.update(path);tree.update(group)
   print(net,'FAILED' if net in failed else 'routed',flush=True)
  # Explicit routed ground connections remain, supplemented by a bottom
  # ground pour. Connectivity is verified after the KiCad zone fill.
  zone=k.ZONE(board);zone.SetLayer(k.B_Cu);zone.SetNet(nets['GND']);zone.SetLocalClearance(k.FromMM(.20));zone.SetMinThickness(k.FromMM(.20))
  zone.SetThermalReliefGap(k.FromMM(.20));zone.SetThermalReliefSpokeWidth(k.FromMM(.25))
  if config.get('solid_ground'):zone.SetPadConnection(k.ZONE_CONNECTION_FULL)
  outline=zone.Outline();outline.NewOutline()
  for x,y in [(.25,.25),(XMAX-.25,.25),(XMAX-.25,YMAX-.25),(.25,YMAX-.25)]:outline.Append(k.FromMM(OX+x),k.FromMM(OY+y))
  board.Add(zone)
 else:failed=[]
 output=dest/(board_name+'.kicad_pcb');k.SaveBoard(str(output),board)
 pro={'meta':{'filename':'ReceiverCarrier16.kicad_pro','version':1},'board':{'design_settings':{'rules':{'min_clearance':CLEAR,'min_track_width':WIDTH,'min_via_diameter':.6,'min_through_hole_diameter':.3,'min_via_annular_width':.15,'min_copper_edge_clearance':.25,'min_hole_clearance':.25}}},'net_settings':{'classes':[{'name':'Default','clearance':CLEAR,'track_width':WIDTH,'via_diameter':.6,'via_drill':.3,'microvia_diameter':.3,'microvia_drill':.1,'diff_pair_width':.2,'diff_pair_gap':.2,'diff_pair_via_gap':.25,'description':'0.15 mm track and clearance, two layers'}],'meta':{'version':3}}}
 pro['meta']['filename']=board_name+'.kicad_pro';output.with_suffix('.kicad_pro').write_text(json.dumps(pro,indent=2)+'\n')
 manifest={'outline_mm':[XMAX,YMAX],'row_spacing_mm':7.62,'pitch_mm':2.54,'pcb_thickness_mm':1.0,'signal_width_mm':WIDTH,'clearance_mm':CLEAR,'via_mm':[.6,.3],'pinout':{'1':'BUS','8':'GND','11':'OUT','16':'+3V3'},'components':{},'pads':[],'failed_nets':failed}
 for ref,fp in footprints.items():
  manifest['components'][ref]={'value':fp.GetValue(),'footprint':str(fp.GetFPID().GetLibItemName()),'x_mm':placements[ref][0],'y_mm':placements[ref][1],'rotation_deg':placements[ref][2],'side':'top'}
  for pad in fp.Pads():
   p=pad.GetPosition();bb=pad.GetBoundingBox()
   manifest['pads'].append({'ref':ref,'pin':pad.GetNumber(),'net':pad.GetNetname(),'x':k.ToMM(p.x)-OX,'y':k.ToMM(p.y)-OY,'x0':k.ToMM(bb.GetX())-OX,'y0':k.ToMM(bb.GetY())-OY,'w':k.ToMM(bb.GetWidth()),'h':k.ToMM(bb.GetHeight()),'th':pad.GetAttribute()==k.PAD_ATTRIB_PTH})
 if 'pinout' in config:manifest['pinout']=config['pinout']
 (dest/'layout.json').write_text(json.dumps(manifest,indent=2)+'\n')
 print('SAVED',output,'failed nets:',failed,flush=True)
 return failed

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--attempt',type=int,default=0);parser.add_argument('--placement-only',action='store_true');args=parser.parse_args()
 xml=ET.parse(ROOT/'build/carrier/receiver.xml').getroot()
 failures=build(xml,args.attempt,args.placement_only)
 raise SystemExit(bool(failures))
