"""Column contracts for the four prospective reporting templates and the D1 input tuple."""
from dataclasses import dataclass

UNITS = ('oocyte', 'zygote', 'embryo', 'transfer_attempt', 'treatment_cycle', 'recipient_participant')
UNIT_RULE = 'Within each comparison, use one declared unit for both arms, their numerators and denominators.'
STATES = 'null = unobserved, unmeasured or unreported; 0 = verified observed zero; NA = structurally inapplicable.'
COUNT = 'nonnegative integer | null | NA'
TEXT = 'text'
BOOL = 'true | false'
DICTIONARY = ('template_name', 'column_name', 'symbol_in_paper', 'allowed_type', 'unit_lock_rule',
              'missing_vs_zero_rule', 'validation_constraint', 'description')

@dataclass(frozen=True)
class Field:
    name: str
    kind: str
    rule: str
    description: str
    symbol: str = ''

def field(name, kind, rule, label, symbol=''):
    return Field(name, kind, rule, label, symbol)

def identifier(name, description):
    return field(name, TEXT, 'Required stable identifier; preserve source case.', description)

def count(name, symbol, rule, description):
    return field(name, COUNT, rule, description, symbol)

STUDY = identifier('study_id', 'Persistent study identifier such as a PMCID.')
COHORT = identifier('cohort_id', 'Defined cohort with one inclusion window and analysis unit.')
UNIT = field('analysis_unit', ' | '.join(UNITS), 'Required on every row and constant across a comparison.', 'Unit counted by both sides of the contrast.')
GROUP = field('group_g', '0 | 1', 'Keep the same orientation across all strata.', 'Group 0 is the reference and group 1 the comparator.', 'g')
LABEL = field('group_label', TEXT, 'Required; use the original arm or period name.', 'Readable group or period label.')
SOURCE = field('source_locator', TEXT, 'Provide a file version and a table, sheet/cell, or section/XPath.', 'Location of the counts and their conditioning definition.')
NOTES = field('notes', 'text | null', 'Record eligibility or measurement qualifications.', 'Free text for restrictions affecting interpretation.')

A = (
    STUDY, identifier('experiment_id', 'Experiment or independently enrolled cohort.'),
    identifier('subtype_stratum_i', 'Disjoint subtype or experiment stratum.'), GROUP, LABEL, UNIT,
    count('enrolled_cohort_N_ig', 'N_ig', 'N >= M and N >= B.', 'Enrolled count shared by both stage margins.'),
    field('earlier_stage_name', TEXT, 'Required; specify the event definition.', 'Earlier developmental assessment.'),
    field('earlier_window_hours_or_day', TEXT, 'Include unit, origin and window boundaries.', 'Earlier assessment window.'),
    count('earlier_count_M_ig','M_ig','0 <= M <= N.', 'Units satisfying the earlier assessment.'),
    field('later_endpoint_name', TEXT, 'Required; specify the endpoint definition.', 'Later endpoint in the same cohort.'),
    field('later_window_hours_or_day', TEXT, 'Use a stated time origin and window.', 'Later assessment window.'),
    count('later_count_B_ig','B_ig','0 <= B <= N.', 'Units satisfying the later endpoint.'),
    field('margin_semantics','snapshot | cumulative','Declare how the reported margins were counted; describe exceptions in notes.','Point-in-time assessment or cumulative event by the deadline.'),
    field('verified_nesting_B_subset_M','true | false | unverified','true requires source-backed nesting, B <= M, and x = B when overlap is supplied.','Whether every later-positive unit belongs to the earlier-positive set.'),
    count('paired_overlap_x_ig','x_ig','max(0, M+B-N) <= x <= min(M,B). Use null for unavailable pairing.','Units satisfying both assessments with verified identity linkage.'),
    field('same_cohort_verified',BOOL,'true requires a common enrollment frame. false is a qualification failure.','Whether the two margins refer to the same units at risk.'),
    SOURCE, NOTES)
B = (
    STUDY, COHORT, UNIT, GROUP, LABEL,
    count('linked_transfers_ell_g','ell_g','0 <= y_g <= ell_g.', 'Transfers or declared transfer units with verified group and outcome.'),
    count('linked_successes_y_g','y_g','0 <= y_g <= ell_g.', 'Successes among those linked to group g.'),
    count('eligible_unlinked_capacity_c_g','c_g','H <= sum(c_g) over the joint allocation; use source-backed eligibility.', 'Maximum known failures eligible for this group.'),
    count('shared_unlinked_known_failures_H','H','Same H on each group row; use the pool once. Include only failures with known outcome.', 'Total failures with known outcome and missing group.'),
    count('unknown_outcome_excluded_count','—','Record the cohort-wide count once conceptually, repeated consistently; exclude from H.', 'Number of units with unknown outcome, including loss to follow-up.'),
    count('recovered_group_failure_subtotal_u_g','u_g','0 <= u_g <= min(c_g,H). Use null when unrecovered; complete allocations sum to H.','Verified subtotal of the shared failures assigned to g.'),
    SOURCE, NOTES)
C = (
    STUDY, field('record_submode','stratum_decomposition | source_reconciliation','Required; mark fields unique to the other submode NA.','Numerical stratum row or bilateral source comparison.'),
    identifier('comparison_id','Stable identifier shared by the rows of one comparison.'),
    field('group_or_period_q','0 | 1 | NA','Use one orientation for all strata; NA for a bilateral record spanning groups.','Reference or comparison group/period.','q'),
    LABEL,field('stratum_k','text | NA','Stable key within both groups; NA when there is no stratum.','Stratum identifier.','k'),
    field('stratum_label','text | NA','Use the source category or NA in an unstratified reconciliation.','Source stratum label.'),
    UNIT,field('analysis_unit_context','text | null','Keep the same underlying unit; use this field for species and transfer context.','Study-specific label or context for the declared analysis unit.'),
    count('linked_units_ell_qk','ell_qk','0 <= y_qk <= ell_qk. NA in the reconciliation submode.','Linked units in period q and stratum k.'),
    count('successes_y_qk','y_qk','0 <= y_qk <= ell_qk. Use the prespecified outcome.','Outcome-positive units in the cell.'),
    count('unlinked_capacity_c_qk','c_qk','Bound to the declared failure pool. Use NA when H=0 renders allocation inapplicable.','Capacity for unlinked failures in this cell.'),
    count('shared_unlinked_failures_H','H','One pool across all cells; do not sum repetitions. Scope H=0 to the complete reported table.','Shared known-failure pool used by the decomposition.'),
    field('qualification_status','confirmed_complete_table | conditional_unresolved_source_split | NA','Declare the qualification for every decomposition row.','Whether the numerical contrast is conditional on a disputed split.'),
    field('discrepancy_type','internal_reporting | source_vs_text | cohort_coverage | NA','Record the original type for a bilateral comparison.','Source classification of the reported discrepancy.'),
    field('side_a_source','text | NA','Both sides require precise source locators.','Versioned section, figure, sheet or cells for side A.'),
    field('side_a_conditioning_or_metric','text | NA','Identify endpoint, denominator and cohort scope.','What is being counted on side A.'),
    field('side_a_counts','JSON object | null | NA','Store named integer counts with their denominators; retain unknowns explicitly.','Reported values on side A.'),
    field('side_a_verbatim_anchor','text | null | NA','Use a short, source-verifiable quotation or literal cells.','Anchor for side A.'),
    field('side_b_source','text | NA','Both sides require precise source locators.','Versioned section, figure, sheet or cells for side B.'),
    field('side_b_conditioning_or_metric','text | NA','Identify endpoint, denominator and cohort scope.','What is being counted on side B.'),
    field('side_b_counts','JSON object | null | NA','Keep side B independent from side A.','Reported values on side B.'),
    field('side_b_verbatim_anchor','text | null | NA','Use a short, source-verifiable quotation or literal cells.','Anchor for side B.'),
    field('resolution_status','confirmed_consistent | unresolved_by_arithmetic_alone | NA','Preserve both sets of counts. Consistency requires compatible definitions.','Evidence status of the comparison.'),
    field('minimum_records_needed_for_adjudication','text | NA','State the minimum source, linkage or clarification required if unresolved.','Evidence that would discriminate between competing counts.'),
    SOURCE)
D2 = (
    STUDY, COHORT, UNIT, field('phenotype_name',TEXT,'Required.','Trait or assay with incomplete observation.'),
    field('binary_positive_rule',TEXT,'Record threshold, scale and measurement window.','Definition of phenotype-positive.'),
    field('outcome_name',TEXT,'Use one endpoint and observation window for both outcome groups.','Positive versus negative outcome definition.'),
    count('outcome_positive_total_S','S','a+u+b=S when jointly observed.','Total outcome-positive units.'),
    count('known_pheno_pos_in_S_a','a','a+u+b=S.','Known phenotype-positive among outcome-positive.'),
    count('unmeasured_pheno_in_S_u','u','a+u+b=S.','Count of units lacking a phenotype in the outcome-positive group.'),
    count('known_pheno_neg_in_S_b','b','a+u+b=S.','Known phenotype-negative among outcome-positive.'),
    count('outcome_negative_total_F','F','c+d+m=F when jointly observed.','Total outcome-negative units.'),
    count('known_pheno_pos_in_F_c','c','c+d+m=F.','Known phenotype-positive among outcome-negative.'),
    count('known_pheno_neg_in_F_d','d','c+d+m=F.','Known phenotype-negative among outcome-negative.'),
    count('unmeasured_pheno_in_F_m','m','c+d+m=F.','Count lacking a phenotype in the outcome-negative group.'),
    field('same_cohort_joint_frame_verified',BOOL,'true requires both outcome strata and phenotype ascertainment in one cohort.','Verified joint cohort and ascertainment frame.'),
    SOURCE, NOTES)
SCHEMAS = {
    'Template_A_Stage_Margins': ('Operator_A_Margins', A),
    'Template_B_Unlinked_Failures': ('Operator_B_Unlinked', B),
    'Template_C_Strata_And_Reconciliation': ('Operator_C_Strata_Reconcile', C),
    'Template_D2_Missing_Phenotypes': ('Operator_D2_Phenotypes', D2),
}

def dictionary_rows():
    rows = [('All templates', 'analysis_unit', '—', ' | '.join(UNITS), UNIT_RULE, STATES, 'Required in every empirical row.', 'Use one counting unit throughout each comparison.'),
            ('All templates', 'count states', '—', COUNT, UNIT_RULE, STATES, 'Use explicit literals null and NA in completed CSV rows; header-only forms contain no observations.', 'The count of unmeasured units can itself be a known integer.')]
    for name, (_, fields) in SCHEMAS.items():
        for f in fields:
            rows.append((name, f.name, f.symbol or '—', f.kind, UNIT_RULE, STATES, f.rule, f.description))
    for g in (1, 0):
        for var, desc in [('n','linked group total'),('y','linked group successes')]:
            key = f'{var}_{g}'
            rows.append(('D1 input tuple (dictionary only)', key, key, COUNT, UNIT_RULE, STATES,
                         f'0 <= y_{g} <= n_{g}. Retain orientation and a nonzero denominator for a rate.',
                         f'Group {g} {desc}. Supply (n_1, y_1, n_0, y_0) for failure-label masking.'))
    return rows
