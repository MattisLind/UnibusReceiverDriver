#!/usr/bin/env python3
"""Explore the original 3.3 V / 10 kohm / 2N7002 open-drain driver.

Run with build/sim-venv/bin/python simulation/driver/run.py. Requires ngspice,
numpy and matplotlib. No PCB or assembly files are modified.
"""
import concurrent.futures
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
BUILD = ROOT / 'build/spice-driver'
RESULTS = HERE / 'results'
MODEL = HERE / 'models/2N7002-family.lib'
TON, TOFF, EDGE = 0.5e-6, 2.5e-6, 2e-9


def crossing(data, col, value, rising, after, before):
    t, y = data[:, 0], data[:, col]
    if rising:
        mask = (y[:-1] < value) & (y[1:] >= value)
    else:
        mask = (y[:-1] > value) & (y[1:] <= value)
    indices = np.flatnonzero(mask & (t[:-1] >= after) & (t[1:] <= before))
    if not len(indices):
        return None
    i = indices[0]
    return float(t[i] + (value-y[i])/(y[i+1]-y[i])*(t[i+1]-t[i]))


def delta_ns(a, b):
    return None if a is None or b is None else (a-b)*1e9


def model_text(case):
    text = MODEL.read_text()
    for name, value in case.get('model_overrides', {}).items():
        text, count = re.subn(r'\b'+name+r'=[^\s)]+', f'{name}={value}', text, flags=re.I)
        assert count == 1, name
    return text


def run_case(case):
    case = {'gate_v': 3.3, 'rdrive_ohm': 25, 'bus_pf': 200,
            'load': 'unibus_two_ends', 'temp_c': 25, **case}
    work = BUILD / case['name']
    work.mkdir(parents=True, exist_ok=True)
    (work / 'model.lib').write_text(model_text(case))
    if case['load'] == 'unibus_two_ends':
        # Two 178 ohm / 383 ohm dividers. Lumped DC equivalent, not a cable.
        load = 'Vterm term 0 5\nRup1 term bus 178\nRdn1 bus 0 383\nRup2 term bus 178\nRdn2 bus 0 383'
        high = 5*383/(178+383)
    else:
        high = case.get('pullup_v', 3.3)
        load = f"Vterm term 0 {high}\nRpull term bus {case.get('pullup_ohm',1000)}"
    if case.get('hiz_release'):
        drive = f'''Vsource source 0 {case['gate_v']}
Vcmd cmd 0 PULSE(0 1 {TON} {EDGE} {EDGE} {TOFF-TON-EDGE} 10u)
Sdrive source gate cmd 0 CONTROL
.model CONTROL SW(Ron={case['rdrive_ohm']} Roff=1e12 Vt=.5 Vh=0)'''
        command = 'v(cmd)'
    else:
        drive = f'''Vcmd cmd 0 PULSE(0 {case['gate_v']} {TON} {EDGE} {EDGE} {TOFF-TON-EDGE} 10u)
Rdrive cmd gate {case['rdrive_ohm']}'''
        command = 'v(cmd)'
    deck = f'''2N7002 driver exploration / {case['name']}
.include model.lib
.temp {case['temp_c']}
{drive}
Rpulldown gate 0 10k
Vcurrent bus drain 0
M1 drain gate 0 0 2N7002
{load}
Cbus bus 0 {case['bus_pf']}p
.options reltol=1e-5 abstol=1e-12 vntol=1e-7
.control
set wr_singlescale
set wr_vecnames
tran .1n 7u
wrdata waveform.txt {command} v(gate) v(bus) i(Vcurrent)
quit
.endc
.end
'''
    (work / 'driver.cir').write_text(deck)
    subprocess.run(['ngspice', '-b', '-o', 'ngspice.log', 'driver.cir'],
                   cwd=work, check=True, stdout=subprocess.DEVNULL)
    log = (work / 'ngspice.log').read_text()
    assert not re.search(r'Error|unknown parameter|failed', log, re.I), log
    data = np.loadtxt(work / 'waveform.txt', skiprows=1)
    assert len(data) > 10000 and data[-1, 0] >= 7e-6*(1-1e-8)
    on = (data[:, 0] > 1.8e-6) & (data[:, 0] < 2.3e-6)
    low = float(data[on, 3].mean())
    current = float(data[on, 4].mean())
    swing = high-low
    # Edge timings use settled bus levels. Threshold measurements are also
    # reported separately so a weak sink cannot masquerade as a valid low.
    fall = [crossing(data, 3, low+swing*f, False, TON, TOFF) for f in (.9, .5, .1)]
    rise = [crossing(data, 3, low+swing*f, True, TOFF, 7e-6) for f in (.1, .5, .9)]
    result = {**case, 'bus_high_v': high, 'bus_low_v': low,
              'sink_ma': current*1e3, 'fet_static_mw': low*current*1e3,
              'gate_high_v': float(data[on, 2].mean()),
              'assert_50_ns': delta_ns(fall[1], TON+EDGE/2),
              'release_50_ns': delta_ns(rise[1], TOFF+EDGE/2),
              'fall_90_10_ns': delta_ns(fall[2], fall[0]),
              'rise_10_90_ns': delta_ns(rise[2], rise[0]),
              'assert_below_0p7_ns': delta_ns(crossing(data, 3, .7, False, TON, TOFF), TON+EDGE/2),
              'release_above_1p5_ns': delta_ns(crossing(data, 3, 1.5, True, TOFF, 7e-6), TOFF+EDGE/2),
              'releases_above_1p5': bool(data[-1, 3] > 1.5),
              'minimum_bus_v': float(data[:, 3].min()),
              'maximum_bus_v': float(data[:, 3].max()),
              'peak_source_current_ma': float(data[:, 4].max()*1e3)}
    # KCL at the settled bus cross-checks the output current measurement.
    if case['load'] == 'unibus_two_ends':
        expected = 2*((5-low)/178-low/383)
    else:
        expected = (high-low)/case.get('pullup_ohm', 1000)
    assert abs(expected-current) < 1e-5
    # Keep all full-resolution data; public CSV for representative cases.
    if case['name'] in ('unibus_200p', 'unibus_1000p', 'hiz_release', 'sensitivity_weak_high_vto'):
        np.savetxt(RESULTS / (case['name']+'.csv.gz'), data, delimiter=',',
                   header='time_s,command_v,gate_v,bus_v,fet_drain_a', comments='')
    return result


def dc_curve(name, gate_v, overrides=None):
    case = {'model_overrides': overrides or {}}
    work = BUILD / ('dc_'+name)
    work.mkdir(parents=True, exist_ok=True)
    (work/'model.lib').write_text(model_text(case))
    deck = f'''2N7002 output current at low bus voltage / {name}
.include model.lib
.temp 25
Vdrive drive 0 {gate_v}
Rdrive drive gate 25
Rpulldown gate 0 10k
Vbus bus 0 0
M1 bus gate 0 0 2N7002
.control
set wr_singlescale
set wr_vecnames
dc Vbus 0 1 .002
wrdata curve.txt v(bus) i(Vbus)
quit
.endc
.end
'''
    (work/'dc.cir').write_text(deck)
    subprocess.run(['ngspice','-b','-o','ngspice.log','dc.cir'],cwd=work,
                   check=True,stdout=subprocess.DEVNULL)
    log=(work/'ngspice.log').read_text()
    assert not re.search(r'Error|unknown parameter|failed', log, re.I)
    data=np.loadtxt(work/'curve.txt',skiprows=1)
    volts,current=data[:,1],-data[:,2]
    value=float(np.interp(.07,current,volts)) if current.max() >= .07 else None
    return {'name':name,'gate_v':gate_v,'model_overrides':overrides or {},
            'sink_ma_at_bus_0p7':float(np.interp(.7,volts,current)*1e3),
            'bus_v_at_70ma':value}


def plot(results):
    os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'build/matplotlib'))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,2,figsize=(12,7))
    for row,(name,title) in enumerate([('unibus_200p','Driven low / driven release, 200 pF'),
                                      ('hiz_release','Input disconnects; release through 10 kΩ')]):
        d=np.loadtxt(RESULTS/(name+'.csv.gz'),delimiter=',',skiprows=1)
        for col,(left,right) in enumerate([(480,580),(2480,2580 if row==0 else 5500)]):
            ax=axes[row,col]
            ax.plot(d[:,0]*1e9,d[:,2],label='MOSFET gate')
            ax.plot(d[:,0]*1e9,d[:,3],label='Bus')
            ax.axhline(1.5,color='gray',lw=.8,ls='--')
            ax.set(xlim=(left,right),ylim=(-.1,3.7),ylabel='Voltage (V)',xlabel='Time (ns)',title=title)
            ax.grid(alpha=.25)
    axes[0,0].legend()
    fig.suptitle('2N7002 family-model SPICE estimate — 3.3 V command, two 178 Ω / 383 Ω terminators')
    fig.tight_layout()
    for ext in ('png','pdf'):fig.savefig(RESULTS/f'driver-transients.{ext}',dpi=170)
    plt.close(fig)
    selected=[r for r in results if r['name'] in ('unibus_50p','unibus_200p','unibus_500p','unibus_1000p')]
    fig,ax=plt.subplots(figsize=(8,4.5))
    for key,label in [('assert_50_ns','Assert, 50% bus swing'),('release_50_ns','Release, 50% bus swing'),('rise_10_90_ns','Release, 10–90%')]:
        ax.plot([r['bus_pf'] for r in selected],[r[key] for r in selected],'o-',label=label)
    ax.set(xlabel='External lumped bus capacitance (pF)',ylabel='Time (ns)',title='Load dependence — includes MOSFET nonlinear capacitances')
    ax.grid(alpha=.25);ax.legend();fig.tight_layout()
    for ext in ('png','pdf'):fig.savefig(RESULTS/f'load-sweep.{ext}',dpi=170)
    plt.close(fig)


def main():
    assert shutil.which('ngspice'), 'ngspice is required'
    RESULTS.mkdir(parents=True,exist_ok=True)
    cases=[{'name':f'unibus_{c}p','bus_pf':c} for c in (50,200,500,1000)]
    cases += [{'name':f'gate_{v}v','gate_v':v} for v in (2.7,3.0,3.6)]
    cases += [{'name':f'source_{r}ohm','rdrive_ohm':r} for r in (10,50,100)]
    cases += [{'name':'pullup_3v3_1k','load':'resistive','pullup_ohm':1000},
              {'name':'pullup_3v3_100ohm','load':'resistive','pullup_ohm':100},
              {'name':'pullup_5v_1k','load':'resistive','pullup_v':5,'pullup_ohm':1000},
              {'name':'hiz_release','hiz_release':True},
              {'name':'sensitivity_high_vto','model_overrides':{'Vto':2.5}},
              {'name':'sensitivity_weak_high_vto','gate_v':3.0,'model_overrides':{'Vto':2.5,'Kp':.08}},
              {'name':'sensitivity_85c','temp_c':85}]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        results=list(pool.map(run_case,cases))
    curves=[dc_curve(f'gate_{v}v',v) for v in (2.7,3.0,3.3,3.6)]
    curves += [dc_curve('sensitivity_weak_high_vto',3.0,{'Vto':2.5,'Kp':.08})]
    (RESULTS/'summary.json').write_text(json.dumps({'transient':results,'dc':curves},indent=2)+'\n')
    keys=list(dict.fromkeys(k for r in results for k in r if k!='model_overrides'))
    with (RESULTS/'summary.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=keys,extrasaction='ignore');writer.writeheader();writer.writerows(results)
    provenance={'simulator':subprocess.run(['ngspice','--version'],capture_output=True,text=True).stdout,
                'model_sha256':hashlib.sha256(MODEL.read_bytes()).hexdigest(),
                'date':'2026-11-28','transient_runs':len(results),'dc_runs':len(curves),
                'limits':'Historical Fairchild family model, not exact CJ/JSMSEMI. Sensitivities are not production corners. Lumped loads, ideal ground and termination supply; no cable, reflections, PCB extraction or guaranteed 3.3 V on-resistance.'}
    (RESULTS/'provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
    plot(results)
    for r in results:print(r['name'],{k:round(r[k],3) if r[k] is not None else None for k in ('bus_low_v','sink_ma','assert_50_ns','release_50_ns','rise_10_90_ns')})
    print('DC',curves)
    print(f'PASS: {len(results)} transient / {len(curves)} DC runs, waveform completion and settled KCL checks.')


if __name__=='__main__':main()
