# Auditing identifiability in embryo development and transfer research

Huaili Zhu (朱怀礼)

Shougang Institute of Technology, Beijing, China  
Correspondence: huailizhu854@gmail.com

## Abstract

Public embryo-study files can report outcome totals while omitting the unit-level linkage, denominators or measurement status needed to identify a comparison. Using a 12-item reporting checklist and four finite-cohort operators across spreadsheet and article-table channels, we audited <<n_audits>> papers (<<n_external>> external studies) to test which conclusions held across all completions consistent with reported counts. Scoped source reconciliation was available or performed in <<c_reconciliation>> audits. Numerical execution comprised three unpaired developmental-margin comparisons, two cohort-difference decompositions and <<d1_ready>> failure-label masking stress tests. Both decompositions used complete tables, with one held conditional on an unresolved training-split discrepancy. Across two confirmed positive-claim benchmarks, losing strictly positive identification required masking at least <<d1_small_kid>> and <<d1_large_kid>> failure labels. No external study supplied complete inputs for unlinked-failure allocation or missing-phenotype bounds, and <<registered_records>> count discrepancies across <<record_papers>> papers remained unresolved by arithmetic alone. Explicit completion sets separate count-supported conclusions from assumption-dependent claims.

## Author Summary

Sharing spreadsheets and summary tables is widely viewed as a safeguard for research transparency, yet accessible files do not automatically make a biological comparison identifiable. In embryo development and transfer studies, knowing how many embryos reached two developmental stages does not reveal how many reached both, and losing group labels among failed transfers leaves true group differences uncertain even when total failures are known. Similarly, measuring molecular or morphological traits only among surviving embryos obscures how unmeasured failures would alter the comparison. Here, we built an audit framework that evaluates every whole-number data completion compatible with a paper's reported counts, without relying on untestable missing-data assumptions. Auditing <<n_audits>> published mouse and human embryo studies showed that accessible tables supported some comparisons across all compatible completions, reversed others, and frequently lacked the linked denominators or unmeasured-failure counts needed to evaluate missingness at all. In <<record_papers>> of the <<n_audits>> audited papers, at least one registered count comparison remained unresolved by arithmetic alone. Making these gaps explicit helps researchers report and request the exact records needed for trustworthy, cumulative science.

**Keywords:** partial identification; embryo development; embryo transfer; missing linkage; source reconciliation; reproducibility

## Introduction

An embryo count requires a defined population, analysis unit, endpoint and observation window. A worksheet may report morulae and blastocysts without identifying their overlap at the recorded assessments. A transfer series may retain failures after losing their group labels, while phenotypes may be measured among successful embryos but unavailable among failures. These information losses define different feasible comparisons; treating them all as missing outcomes changes the problem.

Partial identification describes values compatible with observed information and stated restrictions. Work on fixed margins, selection and contaminated observations establishes bounds without specifying the unobserved distribution [@M01;M03;M10]. Sampling uncertainty around a partially identified population parameter is separate [@M04;M06]. Additional restrictions can narrow identified sets, as in selection, imperfect compliance and monotone instrumental-variable analyses [@M08;M09;M11]; their justification cannot be inferred from file availability.

CONSORT, STROBE and ARRIVE address trial, observational and animal-study reporting [@M20;M21;M25], while RECORD emphasizes routinely collected data and linkage [@M24]. Such guidance does not determine an embryo-study contrast when the required cross-classification is missing. Conversely, a correct bound cannot establish that published numbers describe the same cohort. Source reconciliation and identification need a common record of provenance, units and admissible membership.

GENESIS supplies that record through four operators: A bounds unobserved developmental-assessment overlap; B allocates known failures with missing group identities; C separates source reconciliation from stratum decomposition; D evaluates failure-label masking (D1) or missing phenotypes (D2). Its contribution is an executable audit contract with exact calculations, attainable witnesses and explicit non-execution states, not a new Fréchet inequality or a causal interpretation of retrospective reporting comparisons.

We distinguish computational reproduction from independent validation and biological replication [@M29]. Extending the original examples to <<n_audits>> papers in a fixed availability sample, we ask which accessible studies supply usable inputs, which comparisons require adjudication, and which sensitivity conclusions depend on imposed restrictions.

## Results

### Evidence availability and completed audits were distinct

The existing <<pool_n>>-paper selection yielded <<supp_candidates>> candidates through numerical spreadsheets. Static examination of <<body_screen_n>> papers with JATS body tables admitted <<body_candidates>> additional candidates, producing <<n_candidates>> non-overlapping evidence-availability candidates (Fig. 1; Supplementary Records M1–M4). Body-table admission required a target endpoint, analysis unit, same-cohort integer numerator and directly reported integer denominator. Image-only tables remained unresolved. The two channels describe how a paper entered the evidence set; subsequent use of a PDF supplement to check a discrepancy does not change its admission channel. This separation preserves the original selection history while allowing source reconciliation.

All <<n_audits>> candidates completed formal auditing: <<completed_body>> through body tables and <<completed_supp>> through spreadsheets, comprising <<audited_human>> human-labelled and <<audited_mouse>> mouse-labelled papers, with <<tier1_audited>> Tier 1 and <<tier2_audited>> Tier 2 papers (general and specialist journal sampling strata; Table 2). Sampling labels do not merge experiments from different species within a paper. Original methodology examples accounted for <<n_original>> papers, leaving <<n_external>> external studies. Completion means that the formal record and evidence review were finished, not that every study supplied an executable contrast.

Completing the remaining <<round3_n>> registered attachment audits covered <<round3_human>> human and <<round3_mouse>> mouse sampling labels. The candidate pool and attachment endpoint expression were unchanged. Additional sources, including PDF supplements, completed the assigned papers' evidence; separate hashes and provenance distinguish these files from the earlier archive. They introduced no new candidates or probe results.

The expansion rule concerned effective external audits. A transcriptomic reanalysis supplied sequenced-cell counts without an applicable target event operator [@PMC11213519]; excluding it from the applicability denominator left <<n_effective>> external audits. Of these, <<n_execution_supported>> supported numerical execution or performed reconciliation; the others remained applicable with missing inputs. The trigger, fewer than <<expansion_threshold>> effective external audits, was not met. The transcriptomic paper remains in the completed registry.

### Reporting completeness did not imply execution

The checklist yielded <<checklist_rows>> source-anchored assessments (Table 1; Fig. 2). Group or phenotype rules were reported in <<checklist_group_reported>>/<<n_audits>> audits and endpoints or windows in <<checklist_endpoint_reported>>/<<n_audits>>. Cohort flow was partly reported in <<checklist_flow_partial>>/<<n_audits>>, and batch or clustering information in <<checklist_batch_partial>>/<<n_audits>>. These describe the coded scope, not reporting prevalence across embryo research.

C source reconciliation was available or performed within the documented scope in <<c_reconciliation>> audits; this includes internal-text review and does not imply a complete source-table comparison in every paper. Its <<c_batch_ready>> numerical decompositions comprised <<c_batch_confirmed>> confirmed complete-table example (PMC13168238) and <<c_batch_conditional>> conditional descriptive comparison (PMC13065755), for which the training split is unresolved. M6 separates these qualification states from execution and retains C's submode crosswalk; top-level “ready” labels are not summed across audit-record conventions.

Execution comprised <<a_ready>> A, <<b_ready>> B, <<c_batch_ready>> C and <<d1_ready>> D1 analyses; formal D2 remained <<d2_ready>>. Although <<d1_pairs>> papers contained two outcome pairs, <<d1_pairs_withheld>> lacked the complete-benchmark requirement because outcome or imputation scope remained unresolved. Two numerical pairs alone did not establish a masking benchmark.

The register contained <<integer_mappings>> integer mappings, each a field-to-source link rather than an independent observation. Of these mappings, <<formula_mappings>> were published cached SUM totals, checked against every literal integer term and distinguished from percentage reconstruction. In the original Currie example, phenotype categories could be tallied from individual rows, but these derived totals did not satisfy the formal directly reported aggregate-input rule; its illustrative D2 reconstruction remained separate [@PMC9643329].

### Retained cohort information determined identifiable direction

The original Shibasaki margins bounded the A contrast at <<shiba_A_lower>> to <<shiba_A_upper>> percentage points (pp), retaining a negative direction across compatible overlaps [@PMC11718296]. The external Bzw1 margins instead yielded <<external_A_lower>> to <<external_A_upper>> pp, admitting both signs [@PMC9636173]. This concerns the specified morula-assessment-to-blastocyst contrast, not the paper's molecular conclusion or a claim that cumulative developmental events are non-nested (Fig. 3). An assessment margin records a state at its stated observation, whereas cumulative attainment records whether a stage was ever reached. The free-overlap calculation applies only to the recorded margin contract; a verified nesting restriction would define a different, narrower completion set.

In a Polycomb study (PMC13153255), direct same-cohort morphology counts yielded a maternal-zygotic-knockout-minus-control interval of <<polycomb_A_lower>> to <<polycomb_A_upper>> pp [@PMC13153255]. Source Fig. 4r reports each genotype (CTR $N=<<merge_pooled_CTR_N>>$, mzKO $N=<<merge_pooled_mzKO_N>>$) as a single pooled IVF time-course without separate replicate-experiment rows; a leave-one-experiment-out envelope is therefore undefined and only the exact pooled bound is plotted. Separately, source Supplementary Fig. 5c lists oocyte CKO Rep3 counts $N=<<merge_oocyte_N>>$, $M=<<merge_oocyte_M>>$, $B=<<merge_oocyte_B>>$. These published stage margins are non-nested ($B>M$); their oocyte unit does not replace the embryo example. A yolk-sac study supplied stage fractions for <<yolk_formulations>> formulations, but unresolved snapshot-versus-cumulative scope prevented admission to A [@PMC13737210].

The historical Mashiko example retained <<mash_transfers>> focal transfers, including <<mash_unlinked>> unlinked known failures [@MASHIKO]. Its <<mash_allocations>> count allocations yielded <<mash_B_lower>> to <<mash_B_upper>> pp. Recovering the early-grade missing-failure subtotal would guarantee a width reduction of <<mash_recovery_gain>> pp, leaving at most <<mash_recovery_width>> pp. This is deterministic information recovery, not an expectation. No external formal audit supplied B's complete known-failure pool and capacities.

The confirmed complete-table C example had a fresh-transfer rate difference of <<external_C_delta>> pp: <<external_C_W>> pp within strata and <<external_C_Q>> pp from composition [@PMC13168238]. All components used one reported table and completion. The declared $H=0$ restriction (zero unlinked failures) concerns that table, not all study outcomes; decomposition does not establish causality.

The conditional C example compared validation and training cohorts within metabolic-score strata [@PMC13065755]. Its difference of <<metabolic_C_delta>> pp partitioned into <<metabolic_C_W>> pp within strata and <<metabolic_C_Q>> pp from composition. Directly printed summary counts permit computation, but the source Methods training split of <<merge_training_methods_pregnant>>/<<merge_training_methods_nonpregnant>> differs from its Source Data and the source Fig. 5 caption's <<merge_training_source_pregnant>>/<<merge_training_source_nonpregnant>>. The unresolved training split makes this a conditional descriptive decomposition (open squares, Fig. 3c). Retrospective training selection and prospective validation also preclude a causal interpretation.

Across <<mash_scenarios>> historical Mashiko grading scenarios and <<mash_configurations>> allocations, the within-grade component ranged from <<mash_C_W_lower>> to <<mash_C_W_upper>> pp. Different endpoints had different witnesses and cannot be added as a joint decomposition. Currie's broad-variant phenotype reconstruction ranged from <<currie_lower>> to <<currie_upper>> pp [@PMC9643329]. These conditional demonstrations do not add independent papers to the external denominator.

### Masking thresholds were conditional stress tests

Of <<d1_ready>> D1 executions, <<d1_positive_descriptive>> had positive oriented descriptive contrasts and <<d1_protocol_eligible>> matched positive primary claims. Among the primary-claim benchmarks, <<d1_eligible>> entered the confirmed-input summary: PMC9527461 and PMC12769442. PMC12828018 remained under a disclosed post hoc denominator-quality hold; its positive claim was not reclassified. Secondary endpoints, null claims and reversed labels were kept separate. The original oxytocin case retains historical group identifiers, but PBS is control and oxytocin intervention [@PMC11881891]; group-number direction alone does not establish eligibility.

The smaller confirmed benchmark reported <<d1_small_y1>>/<<d1_small_n1>> versus <<d1_small_y0>>/<<d1_small_n0>> successes, with thresholds $\kappa_{\mathrm{id}}=<<d1_small_kid>>$ for loss of strictly positive identification and $\kappa_{\mathrm{link}}=<<d1_small_klink>>$ for strict linked-only reversal [@PMC9527461]. The larger benchmark reported <<d1_large_y1>>/<<d1_large_n1>> versus <<d1_large_y0>>/<<d1_large_n0>>, with respective thresholds <<d1_large_kid>> and <<d1_large_klink>> [@PMC12769442]. Its grid contained <<d1_large_patterns>> count patterns; the identification threshold represented <<d1_large_mask_share>>% of known failures. These are deliberately hidden labels, not discovered undocumented losses. A generator pattern specifies how many known failures are masked in each arm; it is not an additional embryo, participant or independent replication. The auditor then considers all permitted allocations consistent with that reduced view, rather than assuming the original allocation is known.

PMC12828018's conditional printed comparison, <<conditional_y1>>/<<conditional_n1>> versus <<conditional_y0>>/<<conditional_n0>> live births, yielded $\kappa_{\mathrm{id}}=<<conditional_kid>>$ and $\kappa_{\mathrm{link}}=<<conditional_klink>>$ [@PMC12828018]. Forward Fisher checks reproduce printed $p=<<merge_cpi_live_birth_printed_p>>$ for CPI live births and $p=<<merge_nmn_birth_printed_p>>$ for NMN births using the IVF denominator <<merge_ivf_transferred>>. The endpoint-specific comparisons are CPI <<merge_cpi_live_births>>/<<merge_cpi_transferred>> versus IVF <<merge_ivf_live_births>>/<<merge_ivf_transferred>> live births, and NMN <<merge_nmn_births>>/<<merge_nmn_transferred>> versus IVF <<merge_ivf_births>>/<<merge_ivf_transferred>> births. These are distinct outcomes; substituting live births in the NMN check would not reproduce its printed test. The corresponding printed IVF percentages are arithmetically consistent with <<merge_conditional_pregnant_recipient_embryos>>, a candidate recipient-conditioned denominator, rather than <<merge_ivf_transferred>>. This arithmetic does not establish the intended risk set. Both sides remain recorded, no integer was recovered by inverting a percentage, and the denominator remains unresolved.

At the larger benchmark's threshold, the lower endpoint was exactly $<<d1_large_low_prop_tex>>$ in proportion units, or <<d1_large_low_pp_precise>> pp; unsigned 0.00 would lose its sign. Neither confirmed benchmark had an exactly zero integer completion at the threshold despite a hull crossing zero. Figure 4 distinguishes attainable extrema from interval interiors.

The $\Gamma$ restriction (finite imbalance-ratio upper bound, $\Gamma \geq 1$) constrains hidden-to-linked failure ratios. At the threshold-generated reduced views, $\Gamma=1$ admitted no integer allocation; the first feasible values were $<<d1_small_gamma_min_tex>>$ and $<<d1_large_gamma_min_tex>>$, reported separately. In both cases, identification loss required the unrestricted endpoint: all hidden failures assigned to one arm, excluded by every finite $\Gamma$ with positive linked-failure counts. This is a property of the specified restriction, not an empirical probability of bias.

PMC8217501 reported <<new_d1_y1>>/<<new_d1_n1>> versus <<new_d1_y0>>/<<new_d1_n0>> recovered pups [@PMC8217501]. Its <<new_d1_contrast>> pp intervention-minus-control contrast lay outside the positive-threshold domain. A separately labelled diagnostic mask preserved arm roles and negative direction; it was not positive-claim collapse.

### External missingness contrasts lacked complete inputs

No external audit supplied the complete B or D2 contract. For B, <<b_external_missing>> external records were potentially applicable but lacked the known-failure pool and capacities; <<b_external_na>> were not applicable. Zero execution therefore cannot imply universal reporting failure. Recipient counts and multiple transferred embryos did not establish lost linkage of known embryo failures [@PMC12828018]. Unknown embryo attribution likewise did not establish a known-failure pool [@PMC11629973].

D2 requires outcome status, phenotype measurement and phenotype value in the same cohort. Across <<n_external>> external audit records, its fields contained <<d2_S_fields|direct success total|direct success totals>>, <<d2_F_fields|failure total|failure totals>>, <<d2_a_fields|measured-positive success count|measured-positive success counts>> and <<d2_u_fields|unmeasured-success count|unmeasured-success counts>>; none supplied the full tuple. These are contract-specific field counts, not estimates of everything omitted by the source papers. Relevant metabolites were measured in both outcome groups in the implantation-prediction study, whereas destructive chromatin assays did not follow the same embryo to its later outcome [@PMC13065755;PMC12828018].

The yolk-sac study selected robust, expanded structures for sequencing [@PMC13737210], but culture-optimization denominators did not establish that sequencing cohort's sampling frame. Reusing them would fabricate a phenotype-by-outcome table. Additional assay measurements cannot replace the joint membership and measurement-status counts required by the estimand.

### Source comparisons remained cases for adjudication

The register contained <<registered_records>> unresolved records in <<record_papers>> papers: <<internal_records>> internal-reporting and <<source_vs_text_records>> source-versus-text records. The <<cohort_coverage_records>> Xist source-versus-text records remained unconfirmed cohort-coverage comparisons. These are registered cases, not errors. The earlier <<v3_body_internal>> body-table internal records remain unresolved; PMC11718296 retains <<shiba_discrepancies>> discrepancies after signed cohort reconciliation.

In PMC13065755, source section 2.6 and source Supplementary Tables S7/S10 label column-conditioned score shares as pregnancy rates. For training score 3, $<<merge_training_score3_pregnant>>/<<merge_training_all_pregnant>>\approx<<merge_score3_among_pregnancies_pct>>\%$ represents $P(\mathrm{Score}=3\mid\mathrm{Pregnant})$, whereas $<<merge_training_score3_pregnant>>/<<merge_training_score3_total>>\approx<<merge_score3_pregnancy_pct>>\%$ represents $P(\mathrm{Pregnant}\mid\mathrm{Score}=3)$. For scores above 1, the corresponding fractions are $<<merge_training_high_score_pregnant>>/<<merge_training_all_pregnant>>\approx<<merge_high_score_among_pregnancies_pct>>\%$ and $<<merge_training_high_score_pregnant>>/<<merge_training_high_score_total>>\approx<<merge_high_score_pregnancy_pct>>\%$. This conditioning difference is registered separately from the training-split conflict; neither has a human verdict.

A mouse CRISPR study's Tyr exon 1 narrative reports <<merge_tyr_text_blastocysts>>/<<merge_tyr_text_electroporated>> blastocysts [@PMC13009206]. Source Supplementary Table S1 instead sums to <<merge_tyr_blastocysts_sum>> blastocysts among <<merge_tyr_electroporated_sum>> electroporated embryos for Tyr. Pooling those counts with Fgf10's <<merge_fgf10_blastocysts_sum>> blastocysts among <<merge_fgf10_electroporated_sum>> embryos reproduces the narrative total. We register a cross-gene scope comparison without silently changing either source.

The workbench preserves both sides, exact locators and provisional categories, with human fields blank. Xist records remain unconfirmed cohort-coverage questions [@PMC12807875]. An older Bzw1 duplication statement was narrowed because a row matched selected stage columns, not its entire starting cohort [@PMC9636173]. Other possible analyses were withheld on unit or cohort grounds: separate harvests are not longitudinal margins, surviving-embryo weighing counts are not survival denominators, and an ESC assay's <<esc_lines>>/<<esc_embryos>> derivation count lacked a machine-replayable comparator [@PMC12787582].

### Computational validation separated exactness from optimization

In the archived full-source validation run underlying these analyses, all <<n_audits>> audits passed the unchanged schema and offline replay of <<replay_checks>> checks, including <<integer_mappings>> integer mappings. A second implementation parsed all mappings and <<independent_quotes>> anchors using different XML, spreadsheet and PDF libraries. These are machine/model checks, not independent human coding. The configured suite passed <<pytest_passed>> tests in that archived run; raw-source tests explicitly skip when their required inputs are absent. Retesting of the public staging package is recorded in Supplementary Record M7 and is not a rerun of that full-source validation.

Reported A, B, D and complete-table C calculations use exact fractions; historical C was rerun by exact dynamic programming. Optional sparse MILP reconstructs integer witnesses and evaluates rational objectives, without treating a floating-point solver's success as an exact global proof.

In the synthetic $N={<<bench_N>>}$, $K=<<bench_K>>$, $H=<<bench_H>>$ benchmark with $U_1=U_0=<<bench_U>>$, dense and sparse formulations agreed on rational witness objectives. Median paired solve times were <<dense_solve_ms>> and <<sparse_solve_ms>> ms; matrix storage was <<dense_bytes>> and <<sparse_bytes>> bytes. Sparse assembly took <<sparse_assembly_ms>> ms versus <<dense_assembly_ms>> ms. This supports reduced storage, not general acceleration. The $H=<<small_H>>$ full-union fixture separately compared exact dynamic programming and MILP (Fig. 5); the large-$H$ union was not timed or certified.

## Discussion

This audit distinguishes obtainable evidence, recoverable inputs and contrasts determined across compatible completions. Body-table admission broadened clinical and specialist-journal representation but did not yield an input-complete external B or D2 case under the declared contracts. More accessible files did not increase every operator's executability equally.

Zero external B and D2 execution is interpretable only with qualified denominators. B specifically concerns known failures with lost group linkage; complete linkage leaves no nontrivial missing-label allocation uncertainty for B to resolve. D2 needs a binary phenotype and ascertainment frame. Assays among selected survivors can motivate that question without supplying its inputs. The result identifies a gap between public measurements and executable missingness contrasts, not a demonstrated prevalence of biased conclusions. Reporting candidate capacities and outcome-by-measurement tables would make the distinction testable in an independent sample.

External B and D2 execution depended on both study design and the availability of linked inputs. For an applicable contrast without a complete reported aggregate, reconstruction was unavailable when the source material did not retain row-level inputs linking the required quantities in the same cohort. This explanation applies only to input gaps. In <<b_external_na>> external studies B was inapplicable because there was no documented pool of known failures with missing group labels. Recipient counts or multiple transfers alone do not establish such a pool. In the historical Currie example the surviving rows determine the phenotype tally under the stated coding rule. That arithmetic does not settle a disputed cohort boundary or phenotype definition. Such decisions require adjudication before a derived tally can qualify as a formal input. A general protocol for deriving $(S, F, a, u, c, d)$ from individual rows would require separate validation of cohort eligibility, analysis-unit mapping, measurement status and phenotype thresholds. A source hash verifies the identity of the file used for the tally.

Each operator specifies information that could narrow uncertainty: assessment crosswalks for A, missing-failure group subtotals for B, within-stratum outcomes and denominators for C, and phenotype ascertainment separated from outcome ascertainment for D2. The checklist makes these requests explicit without treating every unreported item as applicable to every design.

An interval crossing zero neither disproves a biological effect nor establishes its absence; a one-sided finite-cohort interval is not a population causal effect. Complete-case, missing-at-random and non-ignorable analyses require different assumptions [@M12;M17;M18;M19]. Our unrestricted bounds assign no probabilities to completions, but their structural assumptions remain consequential: candidate pools, failure status and analysis units must be correct.

The $\Gamma$ restriction concerns placement or phenotype composition of missing records, not the effect odds ratio. It differs from matched-study sensitivity parameters, nonresponse models and E-values [@M13;M14;M15;M16]. Known positive and negative failure phenotypes remain fixed in D2, so some tables remain one-sided even without distributional restrictions. Exact lattice calculations and synthetic tests preserve these cases rather than imposing a universal tipping pattern.

In D1, direction loss occurring solely at $\Gamma=\infty$ in Figure 4 reflects evaluating stress tests at the minimal budget $H=\kappa_{\mathrm{id}}$, not immunity of positive claims to bounded selection at larger missingness volumes. Under the stated failure-label masking contract, $H<\kappa_{\mathrm{id}}$ preserves a strictly positive contrast across all admissible completions. At $H=\kappa_{\mathrm{id}}$, loss of strictly positive identification requires assigning all hidden failures to the higher-performing arm. A finite $\Gamma$ excludes that boundary allocation when both arms retain linked failures. The sensitivity analysis does not establish the empirical plausibility of that boundary allocation. When $H>\kappa_{\mathrm{id}}$ and more than $\kappa_{\mathrm{id}}$ failures are masked from the comparator arm, allocations with hidden failures in both arms can eliminate strictly positive identification at a finite $\Gamma$, provided both linked-failure references remain positive. The tipping value depends jointly on the generator mask and the remaining linked failures. The tipping value need not vary monotonically with $H-\kappa_{\mathrm{id}}$. Whether it approaches a substantively moderate value remains unknown.

Classification scenarios should be disclosed rather than chosen to optimize a result, consistent with multiverse and specification-curve principles [@M30;M31]. Here, completions have structural meanings, not equal probabilities or experimental independence. D1 thresholds measure adversarial information loss; the few qualified examples cannot support a field-wide positive-claim collapse rate.

The added source comparisons demonstrate why arithmetic and adjudication remain distinct. A column share can reproduce a percentage while answering the reverse conditional question; a cross-gene sum can reproduce a numerator without matching the narrative cohort. Likewise, a test denominator can differ from the scope suggested by displayed rates. Reproducible arithmetic identifies these relationships, but does not establish the intended cohort or authorize replacing source values. The symmetric quality holds on PMC13065755's C decomposition and PMC12828018's D1 benchmark keep computations available while withholding confirmed-input status. A quality hold is narrower than exclusion from the evidence sample: the direct counts remain traceable, the requested operation remains computable, and its conditional result remains reproducible. What is withheld is a stronger interpretation that the source discrepancy has been resolved. Removing the calculations would obscure their assumptions; treating them as confirmed would conceal the unresolved denominator or cohort definition. The separate execution and qualification fields preserve this distinction for later signed review. Shibasaki's earlier pseudo-discrepancy correction illustrates the cost of treating repeatable arithmetic as sufficient evidence of error.

### Limitations

This fixed, availability-enriched sample is neither a probability sample nor an exhaustive systematic review. Indexing, open access, publisher policies and evidence-channel requirements affect its composition. Completing the pool removes pending audits, not selection bias; formal completion, effective applicability and execution-supported denominators remain distinct.

Coding was AI-assisted with programmatic replay and a second independent machine/model review. A stratified <<blind_n>>-paper sample with blank forms has been prepared for future independent human double coding; empirical inter-rater reliability statistics (Cohen's $\kappa$ or Gwet's $\mathrm{AC}_1$) are therefore not yet available [@M32;M33]. All <<registered_records>> source comparisons across <<record_papers>> papers remain without a human verdict. Unresolved records cannot support an error rate. The Currie row tally remains an illustration outside the formal D2 aggregate-input contract.

B and D2 lack an external input-complete case in this pool; their support remains the original illustrations and synthetic verification. Both external numerical C decompositions used complete reported tables with $H=0$. One was conditional on an unresolved training split. No external study in this sample had a numerical C execution with $H>0$, so performance with unlinked known failures remains untested in external data. MILP timings cover fixed subtotals and depend on hardware and implementation; rational witness evaluation does not certify floating-point global optimality.

We did not reannotate original microscopy images or advance new micronucleus or developmental-timing mechanisms. Public preregistration and independent holdout validation remain incomplete; internal dated decisions are not prospective public registration [@M28].

Accessible data support transparency, but file availability alone does not establish the identifiability of an embryo-development or transfer contrast. Across developmental margins, unlinked transfer failures, stratified cohorts and selective phenotype assays, bounding a contrast's direction requires unit-level denominators and applicable candidate capacities alongside summary totals, whereas point identification generally requires cross-classified linkage or measurement tables. Coupling standard reporting guidelines with source-linked integer records and explicit completion sets makes those evidentiary requirements concrete before causal or biological interpretation begins. Distinguishing conclusions already determined by reported counts from those requiring cohort adjudication or structural assumptions provides a practical foundation for cumulative, auditable reproductive and developmental research.

## Methods

### Study design and evidence channels

We used the existing <<pool_n>>-paper pool assembled for publications dated 1 January 2021 through 31 October 2026. Journal tiers and sampling-species labels were retained from that selection. Tier 1 denotes the specified general and portfolio journals; Tier 2 denotes the specified reproductive and developmental specialty journals. These are sampling categories, not quality scores. The search and selection history is preserved in M1–M3 following the distinction between transparent search reporting and claims of systematic-review completeness [@M22;M23].

Two admission channels were kept separate. Supplementary-spreadsheet admission required a verified numerical XLSX or CSV source with a relevant developmental or transfer endpoint context. Body-table admission required the four conditions described in Results. The previously reviewed body-table set included <<tier1_human_body_admitted>> eligible papers among <<tier1_human_body_screened>> Tier 1 human-labelled objects; the screened objects were not all clinical randomized trials. Image-based unresolved tables and the non-target-species flag remained in the screening record.

The initial screen attempted all <<pool_n>> papers. Verified supplementary spreadsheets qualified <<supp_candidates>> papers, leaving <<r6_initial_not_admitted>> outside that channel. Of these, <<body_screen_n>> underwent body-table screening. The ledger records <<body_candidates>> admissions, <<r6_body_no>> negative decisions and <<r6_body_unresolved>> unresolved image-based tables. A disjoint set of <<r6_attachment_recheck>> papers underwent attachment review (<<zip_review_n>> ZIP cases and <<header_review_n>> header or caption cases), with no additional admission. Together the two reviews covered <<static_review_total>> papers. Within the body-table set, <<body_prior_attachment_failures>> had prior attachment failures and <<body_prior_context_failures>> had prior context failures.

For the remaining <<r6_no_secondary_review>> papers, neither secondary ledger records a review. Their initial screening codes record <<r6_no_attachment>> with no discoverable numerical attachment, <<r6_unverified_attachment>> with an unverified numerical attachment, <<r6_no_endpoint_link>> without a qualifying endpoint link in the header or caption, <<r6_fulltext_scope>> outside the full-text scope rule and <<r6_no_version>> without a matching archived source version. These are the recorded limits of the original screen. Scientific eligibility beyond that screen remains undetermined. The two admission channels therefore contributed <<supp_candidates>> and <<body_candidates>> distinct papers to the <<n_candidates>>-paper registry. We retained the original endpoint regular expression and retrieved explicitly linked missing source objects in a separate archive.

### Extraction and reporting checklist

Each audit retained source versions and SHA-256 hashes, species and cohort scope, analysis unit, endpoint and observation window, and the fixed checklist items in Table 1. Status codes were reported, partly reported, unreported and not applicable. An observed missing outcome, a known failure with unknown linkage, an embryo not transferred, a stage not reached and a phenotype not measured were kept separate. Missing numerical inputs were null, not zero.

Integer evidence was anchored to a worksheet and cell or range, a positional or unique JATS selector, or a text-extractable PDF page. Quoted anchors were short and replayable. We did not infer integer counts by rounding percentages. Author-published integer SUM aggregates were admitted only with exact verification against their literal integer terms and agreement with the saved cache; their aggregate status was disclosed. Arbitrary formulas, percentage transformations and unverified computed totals were rejected. Raw row tallies were retained in a separate reconstruction layer when the fixed formal input contract did not support them. For B and D2, we recorded an input gap when an applicable contrast lacked a complete reported aggregate and the source material did not retain row-level inputs sufficient to reconstruct it. We recorded design-level inapplicability separately.

The last batch was checked against JATS text, body tables and all linked scientific supplements within its recorded inventory. Graphic-only printed integers were distinguished from absent reports and were not admitted through an unregistered OCR step. Publication and collection years were kept distinct where the source metadata differed. Full-workbook inventories documented which sheets were inspected and at what level. Large molecular tables received header and structure review where a complete cell-level examination was not performed; selected embryo sample sheets received row-level review. A non-ready decision therefore refers to the documented evidence scope, not to a claim that every possible datum in a publication was exhaustively adjudicated.

### Corpus completion, qualification and human review preparation

The final phase audited exactly the remaining registered attachment candidates; no candidate was substituted or newly probed. Formal completion required a fixed-schema record, direct core-unit evidence or an explicit table inventory, and source replay. It did not require a numerical operator result. For the previously specified expansion trigger, an effective external audit retained the target species and at least one applicable operator; applicable but missing inputs was distinct from all operators being inapplicable. Source reconciliation counted within C's explicit scope. The completed registry and the separate effective-denominator ledger preserve these decisions.

C top-level labels followed two conventions across the archived audit records. We retained the original audit files and aggregated source reconciliation and batch decomposition separately through the documented submode crosswalk. Under the stricter convention applied to the remaining attachment audits, top-level ready was permitted only when batch decomposition was ready; records coded under the broader convention were not silently rewritten or summed as equivalent execution states.

D1 positive-claim qualification required a positive primary claim, a matching selected endpoint and a positive appropriately oriented benchmark. The PMC12828018 denominator conflict led to an explicitly post hoc quality hold. Its protocol eligibility, conditional exact result and exclusion from the confirmed-input summary were retained. Symmetrically, PMC13065755 retained its numerical C decomposition from directly printed summary counts but was classified as conditional because the training split is unresolved; PMC13168238 remained the confirmed complete-table C example. These input-quality labels did not change numerical execution or source counts. No aggregate collapse percentage was estimated. Descriptive score or matched-formulation comparisons were labelled as such, with group roles used only to orient the contrast.

To prepare for future independent human double coding, we selected <<blind_n>> papers from the <<n_external>> external audits using seed <<blind_seed>>, stratified by journal tier, sampling-species label and evidence channel. Constrained largest-remainder allocation ensured representation of every nonempty stratum, followed by seeded selection within strata. The prepared blind manifest contains identifiers, journals and source paths only. Separate blank forms for two prospective coders cover the checklist, operator applicability, the two C submodes and D1 eligibility, omitting AI labels and registered discrepancy suggestions to ensure independent completion before reconciliation.

The supplied agreement script uses fixed nominal category sets, treats not applicable as a category and excludes blank responses pairwise within each item. It calculates observed agreement, Cohen's $\kappa$ and Gwet's $\mathrm{AC}_1$ [@M32;M33]. Percentile intervals use <<agreement_reps>> whole-paper bootstrap resamples at a <<agreement_ci>>% level, retaining dependence among items within a paper. These unweighted descriptive intervals apply to the selected sample once coded, not the disproportionate design's population agreement. Sparse categories, singleton strata and undefined coefficients are disclosed; undefined or degenerate intervals remain null. Synthetic tests validate the calculations, whereas the prepared forms remain blank pending future human double coding and therefore return no empirical agreement estimates.

The adjudication workbench groups records provisionally as cohort/scope differences, arithmetic/data inconsistencies, definition/unit wording or questions requiring author clarification. It distinguishes literal source quantities, forward arithmetic checks and row inventories. Each record preserves its original content and both sources. AI suggestions are triage labels only; human verdict, reviewer identity and signature date remain blank. No confirmed-error prevalence was calculated.

### Common identification contract

For recorded information $D$, structural restrictions $\mathcal A$, operator $T$ and integer completion $z$, define

$$
\mathcal F_T(D;\mathcal A)=\{z:z\text{ satisfies the recorded counts and restrictions}\}.
$$

For a proportion contrast $\delta_T(z)$, the reported percentage-point hull is

$$
I_T=100\left[\min_{z\in\mathcal F_T}\delta_T(z),\ \max_{z\in\mathcal F_T}\delta_T(z)\right].
$$

An empty feasible set indicates incompatibility of the supplied data and imposed restrictions, not necessarily a source reporting error. A zero denominator is an undefined rate. A result conditional on the subdomain with defined denominators is labelled accordingly. The attainable set is generally discrete: attainable endpoints do not imply attainability of every interior value. Positive direction is identified only if its minimum is strictly positive; zero contact, both signs and an exactly zero-valued completion are distinct statements.

The bounds describe completion uncertainty in a fixed cohort. No sampling confidence level, missing-at-random mechanism or weighting over completions is attached. Exact rational arithmetic prevents a small nonzero result from being rounded into an apparent zero. Supplemental proofs state attainability under the specified feasible sets.

### Operator A for unpaired assessment margins

Let $i$ index disjoint experiment-by-subtype strata and $g\in\{0,1\}$ the comparison groups. The same enrolled cohort supplies $N_{ig}$ embryos, $M_{ig}$ satisfying an earlier assessment and $B_{ig}$ satisfying a later endpoint. With $0\leq M_{ig},B_{ig}\leq N_{ig}$, the unknown overlap obeys

$$
L_{ig}=\max(0,M_{ig}+B_{ig}-N_{ig}),\qquad U_{ig}=\min(M_{ig},B_{ig}).
$$

Every integer $x_{ig}\in[L_{ig},U_{ig}]$ constructs a nonnegative table with those margins. For positive $M_g=\sum_iM_{ig}$, the contrast bounds are

$$
I_A=100\left[
\frac{\sum_iL_{i1}}{M_1}-\frac{\sum_iU_{i0}}{M_0},
\frac{\sum_iU_{i1}}{M_1}-\frac{\sum_iL_{i0}}{M_0}
\right].
$$

This formula assumes no extra coupling between strata. If a later event is known to be a subset of a cumulative earlier event, that additional restriction must be imposed; a free overlap cannot be substituted. Distinct sacrificed cohorts are not eligible margins. Leave-one-experiment analysis removes a whole experiment and all its subtypes before recomputing denominators and bounds.

### Operator B for unlinked known failures

For group $g$, let $\ell_g$ be linked transfers, $y_g$ linked successes and $c_g$ eligible unlinked capacity. With $H$ known failed transfers lacking group labels,

$$
\mathcal F_B=\left\{u\in\mathbb Z_{\geq0}^{G}:\sum_g u_g=H,\ u_g\leq c_g\right\},
\qquad
\delta_B(u)=\frac{y_1}{\ell_1+u_1}-\frac{y_0}{\ell_0+u_0}.
$$

Verified group totals add equalities to this set. Successes cannot be reassigned as failures, and unknown outcomes cannot enter $H$. Count-allocation enumeration is distinct from enumeration of individual identities. Recovering a subtotal $u_g=q$ restricts the same set; its value is the difference between the original and conditional hull widths, without a probability distribution over possible recovered subtotals.

### Operator C for joint decomposition and reconciliation

For comparison group or period $q$, stratum $k$ and scenario $s$, define completed counts $n_{qk}=\ell_{qk}+u_{qk}$, rates $r_{qk}=y_{qk}/n_{qk}$ and weights $w_{qk}=n_{qk}/\sum_h n_{qh}$. Allocations obey their capacities and the shared failure total. On the defined domain, Kitagawa's identity [@M34] gives

$$
\Delta_C=100\left(\sum_k w_{1k}r_{1k}-\sum_k w_{0k}r_{0k}\right)=W_C+Q_C,
$$

$$
W_C=100\sum_k\frac{w_{1k}+w_{0k}}{2}(r_{1k}-r_{0k}),\qquad
Q_C=100\sum_k\frac{r_{1k}+r_{0k}}{2}(w_{1k}-w_{0k}).
$$

The primary object is the joint triple from one completion. Marginal extrema of its components need not co-occur. Date omission projects a complete allocation onto retained dates, reducing the retained failure total by the failures assigned to the omitted date.

The exact algorithm conditions on feasible group subtotals, optimizes additive stratum contributions with rational dynamic programming, and takes the union across subtotals and declared scenarios. The optional MILP uses sparse CSC constraints and exact post-solution evaluation of reconstructed integer witnesses. Numerical solver certification and exact global certification are stored separately.

Source reconciliation is a distinct C submode. It records both reported sides, their units, cohort definitions and source positions. An unresolved internal-reporting comparison, a source-versus-text comparison and a cohort-coverage question retain separate labels. None authorizes automatic replacement of a published count.

### Operator D for masking and missing phenotypes

D1 starts from complete benchmark arms $(n_g,y_g)$, with known failures $f_g=n_g-y_g$. A generator hides $m_g\leq f_g$ failure labels, producing $\ell_g=n_g-m_g$ and $H=m_1+m_0$. The auditor receives $(y_1,\ell_1,y_0,\ell_0,H)$, while original arm totals and generator labels are withheld. It considers integer allocations $t_1+t_0=H$ with positive linked denominators. Retaining original arm totals would determine the missing allocation and define a different audit.

For a strictly positive full contrast and $y_0>0$, the candidate thresholds are

$$
\kappa_{\mathrm{id}}=
\left\lceil\frac{y_1n_0-y_0n_1}{y_1+y_0}\right\rceil,\qquad
\kappa_{\mathrm{link}}=
\left\lfloor\frac{y_1n_0-y_0n_1}{y_1}\right\rfloor+1.
$$

They are retained only when their generator masks and denominators are admissible. Nonpositive original contrasts are outside the positive-threshold domain, and unattainable thresholds are not replaced by zeros. Primary-claim eligibility additionally requires the specified claim and endpoint correspondence; numerical positivity alone is insufficient.

D2 uses $S$ outcome-positive and $F$ outcome-negative units. In $S$, $a$ are known phenotype-positive and $u$ have unmeasured phenotype. In $F$, $c$ and $d$ have known positive and negative phenotypes. The remaining phenotype-positive counts satisfy

$$
h\in\{a,\ldots,a+u\},\qquad f\in\{c,\ldots,F-d\},
$$

$$
\delta_{D2}(h,f)=\frac{h}{h+f}
-\frac{S-h}{S-h+F-f}.
$$

Only defined denominators are evaluated. The known failure phenotypes remain fixed, so some complete sets can retain a single sign.

### Selection sensitivity and integer feasibility

For D1, put $f_g^L=\ell_g-y_g$. The finite-$\Gamma$ restriction is

$$
t_1f_0^L\leq\Gamma t_0f_1^L,\qquad
t_0f_1^L\leq\Gamma t_1f_0^L,\qquad \Gamma\geq1.
$$

It bounds the ratio of hidden to linked failures, not hidden to all linked transfers. When $H=0$, the restriction is vacuous. If $f_1^L=f_0^L=0<H$, the finite-$\Gamma$ reference is unavailable rather than treating the two vacuous inequalities as a valid reference. One zero reference count preserves the corresponding support at every finite $\Gamma$. B instead restricts candidate-allocation odds:

$$
u_1(c_0-u_0)\leq\Gamma u_0(c_1-u_1),\qquad
u_0(c_1-u_1)\leq\Gamma u_1(c_0-u_0).
$$

Zero linked denominators make the linked-only reference direction and its tipping comparison undefined; bounds on completions with positive completed denominators may still be calculated and are labelled conditional. No pseudocount is introduced.

For D2, let $b=S-a-u$ and $m=F-c-d$. If $k$ of the $m$ unmeasured failure phenotypes are positive, restrict

$$
kb\leq\Gamma(m-k)a,\qquad
(m-k)a\leq\Gamma kb,
$$

while $h\in[a,a+u]$ remains free. This is a distribution-shift assumption comparing unmeasured failure phenotypes with measured positive-outcome phenotypes. It neither bounds the target effect odds ratio nor treats measured and unmeasured successful units as interchangeable. The case $m=0$ is vacuous; an unavailable reference distribution is reported explicitly.

At any finite $\Gamma$, only exact feasible integers are retained. If $\Gamma=1$ has no completion, the smallest feasible $\Gamma$ and its hull are reported separately. The unrestricted endpoint removes support restrictions explicitly and may be discontinuous at infinity. No generic $\Gamma$ curve is attached to A or source reconciliation without an additional defined selection model; their recorded sensitivity analyses use experiment omission or structural scenarios instead.

### Historical examples and computational reproducibility

Shibasaki, Mashiko and Currie were recalculated by reading archived XLSX sources. Mashiko additionally used the transfer total and published figure comparators retained from the signed historical transcription; these were not falsely labelled as extracted by the workbook parser. The Ajduk and Yanez examples used PDF row-level transcription followed by deterministic recalculation [@AJDUK;YANEZ]. Their record does not claim successful automated parsing of every PDF trial row.

Empirical totals, bounds, masking thresholds and validation results are rendered from the audit, solver or validation JSON rather than retyped into the prose. Dates, equation constants and fixed design labels retain their stated definitions. Main-text references are numbered only on first main-text citation; the supplementary source catalogue is separate. Reference DOI identity and bibliographic metadata were checked against official public API responses, whose bytes and hashes are archived.

Source files and the fixed schema are hashed before replay. The offline validation process disables Python socket connections and HTTP requests and verifies its own block. Tests cover feasibility, zero denominators, nonpositive thresholds, known failure phenotypes, integer-lattice gaps, source-encoded aggregates and witness consistency. The absence of independent human coding is not replaced by a computed agreement statistic.

Figures use fixed metadata and a fixed SVG hash salt; independent output directories are compared byte-for-byte. Timing benchmarks are measured execution records and are not expected to reproduce identical elapsed times. The accompanying evidence package implements principles of findability, accessibility, interoperability and reuse, and transparent computational reporting, without claiming that a private delivery is already a public permanent archive [@M26;M27].

## Declarations

### Data and code availability

The release contains the formal audit JSON files, source objects needed for offline replay, source hashes, exact solver outputs, plotting and build scripts, and the M1–M7 supplementary records. Newly retrieved source objects have a separate fetch manifest. All registered candidates have completed audit records; unresolved comparisons remain listed for human review. The public staging directory contains project code, derived audit records and source-recovery manifests, with publisher originals excluded. Official retrieval scripts require exact recorded hashes before local offline reproduction.

### Ethics

This study analysed published sources and did not recruit participants, intervene in clinical care or perform new animal experiments.

### Author contribution and assistance

Huaili Zhu designed and directed the project and is responsible for the submitted work. Large language models assisted with source extraction, code development, manuscript preparation and review. Deterministic source replay and computational tests were used to check mapped evidence; they do not establish independent human adjudication or biological replication.

### Acknowledgements

The author thanks Zhongda Shen (沈忠达) for providing computational resources.

### Funding and competing interests

No specific funding was received. The author declares no competing interests.

## Tables

<<table1>>

<<table2>>

## Figures

<<figures_with_captions>>

## References

<<main_references>>

S1 Text. Supplementary mathematical specification (Sections S1-S8), archive record guide (M1-M7) and supplementary study-reference catalogue.
