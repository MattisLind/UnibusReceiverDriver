#!/usr/bin/env python3
"""BC817-40 gain/capacitance sensitivity, NOT an exact FOSAN part model."""
import hashlib
import json
from pathlib import Path
import run as receiver

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / 'build/bc81740-capacitance'


def main():
    BUILD.mkdir(parents=True, exist_ok=True)
    source = (ROOT / 'simulation/receiver.inc').read_text()
    results = []
    cases = [('bc81725_baseline', 'BC817-25', 0),
             ('bc81740_baseline', 'BC817-40', 0),
             ('bc81740_extra6p5', 'BC817-40', 6.5),
             ('bc81740_extra12p', 'BC817-40', 12)]
    for name, model, extra in cases:
        # Equal, constant added B-C capacitances isolate capacitance sensitivity.
        # At VCB=10 V the NXP-tagged BC817-40 CJC/VJC/MJC imply ~3.56 pF;
        # 6.5 pF extra approximates a 10 pF device at that ONE bias only.
        # It does not fit FOSAN gain, diffusion/storage charge or bias dependence.
        extra_text = f'''CEXBUS VA BINPUT {extra}p
CEXREF COLLECTOR BREF {extra}p
CEXFOLLOW VA COLLECTOR {extra}p
''' if extra else ''
        inc = source.replace('.ends LTP_RECEIVER', extra_text+'.ends LTP_RECEIVER')
        path = BUILD / (name+'.inc')
        path.write_text(inc)
        case = {'name':name,'model_file':f'simulation/models/candidates/{model}.lib',
                'receiver_file':str(path.relative_to(ROOT)),
                'lo':0,'hi':3,'output_threshold_v':1.5}
        result = receiver.run_case(case)
        result['extra_bc_pf_each_transistor'] = extra
        result['receiver_include_sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
        result['model_sha256'] = hashlib.sha256((ROOT/case['model_file']).read_bytes()).hexdigest()
        assert result['missing_response_count']==0
        assert result['output_recrossings']==0
        assert result['output_edge_count']==10
        result['within_ds8640_delay_benchmark'] = result['tphl_ns']<=30 and result['tplh_ns']<=35
        results.append(result)
        print(name, round(result['tphl_ns'],3), round(result['tplh_ns'],3),
              result['within_ds8640_delay_benchmark'])
    out = {'date':'2026-11-28',
           'scope':'NXP-tagged family models, ideal reference and TI hex inverter. Not FOSAN qualification, not the AOTE single-gate model. Added constant B-C capacitances are sensitivity assumptions, not fitted physical capacitors.',
           'conditions':'3.3 V, 25 C, 0-3 V bus, 2 ns edges, 15 pF output; bus/output timing at 1.5 V; no fan-out-of-ten DC load.',
           'results':results}
    (ROOT/'simulation/results/bc81740_capacitance.json').write_text(json.dumps(out,indent=2)+'\n')


if __name__=='__main__':main()
