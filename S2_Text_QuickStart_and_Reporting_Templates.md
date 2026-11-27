# S2 Text. Reporting embryo cohorts

## Researcher quick-start

Choose the row that matches your records before submitting a cohort report. Each blank CSV has a matching worksheet in the reporting workbook.

| Study scenario and missingness | Operator and template | Minimum integer counts to preserve | Common pitfall avoided |
|---|---|---|---|
| Two developmental assessments in the same cohort, with pairing unavailable | A · Stage margins | Per group and stratum, enrollment N, earlier count M and later count B. Give both windows and any known overlap. | Treating stage totals as an observed transition. |
| Known failures have lost their group labels | B · Unlinked failures | Linked totals and successes in each arm, eligible capacities, shared known failures H and the separate unknown-outcome count. | Pooling missing outcomes with known failures. |
| Rates differ across periods or strata, or two sources report conflicting counts | C · Strata and reconciliation | Linked total and successes in each group–stratum cell, shared H and applicable capacities. For discrepancies, keep both counts, definitions and locators. | Pooling strata or silently choosing one published value. |
| Failure labels may be lost, or phenotype assays cover only part of a cohort | D · D1 tuple or D2 phenotypes | D1 uses (n₁, y₁, n₀, y₀). D2 needs both outcome totals and phenotype-positive, negative and unmeasured counts within each. | Treating a stress test as observed label loss or unmeasured phenotypes as negative. |

**Keep one unit.** Record whether you count oocytes, zygotes, embryos, transfer attempts, treatment cycles or recipients. Use the same unit in numerators, denominators and both arms.

**Distinguish three states.** Write `null` for an unavailable count, `0` for a verified zero and `NA` for an inapplicable field. Record outcome and observation window together.

**Preserve both sources.** Attach a locator and a short anchor to each side of a conflict. Keep the original values and state which record would distinguish the alternatives.

## Template schema reference

Use the CSV or its matching workbook tab. The field dictionary specifies the accepted values and cross-field checks for every column. The blank sheets contain headers only.

**A · Stage margins.** Use one row per experiment, subtype and arm. State snapshot or cumulative semantics and whether nesting is verified. For an unpaired intersection, leave its value as `null`. A supplied overlap must lie between max(0, M+B−N) and min(M,B). Verified nesting makes the overlap equal to B. A shared cohort must be established before computing a contrast.

**B · Unlinked failures.** Use one row per group. Linked successes cannot exceed linked transfers. The single H is shared by both arms. Recovered subtotals constrain the same pool and the eligible group capacities. Record loss to follow-up separately.

**C · Strata and reconciliation.** Set `record_submode` on each row. For decomposition, supply a consistent pair of groups and stratum keys, their denominators, outcomes, H and any active capacity constraints. For a source comparison, enter both locators, definitions, named counts and short anchors. Use `NA` in fields specific to the other submode. The qualification column records a conditional source split.

**D · Failure labels and missing phenotypes.** The D1 dictionary tuple uses the linked group totals and successes with a fixed orientation. For D2 the positive-outcome counts obey a + u + b = S, and the negative-outcome counts obey c + d + m = F. Each side counts the phenotype-positive, unmeasured and phenotype-negative cells as defined in the dictionary. Supply the phenotype rule, outcome window and joint enrollment frame.

Open `GENESIS_Embryo_Reporting_Templates_Blank.xlsx` or the four operator CSVs under `templates/`. The field dictionary and filled example are provided as separate CSVs.

## A training cohort with conflicting counts

The published study (PMC13065755, DOI 10.1038/s41467-026-69999-5) reports one blastocyst per transfer. The frozen audit counts embryos. The example records `analysis_unit=embryo` and `analysis_unit_context=human_single_blastocyst_transfer`. The outcome is clinical pregnancy, defined by an intrauterine gestational sac on transvaginal ultrasound 30 days after transfer.

**1. Reconstruct the reported strata.** Read the training integers from Source Data Figure 6d (also Table S7) and the validation integers from Figure 7f (also Table S10). Each entry below is clinical pregnancies / transferred blastocysts.

| Metabolic score | Training cohort | Validation cohort |
|---|---:|---:|
| 3 | 22/24 | 33/40 |
| 2 | 9/14 | 30/33 |
| 1 | 2/17 | 6/27 |
| 0 | 0/6 | 0/8 |
| **All scores** | **33/61** | **69/108** |

Across both tables there are 169 transferred blastocysts. Use H = 0 for these complete printed tables. Failure capacity is structurally inapplicable to this calculation.

**2. Record both training splits as reported.** Methods gives 34 clinical pregnancies and 27 nonpregnancies (total 61). The Figure 5 caption gives 33 and 28 (total 61). The published Training set worksheet contains 61 distinct culture-medium tube numbers and reproduces the caption split. The matching totals leave the Methods discrepancy open.

**3. Qualify the decomposition.** Conditional on the source-table split, validation minus training is +9.79 percentage points. The within-stratum component is +6.39 and the composition component is +3.40 percentage points. These describe the two reported cohorts. The retrospective enrollment mechanism limits generalization.

**4. State the minimum evidence.** Obtain the tube-linked retrospective hospital enrollment log and day-30 ultrasound outcomes, or a formal author clarification or erratum linking the Methods split to the training list. Keep both values in record `PMC13065755:C:01` with status `unresolved_by_arithmetic_alone`.

The example CSV preserves the source sheet/cells and both XML locators. The public aggregate replay receipt records the frozen workbook fingerprint and counts, without individual tube identifiers.
