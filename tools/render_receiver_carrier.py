#!/usr/bin/env python3
"""Plot actual routed carrier geometry, enlarged for review and assembly."""
from pathlib import Path
import json,os,sys,math
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from kicad_helpers import parse
os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'build/matplotlib'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Circle,Polygon
DEST=ROOT/'carrier'
manifest=json.loads((DEST/'layout.json').read_text())
board=parse((DEST/'ReceiverCarrier16.kicad_pcb').read_text())
def child(node,key):return next((c for c in node if isinstance(c,list) and c[0]==key),None)
def value(node,key):return child(node,key)[1]
def point(node,key):return tuple(float(v) for v in child(node,key)[1:3])
def local(p):return p[0]-100,p[1]-50

def plot(ax,layer,assembly=False):
 ax.set_aspect('equal');ax.set_xlim(-.8,10.96);ax.set_ylim(23.6,-.8)
 ax.set_facecolor('#f8fafc')
 ax.add_patch(Rectangle((0,0),10.16,22.86,fc='#eef5f0',ec='#273d36',lw=1.3))
 color='#b8463e' if layer=='F.Cu' else '#386da8'
 if not assembly:
  for node in board[1:]:
   if not isinstance(node,list):continue
   if node[0]=='zone':
    for poly in node[1:]:
     if isinstance(poly,list) and poly[0]=='filled_polygon' and value(poly,'layer')=='"'+layer+'"':
      pts=child(poly,'pts')
      if pts:ax.add_patch(Polygon([local((float(p[1]),float(p[2]))) for p in pts[1:] if p[0]=='xy'],fc=color,ec='none',alpha=.19))
   if node[0]=='segment' and value(node,'layer')=='"'+layer+'"':
    a=local(point(node,'start'));b=local(point(node,'end'));width=float(value(node,'width'))
    dx,dy=b[0]-a[0],b[1]-a[1];length=math.hypot(dx,dy)
    if length:
     nx,ny=-dy/length*width/2,dx/length*width/2
     ax.add_patch(Polygon([(a[0]+nx,a[1]+ny),(b[0]+nx,b[1]+ny),(b[0]-nx,b[1]-ny),(a[0]-nx,a[1]-ny)],fc=color,ec='none',zorder=3))
     for p in (a,b):ax.add_patch(Circle(p,width/2,fc=color,ec='none',zorder=3))
 for pad in manifest['pads']:
  if layer=='B.Cu' and not pad['th']:continue
  if pad['th']:
   ax.add_patch(Circle((pad['x'],pad['y']),.725,fc='#bb984e',ec='#866a31',lw=.4,zorder=4))
   ax.add_patch(Circle((pad['x'],pad['y']),.4,fc='white',ec='none',zorder=5))
  else:
   ax.add_patch(Rectangle((pad['x0'],pad['y0']),pad['w'],pad['h'],fc='#c5a65b',ec='#8b743d',lw=.3,zorder=4))
 for node in board[1:]:
  if isinstance(node,list) and node[0]=='via':
   x,y=local(point(node,'at'));radius=float(value(node,'size'))/2
   ax.add_patch(Circle((x,y),radius,fc=color,ec='none',zorder=5))
   ax.add_patch(Circle((x,y),float(value(node,'drill'))/2,fc='white',ec='none',zorder=6))
 if layer=='F.Cu':
  for ref,c in manifest['components'].items():
   if ref=='J1':continue
   x,y=c['x_mm'],c['y_mm'];a=c['rotation_deg']
   if ref.startswith(('R','C')):w,h=(1,.5)
   elif ref=='D1':w,h=(1.8,1.25)
   elif ref=='U1':w,h=(1.6,2.9)
   else:w,h=(1.3,2.9)
   if a%180:w,h=h,w
   ax.add_patch(Rectangle((x-w/2,y-h/2),w,h,fc='#f5edda' if ref.startswith('C') else '#36414b',ec='#202c36',lw=.5,zorder=7,alpha=1 if assembly else .88))
   if ref.startswith(('Q','U')):
    pin1=next(p for p in manifest['pads'] if p['ref']==ref and p['pin']=='1')
    px=x+math.copysign(w*.30,pin1['x']-x);py=y+math.copysign(h*.30,pin1['y']-y)
    ax.add_patch(Circle((px,py),.09,fc='white',ec='none',zorder=9))
   if ref=='D1':ax.add_patch(Rectangle((x-w/2+.12,y-h/2),.16,h,fc='white',ec='none',zorder=9))
   ax.text(x,y,ref,ha='center',va='center',rotation=90 if ref.startswith(('R','C')) and a%180 else 0,color='#141a20' if ref.startswith('C') else 'white',fontsize=7 if ref.startswith(('R','C')) else 9,zorder=8)
 for pin in range(1,17):
  pad=next(p for p in manifest['pads'] if p['ref']=='J1' and p['pin']==str(pin))
  ax.text(.25 if pin<=8 else 9.91,pad['y'],str(pin),ha='center',va='center',fontsize=8,color='#263842',zorder=9)
 ax.set_xticks([0,2.54,5.08,7.62,10.16]);ax.set_yticks([0,5,10,15,20,22.86]);ax.tick_params(labelsize=8)
 ax.set_xlabel('mm',fontsize=9)
 if layer=='B.Cu':ax.invert_xaxis()
 ax.set_title(('Top assembly' if assembly else 'Top copper + component bodies') if layer=='F.Cu' else 'Bottom copper / viewed from underneath',fontsize=11,pad=12)

fig,axes=plt.subplots(1,2,figsize=(9,10.5))
plot(axes[0],'F.Cu');plot(axes[1],'B.Cu')
fig.suptitle('Receiver only — 300 mil DIP-16 carrier / rev D',fontsize=15,y=.98)
fig.text(.5,.03,'22.86 × 10.16 mm • two layers • top-side SMT • +3.3 V pin 16 • GND pin 8\nBUS IN pin 1 → RX OUT pin 11 (inverting); enlarged for review, not to scale',ha='center',fontsize=10)
fig.tight_layout(rect=[0,.07,1,.95]);fig.savefig(DEST/'docs/ReceiverCarrier16-layout.png',dpi=200);fig.savefig(DEST/'docs/ReceiverCarrier16-layout.pdf');plt.close(fig)
fig,(ax,table)=plt.subplots(1,2,figsize=(10,11),gridspec_kw={'width_ratios':[1,1.2]})
plot(ax,'F.Cu',True);table.axis('off')
rows=[[ref,c['value'],c['footprint'].replace('_1005Metric','')] for ref,c in manifest['components'].items() if ref!='J1']
t=table.table(cellText=rows,colLabels=['Ref','Value','Package'],loc='center',cellLoc='left',colWidths=[.16,.36,.64]);t.auto_set_font_size(False);t.set_fontsize(8);t.scale(1,1.6)
fig.suptitle('ReceiverCarrier16 — top assembly, revision D',fontsize=15)
fig.text(.5,.035,'All SMT components on the top side. Carrier contacts extend down into the socket.\nR2: 200 Ω, 0402, 62.5 mW. Observe U1/U2 pin 1 and D1 cathode orientation.',ha='center',fontsize=10)
fig.tight_layout(rect=[0,.08,1,.96]);fig.savefig(DEST/'docs/ReceiverCarrier16-assembly.pdf');plt.close(fig)
print('Wrote routed layout and assembly previews.')
