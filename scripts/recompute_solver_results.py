#!/usr/bin/env python3
"""Recompute exact results from archived audit inputs; never reuse prose numbers."""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path


def d1_curve_spec(d1, grid, solver):
    """Separate a claim-directed threshold from a diagnostic masking scenario."""
    if d1.get('kappa_id_witness'):
        reduced = d1['kappa_id_witness']['auditor_inputs']
        generator = d1['kappa_id_witness']['generator_mask_m']
        scope = 'Synthetic reduced view at the minimum adversarial masking threshold; not observed missingness.'
        mode = 'positive_direction_threshold'
    else:
        # A nonpositive benchmark has no positive-direction collapse threshold.
        # A transparent, fixed diagnostic scenario still exercises the selection
        # model without reversing the arms or assigning a fictitious threshold.
        g1, g0 = d1['group1'], d1['group0']
        m1 = min(1, g1['f_failure'], max(0, g1['n_total'] - 1))
        m0 = min(1, g0['f_failure'], max(0, g0['n_total'] - 1))
        generator = {'m1': m1, 'm0': m0, 'H': m1 + m0}
        reduced = {'y1': g1['y_success'], 'l1': g1['n_total'] - m1,
                   'y0': g0['y_success'], 'l0': g0['n_total'] - m0,
                   'H': m1 + m0}
        mode = 'diagnostic_mask_without_positive_direction_threshold'
        scope = ('Synthetic diagnostic only: hide one known failure per arm when '
                 'available while retaining a positive linked denominator. These '
                 'are not observed missing failures or a positive-claim collapse '
                 'threshold. Arm roles and the original contrast are unchanged.')
    return {'mode': mode, 'scope': scope, 'generator_mask': generator,
            'reduced_inputs': reduced,
            'points': [solver(**reduced, gamma=g).to_dict() for g in grid]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    root = args.root.resolve()
    sys.path.insert(0, str(root / 'embryo_piaudit/src'))
    from embryo_piaudit import evaluate_audit_file
    from embryo_piaudit.sensitivity import solve_d1_gamma_sensitivity, solve_d2_gamma_sensitivity, solve_operator_b_gamma_sensitivity
    from embryo_piaudit.operator_b import GroupB
    reports = root / 'reports'
    reports.mkdir(exist_ok=True)
    curves = ['1', '5/4', '3/2', '2', '3', '5', '10', '20', '100', 'inf']
    results = {}
    for path in sorted((root / 'audits').glob('*.audit.json')):
        document = json.loads(path.read_text())
        result = evaluate_audit_file(path)
        pmcid = result['pmcid']
        result['input_audit_path'] = 'audits/' + path.name
        result['evidence_channel'] = document['metadata']['evidence_channel']
        result['in_original_methodology_paper'] = document['metadata']['in_original_methodology_paper']
        result['gamma_sensitivity'] = {}
        d1 = result['operators']['D'].get('D1')
        if d1 and d1['feasible']:
            result['gamma_sensitivity']['D1'] = d1_curve_spec(d1, curves, solve_d1_gamma_sensitivity)
        inputs = document['operator_inputs']
        b = inputs['operator_B_unlinked_failures']
        if b['execution_status'] == 'ready':
            groups = [GroupB(str(x['group_id']), x['l_linked'], x['y_success'], x['c_unlinked_capacity']) for x in b['groups']]
            labels = [x.group_id for x in groups]
            result['gamma_sensitivity']['B'] = {'points': [solve_operator_b_gamma_sensitivity(groups, b['H_unlinked_known_failures'], gamma=g, focal_group_1='1' if '1' in labels else labels[0], focal_group_0='0' if '0' in labels else labels[1]).to_dict() for g in curves]}
        d2 = result['operators']['D'].get('D2')
        if d2:
            inp = inputs['operator_D_selection_and_missing_phenotype']['D2_counts']
            values = {k: inp[k] for k in ('S_pos','F_neg','a_known_pheno_pos_in_S','u_unknown_in_S')}
            known = inp.get('known_in_F') or {}
            values.update({k: known.get(k, 0) for k in ('known_pheno_pos_in_F','known_pheno_neg_in_F')})
            result['gamma_sensitivity']['D2'] = {'points': [solve_d2_gamma_sensitivity(**values, gamma=g).to_dict() for g in curves]}
        # Gamma is a selection model for B/D; no fictitious Gamma scale is attached
        # to deterministic source reconciliation or the unpaired-overlap operator.
        result['gamma_sensitivity']['A_C_scope_note'] = 'A uses overlap bounds and experiment omission; C uses exact complete-table decomposition or shared allocations. No Gamma restriction on A or C is asserted without an additional specified model.'
        results[pmcid] = result
    (reports/'all_audits_solver_results.json').write_text(json.dumps(results, ensure_ascii=False, indent=2)+'\n')
    benchmarks = {k: results[k] for k in ('PMC9527461','PMC12769442')}
    (reports/'d1_benchmarks_exact_results.json').write_text(json.dumps(benchmarks, ensure_ascii=False, indent=2)+'\n')
    r1 = ('PMC11377718','PMC9643329','PMC9636173','PMC13168238','PMC12000469','PMC10866708','PMC9755531','PMC11711444','PMC13680382')
    (reports/'round1_9audits_solver_results.json').write_text(json.dumps({k:results[k] for k in r1}, ensure_ascii=False, indent=2)+'\n')
    from embryo_piaudit.historical_recalc import (
        recalculate_shibasaki_from_xlsx, recalculate_mashiko_from_xlsx,
        recalculate_ajduk_and_yanez_d1, recalculate_currie_from_xlsx,
    )
    historical = {
        'case_1_shibasaki_operator_A': recalculate_shibasaki_from_xlsx(root/'downloads_run/objects/1296fb22c76e7d12e9e6dde24140e456b63e9d0ac6e118837b10ef2c1ce734d3.xlsx'),
        'cases_2_3_mashiko_operators_B_C': recalculate_mashiko_from_xlsx(root/'supplemental_fetched_objects/a4d084621bff02ead412918d27f56b88b2bfd3ebaa2eb7c0eeb38a13e09d74ec.xlsx'),
        'case_4_ajduk_yanez_operator_D1': recalculate_ajduk_and_yanez_d1(),
        'case_5_currie_operator_D2': recalculate_currie_from_xlsx(root/'downloads_full/objects/2f4d9fc82da94a5b37b950d30f6f748bded67f80b1377f552f525a184cc6f827.xlsx'),
    }
    (reports/'historical_5_cases_recalculation.json').write_text(json.dumps(historical,ensure_ascii=False,indent=2)+'\n')
    hist_gamma = {'scope':'Historical row-level reconstructions; not formal-schema readiness counts.',
                  'D1':{}, 'D2':{}}
    for name,d1 in historical['case_4_ajduk_yanez_operator_D1'].items():
        if isinstance(d1,dict) and d1.get('operator')=='D1':
            hist_gamma['D1'][name]=d1_curve_spec(d1,curves,solve_d1_gamma_sensitivity)
    for name,d2 in historical['case_5_currie_operator_D2'].items():
        if isinstance(d2,dict) and d2.get('operator')=='D2':
            values={k:d2[k] for k in ('S_pos','F_neg','a_known_pheno_pos_in_S','u_unknown_in_S')}
            hist_gamma['D2'][name]={'reconstructed_inputs':values,'known_failure_phenotypes':'None reported as measured in this historical reconstruction.',
                'points':[solve_d2_gamma_sensitivity(**values,gamma=g).to_dict() for g in curves]}
    (reports/'historical_gamma_curves.json').write_text(json.dumps(hist_gamma,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'audits_computed':len(results),'benchmark_count':len(benchmarks)}))


if __name__ == '__main__':
    main()
