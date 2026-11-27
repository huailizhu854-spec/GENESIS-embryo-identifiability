# S1 Text. Supplementary mathematical specification, archive record guide and study-reference catalogue

## Archive record guide (M1–M7)

Source paths are relative to the release root. Study identifiers [S1]–[S53] refer to the study-reference catalogue in this file. Mathematical references [1]–[3] appear at the end.

| ID | Record set | Scope |
|---|---|---|
| M1 | Candidate registry and selection history | Candidate identity, sampling strata, admission channel and completed status |
| M2 | Body-table screening ledger | Static decisions and source locations for every reviewed body-table object |
| M3 | Attachment investigations | ZIP members, header or caption decisions and limits of earlier inspection |
| M4 | Formal audits and admission witnesses | Completed paper-level records, cohort definitions and source locations |
| M5 | Historical inputs and exact reconstructions | Original operator demonstrations and their declared ingestion modes |
| M6 | Checklist, operator, missingness and source records | Field-level evidence, eligibility, formula provenance, effective denominators and unresolved cases |
| M7 | Numerical claim ledger and validation | Source hashes, exact outputs, code tests, figure replay, human-review preparation and release receipt |

## Supplementary mathematical specification

### S1. Finite-cohort estimands and certification

Let \(\mathcal F\) contain integer completions consistent with the recorded cohort, margins and capacities. For a defined contrast \(\Delta\), its attainable set is \(\mathcal I=\{\Delta(z):z\in\mathcal F\}\); the reported interval is its hull \([\min\mathcal I,\max\mathcal I]\). A hull spanning zero need not contain an attainable zero-valued completion. “Sharp” means both endpoints are attained under the stated constraints. These are non-probabilistic identification bounds, without sampling coverage, equal-probability allocations or causal interpretation. All formulas below use proportions; percentage-point displays multiply by 100. Rational values determine signs.

Undefined denominators are not replaced. The default solver distinguishes infeasibility from an undefined estimand; restricting to completions with positive denominators is an explicit conditional analysis. This distinction also separates identification from sampling inference, as discussed by Imbens and Manski [2].

### S2. Operator A: unpaired margins

Within stratum \(s\), let \(N_s\) be the common enrolled cohort, \(M_s,B_s\) its two indicator totals, and \(x_s\) their unobserved overlap. The table

\[
\begin{pmatrix}x_s&M_s-x_s\\B_s-x_s&N_s-M_s-B_s+x_s\end{pmatrix}
\]

is nonnegative exactly when
\[
L_s=\max(0,M_s+B_s-N_s)\le x_s\le U_s=\min(M_s,B_s).
\]

Every integer in this range constructs a valid table, proving sharpness. For groups \(g\in\{0,1\}\), define \(M_g=\sum_{s\in g}M_s>0\), \(L_g=\sum L_s\), and \(U_g=\sum U_s\). If completions of disjoint strata are freely combinable,

\[
\operatorname{hull}(\Delta_A)=
\left[\frac{L_1}{M_1}-\frac{U_0}{M_0},
\frac{U_1}{M_1}-\frac{L_0}{M_0}\right].
\]

Opposite group corners attain these endpoints. The assumption is Cartesian-product feasibility, not stochastic independence. These are classical Fréchet-type restrictions [1].

Indicator semantics are essential. A noncumulative stage snapshot can lack pairing with a later outcome. If \(M\) instead means “ever reached the earlier stage” and \(B\subseteq M\) is logically guaranteed, then \(x=B\): the additional nesting constraint must replace the unrestricted overlap set. Different sampled populations cannot share an invented denominator. Leaving out an experiment recomputes a different finite-cohort estimand; it supplies no confidence probability.

### S3. Operator B: failure allocations and recovered subtotals

For each group, let \(\ell_g\) denote linked units, \(y_g\le \ell_g\) successes, \(c_g\) eligible unlinked capacity, and \(H\) known failures lacking group linkage. Then

\[
\mathcal F_B=\{u\in\mathbb Z_{\ge0}^{G}:u_g\le c_g,\ \sum_gu_g=H\},
\qquad
\Delta_B=\frac{y_1}{\ell_1+u_1}-\frac{y_0}{\ell_0+u_0}.
\]

Reported group subtotals impose further equalities. After subtracting fixed nonfocal allocations, let \(R\) be the remaining total and \(C\) the free nonfocal capacity. Write focal domains as \([a_g,b_g]\), incorporating known subtotals and any denominator restriction. The exact projection satisfies
\[
a_g\le u_g\le b_g,\qquad R-C\le u_1+u_0\le R.
\]

The contrast decreases with \(u_1\) and increases with \(u_0\). For a nonempty projection, its minimum is attained at
\[
u_1^*=\min(b_1,R-a_0),\qquad
u_0^*=\max(a_0,R-C-u_1^*).
\]

This point maximizes \(u_1\) while minimizing the feasible \(u_0\); reversing the roles gives the maximum. Remaining failures can be assigned within the nonfocal capacities, completing the witness.

Allocation counts follow \(C_j(h)=\sum_{v=0}^{\min(c_j,h)}C_{j-1}(h-v)\), with \(C_0(0)=1\); fixed subtotals shift the residual total. Recovering \(u_j=q\) restricts the feasible set, so a defined hull's width cannot increase. Width reduction and its minimum over feasible \(q\) are deterministic information gains, not expected gains under a probability distribution. Zero is attainable only if an admissible integer allocation satisfies \(y_1(\ell_0+u_0)=y_0(\ell_1+u_1)\); interval crossing alone does not establish this equality.

### S4. Operator C: decomposition and optimization

For period \(q\) and stratum \(k\), set \(n_{qk}=\ell_{qk}+u_{qk}>0\), \(N_q=\sum_kn_{qk}\), \(r_{qk}=y_{qk}/n_{qk}\), and \(w_{qk}=n_{qk}/N_q\). The symmetric Kitagawa decomposition [3] is

\[
D=\sum_k(w_{1k}r_{1k}-w_{0k}r_{0k}),\quad
W=\tfrac12\sum_k(w_{1k}+w_{0k})(r_{1k}-r_{0k}),\quad
Q=\tfrac12\sum_k(r_{1k}+r_{0k})(w_{1k}-w_{0k}).
\]

Expansion proves \(D=W+Q\) for each completion. Separate extrema of \(W\) and \(Q\) generally have different witnesses and cannot be added as jointly attainable endpoints.

Conditional on totals \(U_q=\sum_ku_{qk}\), both \(N_q\) and \(D\) are fixed, and
\[
W=\tfrac12D+\tfrac12\sum_kg_k(a_k,b_k),\qquad
g_k(a,b)=\frac{y_{1k}(\ell_{0k}+b)}{N_0(\ell_{1k}+a)}
-\frac{y_{0k}(\ell_{1k}+a)}{N_1(\ell_{0k}+b)}.
\]

With admissible capacity-bounded integer pairs \((a,b)\), the recurrence
\[
V_i(s,t)=\min_{a,b}\{V_{i-1}(s-a,t-b)+g_i(a,b)\},
\quad V_0(0,0)=0
\]

and infinite values for unreachable states proves exact optimization by induction; replacing minimum by maximum gives the other endpoint. Every feasible prefix decomposes into its final stratum choice and a feasible predecessor, and every such combination is admissible. Thus the recurrence omits no completion. Predecessors reconstruct witnesses. Union over feasible \((U_1,U_0)\), external allocations and prespecified classification scenarios gives global extrema. Scenario and stratum identifiers must preserve witness identity. Scenario labels carry no probability weights; duplicate labels cannot silently overwrite a witness.

The optional multiple-choice MILP uses sparse constraints and floating-point objective coefficients. Returned selections undergo integer feasibility checks and rational reevaluation of \((D,W,Q)\). This certifies a feasible witness, not exact global optimality; numerical MILP candidates are labelled accordingly. Batch omission retains uncertainty about failures belonging to the omitted batch, using its capacity before recalculation. Source reconciliation remains a distinct evidentiary submode, without an invented numerical decomposition.

### S5. Operator D1: failure-label masking

Let complete arms have totals \(n_g>0\), successes \(y_g\), and failures \(f_g=n_g-y_g\), with fixed orientation \(y_1/n_1>y_0/n_0\). A generator hides \(m_g\le f_g\) failures, leaving \(\ell_g=n_g-m_g>0\) and \(H=m_1+m_0\). The auditor receives these linked counts and total, without the original group totals or extra capacities. Its worst allocation is \((t_1,t_0)=(H,0)\), giving
\[
L(m)=\frac{y_1}{n_1+m_0}-\frac{y_0}{n_0-m_0}.
\]

Write \(A=y_1n_0-y_0n_1>0\). Since increasing \(m_1\) cannot improve the minimum-total attack,
\[
\kappa_{\mathrm{id}}=\left\lceil\frac{A}{y_1+y_0}\right\rceil,
\qquad
\kappa_{\mathrm{link}}=\left\lfloor\frac{A}{y_1}\right\rfloor+1,
\]

provided the resulting \(m_0\) is feasible. The first solves \(L\le0\); the second solves strict reversal of the linked-only contrast. Both are unattained when \(y_0=0\); linked reversal is also unattained when \(y_1=n_1\). Nonpositive benchmarks are ineligible, without swapping arms. Invalid denominators and unattained thresholds remain explicit. Counts of \((m_1,m_0)\) pairs are aggregate configurations, not counts of individual masking subsets or probabilities. Numerical benchmark positivity also does not establish a positive published primary claim.

### S6. Operator D2: missing phenotypes

Let \(S,F\) be outcome-positive and outcome-negative totals. In \(S\), \(a\) are known phenotype-positive and \(u\) unmeasured, leaving \(b=S-a-u\) known negative. In \(F\), \(c,d\) are known positive and negative, leaving \(m=F-c-d\) unmeasured. Completions have \(h\in[a,a+u]\), \(f\in[c,F-d]\), and
\[
\Delta(h,f)=\frac{h}{h+f}-\frac{S-h}{S+F-h-f}.
\]

Every integer pair constructs the corresponding contingency table. Writing \(T=S+F\), on positive denominators,
\[
\frac{\partial\Delta}{\partial h}=\frac{f}{(h+f)^2}+\frac{F-f}{(T-h-f)^2}\ge0,\qquad
\frac{\partial\Delta}{\partial f}=-\frac{h}{(h+f)^2}-\frac{S-h}{(T-h-f)^2}\le0.
\]
Thus opposite corners attain the hull; an undefined empty-phenotype corner requires the nearest admissible integer boundary. The sign is that of \(hF-Sf\). Known \(c,d\) can prevent zero crossing; crossing is not guaranteed.

The implemented sensitivity model sets \(f=c+k\) and restricts unmeasured-\(F\) phenotype odds relative to observed \(S\):
\[
kb\le\Gamma(m-k)a,\qquad(m-k)a\le\Gamma kb.
\]

Known \(F\) phenotypes remain fixed and unknown \(S\) phenotypes unrestricted. This is an additional distribution-shift assumption, not a bound on the target effect odds ratio. For \(a,b>0\), admissible integers satisfy
\[
\left\lceil\frac{ma}{a+\Gamma b}\right\rceil\le k\le
\left\lfloor\frac{\Gamma ma}{b+\Gamma a}\right\rfloor.
\]

At fixed \(k\), monotonicity in \(h\) makes endpoint evaluation exact. A finite-\(\Gamma\) reference is unavailable if \(a+b=0<m\); when \(m=0\), the restriction is vacuous.

### S7. Other sensitivity restrictions and boundary cases

D1 uses linked failures \(f_g^L=\ell_g-y_g\): require both \(t_1f_0^L\le\Gamma t_0f_1^L\) and its reciprocal. B instead uses candidate-allocation odds, with cross-products \(u_1(c_0-u_0)\) and \(u_0(c_1-u_1)\). A zero linked denominator supplies no reference sign.

For all three models, integer equality at \(\Gamma=1\) can be infeasible. In D1 it requires an integer \(t_1=Hf_1^L/(f_1^L+f_0^L)\); in D2 it requires an integer \(k=ma/(a+b)\), when these references exist. The minimum feasible multiplicative imbalance and its hull are reported separately; a rounded allocation is not relabelled \(\Gamma=1\). Increasing finite \(\Gamma\) nests feasible sets. A zero reference cell preserves its support at every finite value; the explicitly unrestricted endpoint releases that restriction and can be discontinuous. If both linked failure counts vanish while hidden failures remain, D1 reports its finite reference as unavailable. Empty B candidate pools impose no between-pool odds restriction. D2 tipping is relative to the minimum-feasible hull, which need not be zero or sign-identified. No universal tipping value is imposed. A and C use their stated omission/scenario analyses, without an unimplemented generic \(\Gamma\) model.

### S8. Evidence contract

Byte hashes and literal replay verify provenance and extraction, not cohort comparability. Historical Shibasaki, Mashiko and Currie calculations use XLSX parsing; Mashiko additionally uses transcribed textual/figure inputs. Ajduk and Yanez use PDF row-level transcription with arithmetic verification, not automatic PDF-table parsing. No image reannotation is involved. Mathematical exactness remains conditional on the correctness and completeness of these source mappings.

## Supplementary source and computation notes

The source-linked integer registry distinguishes 1,931 literal-token or cell mappings from 10 verified source-published SUM aggregate mappings. These totals count mappings, not unique embryos or independent data points. The exact SUM terms, cached values and blank-cell handling are recorded in the provenance report.

The unchanged-schema requirement prevents silent promotion of derived row tallies into direct aggregate inputs. Currie's historical phenotype reconstruction and the formal missing-input audit are therefore both retained, with different scopes. Similarly, supplemental PDF row transcription is distinguished from automated workbook parsing.

The unresolved-record register retains all original comparisons and explicitly marks unconfirmed cohort equivalence. No registered count is a confirmed-error numerator. The completed auditing phases are non-overlapping and cover the full candidate registry; there are no pending candidates. Separate records retain protocol claim eligibility, the post hoc denominator-quality hold and the human-review workload without turning them into observed errors.

The release receipt reports file counts, SHA-256 hashes, schema validation, offline replay, numerical tests, figure reproducibility and the equality of the standalone and packaged manuscript PDF. Benchmark timings are not included in any deterministic-byte claim.

## Supplementary study reference catalogue

References [S1]–[S53] identify studies in the supplementary registries and are separate from main-text reference numbers. Audit completion is recorded in M1, rather than inferred from inclusion in this bibliography.

[S1] Shibasaki, I. et al. Extracting and analyzing micronuclei from mouse two-cell embryos fertilized with freeze-dried spermatozoa. *Communications Biology* **8**, 6 (2025). https://doi.org/10.1038/s42003-024-07358-0

[S2] Huang, J. et al. Embryo selection by non-invasive preimplantation genetic testing for aneuploidy in women of advanced maternal age: a randomized, clinical trial. *Nature Communications* **17**, 10634 (2026). https://doi.org/10.1038/s41467-026-77628-4

[S3] Li, T. et al. Once, twice, three times frozen: viability and post-transfer outcomes of fresh and vitrified-warmed mouse embryos. *Human Reproduction* **41**, 1097–1105 (2026). https://doi.org/10.1093/humrep/deag065

[S4] Wånggren, K., Dahlgren Granbom, M., Iliadis, S. I., Gudmundsson, J. & Stavreus-Evers, A. Progesterone supplementation in natural cycles improves live birth rates after embryo transfer of frozen-thawed embryos—a randomized controlled trial. *Human Reproduction* **37**, 2366–2374 (2022). https://doi.org/10.1093/humrep/deac181

[S5] Minder, J. L. et al. Oxytocin induces embryonic diapause. *Science Advances* **11**, eadt1763 (2025). https://doi.org/10.1126/sciadv.adt1763

[S6] Ma, X. et al. Effect of single blastocyst-stage versus single cleavage-stage embryo transfer on cumulative live births in women with good prognosis undergoing in vitro fertilization: Multicenter Randomized Controlled Trial. *Nature Communications* **15**, 7747 (2024). https://doi.org/10.1038/s41467-024-52008-y

[S7] Sobkowiak, A. et al. The number of nuclei in compacted embryos, assessed by optical coherence microscopy, is a non-invasive and robust marker of mouse embryo quality. *Molecular Human Reproduction* **30**, gaae012 (2024). https://doi.org/10.1093/molehr/gaae012

[S8] Cimadomo, D. et al. Germinal vesicle oocytes’ rescue: a worthless treatment or a patient-centred approach? Eight years of clinical experience in poor prognosis patients. *Human Reproduction* **41**, 1507–1521 (2026). https://doi.org/10.1093/humrep/deag115

[S9] Currie, C. E. et al. The first mitotic division of human embryos is highly error prone. *Nature Communications* **13**, 6755 (2022). https://doi.org/10.1038/s41467-022-34294-6

[S10] Horta, F. et al. Investigating metabolic activity during oocyte and early embryo development through label-free metabolic imaging: a systematic approach for timelapse applications. *Human Reproduction* **40**, 2272–2285 (2025). https://doi.org/10.1093/humrep/deaf196

[S11] Mourad, A. et al. Empirical use of growth hormone in IVF is useless: the largest randomized controlled trial. *Human Reproduction* **40**, 77–84 (2025). https://doi.org/10.1093/humrep/deae251

[S12] Zhang, J. et al. Translation regulatory factor BZW1 regulates preimplantation embryo development and compaction by restricting global non-AUG Initiation. *Nature Communications* **13**, 6621 (2022). https://doi.org/10.1038/s41467-022-34427-x

[S13] Zhao, Y. et al. Modified letrozole vs GnRH antagonist protocols in ovarian aging women for IVF: an open-label, multicenter, randomized controlled trial. *Nature Communications* **17**, 4282 (2026). https://doi.org/10.1038/s41467-026-70964-5

[S14] Wang, F., Hao, S., Park, K., Ahmady, A. & Zhou, C. Label-free evaluation of mouse embryo quality using time-lapse bright field and optical coherence microscopy. *Communications Biology* **8**, 612 (2025). https://doi.org/10.1038/s42003-025-08044-5

[S15] Li, Y. et al. Zishen Yutai Pill increased live births in advanced maternal age women: a randomized clinical trial. *Nature Communications* **17**, 980 (2026). https://doi.org/10.1038/s41467-025-67714-4

[S16] Dhillon-Smith, R. K. et al. A comparison of progesterone via vaginal oil capsules versus pessaries for luteal phase support in assisted reproduction treatment: a multicentre cohort study of 42 291 cycles. *Human Reproduction* **41**, 59–68 (2026). https://doi.org/10.1093/humrep/deaf219

[S17] Whatley, E. G., Truong, T. T., Wilhelm, D., Harvey, A. J. & Gardner, D. K. β-hydroxybutyrate reduces blastocyst viability via trophectoderm-mediated metabolic aberrations in mice. *Human Reproduction* **37**, 1994–2011 (2022). https://doi.org/10.1093/humrep/deac153

[S18] van der Weijden, V. A. et al. FOXO1-mediated lipid metabolism maintains mammalian embryos in dormancy. *Nature Cell Biology* **26**, 181–193 (2024). https://doi.org/10.1038/s41556-023-01325-3

[S19] Polyzos, N. P. et al. Transdermal testosterone gel vs placebo in women with diminished ovarian reserve prior to in vitro fertilization: a randomized, clinical trial. *Nature Communications* **17**, 2713 (2026). https://doi.org/10.1038/s41467-026-69557-z

[S20] Tian, C. et al. Microencapsulation and nanowarming enables vitrification cryopreservation of mouse preantral follicles. *Nature Communications* **13**, 7515 (2022). https://doi.org/10.1038/s41467-022-34549-2

[S21] Datta, A. K., Campbell, S., Diaz-Fernandez, R. & Nargund, G. Livebirth rates are influenced by an interaction between male and female partners’ age: analysis of 59 951 fresh IVF/ICSI cycles with and without male infertility. *Human Reproduction* **39**, 2491–2500 (2024). https://doi.org/10.1093/humrep/deae198

[S22] Hanassab, S. et al. Explainable artificial intelligence to identify follicles that optimize clinical outcomes during assisted conception. *Nature Communications* **16**, 296 (2025). https://doi.org/10.1038/s41467-024-55301-y

[S23] Diakiw, S. M. et al. Development of an artificial intelligence model for predicting the likelihood of human embryo euploidy based on blastocyst images from multiple imaging systems during IVF. *Human Reproduction* **37**, 1746–1759 (2022). https://doi.org/10.1093/humrep/deac131

[S24] Solé-Ferran, M. et al. Contribution of cohesins STAG1 and STAG2 to preimplantation development in mice. *Communications Biology* **9**, 1366 (2026). https://doi.org/10.1038/s42003-026-10665-3

[S25] Lobo, R. et al. BEYOND: a randomized controlled trial comparing efficacy and safety of individualized follitropin delta dosing in a GnRH agonist versus antagonist protocol during the first ovarian stimulation cycle. *Human Reproduction* **39**, 1481–1494 (2024). https://doi.org/10.1093/humrep/deae092

[S26] Diop, S. et al. H3K27me3-dependent imprinting and transcriptional regulation in early mouse embryos requires EZHIP-mediated restriction of PRC2 activity. *Nature Communications* **17**, 1758 (2026). https://doi.org/10.1038/s41467-026-68467-4

[S27] Weatherbee, B. A. T. et al. Distinct pathways drive anterior hypoblast specification in the implanting human embryo. *Nature Cell Biology* **26**, 353–365 (2024). https://doi.org/10.1038/s41556-024-01367-1

[S28] Jin, J. et al. Multi-omics PGT: re-evaluation of euploid blastocysts for implantation potential based on RNA sequencing. *Human Reproduction* **39**, 2861–2872 (2024). https://doi.org/10.1093/humrep/deae237

[S29] Pan, S. et al. Maternal diet-induced alterations in uterine fluid sncRNAs compromise preimplantation embryo development and offspring metabolic health. *Nature Communications* **16**, 7637 (2025). https://doi.org/10.1038/s41467-025-63054-5

[S30] Wu, J. et al. Maternal anxiety affects embryo implantation via impairing adrenergic receptor signaling in decidual cells. *Communications Biology* **5**, 840 (2022). https://doi.org/10.1038/s42003-022-03694-1

[S31] Granger, K. et al. Murine uterine gland branching is necessary for gland function in implantation. *Molecular Human Reproduction* **30**, gaae020 (2024). https://doi.org/10.1093/molehr/gaae020

[S32] Zou, H. et al. Blastocyst quality and reproductive and perinatal outcomes: a multinational multicentre observational study. *Human Reproduction* **38**, 2391–2399 (2023). https://doi.org/10.1093/humrep/dead212

[S33] Li-Bao, L. et al. Regulation of Myc transcription by an enhancer cluster dedicated to pluripotency and early embryonic expression. *Nature Communications* **15**, 3931 (2024). https://doi.org/10.1038/s41467-024-48258-5

[S34] Chen, H. et al. Even high normal blood pressure affects live birth rate in women undergoing fresh embryo transfer. *Human Reproduction* **37**, 2578–2588 (2022). https://doi.org/10.1093/humrep/deac201

[S35] Santini, L. et al. Genomic imprinting in mouse blastocysts is predominantly associated with H3K27me3. *Nature Communications* **12**, 3804 (2021). https://doi.org/10.1038/s41467-021-23510-4

[S36] Kobayashi, W., Ruangroengkulrith, S., Arslantas, E. N., Mohanan, A. & Tachibana, K. Feed-forward loops by NR5A2 ensure robust gene activation during pre-implantation development. *Development* **153**, dev205059 (2026). https://doi.org/10.1242/dev.205059

[S37] Chen, F. et al. Developmental regulation of Erk signaling by mitotic kinases. *Science Advances* **12**, eadq7469 (2026). https://doi.org/10.1126/sciadv.adq7469

[S38] Hauth, A. et al. Escape from X inactivation is directly modulated by Xist noncoding RNA. *Nature Cell Biology* **28**, 166–181 (2026). https://doi.org/10.1038/s41556-025-01823-6

[S39] Haahr, T. et al. Efficacy of clindamycin and LACTIN-V for in vitro fertilization patients with vaginal dysbiosis: a randomised double-blind, placebo-controlled multicentre trial. *Nature Communications* **16**, 5166 (2025). https://doi.org/10.1038/s41467-025-60205-6

[S40] Bosch, A. et al. Does mRNA COVID-19 vaccination in oocyte donors impact ovarian stimulation parameters or IVF outcomes for recipients? *Reproductive Biomedicine Online* **46**, 697–704 (2023). https://doi.org/10.1016/j.rbmo.2023.01.002

[S41] Yang, L. et al. High-throughput functional characterization of enhancers in totipotent-like cells. *Nature Communications* **17**, 10399 (2026). https://doi.org/10.1038/s41467-026-77311-8

[S42] Illingworth, P. J. et al. Deep learning versus manual morphology-based embryo selection in IVF: a randomized, double-blind noninferiority trial. *Nature Medicine* **30**, 3114–3120 (2024). https://doi.org/10.1038/s41591-024-03166-5

[S43] Avraham, S. et al. Coronavirus disease 2019 vaccination and infertility treatment outcomes. *Fertility and Sterility* **117**, 1291–1299 (2022). https://doi.org/10.1016/j.fertnstert.2022.02.025

[S44] Lkhagvadorj, K. et al. Optimizing CRISPR precision in mouse embryos via microhomology-mediated end joining-dominant targeting. *Communications Biology* **9**, 371 (2026). https://doi.org/10.1038/s42003-026-09771-z

[S45] Boudry, L. et al. Undetectable viral RNA in follicular fluid, cumulus cells, and endometrial tissue samples in SARS-CoV-2–positive women. *Fertility and Sterility* **117**, 771–780 (2022). https://doi.org/10.1016/j.fertnstert.2021.12.032

[S46] Kang, J. et al. Polycomb repressive-deubiquitinase complex safeguards oocyte epigenome and female fertility by restraining Polycomb activity. *Nature Communications* **17**, 4149 (2026). https://doi.org/10.1038/s41467-026-70845-x

[S47] Tong, W. et al. Embryo metabolite analysis and implantation potential prediction using chemiluminescent microfluidic chips with dielectric wetting valves. *Nature Communications* **17**, 3331 (2026). https://doi.org/10.1038/s41467-026-69999-5

[S48] Jin, S. et al. Ex utero 3D culture system illuminates post-implantation development and functions of the mouse yolk sac. *Communications Biology* **9**, 1469 (2026). https://doi.org/10.1038/s42003-026-10656-4

[S49] Radley, A., Boeing, S. & Smith, A. Branching topology of the human embryo transcriptome revealed by Entropy Sort Feature Weighting. *Development* **151**, dev202832 (2024). https://doi.org/10.1242/dev.202832

[S50] Zhang, C. et al. Crosstalk between H3K4me3 and oxidative stress is a potential target for the improvement of ART-derived embryos. *Nature Communications* **17**, 852 (2026). https://doi.org/10.1038/s41467-025-67560-4

[S51] Kawamura, Y. K. et al. Preventing CpG hypermethylation in oocytes safeguards mouse development. *Developmental Cell* **60**, 3285–3303.e9 (2025). https://doi.org/10.1016/j.devcel.2025.08.005

[S52] Moghe, P. et al. Coupling of cell shape, matrix and tissue dynamics ensures embryonic patterning robustness. *Nature Cell Biology* **27**, 408–423 (2025). https://doi.org/10.1038/s41556-025-01618-9

[S53] He, C. et al. Seeking arrangements: cell contact as a cleavage-stage biomarker. *Reproductive Biomedicine Online* **48**, 103654 (2024). https://doi.org/10.1016/j.rbmo.2023.103654

## Mathematical references

[1] Fréchet, M. Les tableaux dont les marges sont données. *Trabajos de Estadistica* **11**, 3–18 (1960). https://doi.org/10.1007/bf03009203

[2] Imbens, G. W. & Manski, C. F. Confidence intervals for partially identified parameters. *Econometrica* **72**, 1845–1857 (2004). https://doi.org/10.1111/j.1468-0262.2004.00555.x

[3] Kitagawa, E. M. Components of a Difference Between Two Rates. *Journal of the American Statistical Association* **50**, 1168–1194 (1955). https://doi.org/10.1080/01621459.1955.10501299
