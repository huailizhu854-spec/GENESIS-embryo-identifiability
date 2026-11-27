# Reporting embryo cohorts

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
