#!/usr/bin/env python3
"""Run ngspice with the vendor logic model, extract timings, and plot results.

Use: build/sim-venv/bin/python simulation/run.py
Raw decks, models, waveforms and logs are retained under build/spice/.
"""
import concurrent.futures
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / 'simulation'
BUILD = ROOT / 'build/spice'
RESULTS = SIM / 'results'
VREF = 1.24 * (1 + 1910 / 10000)


def crossings(rows, column, threshold, after=0, before=float('inf')):
    result = []
    for a, b in zip(rows, rows[1:]):
        if a[0] < after or b[0] > before:
            continue
        if (a[column] - threshold) * (b[column] - threshold) < 0:
            f = (threshold - a[column]) / (b[column] - a[column])
            result.append((a[0] + f * (b[0] - a[0]), b[column] > a[column],
                           a[1] + f * (b[1] - a[1])))
    return result


def at(rows, time, col):
    import bisect
    index = bisect.bisect_left([r[0] for r in rows], time)
    a, b = rows[max(index - 1, 0)], rows[min(index, len(rows) - 1)]
    return a[col] if a[0] == b[0] else a[col] + (time - a[0]) / (b[0] - a[0]) * (b[col] - a[col])


def run_case(case):
    name = case['name']
    work = BUILD / name
    work.mkdir(parents=True, exist_ok=True)
    (work / '.spiceinit').write_text('set ngbehavior=ps\n')
    model_path = ROOT / case['model_file'] if 'model_file' in case else SIM / 'models/discrete.lib'
    model = model_path.read_text()
    npn = model[model.index('.model NPN_GENERIC'):model.index('.model BAT54')]
    for role in ('BUS', 'REF'):
        copy = npn.replace('NPN_GENERIC', f'NPN_{role}')
        if 'bf_' + role.lower() in case:
            import re
            copy = re.sub(r'\bBF\s*=\s*[^\s)]+', f'BF={case["bf_" + role.lower()]}', copy, flags=re.I)
        model += '\n' + copy
    (work / 'discrete.lib').write_text(model)
    logic = (SIM / 'models/SN74LVC04A.cir').read_text()
    if 'gate_threshold' in case:
        # Deliberate threshold sensitivity study; original vendor model stays intact.
        logic = logic.replace('(3.3,1.65)', f'(3.3,{case["gate_threshold"]})')
    (work / 'logic.cir').write_text(logic)
    receiver_path = ROOT / case['receiver_file'] if 'receiver_file' in case else SIM / 'receiver.inc'
    shutil.copy(receiver_path, work / 'receiver.inc')
    vcc, va = case.get('vcc', 3.3), case.get('va', case.get('vcc', 3.3))
    is_ramp = case.get('ramp', False)
    lo, hi, rise = case.get('lo', 0.2), case.get('hi', 3.3), case.get('rise_ns', 2) * 1e-9
    period = case.get('period_ns', 400) * 1e-9
    delay = 100e-9
    width = period / 2 - rise
    ramp_scale = case.get('ramp_scale', 40)
    if is_ramp:
        signal = ('PWL(0 0.5 ' + ' '.join(f'{t * 1e-6 * ramp_scale} {v}' for t, v in
                  [(1, .5), (21, 2.5), (22, 2.5), (42, .5), (43, .5)]) + ')')
        stop, step = str(43e-6 * ramp_scale), str(2e-9 * max(1, ramp_scale / 4))
    else:
        signal = f'PULSE({lo} {hi} {delay} {rise} {rise} {width} {period})'
        stop, step = str(delay + period * 5), '0.1n'
    params = {'CPAR': case.get('cpar_pf', 2) * 1e-12,
              'CLOAD': case.get('load_pf', 15) * 1e-12,
              'VOS': case.get('offset_mv', 0) * 1e-3,
              'RFB': case.get('rfb', 6800),
              'RCOL': case.get('rcol', 680),
              'RTAIL': case.get('rtail', 180)}
    param_text = ' '.join(f'{key}={value}' for key, value in params.items())
    deck = f'''Discrete LTP receiver / {name}
.include discrete.lib
.include logic.cir
.include receiver.inc
.temp {case.get('temp', 25)}
VCC VCC 0 {vcc}
VA VA 0 {va}
VREF VREF 0 {VREF + case.get('ref_offset_mv', 0) * 1e-3}
VIN BUS 0 {signal}
XRX BUS OUT VA VCC VREF 0 LTP_RECEIVER {param_text}
.options reltol=1e-4 abstol=1e-12 vntol=1e-6
.control
set wr_singlescale
set wr_vecnames
tran {step} {stop}
wrdata waveform.txt v(bus) v(out) v(xrx.collector) v(xrx.logic_in) v(xrx.bref) v(xrx.tail) i(VA) i(VREF)
quit
.endc
.end
'''
    (work / 'test.cir').write_text(deck)
    proc = subprocess.run(['ngspice', '-b', 'test.cir'], cwd=work, capture_output=True, text=True)
    (work / 'ngspice.log').write_text(proc.stdout + '\n' + proc.stderr)
    assert proc.returncode == 0 and (work / 'waveform.txt').exists(), name + ': ngspice failed'
    rows = [list(map(float, line.split())) for line in (work / 'waveform.txt').read_text().splitlines()[1:]]
    assert len(rows) > 100
    out_edges = crossings(rows, 2, case.get('output_threshold_v', vcc / 2), after=50e-9)
    result = dict(case)
    result.update(vref_v=VREF + case.get('ref_offset_mv', 0) * 1e-3,
                  logic_low_v=at(rows, 90e-9 if not is_ramp else 0.5e-6 * ramp_scale, 4),
                  logic_high_v=at(rows, delay + period * 0.47 if not is_ramp else 21.5e-6 * ramp_scale, 4))
    result['supply_low_bus_ma'] = -at(rows, 90e-9 if not is_ramp else 0.5e-6 * ramp_scale, 7) * 1000
    result['ref_low_bus_ma'] = -at(rows, 90e-9 if not is_ramp else 0.5e-6 * ramp_scale, 8) * 1000
    result['supply_high_bus_ma'] = -at(rows, delay + period * 0.47 if not is_ramp else 21.5e-6 * ramp_scale, 7) * 1000
    if is_ramp:
        result['ramp_v_per_us'] = 0.1 / ramp_scale
        # Keep short recrossings visible in the report. The ideal threshold
        # elements in the vendor model can recross while feedback settles.
        # Measure the final crossing of each widely separated transition.
        groups = []
        for edge in out_edges:
            if groups and edge[0] - groups[-1][-1][0] < 50e-9:
                groups[-1].append(edge)
            else:
                groups.append([edge])
        assert len(groups) == 2 and not groups[0][-1][1] and groups[1][-1][1], (name, groups)
        result['output_recrossings'] = len(out_edges) - 2
        result['max_transition_settling_ns'] = max(g[-1][0] - g[0][0] for g in groups) * 1e9
        result['rising_trip_v'], result['falling_trip_v'] = groups[0][-1][2], groups[1][-1][2]
        result['hysteresis_mv'] = (result['rising_trip_v'] - result['falling_trip_v']) * 1000
    else:
        in_edges = crossings(rows, 1, 1.5, after=50e-9)
        falls = [e for e in out_edges if not e[1]]
        rises = [e for e in out_edges if e[1]]
        recrossings = 0
        missing = 0
        # Associate each response with its own input half-cycle. A brief
        # recrossing after input rise must not become a negative tPLH.
        for index, edge in enumerate(in_edges):
            end = in_edges[index + 1][0] if index + 1 < len(in_edges) else float(stop)
            window = [out for out in out_edges if edge[0] <= out[0] < end]
            matching = [out for out in window if out[1] != edge[1]]
            recrossings += max(0, len(window) - 1)
            if not matching:
                missing += 1
                continue
            metric = 'tphl_ns' if edge[1] else 'tplh_ns'
            if metric not in result:
                result[metric] = (matching[0][0] - edge[0]) * 1e9
                result[metric.replace('_ns', '_settled_ns')] = (matching[-1][0] - edge[0]) * 1e9
        result['output_recrossings'] = recrossings
        result['missing_response_count'] = missing
        result['output_edge_count'] = len(out_edges)
        low_widths = [b[0] - a[0] for a, b in zip(out_edges, out_edges[1:])
                      if not a[1] and b[1]]
        high_widths = [b[0] - a[0] for a, b in zip(out_edges, out_edges[1:])
                       if a[1] and not b[1]]
        if low_widths:
            result['min_output_low_ns'] = min(low_widths) * 1e9
        if high_widths:
            result['min_output_high_ns'] = min(high_widths) * 1e9
        steady = [r[2] for r in rows if r[0] > delay + 2 * period]
        result['steady_high_v'], result['steady_low_v'] = max(steady), min(steady)
        result['pulses_observed'] = (len(falls) == 5 and len(rises) == 5 and
                                    max(steady) > 0.8 * vcc and min(steady) < 0.2 * vcc)
    if name in ('nominal', 'hysteresis', 'no_feedback', 'analog_5v', 'small_overdrive'):
        with (RESULTS / f'{name}.csv').open('w') as f:
            writer = csv.writer(f)
            writer.writerow(['time_s', 'bus_v', 'out_v', 'collector_v', 'logic_input_v', 'reference_base_v',
                             'tail_v', 'analog_supply_a', 'reference_supply_a'])
            writer.writerows(rows)
    return result


def plots():
    os.environ.setdefault('MPLCONFIGDIR', str(ROOT / 'build/matplotlib'))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    a = np.loadtxt(RESULTS / 'nominal.csv', delimiter=',', skiprows=1)
    fig, axes = plt.subplots(2, 1, figsize=(10, 6), sharey=True)
    for ax, (left, right, title) in zip(axes, [(85, 165, 'Bus rises / output falls'),
                                            (285, 365, 'Bus falls / output rises')]):
        for col, label in [(1, 'Bus'), (2, '3.3 V output'), (4, 'LVC input')]:
            ax.plot(a[:, 0] * 1e9, a[:, col], label=label)
        ax.axhline(1.5, color='gray', lw=0.7, ls='--')
        ax.set(xlim=(left, right), ylim=(-0.1, 3.6), ylabel='Voltage (V)', title=title)
        ax.grid(alpha=.25)
    axes[0].legend(loc='upper right')
    axes[1].set_xlabel('Time (ns)')
    fig.suptitle('Discrete receiver transient — simulated, 25 °C, 15 pF output load')
    fig.tight_layout()
    fig.savefig(RESULTS / 'transient.png', dpi=180)
    fig.savefig(RESULTS / 'transient.pdf')
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(8, 5))
    for name, label in [('hysteresis', '6.8 kΩ feedback'), ('no_feedback', 'Feedback disconnected')]:
        a = np.loadtxt(RESULTS / f'{name}.csv', delimiter=',', skiprows=1)
        midpoint = a[-1, 0] / 2
        for mask, suffix, style in [(a[:, 0] < midpoint, 'bus rising', '-'),
                                     (a[:, 0] > midpoint, 'bus falling', '--')]:
            ax.plot(a[mask, 1], a[mask, 2], style, label=f'{label}, {suffix}')
    ax.set(xlim=(1.38, 1.62), ylim=(-.1, 3.5), xlabel='Bus voltage (V)', ylabel='Output voltage (V)',
           title='Schmitt effect — simulated quasi-static ramps, 0.0025 V/µs')
    ax.grid(alpha=.25)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(RESULTS / 'hysteresis.png', dpi=180)
    fig.savefig(RESULTS / 'hysteresis.pdf')
    plt.close(fig)


def main():
    assert shutil.which('ngspice'), 'Install ngspice first.'
    RESULTS.mkdir(parents=True, exist_ok=True)
    cases = [{'name': 'nominal'}, {'name': 'hysteresis', 'ramp': True},
             {'name': 'no_feedback', 'ramp': True, 'rfb': 1e12},
             {'name': 'dynamic_hysteresis', 'ramp': True, 'ramp_scale': 1},
             {'name': 'analog_5v', 'va': 5.0},
             {'name': 'small_overdrive', 'lo': 1.4, 'hi': 1.6}]
    cases += [{'name': f'temp_{t}', 'temp': t} for t in (-20, 70)]
    cases += [{'name': f'supply_{v}', 'vcc': v} for v in (3.0, 3.6)]
    cases += [{'name': f'parasitic_{c}', 'cpar_pf': c} for c in (0, 5, 10)]
    cases += [{'name': f'load_{c}', 'load_pf': c} for c in (5, 30, 50)]
    cases += [{'name': f'gate_trip_{v}', 'gate_threshold': v} for v in (0.8, 2.0)]
    cases += [{'name': 'beta_low_bus', 'bf_bus': 100}, {'name': 'beta_low_ref', 'bf_ref': 100}]
    cases += [{'name': f'offset_{v}', 'ramp': True, 'offset_mv': v} for v in (-10, 10)]
    cases += [{'name': f'ref_{v}', 'ramp': True, 'ref_offset_mv': v} for v in (-20, 20)]
    cases += [{'name': f'frequency_{f}MHz', 'period_ns': 1000 / f} for f in (5, 10, 20, 25)]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(run_case, cases))
    (RESULTS / 'summary.json').write_text(json.dumps(results, indent=2) + '\n')
    provenance = {
        'simulator': subprocess.run(['ngspice', '--version'], capture_output=True, text=True).stdout,
        'model_limits': 'LTspice NXP-tagged BC817-25 family model; TI logic model typical at 25 C; ideal reference; assumed layout capacitance.',
        'cases': len(results),
        'model_sha256': {str(p.relative_to(SIM)): hashlib.sha256(p.read_bytes()).hexdigest()
                         for p in (SIM / 'models').glob('*') if p.is_file()},
    }
    (RESULTS / 'provenance.json').write_text(json.dumps(provenance, indent=2) + '\n')
    keys = sorted(set().union(*(r.keys() for r in results)))
    with (RESULTS / 'summary.csv').open('w') as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        writer.writerows(results)
    plots()
    for r in results:
        print(r['name'], {key: round(r[key], 4) for key in
              ('tphl_ns', 'tplh_ns', 'rising_trip_v', 'falling_trip_v', 'hysteresis_mv') if key in r})
    print(f'Completed {len(results)} SPICE runs; results in simulation/results/.')


if __name__ == '__main__':
    main()
