"""Exact rational partial-identification solvers for the GENESIS framework."""

from .types import (
    DirectionStatus,
    IntervalHull,
    classify_direction,
    format_fraction_pp,
    fraction_to_dict,
    round_fraction_decimal,
)
from .operator_a import (
    OperatorAResult,
    StratumA,
    solve_operator_a,
    solve_operator_a_loeo,
)
from .operator_b import (
    GroupB,
    OperatorBResult,
    SubtotalRecoveryPoint,
    compute_subtotal_recovery_profile,
    count_allocations_dp,
    solve_operator_b,
)
from .operator_c import (
    BatchOmissionResult,
    BatchRecordC,
    KitagawaResult,
    KitagawaScenario,
    StratumC,
    reconcile_count_pairs,
    solve_batch_omission,
    solve_kitagawa_decomposition,
)
from .operator_d import (
    OperatorD1Result,
    OperatorD2Result,
    solve_operator_d1,
    solve_operator_d2,
)
from .sensitivity import (
    GammaSensitivityResult,
    solve_d1_gamma_sensitivity,
    solve_d2_gamma_sensitivity,
    solve_operator_b_gamma_sensitivity,
)
from .audit_runner import evaluate_audit_document, evaluate_audit_file

__version__ = "0.2.0"

__all__ = [
    "__version__",
    "DirectionStatus",
    "IntervalHull",
    "classify_direction",
    "format_fraction_pp",
    "fraction_to_dict",
    "round_fraction_decimal",
    "StratumA",
    "OperatorAResult",
    "solve_operator_a",
    "solve_operator_a_loeo",
    "GroupB",
    "OperatorBResult",
    "SubtotalRecoveryPoint",
    "count_allocations_dp",
    "solve_operator_b",
    "compute_subtotal_recovery_profile",
    "StratumC",
    "KitagawaScenario",
    "KitagawaResult",
    "BatchRecordC",
    "BatchOmissionResult",
    "solve_kitagawa_decomposition",
    "solve_batch_omission",
    "reconcile_count_pairs",
    "OperatorD1Result",
    "OperatorD2Result",
    "solve_operator_d1",
    "solve_operator_d2",
    "GammaSensitivityResult",
    "solve_operator_b_gamma_sensitivity",
    "solve_d1_gamma_sensitivity",
    "solve_d2_gamma_sensitivity",
    "evaluate_audit_document",
    "evaluate_audit_file",
]
