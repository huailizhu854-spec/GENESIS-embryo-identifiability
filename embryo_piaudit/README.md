# `embryo_piaudit`

Exact rational partial-identification audit solvers for embryo development and transfer studies with incomplete linkage (**GENESIS** methodological framework).

## Scope & Guarantees

- **Exact rational arithmetic**: Analytical solvers and the Kitagawa dynamic program use `fractions.Fraction`. The optional sparse MILP uses floating-point optimization; its integer witnesses are checked exactly and their objectives are evaluated rationally, which does not certify global exact optimality.
- **Minimal runtime dependencies**: Only Python standard library (`fractions`, `decimal`, `dataclasses`, `json`, `csv`, `zipfile`, `xml.etree.ElementTree`) plus `numpy` and `scipy` (`scipy.optimize.milp` for scalable integer/fractional Kitagawa optimization).
- **Finite-cohort non-probabilistic bounds**: Bounds characterize compatible completions of a fixed recorded cohort under stated constraints; they carry no sampling confidence coverage and do not identify population or causal effects.

## Implemented Operators

- **Operator A (`operator_a.py`)**: Unpaired two-stage developmental margins with stratum-level Fréchet overlap bounds, per-experiment bounds, and leave-one-experiment-out (LOEO) sensitivity.
- **Operator B (`operator_b.py`)**: Allocation of unlinked known failures with $O(1)$ closed-form analytical extremes, polynomial-time DP allocation counting, and conditional group-subtotal width-reduction profiles $G(q) = W - W(q)$.
- **Operator C (`operator_c.py`)**: Symmetric Kitagawa within-stratum ($W_C$) and composition ($Q_C$) decomposition over joint failure allocations using exact separable 2D DP. Sparse `scipy.optimize.milp` is an explicitly numerical alternative, with exact witness validation and an honest certification label. Large exact-DP requests have an explicit workload guard. Source reconciliation is a distinct submode.
- **Operator D (`operator_d.py`)**:
  - **D1**: Failure-label masking stress tests with $O(1)$ exact closed-form thresholds $\kappa_{\mathrm{id}}$ (loss of strictly positive direction identification) and $\kappa_{\mathrm{link}}$ (strictly negative linked-only contrast), plus explicit adversarial mask witnesses.
  - **D2**: Outcome-by-phenotype missingness bounds across outcome-positive and outcome-negative cohorts with explicit zero-denominator subdomain tracking.
- **Sensitivity (`sensitivity.py`)**: B restricts failure-allocation odds among candidates. D1 restricts hidden-to-linked failure ratios, anchored in linked failures rather than all linked records. D2 restricts phenotype odds in unmeasured outcome-negative records relative to observed phenotyped outcome-positive records, leaving known negative-outcome phenotypes fixed. Integer-infeasible requests remain infeasible, with the nearest feasible Gamma reported separately. Zero reference cells can make the unrestricted endpoint discontinuous from all finite Gamma values. A and source reconciliation are not assigned an unsupported Gamma model.

## Historical inputs and testing

Shibasaki, Mashiko and Currie use direct XLSX parsing; Mashiko retains explicitly identified historical text/figure inputs. Ajduk and Yanez use stored PDF row-level transcriptions with arithmetic verification, not automated PDF table ingestion. The optional raw-XLSX test is reported as skipped when its three required environment variables are not configured. The supplied release runs it with the archived inputs.

The twelve-item checklist records report availability; it is not a validated quality score. Unknown outcomes, unlinked known failures, no transfer, an unreached stage and an unmeasured phenotype must remain separate. Computed solver outputs and their source inputs are distinct files.

## CLI Usage

```bash
pip install -e .[dev]
embryo-piaudit --help
embryo-piaudit run-audit path/to/PMC9527461.audit.json
pytest
```
