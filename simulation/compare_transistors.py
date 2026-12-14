#!/usr/bin/env python3
"""Reproduce family-model comparisons and the selected BC817-25 timing checks.

Not every requested transistor has an exact available SPICE model. Missing
models are discussed in docs/TransistorSelection.md, never replaced silently
by an unrelated transistor. Run with the same environment as simulation/run.py.
"""
import concurrent.futures
import csv
import hashlib
import json

from run import ROOT, RESULTS, VREF, run_case


def main():
    RESULTS.mkdir(parents=True, exist_ok=True)
    cases = []
    # Preserve the earlier circuit for a fair, reproducible substitution study.
    for part in ('BC817-25', 'BC817-40', 'BC817-16', 'BC546B', '2N2369'):
        for va in (3.3, 5):
            cases.append(dict(name=f'comparison_{part}_{va}',
                              model_file=f'simulation/models/candidates/{part}.lib',
                              rcol=1500, rtail=220, va=va, lo=0, hi=3,
                              ref_offset_mv=(1.45576 - VREF) * 1000,
                              output_threshold_v=1.5))
    for suffix, overrides in [('25C', {}), ('0C', {'temp': 0}),
                               ('70C', {'temp': 70}),
                               ('gate_trip_2V', {'gate_threshold': 2.0})]:
        cases.append(dict(name=f'selected_BC817-25_{suffix}',
                          model_file='simulation/models/candidates/BC817-25.lib',
                          rcol=680, rtail=180, lo=0, hi=3,
                          output_threshold_v=1.5, **overrides))
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(run_case, cases))
    for result in results:
        result['ds8640_delay_target_met_in_model'] = (
            result.get('tphl_ns', float('inf')) <= 30 and
            result.get('tplh_ns', float('inf')) <= 35 and
            result.get('pulses_observed', False))
        model = ROOT / result['model_file']
        result['model_sha256'] = hashlib.sha256(model.read_bytes()).hexdigest()
        print(result['name'], round(result.get('tphl_ns', 0), 3),
              round(result.get('tplh_ns', 0), 3))
    (RESULTS / 'transistor_comparison.json').write_text(json.dumps(results, indent=2) + '\n')
    with (RESULTS / 'transistor_comparison.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=sorted(set().union(*(r.keys() for r in results))))
        writer.writeheader()
        writer.writerows(results)


if __name__ == '__main__':
    main()
