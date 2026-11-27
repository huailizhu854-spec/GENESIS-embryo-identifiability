# Supplementary mathematical specification and constructive proofs

## S1. Finite-cohort estimands and certification

Let \(\mathcal F\) contain integer completions consistent with the recorded cohort, margins and capacities. For a defined contrast \(\Delta\), its attainable set is \(\mathcal I=\{\Delta(z):z\in\mathcal F\}\); the reported interval is its hull \([\min\mathcal I,\max\mathcal I]\). A hull spanning zero need not contain an attainable zero-valued completion. “Sharp” means both endpoints are attained under the stated constraints. These are non-probabilistic identification bounds, without sampling coverage, equal-probability allocations or causal interpretation. All formulas below use proportions; percentage-point displays multiply by 100. Rational values determine signs.

Undefined denominators are not replaced. The default solver distinguishes infeasibility from an undefined estimand; restricting to completions with positive denominators is an explicit conditional analysis. This distinction also separates identification from sampling inference, as discussed by [Imbens and Manski](https://doi.org/10.1111/j.1468-0262.2004.00555.x).

## S2. Operator A: unpaired margins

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

Opposite group corners attain these endpoints. The assumption is Cartesian-product feasibility, not stochastic independence. These are classical [Fréchet-type restrictions](https://doi.org/10.1007/bf03009203).

Indicator semantics are essential. A noncumulative stage snapshot can lack pairing with a later outcome. If \(M\) instead means “ever reached the earlier stage” and \(B\subseteq M\) is logically guaranteed, then \(x=B\): the additional nesting constraint must replace the unrestricted overlap set. Different sampled populations cannot share an invented denominator. Leaving out an experiment recomputes a different finite-cohort estimand; it supplies no confidence probability.

## S3. Operator B: failure allocations and recovered subtotals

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

## S4. Operator C: decomposition and optimization

For period \(q\) and stratum \(k\), set \(n_{qk}=\ell_{qk}+u_{qk}>0\), \(N_q=\sum_kn_{qk}\), \(r_{qk}=y_{qk}/n_{qk}\), and \(w_{qk}=n_{qk}/N_q\). The symmetric [Kitagawa decomposition](https://doi.org/10.1080/01621459.1955.10501299) is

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

## S5. Operator D1: failure-label masking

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

## S6. Operator D2: missing phenotypes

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

## S7. Other sensitivity restrictions and boundary cases

D1 uses linked failures \(f_g^L=\ell_g-y_g\): require both \(t_1f_0^L\le\Gamma t_0f_1^L\) and its reciprocal. B instead uses candidate-allocation odds, with cross-products \(u_1(c_0-u_0)\) and \(u_0(c_1-u_1)\). A zero linked denominator supplies no reference sign.

For all three models, integer equality at \(\Gamma=1\) can be infeasible. In D1 it requires an integer \(t_1=Hf_1^L/(f_1^L+f_0^L)\); in D2 it requires an integer \(k=ma/(a+b)\), when these references exist. The minimum feasible multiplicative imbalance and its hull are reported separately; a rounded allocation is not relabelled \(\Gamma=1\). Increasing finite \(\Gamma\) nests feasible sets. A zero reference cell preserves its support at every finite value; the explicitly unrestricted endpoint releases that restriction and can be discontinuous. If both linked failure counts vanish while hidden failures remain, D1 reports its finite reference as unavailable. Empty B candidate pools impose no between-pool odds restriction. D2 tipping is relative to the minimum-feasible hull, which need not be zero or sign-identified. No universal tipping value is imposed. A and C use their stated omission/scenario analyses, without an unimplemented generic \(\Gamma\) model.

## S8. Evidence contract

Byte hashes and literal replay verify provenance and extraction, not cohort comparability. Historical Shibasaki, Mashiko and Currie calculations use XLSX parsing; Mashiko additionally uses transcribed textual/figure inputs. Ajduk and Yanez use PDF row-level transcription with arithmetic verification, not automatic PDF-table parsing. No image reannotation is involved. Mathematical exactness remains conditional on the correctness and completeness of these source mappings.
