# Auditing identifiability in embryo development and transfer research

Huaili Zhu (朱怀礼)

Shougang Institute of Technology, Beijing, China  
Correspondence: huailizhu854@gmail.com

## Abstract

Public embryo-study files can report outcome totals while omitting the unit-level linkage, denominators or measurement status needed to identify a comparison. Using a 12-item reporting checklist and four finite-cohort operators across spreadsheet and article-table channels, we audited 53 papers (51 external studies) to test which conclusions held across all completions consistent with reported counts. Scoped source reconciliation was available or performed in 48 audits. Numerical execution comprised three unpaired developmental-margin comparisons, two cohort-difference decompositions and 27 failure-label masking stress tests. Both decompositions used complete tables, with one held conditional on an unresolved training-split discrepancy. Across two confirmed positive-claim benchmarks, losing strictly positive identification required masking at least 43 and 816 failure labels. No external study supplied complete inputs for unlinked-failure allocation or missing-phenotype bounds, and 33 count discrepancies across 24 papers remained unresolved by arithmetic alone. Explicit completion sets separate count-supported conclusions from assumption-dependent claims.

## Author Summary

Sharing spreadsheets and summary tables is widely viewed as a safeguard for research transparency, yet accessible files do not automatically make a biological comparison identifiable. In embryo development and transfer studies, knowing how many embryos reached two developmental stages does not reveal how many reached both, and losing group labels among failed transfers leaves true group differences uncertain even when total failures are known. Similarly, measuring molecular or morphological traits only among surviving embryos obscures how unmeasured failures would alter the comparison. Here, we built an audit framework that evaluates every whole-number data completion compatible with a paper's reported counts, without relying on untestable missing-data assumptions. Auditing 53 published mouse and human embryo studies showed that accessible tables supported some comparisons across all compatible completions, reversed others, and frequently lacked the linked denominators or unmeasured-failure counts needed to evaluate missingness at all. In 24 of the 53 audited papers, at least one registered count comparison remained unresolved by arithmetic alone. Making these gaps explicit helps researchers report and request the exact records needed for trustworthy, cumulative science.

**Keywords:** partial identification; embryo development; embryo transfer; missing linkage; source reconciliation; reproducibility

## Introduction

An embryo count requires a defined population, analysis unit, endpoint and observation window. A worksheet may report morulae and blastocysts without identifying their overlap at the recorded assessments. A transfer series may retain failures after losing their group labels, while phenotypes may be measured among successful embryos but unavailable among failures. These information losses define different feasible comparisons; treating them all as missing outcomes changes the problem.

Partial identification describes values compatible with observed information and stated restrictions. Work on fixed margins, selection and contaminated observations establishes bounds without specifying the unobserved distribution [1, 2, 3]. Sampling uncertainty around a partially identified population parameter is separate [4, 5]. Additional restrictions can narrow identified sets, as in selection, imperfect compliance and monotone instrumental-variable analyses [6, 7, 8]; their justification cannot be inferred from file availability.

CONSORT, STROBE and ARRIVE address trial, observational and animal-study reporting [9, 10, 11], while RECORD emphasizes routinely collected data and linkage [12]. Such guidance does not determine an embryo-study contrast when the required cross-classification is missing. Conversely, a correct bound cannot establish that published numbers describe the same cohort. Source reconciliation and identification need a common record of provenance, units and admissible membership.

GENESIS supplies that record through four operators: A bounds unobserved developmental-assessment overlap; B allocates known failures with missing group identities; C separates source reconciliation from stratum decomposition; D evaluates failure-label masking (D1) or missing phenotypes (D2). Its contribution is an executable audit contract with exact calculations, attainable witnesses and explicit non-execution states, not a new Fréchet inequality or a causal interpretation of retrospective reporting comparisons.

We distinguish computational reproduction from independent validation and biological replication [13]. Extending the original examples to 53 papers in a fixed availability sample, we ask which accessible studies supply usable inputs, which comparisons require adjudication, and which sensitivity conclusions depend on imposed restrictions.

## Results

### Evidence availability and completed audits were distinct

The existing 100-paper selection yielded 30 candidates through numerical spreadsheets. Static examination of 33 papers with JATS body tables admitted 23 additional candidates, producing 53 non-overlapping evidence-availability candidates (Fig. 1; Supplementary Records M1–M4). Body-table admission required a target endpoint, analysis unit, same-cohort integer numerator and directly reported integer denominator. Image-only tables remained unresolved. The two channels describe how a paper entered the evidence set; subsequent use of a PDF supplement to check a discrepancy does not change its admission channel. This separation preserves the original selection history while allowing source reconciliation.

All 53 candidates completed formal auditing: 23 through body tables and 30 through spreadsheets, comprising 27 human-labelled and 26 mouse-labelled papers, with 32 Tier 1 and 21 Tier 2 papers (general and specialist journal sampling strata; Table 2). Sampling labels do not merge experiments from different species within a paper. Original methodology examples accounted for 2 papers, leaving 51 external studies. Completion means that the formal record and evidence review were finished, not that every study supplied an executable contrast.

Completing the remaining 9 registered attachment audits covered 2 human and 7 mouse sampling labels. The candidate pool and attachment endpoint expression were unchanged. Additional sources, including PDF supplements, completed the assigned papers' evidence; separate hashes and provenance distinguish these files from the earlier archive. They introduced no new candidates or probe results.

The expansion rule concerned effective external audits. A transcriptomic reanalysis supplied sequenced-cell counts without an applicable target event operator [14]; excluding it from the applicability denominator left 50 external audits. Of these, 48 supported numerical execution or performed reconciliation; the others remained applicable with missing inputs. The trigger, fewer than 50 effective external audits, was not met. The transcriptomic paper remains in the completed registry.

### Reporting completeness did not imply execution

The checklist yielded 636 source-anchored assessments (Table 1; Fig. 2). Group or phenotype rules were reported in 45/53 audits and endpoints or windows in 41/53. Cohort flow was partly reported in 51/53, and batch or clustering information in 51/53. These describe the coded scope, not reporting prevalence across embryo research.

C source reconciliation was available or performed within the documented scope in 48 audits; this includes internal-text review and does not imply a complete source-table comparison in every paper. Its 2 numerical decompositions comprised 1 confirmed complete-table example (PMC13168238) and 1 conditional descriptive comparison (PMC13065755), for which the training split is unresolved. M6 separates these qualification states from execution and retains C's submode crosswalk; top-level “ready” labels are not summed across audit-record conventions.

Execution comprised 3 A, 0 B, 2 C and 27 D1 analyses; formal D2 remained 0. Although 31 papers contained two outcome pairs, 4 lacked the complete-benchmark requirement because outcome or imputation scope remained unresolved. Two numerical pairs alone did not establish a masking benchmark.

The register contained 1,941 integer mappings, each a field-to-source link rather than an independent observation. Of these mappings, 10 were published cached SUM totals, checked against every literal integer term and distinguished from percentage reconstruction. In the original Currie example, phenotype categories could be tallied from individual rows, but these derived totals did not satisfy the formal directly reported aggregate-input rule; its illustrative D2 reconstruction remained separate [15].

### Retained cohort information determined identifiable direction

The original Shibasaki margins bounded the A contrast at -55.00 to -35.44 percentage points (pp), retaining a negative direction across compatible overlaps [16]. The external Bzw1 margins instead yielded -89.36 to +12.47 pp, admitting both signs [17]. This concerns the specified morula-assessment-to-blastocyst contrast, not the paper's molecular conclusion or a claim that cumulative developmental events are non-nested (Fig. 3). An assessment margin records a state at its stated observation, whereas cumulative attainment records whether a stage was ever reached. The free-overlap calculation applies only to the recorded margin contract; a verified nesting restriction would define a different, narrower completion set.

In a Polycomb study (PMC13153255), direct same-cohort morphology counts yielded a maternal-zygotic-knockout-minus-control interval of -95.83 to -87.50 pp [18]. Source Fig. 4r reports each genotype (CTR $N=26$, mzKO $N=39$) as a single pooled IVF time-course without separate replicate-experiment rows; a leave-one-experiment-out envelope is therefore undefined and only the exact pooled bound is plotted. Separately, source Supplementary Fig. 5c lists oocyte CKO Rep3 counts $N=32$, $M=22$, $B=23$. These published stage margins are non-nested ($B>M$); their oocyte unit does not replace the embryo example. A yolk-sac study supplied stage fractions for 31 formulations, but unresolved snapshot-versus-cumulative scope prevented admission to A [19].

The historical Mashiko example retained 75 focal transfers, including 10 unlinked known failures [20]. Its 65 count allocations yielded -13.33 to +43.33 pp. Recovering the early-grade missing-failure subtotal would guarantee a width reduction of 40.00 pp, leaving at most 16.67 pp. This is deterministic information recovery, not an expectation. No external formal audit supplied B's complete known-failure pool and capacities.

The confirmed complete-table C example had a fresh-transfer rate difference of +11.82 pp: +12.08 pp within strata and -0.26 pp from composition [21]. All components used one reported table and completion. The declared $H=0$ restriction (zero unlinked failures) concerns that table, not all study outcomes; decomposition does not establish causality.

The conditional C example compared validation and training cohorts within metabolic-score strata [22]. Its difference of +9.79 pp partitioned into +6.39 pp within strata and +3.40 pp from composition. Directly printed summary counts permit computation, but the source Methods training split of 34/27 differs from its Source Data and the source Fig. 5 caption's 33/28. The unresolved training split makes this a conditional descriptive decomposition (open squares, Fig. 3c). Retrospective training selection and prospective validation also preclude a causal interpretation.

Across 3 historical Mashiko grading scenarios and 58,320 allocations, the within-grade component ranged from -0.36 to +32.12 pp. Different endpoints had different witnesses and cannot be added as a joint decomposition. Currie's broad-variant phenotype reconstruction ranged from -73.08 to +62.81 pp [15]. These conditional demonstrations do not add independent papers to the external denominator.

### Masking thresholds were conditional stress tests

Of 27 D1 executions, 10 had positive oriented descriptive contrasts and 3 matched positive primary claims. Among the primary-claim benchmarks, 2 entered the confirmed-input summary: PMC9527461 and PMC12769442. PMC12828018 remained under a disclosed post hoc denominator-quality hold; its positive claim was not reclassified. Secondary endpoints, null claims and reversed labels were kept separate. The original oxytocin case retains historical group identifiers, but PBS is control and oxytocin intervention [23]; group-number direction alone does not establish eligibility.

The smaller confirmed benchmark reported 83/243 versus 59/245 successes, with thresholds $\kappa_{\mathrm{id}}=43$ for loss of strictly positive identification and $\kappa_{\mathrm{link}}=73$ for strict linked-only reversal [24]. The larger benchmark reported 4,026/11,753 versus 1,715/6,170, with respective thresholds 816 and 1,164 [25]. Its grid contained 34,435,968 count patterns; the identification threshold represented 6.70% of known failures. These are deliberately hidden labels, not discovered undocumented losses. A generator pattern specifies how many known failures are masked in each arm; it is not an additional embryo, participant or independent replication. The auditor then considers all permitted allocations consistent with that reduced view, rather than assuming the original allocation is known.

PMC12828018's conditional printed comparison, 55/108 versus 63/198 live births, yielded $\kappa_{\mathrm{id}}=35$ and $\kappa_{\mathrm{link}}=75$ [26]. Forward Fisher checks reproduce printed $p=0.0014$ for CPI live births and $p=0.0040$ for NMN births using the IVF denominator 198. The endpoint-specific comparisons are CPI 55/108 versus IVF 63/198 live births, and NMN 46/90 versus IVF 65/198 births. These are distinct outcomes; substituting live births in the NMN check would not reproduce its printed test. The corresponding printed IVF percentages are arithmetically consistent with 180, a candidate recipient-conditioned denominator, rather than 198. This arithmetic does not establish the intended risk set. Both sides remain recorded, no integer was recovered by inverting a percentage, and the denominator remains unresolved.

At the larger benchmark's threshold, the lower endpoint was exactly $-\frac{631}{67294426}$ in proportion units, or -0.0009377 pp; unsigned 0.00 would lose its sign. Neither confirmed benchmark had an exactly zero integer completion at the threshold despite a hull crossing zero. Figure 4 distinguishes attainable extrema from interval interiors.

The $\Gamma$ restriction (finite imbalance-ratio upper bound, $\Gamma \geq 1$) constrains hidden-to-linked failure ratios. At the threshold-generated reduced views, $\Gamma=1$ admitted no integer allocation; the first feasible values were $\frac{3289}{3200}$ and $\frac{224405}{224083}$, reported separately. In both cases, identification loss required the unrestricted endpoint: all hidden failures assigned to one arm, excluded by every finite $\Gamma$ with positive linked-failure counts. This is a property of the specified restriction, not an empirical probability of bias.

PMC8217501 reported 0/132 versus 18/32 recovered pups [27]. Its -56.25 pp intervention-minus-control contrast lay outside the positive-threshold domain. A separately labelled diagnostic mask preserved arm roles and negative direction; it was not positive-claim collapse.

### External missingness contrasts lacked complete inputs

No external audit supplied the complete B or D2 contract. For B, 2 external records were potentially applicable but lacked the known-failure pool and capacities; 49 were not applicable. Zero execution therefore cannot imply universal reporting failure. Recipient counts and multiple transferred embryos did not establish lost linkage of known embryo failures [26]. Unknown embryo attribution likewise did not establish a known-failure pool [28].

D2 requires outcome status, phenotype measurement and phenotype value in the same cohort. Across 51 external audit records, its fields contained 2 direct success totals, 1 failure total, 1 measured-positive success count and 0 unmeasured-success counts; none supplied the full tuple. These are contract-specific field counts, not estimates of everything omitted by the source papers. Relevant metabolites were measured in both outcome groups in the implantation-prediction study, whereas destructive chromatin assays did not follow the same embryo to its later outcome [22, 26].

The yolk-sac study selected robust, expanded structures for sequencing [19], but culture-optimization denominators did not establish that sequencing cohort's sampling frame. Reusing them would fabricate a phenotype-by-outcome table. Additional assay measurements cannot replace the joint membership and measurement-status counts required by the estimand.

### Source comparisons remained cases for adjudication

The register contained 33 unresolved records in 24 papers: 26 internal-reporting and 7 source-versus-text records. The 2 Xist source-versus-text records remained unconfirmed cohort-coverage comparisons. These are registered cases, not errors. The earlier 8 body-table internal records remain unresolved; PMC11718296 retains 0 discrepancies after signed cohort reconciliation.

In PMC13065755, source section 2.6 and source Supplementary Tables S7/S10 label column-conditioned score shares as pregnancy rates. For training score 3, $22/33\approx66.67\%$ represents $P(\mathrm{Score}=3\mid\mathrm{Pregnant})$, whereas $22/24\approx91.67\%$ represents $P(\mathrm{Pregnant}\mid\mathrm{Score}=3)$. For scores above 1, the corresponding fractions are $31/33\approx93.94\%$ and $31/38\approx81.58\%$. This conditioning difference is registered separately from the training-split conflict; neither has a human verdict.

A mouse CRISPR study's Tyr exon 1 narrative reports 530/1,364 blastocysts [29]. Source Supplementary Table S1 instead sums to 494 blastocysts among 1,294 electroporated embryos for Tyr. Pooling those counts with Fgf10's 36 blastocysts among 70 embryos reproduces the narrative total. We register a cross-gene scope comparison without silently changing either source.

The workbench preserves both sides, exact locators and provisional categories, with human fields blank. Xist records remain unconfirmed cohort-coverage questions [30]. An older Bzw1 duplication statement was narrowed because a row matched selected stage columns, not its entire starting cohort [17]. Other possible analyses were withheld on unit or cohort grounds: separate harvests are not longitudinal margins, surviving-embryo weighing counts are not survival denominators, and an ESC assay's 9/23 derivation count lacked a machine-replayable comparator [31].

### Computational validation separated exactness from optimization

In the archived full-source validation run underlying these analyses, all 53 audits passed the unchanged schema and offline replay of 6,115 checks, including 1,941 integer mappings. A second implementation parsed all mappings and 3,609 anchors using different XML, spreadsheet and PDF libraries. These are machine/model checks, not independent human coding. The configured suite passed 144 tests in that archived run; raw-source tests explicitly skip when their required inputs are absent. Retesting of the public staging package is recorded in Supplementary Record M7 and is not a rerun of that full-source validation.

Reported A, B, D and complete-table C calculations use exact fractions; historical C was rerun by exact dynamic programming. Optional sparse MILP reconstructs integer witnesses and evaluates rational objectives, without treating a floating-point solver's success as an exact global proof.

In the synthetic $N={10,000}$, $K=10$, $H=500$ benchmark with $U_1=U_0=250$, dense and sparse formulations agreed on rational witness objectives. Median paired solve times were 8,299.633 and 8,062.466 ms; matrix storage was 2,496,960 and 1,028,164 bytes. Sparse assembly took 32.739 ms versus 8.354 ms. This supports reduced storage, not general acceleration. The $H=20$ full-union fixture separately compared exact dynamic programming and MILP (Fig. 5); the large-$H$ union was not timed or certified.

## Discussion

This audit distinguishes obtainable evidence, recoverable inputs and contrasts determined across compatible completions. Body-table admission broadened clinical and specialist-journal representation but did not yield an input-complete external B or D2 case under the declared contracts. More accessible files did not increase every operator's executability equally.

Zero external B and D2 execution is interpretable only with qualified denominators. B specifically concerns known failures with lost group linkage; complete linkage leaves no nontrivial missing-label allocation uncertainty for B to resolve. D2 needs a binary phenotype and ascertainment frame. Assays among selected survivors can motivate that question without supplying its inputs. The result identifies a gap between public measurements and executable missingness contrasts, not a demonstrated prevalence of biased conclusions. Reporting candidate capacities and outcome-by-measurement tables would make the distinction testable in an independent sample.

External B and D2 execution depended on both study design and the availability of linked inputs. For an applicable contrast without a complete reported aggregate, reconstruction was unavailable when the source material did not retain row-level inputs linking the required quantities in the same cohort. This explanation applies only to input gaps. In 49 external studies B was inapplicable because there was no documented pool of known failures with missing group labels. Recipient counts or multiple transfers alone do not establish such a pool. In the historical Currie example the surviving rows determine the phenotype tally under the stated coding rule. That arithmetic does not settle a disputed cohort boundary or phenotype definition. Such decisions require adjudication before a derived tally can qualify as a formal input. A general protocol for deriving $(S, F, a, u, c, d)$ from individual rows would require separate validation of cohort eligibility, analysis-unit mapping, measurement status and phenotype thresholds. A source hash verifies the identity of the file used for the tally.

Each operator specifies information that could narrow uncertainty: assessment crosswalks for A, missing-failure group subtotals for B, within-stratum outcomes and denominators for C, and phenotype ascertainment separated from outcome ascertainment for D2. The checklist makes these requests explicit without treating every unreported item as applicable to every design.

An interval crossing zero neither disproves a biological effect nor establishes its absence; a one-sided finite-cohort interval is not a population causal effect. Complete-case, missing-at-random and non-ignorable analyses require different assumptions [32, 33, 34, 35]. Our unrestricted bounds assign no probabilities to completions, but their structural assumptions remain consequential: candidate pools, failure status and analysis units must be correct.

The $\Gamma$ restriction concerns placement or phenotype composition of missing records, not the effect odds ratio. It differs from matched-study sensitivity parameters, nonresponse models and E-values [36, 37, 38, 39]. Known positive and negative failure phenotypes remain fixed in D2, so some tables remain one-sided even without distributional restrictions. Exact lattice calculations and synthetic tests preserve these cases rather than imposing a universal tipping pattern.

In D1, direction loss occurring solely at $\Gamma=\infty$ in Figure 4 reflects evaluating stress tests at the minimal budget $H=\kappa_{\mathrm{id}}$, not immunity of positive claims to bounded selection at larger missingness volumes. Under the stated failure-label masking contract, $H<\kappa_{\mathrm{id}}$ preserves a strictly positive contrast across all admissible completions. At $H=\kappa_{\mathrm{id}}$, loss of strictly positive identification requires assigning all hidden failures to the higher-performing arm. A finite $\Gamma$ excludes that boundary allocation when both arms retain linked failures. The sensitivity analysis does not establish the empirical plausibility of that boundary allocation. When $H>\kappa_{\mathrm{id}}$ and more than $\kappa_{\mathrm{id}}$ failures are masked from the comparator arm, allocations with hidden failures in both arms can eliminate strictly positive identification at a finite $\Gamma$, provided both linked-failure references remain positive. The tipping value depends jointly on the generator mask and the remaining linked failures. The tipping value need not vary monotonically with $H-\kappa_{\mathrm{id}}$. Whether it approaches a substantively moderate value remains unknown.

Classification scenarios should be disclosed rather than chosen to optimize a result, consistent with multiverse and specification-curve principles [40, 41]. Here, completions have structural meanings, not equal probabilities or experimental independence. D1 thresholds measure adversarial information loss; the few qualified examples cannot support a field-wide positive-claim collapse rate.

The added source comparisons demonstrate why arithmetic and adjudication remain distinct. A column share can reproduce a percentage while answering the reverse conditional question; a cross-gene sum can reproduce a numerator without matching the narrative cohort. Likewise, a test denominator can differ from the scope suggested by displayed rates. Reproducible arithmetic identifies these relationships, but does not establish the intended cohort or authorize replacing source values. The symmetric quality holds on PMC13065755's C decomposition and PMC12828018's D1 benchmark keep computations available while withholding confirmed-input status. A quality hold is narrower than exclusion from the evidence sample: the direct counts remain traceable, the requested operation remains computable, and its conditional result remains reproducible. What is withheld is a stronger interpretation that the source discrepancy has been resolved. Removing the calculations would obscure their assumptions; treating them as confirmed would conceal the unresolved denominator or cohort definition. The separate execution and qualification fields preserve this distinction for later signed review. Shibasaki's earlier pseudo-discrepancy correction illustrates the cost of treating repeatable arithmetic as sufficient evidence of error.

### Limitations

This fixed, availability-enriched sample is neither a probability sample nor an exhaustive systematic review. Indexing, open access, publisher policies and evidence-channel requirements affect its composition. Completing the pool removes pending audits, not selection bias; formal completion, effective applicability and execution-supported denominators remain distinct.

Coding was AI-assisted with programmatic replay and a second independent machine/model review. A stratified 12-paper sample with blank forms has been prepared for future independent human double coding; empirical inter-rater reliability statistics (Cohen's $\kappa$ or Gwet's $\mathrm{AC}_1$) are therefore not yet available [42, 43]. All 33 source comparisons across 24 papers remain without a human verdict. Unresolved records cannot support an error rate. The Currie row tally remains an illustration outside the formal D2 aggregate-input contract.

B and D2 lack an external input-complete case in this pool; their support remains the original illustrations and synthetic verification. Both external numerical C decompositions used complete reported tables with $H=0$. One was conditional on an unresolved training split. No external study in this sample had a numerical C execution with $H>0$, so performance with unlinked known failures remains untested in external data. MILP timings cover fixed subtotals and depend on hardware and implementation; rational witness evaluation does not certify floating-point global optimality.

We did not reannotate original microscopy images or advance new micronucleus or developmental-timing mechanisms. Public preregistration and independent holdout validation remain incomplete; internal dated decisions are not prospective public registration [44].

Accessible data support transparency, but file availability alone does not establish the identifiability of an embryo-development or transfer contrast. Across developmental margins, unlinked transfer failures, stratified cohorts and selective phenotype assays, bounding a contrast's direction requires unit-level denominators and applicable candidate capacities alongside summary totals, whereas point identification generally requires cross-classified linkage or measurement tables. Coupling standard reporting guidelines with source-linked integer records and explicit completion sets makes those evidentiary requirements concrete before causal or biological interpretation begins. Distinguishing conclusions already determined by reported counts from those requiring cohort adjudication or structural assumptions provides a practical foundation for cumulative, auditable reproductive and developmental research.

## Methods

### Study design and evidence channels

We used the existing 100-paper pool assembled for publications dated 1 January 2021 through 31 October 2026. Journal tiers and sampling-species labels were retained from that selection. Tier 1 denotes the specified general and portfolio journals; Tier 2 denotes the specified reproductive and developmental specialty journals. These are sampling categories, not quality scores. The search and selection history is preserved in M1–M3 following the distinction between transparent search reporting and claims of systematic-review completeness [45, 46].

Two admission channels were kept separate. Supplementary-spreadsheet admission required a verified numerical XLSX or CSV source with a relevant developmental or transfer endpoint context. Body-table admission required the four conditions described in Results. The previously reviewed body-table set included 4 eligible papers among 6 Tier 1 human-labelled objects; the screened objects were not all clinical randomized trials. Image-based unresolved tables and the non-target-species flag remained in the screening record.

The initial screen attempted all 100 papers. Verified supplementary spreadsheets qualified 30 papers, leaving 70 outside that channel. Of these, 33 underwent body-table screening. The ledger records 23 admissions, 7 negative decisions and 3 unresolved image-based tables. A disjoint set of 5 papers underwent attachment review (2 ZIP cases and 3 header or caption cases), with no additional admission. Together the two reviews covered 38 papers. Within the body-table set, 31 had prior attachment failures and 2 had prior context failures.

For the remaining 32 papers, neither secondary ledger records a review. Their initial screening codes record 18 with no discoverable numerical attachment, 3 with an unverified numerical attachment, 5 without a qualifying endpoint link in the header or caption, 5 outside the full-text scope rule and 1 without a matching archived source version. These are the recorded limits of the original screen. Scientific eligibility beyond that screen remains undetermined. The two admission channels therefore contributed 30 and 23 distinct papers to the 53-paper registry. We retained the original endpoint regular expression and retrieved explicitly linked missing source objects in a separate archive.

### Extraction and reporting checklist

Each audit retained source versions and SHA-256 hashes, species and cohort scope, analysis unit, endpoint and observation window, and the fixed checklist items in Table 1. Status codes were reported, partly reported, unreported and not applicable. An observed missing outcome, a known failure with unknown linkage, an embryo not transferred, a stage not reached and a phenotype not measured were kept separate. Missing numerical inputs were null, not zero.

Integer evidence was anchored to a worksheet and cell or range, a positional or unique JATS selector, or a text-extractable PDF page. Quoted anchors were short and replayable. We did not infer integer counts by rounding percentages. Author-published integer SUM aggregates were admitted only with exact verification against their literal integer terms and agreement with the saved cache; their aggregate status was disclosed. Arbitrary formulas, percentage transformations and unverified computed totals were rejected. Raw row tallies were retained in a separate reconstruction layer when the fixed formal input contract did not support them. For B and D2, we recorded an input gap when an applicable contrast lacked a complete reported aggregate and the source material did not retain row-level inputs sufficient to reconstruct it. We recorded design-level inapplicability separately.

The last batch was checked against JATS text, body tables and all linked scientific supplements within its recorded inventory. Graphic-only printed integers were distinguished from absent reports and were not admitted through an unregistered OCR step. Publication and collection years were kept distinct where the source metadata differed. Full-workbook inventories documented which sheets were inspected and at what level. Large molecular tables received header and structure review where a complete cell-level examination was not performed; selected embryo sample sheets received row-level review. A non-ready decision therefore refers to the documented evidence scope, not to a claim that every possible datum in a publication was exhaustively adjudicated.

### Corpus completion, qualification and human review preparation

The final phase audited exactly the remaining registered attachment candidates; no candidate was substituted or newly probed. Formal completion required a fixed-schema record, direct core-unit evidence or an explicit table inventory, and source replay. It did not require a numerical operator result. For the previously specified expansion trigger, an effective external audit retained the target species and at least one applicable operator; applicable but missing inputs was distinct from all operators being inapplicable. Source reconciliation counted within C's explicit scope. The completed registry and the separate effective-denominator ledger preserve these decisions.

C top-level labels followed two conventions across the archived audit records. We retained the original audit files and aggregated source reconciliation and batch decomposition separately through the documented submode crosswalk. Under the stricter convention applied to the remaining attachment audits, top-level ready was permitted only when batch decomposition was ready; records coded under the broader convention were not silently rewritten or summed as equivalent execution states.

D1 positive-claim qualification required a positive primary claim, a matching selected endpoint and a positive appropriately oriented benchmark. The PMC12828018 denominator conflict led to an explicitly post hoc quality hold. Its protocol eligibility, conditional exact result and exclusion from the confirmed-input summary were retained. Symmetrically, PMC13065755 retained its numerical C decomposition from directly printed summary counts but was classified as conditional because the training split is unresolved; PMC13168238 remained the confirmed complete-table C example. These input-quality labels did not change numerical execution or source counts. No aggregate collapse percentage was estimated. Descriptive score or matched-formulation comparisons were labelled as such, with group roles used only to orient the contrast.

To prepare for future independent human double coding, we selected 12 papers from the 51 external audits using seed 20261126, stratified by journal tier, sampling-species label and evidence channel. Constrained largest-remainder allocation ensured representation of every nonempty stratum, followed by seeded selection within strata. The prepared blind manifest contains identifiers, journals and source paths only. Separate blank forms for two prospective coders cover the checklist, operator applicability, the two C submodes and D1 eligibility, omitting AI labels and registered discrepancy suggestions to ensure independent completion before reconciliation.

The supplied agreement script uses fixed nominal category sets, treats not applicable as a category and excludes blank responses pairwise within each item. It calculates observed agreement, Cohen's $\kappa$ and Gwet's $\mathrm{AC}_1$ [42, 43]. Percentile intervals use 4,000 whole-paper bootstrap resamples at a 95% level, retaining dependence among items within a paper. These unweighted descriptive intervals apply to the selected sample once coded, not the disproportionate design's population agreement. Sparse categories, singleton strata and undefined coefficients are disclosed; undefined or degenerate intervals remain null. Synthetic tests validate the calculations, whereas the prepared forms remain blank pending future human double coding and therefore return no empirical agreement estimates.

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

For comparison group or period $q$, stratum $k$ and scenario $s$, define completed counts $n_{qk}=\ell_{qk}+u_{qk}$, rates $r_{qk}=y_{qk}/n_{qk}$ and weights $w_{qk}=n_{qk}/\sum_h n_{qh}$. Allocations obey their capacities and the shared failure total. On the defined domain, Kitagawa's identity [47] gives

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

Shibasaki, Mashiko and Currie were recalculated by reading archived XLSX sources. Mashiko additionally used the transfer total and published figure comparators retained from the signed historical transcription; these were not falsely labelled as extracted by the workbook parser. The Ajduk and Yanez examples used PDF row-level transcription followed by deterministic recalculation [48, 49]. Their record does not claim successful automated parsing of every PDF trial row.

Empirical totals, bounds, masking thresholds and validation results are rendered from the audit, solver or validation JSON rather than retyped into the prose. Dates, equation constants and fixed design labels retain their stated definitions. Main-text references are numbered only on first main-text citation; the supplementary source catalogue is separate. Reference DOI identity and bibliographic metadata were checked against official public API responses, whose bytes and hashes are archived.

Source files and the fixed schema are hashed before replay. The offline validation process disables Python socket connections and HTTP requests and verifies its own block. Tests cover feasibility, zero denominators, nonpositive thresholds, known failure phenotypes, integer-lattice gaps, source-encoded aggregates and witness consistency. The absence of independent human coding is not replaced by a computed agreement statistic.

Figures use fixed metadata and a fixed SVG hash salt; independent output directories are compared byte-for-byte. Timing benchmarks are measured execution records and are not expected to reproduce identical elapsed times. The accompanying evidence package implements principles of findability, accessibility, interoperability and reuse, and transparent computational reporting, without claiming that a private delivery is already a public permanent archive [50, 51].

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

**Table 1. Minimum Auditable Reporting Checklist and descriptive coding counts (*n* = 53).** Counts refer to the completed audit scope. R, reported; P, partly reported; U, unreported; NA, not applicable. Each row has the same completed-audit denominator.

| Item | Required information | R | P | U | NA |
|---|---|---:|---:|---:|---:|
| 1 | **Source and version.** Identify the full text, source tables, versions and provenance. | 12 | 41 | 0 | 0 |
| 2 | **Analysis unit and linkage.** Distinguish embryos, transfers, recipients and patients; state crosswalks. | 10 | 43 | 0 | 0 |
| 3 | **Cohort and candidate flow.** Report entry, selection, exclusion, transfer and observation counts. | 2 | 51 | 0 | 0 |
| 4 | **Group and phenotype rule.** Define exposure, phenotype, grading and comparison orientation. | 45 | 8 | 0 | 0 |
| 5 | **Endpoint and observation window.** Specify outcome, timing, censoring and observed versus imputed status. | 41 | 12 | 0 | 0 |
| 6 | **Two-stage margins.** Supply same-cohort assessment margins and any known nesting or pairing. | 4 | 22 | 0 | 27 |
| 7 | **Linked and unlinked outcomes.** Separate known failures without linkage from unknown outcomes. | 0 | 33 | 4 | 16 |
| 8 | **Capacities and group totals.** Report admissible candidate capacities and verified group subtotals. | 3 | 41 | 0 | 9 |
| 9 | **Batch and clustering.** Identify experiment, imaging batch, donor, recipient or repeated measures. | 2 | 51 | 0 | 0 |
| 10 | **Source reconciliation.** Supply comparable source counts and explain scope differences. | 3 | 43 | 7 | 0 |
| 11 | **Phenotype by outcome missingness.** Report measured and unmeasured phenotype states in each outcome group. | 1 | 42 | 4 | 6 |
| 12 | **Reproducible audit specification.** State estimands, constraints, extraction rules and reproducible inputs. | 1 | 22 | 30 | 0 |

**Table 2. Evidence-availability candidates and audit completion by sampling stratum (*n* = 53).** Species, tier and channel rows are separate partitions and must not be added across partitions. Pending candidates are not exclusions.

| Stratum | Evidence available | Completed audits | Pending |
|---|---:|---:|---:|
| All papers | 53 | 53 | 0 |
| Human sampling label | 27 | 27 | 0 |
| Mouse sampling label | 26 | 26 | 0 |
| Tier 1 | 32 | 32 | 0 |
| Tier 2 | 21 | 21 | 0 |
| Body JATS tables | 23 | 23 | 0 |
| Supplementary spreadsheets | 30 | 30 | 0 |

## Figures

![Fig1](Figures/Fig1.png){width=6.8in}

**Figure 1. Evidence channels, audit denominator and operator scope.** The assigned evidence-availability registry contains 53 distinct candidates: 30 from numerical XLSX/CSV attachments and 23 from qualified JATS body tables. All 53 formal audits are complete (51 external papers and 2 papers also used in the original methodology); pending audits=0. The screening account in Methods gives the disposition of papers outside the candidate registry. The channels retain separate evidence provenance. The conceptual operator panel follows a 12-item reporting assessment and does not imply that every audited paper supports every operator. Unknown biological counts are not replaced by zero. Counts and source JSON pointers are in Fig1_values.csv; source identity and scope are in Fig1_contract.json.

![Fig2](Figures/Fig2.png){width=6.8in}

**Figure 2. Executable inputs and reporting coverage in 53 completed audits.** (a) Numerical execution counts are A=3, B=0, C batch decomposition=2, D1=27 and D2=0. Numerical C comprises 1 confirmed complete-table calculation (PMC13168238) and 1 conditional descriptive decomposition (PMC13065755), whose training split is unresolved. Source comparison is available or performed in a scope-qualified 48 audits; that count is not added to the numerical C count. D1 has 31 pairs of integer arm totals, but 4 incomplete benchmark cases are withheld. The original positive-primary-claim rule is met by 3 benchmarks: 2 are included and 1 is conditionally calculated but held out by a transparent post hoc source-quality rule because its denominator is unresolved. (b) The 12 reporting items are displayed by their recorded coding status. Each row has denominator 53; status counts are descriptive audit tallies, not estimates of the prevalence of scientific error or bias. The non-probability evidence-availability corpus and pending independent human double coding limit generalization. Exact status counts, source pointers and normalization scope are exported in Fig2_values.csv and Fig2_contract.json.

![Fig3](Figures/Fig3.png){width=6.8in}

**Figure 3. Identification and reporting information in separate reconstructed cohorts.** Historical worked-example reconstructions are reported separately from the formal-audit execution inventory in Figure 2; their outputs are not added to that inventory. (a) Exact marginal bounds from the Shibasaki case, the BZW1 study (PMC9636173), and the BAP1 study (PMC13153255); omission envelopes are shown only where separately computed. The BAP1 contrast is mzKO minus CTR and joins 72-h morula-status and 96-h blastocyst-status snapshots of the same cohort without individual pairing. These are snapshot margins, not cumulative attainment counts or a new developmental-mechanism claim. In PMC13153255, source Fig. 4r reports each genotype (CTR N=26, mzKO N=39) as a single pooled IVF time-course without separate replicate-experiment rows; a leave-one-experiment-out envelope is therefore undefined and only the exact pooled bound is plotted. All bounds are conditional on the supplied margins. (b) Mashiko has 65 feasible allocations of 10 known failures; gray shows the unrestricted hull [−13.33, 43.33] pp and vertical orange segments show the conditional hull after revealing the group-1 subtotal. The guaranteed minimum width reduction is 40.00 pp. (c) Within-stratum, composition and total rate components from the Mashiko scenario union are separate from one confirmed external complete-table calculation (PMC13168238) and one conditional descriptive calculation (PMC13065755). Mashiko uses focal-transfer attempts and focal-pup recovery at E18.5; PMC13168238 uses fresh-transfer PPS participants and live birth. PMC13065755 compares clinical pregnancy at 30 days after single-embryo transfer as prospective validation minus outcome-balanced retrospective training, across metabolic-score strata. Open squares denote a conditional decomposition because the training split is unresolved. The decomposition is descriptive, conditional on the printed Source Data, and cannot be interpreted as a causal or biological batch effect; source Methods reports 34/27 training outcomes whereas its Source Data reports 33/28, and that discrepancy remains unresolved. Components share a joint allocation and their separate extrema must not be added. (d) Currie selected-human-transfer heartbeat outcomes at seven weeks are evaluated under three explicitly different phenotype rules. Each interval is an identification bound, without a sampling confidence level. Sources and exact rational endpoints are recorded in Fig3_values.csv and Fig3_contract.json. Historical XLSX sources were parsed directly; Mashiko also retains source-annotated text/figure inputs described in the provenance record. No PDF-transcription-only D1 case is plotted here.

![Fig4](Figures/Fig4.png){width=6.8in}

**Figure 4. Positive-claim masking thresholds and selection sensitivity.** Panels (a,b) distinguish the first loss of direction identification ($\kappa_{\mathrm{id}}$) from strict reversal in the linked-only comparison ($\kappa_{\mathrm{link}}$). PMC9527461: $\kappa_{\mathrm{id}}$=43, $\kappa_{\mathrm{link}}$=73, 30,107 generator patterns; minimum feasible $\Gamma$=3289/3200; unrestricted lower endpoint=-2700/14443 pp; PMC12769442: $\kappa_{\mathrm{id}}$=816, $\kappa_{\mathrm{link}}$=1,164, 34,435,968 generator patterns; minimum feasible $\Gamma$=224405/224083; unrestricted lower endpoint=-31550/33647213 pp. Panels (c,d) show exact lower and upper bounds only at the evaluated $\Gamma$ values, anchored to linked failures $\ell_g - y_g$. The gray $\Gamma=1$ column has no feasible integer allocation and is not a zero effect. The unrestricted endpoint $\Gamma=\infty$ is an explicit release of the finite-ratio restriction, not a finite parameter value. Rate units are per participant for PMC9527461 and per fresh IVF/ICSI cycle for PMC12769442; they are not pooled. PMC12828018 also meets the original positive-claim rule: its literal 55/108 versus 63/198 counts give conditional $\kappa_{\mathrm{id}}$=35 and $\kappa_{\mathrm{link}}$=75. It is held out of the confirmed summary by a post hoc source-quality rule because the printed denominator/rate definition remains unresolved; the calculation does not resolve that discrepancy. The masks are synthetic and neither observed missingness nor an empirical collapse prevalence is estimated. Exact counts, rational bounds, scope and source pointers accompany this figure in its numerical table and contract.

![Fig5](Figures/Fig5.png){width=6.8in}

**Figure 5. Measured computational cost with a clearly bounded optimization scope.** The archived benchmark measurements were retained without rerunning timings during manuscript assembly. The synthetic fixture has $N=10,000$ completed units and $K=10$ strata. (a) Full allocation-union computation at $H=20$: exact dynamic programming median 333.684 ms; numerical MILP median 197.265 ms. The six exact objective extrema agree on this fixture. (b) At $H = 500$, only the fixed $U_1 = U_0 = 250$ slice was timed: the median times for the dense and sparse two-solve calculations were 8,299.633 and 8,062.466 ms. (c) Dense and sparse matrix storage is 2,496,960 and 1,028,164 bytes; this is not process peak RSS. (d) Median matrix assembly times are 8.354 and 32.739 ms. All individual runs are shown. The shared exact-coefficient/program construction (124.804 ms) is excluded from assembly panels. These machine-specific measurements show reduced matrix storage, not a general speed or global exactness guarantee. The $H=500$ full union was not run. Source environment, solver statuses and exact witness checks remain in reports/operator_c_benchmark.json; panel data and source hashes are in Fig5_values.csv and Fig5_contract.json.

## References

1. Fréchet, M. Les tableaux dont les marges sont données. *Trabajos de Estadistica* **11**, 3–18 (1960). https://doi.org/10.1007/bf03009203

2. Manski, C. F. Anatomy of the Selection Problem. *The Journal of Human Resources* **24**, 343–360 (1989). https://doi.org/10.2307/145818

3. Horowitz, J. L. & Manski, C. F. Identification and Robustness with Contaminated and Corrupted Data. *Econometrica* **63**, 281–302 (1995). https://doi.org/10.2307/2951627

4. Imbens, G. W. & Manski, C. F. Confidence intervals for partially identified parameters. *Econometrica* **72**, 1845–1857 (2004). https://doi.org/10.1111/j.1468-0262.2004.00555.x

5. Tamer, E. Partial Identification in Econometrics. *Annual Review of Economics* **2**, 167–195 (2010). https://doi.org/10.1146/annurev.economics.050708.143401

6. Lee, D. S. Training, wages, and sample selection: estimating sharp bounds on treatment effects. *Review of Economic Studies* **76**, 1071–1102 (2009). https://doi.org/10.1111/j.1467-937x.2009.00536.x

7. Balke, A. & Pearl, J. Bounds on Treatment Effects from Studies with Imperfect Compliance. *Journal of the American Statistical Association* **92**, 1171–1176 (1997). https://doi.org/10.1080/01621459.1997.10474074

8. Manski, C. F. & Pepper, J. V. Monotone Instrumental Variables: With an Application to the Returns to Schooling. *Econometrica* **68**, 997–1010 (2000). https://doi.org/10.1111/1468-0262.00144

9. Hopewell, S. et al. CONSORT 2025 statement: updated guideline for reporting randomised trials. *BMJ* **389**, e081123 (2025). https://doi.org/10.1136/bmj-2024-081123

10. von Elm, E. et al. The Strengthening the Reporting of Observational Studies in Epidemiology (STROBE) Statement: Guidelines for Reporting Observational Studies. *PLoS Medicine* **4**, e296 (2007). https://doi.org/10.1371/journal.pmed.0040296

11. Percie du Sert, N. et al. The ARRIVE guidelines 2.0: Updated guidelines for reporting animal research. *PLOS Biology* **18**, e3000410 (2020). https://doi.org/10.1371/journal.pbio.3000410

12. Benchimol, E. I. et al. The REporting of studies Conducted using Observational Routinely-collected health Data (RECORD) Statement. *PLOS Medicine* **12**, e1001885 (2015). https://doi.org/10.1371/journal.pmed.1001885

13. Goodman, S. N., Fanelli, D. & Ioannidis, J. P. A. What does research reproducibility mean? *Science Translational Medicine* **8**, 341ps12 (2016). https://doi.org/10.1126/scitranslmed.aaf5027

14. Radley, A., Boeing, S. & Smith, A. Branching topology of the human embryo transcriptome revealed by Entropy Sort Feature Weighting. *Development* **151**, dev202832 (2024). https://doi.org/10.1242/dev.202832

15. Currie, C. E. et al. The first mitotic division of human embryos is highly error prone. *Nature Communications* **13**, 6755 (2022). https://doi.org/10.1038/s41467-022-34294-6

16. Shibasaki, I. et al. Extracting and analyzing micronuclei from mouse two-cell embryos fertilized with freeze-dried spermatozoa. *Communications Biology* **8**, 6 (2025). https://doi.org/10.1038/s42003-024-07358-0

17. Zhang, J. et al. Translation regulatory factor BZW1 regulates preimplantation embryo development and compaction by restricting global non-AUG Initiation. *Nature Communications* **13**, 6621 (2022). https://doi.org/10.1038/s41467-022-34427-x

18. Kang, J. et al. Polycomb repressive-deubiquitinase complex safeguards oocyte epigenome and female fertility by restraining Polycomb activity. *Nature Communications* **17**, 4149 (2026). https://doi.org/10.1038/s41467-026-70845-x

19. Jin, S. et al. Ex utero 3D culture system illuminates post-implantation development and functions of the mouse yolk sac. *Communications Biology* **9**, 1469 (2026). https://doi.org/10.1038/s42003-026-10656-4

20. Mashiko, D. et al. Chromosome segregation error during early cleavage in mouse pre-implantation embryo does not necessarily cause developmental failure after blastocyst stage. *Scientific Reports* **10**, 854 (2020). https://doi.org/10.1038/s41598-020-57817-x

21. Zhao, Y. et al. Modified letrozole vs GnRH antagonist protocols in ovarian aging women for IVF: an open-label, multicenter, randomized controlled trial. *Nature Communications* **17**, 4282 (2026). https://doi.org/10.1038/s41467-026-70964-5

22. Tong, W. et al. Embryo metabolite analysis and implantation potential prediction using chemiluminescent microfluidic chips with dielectric wetting valves. *Nature Communications* **17**, 3331 (2026). https://doi.org/10.1038/s41467-026-69999-5

23. Minder, J. L. et al. Oxytocin induces embryonic diapause. *Science Advances* **11**, eadt1763 (2025). https://doi.org/10.1126/sciadv.adt1763

24. Wånggren, K., Dahlgren Granbom, M., Iliadis, S. I., Gudmundsson, J. & Stavreus-Evers, A. Progesterone supplementation in natural cycles improves live birth rates after embryo transfer of frozen-thawed embryos—a randomized controlled trial. *Human Reproduction* **37**, 2366–2374 (2022). https://doi.org/10.1093/humrep/deac181

25. Dhillon-Smith, R. K. et al. A comparison of progesterone via vaginal oil capsules versus pessaries for luteal phase support in assisted reproduction treatment: a multicentre cohort study of 42 291 cycles. *Human Reproduction* **41**, 59–68 (2026). https://doi.org/10.1093/humrep/deaf219

26. Zhang, C. et al. Crosstalk between H3K4me3 and oxidative stress is a potential target for the improvement of ART-derived embryos. *Nature Communications* **17**, 852 (2026). https://doi.org/10.1038/s41467-025-67560-4

27. Santini, L. et al. Genomic imprinting in mouse blastocysts is predominantly associated with H3K27me3. *Nature Communications* **12**, 3804 (2021). https://doi.org/10.1038/s41467-021-23510-4

28. Jin, J. et al. Multi-omics PGT: re-evaluation of euploid blastocysts for implantation potential based on RNA sequencing. *Human Reproduction* **39**, 2861–2872 (2024). https://doi.org/10.1093/humrep/deae237

29. Lkhagvadorj, K. et al. Optimizing CRISPR precision in mouse embryos via microhomology-mediated end joining-dominant targeting. *Communications Biology* **9**, 371 (2026). https://doi.org/10.1038/s42003-026-09771-z

30. Hauth, A. et al. Escape from X inactivation is directly modulated by Xist noncoding RNA. *Nature Cell Biology* **28**, 166–181 (2026). https://doi.org/10.1038/s41556-025-01823-6

31. Chen, F. et al. Developmental regulation of Erk signaling by mitotic kinases. *Science Advances* **12**, eadq7469 (2026). https://doi.org/10.1126/sciadv.adq7469

32. Rubin, D. B. Inference and missing data. *Biometrika* **63**, 581–592 (1976). https://doi.org/10.1093/biomet/63.3.581

33. Seaman, S., Galati, J., Jackson, D. & Carlin, J. What is meant by “missing at random”? *Statistical Science* **28**, 257–268 (2013). https://doi.org/10.1214/13-sts415

34. Little, R. J. et al. The Prevention and Treatment of Missing Data in Clinical Trials. *New England Journal of Medicine* **367**, 1355–1360 (2012). https://doi.org/10.1056/nejmsr1203730

35. Molenberghs, G., Beunckens, C., Sotto, C. & Kenward, M. G. Every Missingness not at Random Model Has a Missingness at Random Counterpart with Equal Fit. *Journal of the Royal Statistical Society Series B: Statistical Methodology* **70**, 371–388 (2008). https://doi.org/10.1111/j.1467-9868.2007.00640.x

36. Rosenbaum, P. R. Sensitivity analysis for certain permutation inferences in matched observational studies. *Biometrika* **74**, 13–26 (1987). https://doi.org/10.1093/biomet/74.1.13

37. Scharfstein, D. O., Rotnitzky, A. & Robins, J. M. Adjusting for Nonignorable Drop-Out Using Semiparametric Nonresponse Models. *Journal of the American Statistical Association* **94**, 1096–1120 (1999). https://doi.org/10.1080/01621459.1999.10473862

38. Ding, P. & VanderWeele, T. J. Sensitivity Analysis Without Assumptions. *Epidemiology* **27**, 368–377 (2016). https://doi.org/10.1097/ede.0000000000000457

39. VanderWeele, T. J. & Ding, P. Sensitivity Analysis in Observational Research: Introducing the E-Value. *Annals of Internal Medicine* **167**, 268–274 (2017). https://doi.org/10.7326/m16-2607

40. Steegen, S., Tuerlinckx, F., Gelman, A. & Vanpaemel, W. Increasing Transparency Through a Multiverse Analysis. *Perspectives on Psychological Science* **11**, 702–712 (2016). https://doi.org/10.1177/1745691616658637

41. Simonsohn, U., Simmons, J. P. & Nelson, L. D. Specification curve analysis. *Nature Human Behaviour* **4**, 1208–1214 (2020). https://doi.org/10.1038/s41562-020-0912-z

42. Cohen, J. A Coefficient of Agreement for Nominal Scales. *Educational and Psychological Measurement* **20**, 37–46 (1960). https://doi.org/10.1177/001316446002000104

43. Gwet, K. L. Computing inter‐rater reliability and its variance in the presence of high agreement. *British Journal of Mathematical and Statistical Psychology* **61**, 29–48 (2008). https://doi.org/10.1348/000711006x126600

44. Nosek, B. A., Ebersole, C. R., DeHaven, A. C. & Mellor, D. T. The preregistration revolution. *Proceedings of the National Academy of Sciences* **115**, 2600–2606 (2018). https://doi.org/10.1073/pnas.1708274114

45. Page, M. J. et al. The PRISMA 2020 statement: an updated guideline for reporting systematic reviews. *BMJ* **372**, n71 (2021). https://doi.org/10.1136/bmj.n71

46. Rethlefsen, M. L. et al. PRISMA-S: an extension to the PRISMA Statement for Reporting Literature Searches in Systematic Reviews. *Systematic Reviews* **10**, 39 (2021). https://doi.org/10.1186/s13643-020-01542-z

47. Kitagawa, E. M. Components of a Difference Between Two Rates. *Journal of the American Statistical Association* **50**, 1168–1194 (1955). https://doi.org/10.1080/01621459.1955.10501299

48. Ajduk, A. et al. Rhythmic actomyosin-driven contractions induced by sperm entry predict mammalian embryo viability. *Nature Communications* **2**, 417 (2011). https://doi.org/10.1038/ncomms1424

49. Yanez, L. Z., Han, J., Behr, B. B., Pera, R. A. R. & Camarillo, D. B. Human oocyte developmental potential is predicted by mechanical properties within hours after fertilization. *Nature Communications* **7**, 10809 (2016). https://doi.org/10.1038/ncomms10809

50. Wilkinson, M. D. et al. The FAIR Guiding Principles for scientific data management and stewardship. *Scientific Data* **3**, 160018 (2016). https://doi.org/10.1038/sdata.2016.18

51. Nosek, B. A. et al. Promoting an open research culture. *Science* **348**, 1422–1425 (2015). https://doi.org/10.1126/science.aab2374

S1 Text. Supplementary mathematical specification (Sections S1-S8), archive record guide (M1-M7) and supplementary study-reference catalogue.
