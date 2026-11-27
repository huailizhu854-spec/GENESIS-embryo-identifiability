"""Full regression alignment tests for all 5 Historical Cases against the 17-page Methodology Article."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from embryo_piaudit.historical_recalc import (
    _direct_count_cell,
    recalculate_ajduk_and_yanez_d1,
    recalculate_currie_from_xlsx,
    recalculate_mashiko_from_xlsx,
    recalculate_shibasaki_from_xlsx,
)
from embryo_piaudit.operator_b import GroupB, compute_subtotal_recovery_profile, solve_operator_b
from embryo_piaudit.operator_c import (
    BatchRecordC,
    KitagawaScenario,
    StratumC,
    solve_batch_omission,
    solve_kitagawa_decomposition,
)
from embryo_piaudit.operator_d import solve_operator_d2


def test_missing_or_noninteger_source_counts_never_become_zero() -> None:
    for bad in (None, 1.5, True, -1):
        with pytest.raises(ValueError, match="absent or not a nonnegative integer"):
            _direct_count_cell({(1, 1): bad}, 1, 1)
    with pytest.raises(ValueError, match="absent or not a nonnegative integer"):
        _direct_count_cell({}, 1, 1)
    assert _direct_count_cell({(1, 1): 0}, 1, 1) == 0


def test_historical_case4_ajduk_and_yanez_d1_exact_alignment() -> None:
    res = recalculate_ajduk_and_yanez_d1()
    aj = res["ajduk_2011"]
    assert aj["group1"] == {"n_total": 24, "y_success": 21, "f_failure": 3}
    assert aj["group0"] == {"n_total": 19, "y_success": 6, "f_failure": 13}
    assert aj["enumerated_mask_patterns"] == 56
    assert aj["kappa_id"] == 10
    assert aj["kappa_link"] == 13
    assert aj["kappa_id_witness"]["exact_zero_completion_attainable"] is False

    yn = res["yanez_2016"]
    assert yn["group1"] == {"n_total": 55, "y_success": 39, "f_failure": 16}
    assert yn["group0"] == {"n_total": 55, "y_success": 13, "f_failure": 42}
    assert yn["enumerated_mask_patterns"] == 731
    assert yn["kappa_id"] == 28
    assert yn["kappa_link"] == 37
    assert yn["kappa_id_witness"]["exact_zero_completion_attainable"] is False

    # Arithmetic agreement cannot establish direct PDF ingestion or row accuracy.
    for result in (aj, yn):
        provenance = result["source_provenance"]
        assert provenance["ingestion_mode"] == "pdf_row_level_transcription_verification"
        assert provenance["pdf_parsed_by_this_function"] is False
        assert provenance["source_file_read_this_run"] is False
        assert provenance["row_transcription_verified_against_pdf_in_this_function"] is False
        assert provenance["transcribed_rows"]
    assert aj["source_provenance"]["selected_rows"] == list(range(3, 11))


def test_historical_cases_2_3_5_solver_regression() -> None:
    # Mashiko Operator B
    groups_b = [
        GroupB("1", 5, 3, 12),
        GroupB("0", 9, 3, 9),
        GroupB("other", 51, 32, 108),
    ]
    res_b = solve_operator_b(groups_b, 10).to_dict(digits=2)
    assert res_b["n_feasible_allocations"] == 65
    assert res_b["contrast_hull"]["lower"]["pp_rounded"] == "-13.33"
    assert res_b["contrast_hull"]["upper"]["pp_rounded"] == "+43.33"

    prof = compute_subtotal_recovery_profile(groups_b, 10, recover_group_id="1")
    assert prof["max_residual_width"]["pp_rounded"] == "16.67"
    by_q = {p["subtotal_q"]: p for p in prof["points"]}
    assert (by_q[0]["n_allocations"], by_q[0]["hull"]["lower"]["pp_rounded"], by_q[0]["hull"]["upper"]["pp_rounded"]) == (
        10,
        "+26.67",
        "+43.33",
    )
    assert (by_q[5]["n_allocations"], by_q[5]["hull"]["lower"]["pp_rounded"], by_q[5]["hull"]["upper"]["pp_rounded"]) == (
        6,
        "-3.33",
        "+8.57",
    )
    assert (by_q[10]["n_allocations"], by_q[10]["hull"]["lower"]["pp_rounded"], by_q[10]["hull"]["upper"]["pp_rounded"]) == (
        1,
        "-13.33",
        "-13.33",
    )

    # Mashiko Operator C batch omission
    batches = [
        BatchRecordC("20180720", 0, 11, 7, 38),
        BatchRecordC("20180813", 0, 19, 7, 19),
        BatchRecordC("20180820", 1, 16, 11, 32),
        BatchRecordC("20180910", 1, 19, 13, 40),
    ]
    om = solve_batch_omission(batches, 10).to_dict(digits=2)
    assert om["full_cohort"]["contrast_hull"]["lower"]["pp_rounded"] == "+6.67"
    assert om["full_cohort"]["contrast_hull"]["upper"]["pp_rounded"] == "+33.57"
    assert om["omissions"]["20180720"]["contrast_hull"]["lower"]["pp_rounded"] == "+16.49"
    assert om["omissions"]["20180720"]["contrast_hull"]["upper"]["pp_rounded"] == "+44.43"
    assert om["omissions"]["20180720"]["contrast_hull"]["direction"] == "strictly_positive"
    for other_d in ("20180813", "20180820", "20180910"):
        assert om["omissions"][other_d]["contrast_hull"]["direction"] == "unidentified_spans_zero"

    # Mashiko Operator C Kitagawa (S1 and 3-scenario union)
    s1 = KitagawaScenario(
        "S1",
        (
            StratumC("g1", l0=4, y0=2, c0=12, l1=14, y1=10, c1=24),
            StratumC("g2", l0=8, y0=4, c0=16, l1=8, y1=5, c1=20),
            StratumC("g3", l0=7, y0=3, c0=16, l1=10, y1=8, c1=20),
            StratumC("g4", l0=11, y0=5, c0=13, l1=3, y1=1, c1=8),
        ),
    )
    alt0 = KitagawaScenario(
        "alt0",
        (
            StratumC("g1", l0=5, y0=3, c0=12, l1=14, y1=10, c1=24),
            StratumC("g2", l0=7, y0=3, c0=16, l1=8, y1=5, c1=20),
            StratumC("g3", l0=7, y0=3, c0=16, l1=10, y1=8, c1=20),
            StratumC("g4", l0=11, y0=5, c0=13, l1=3, y1=1, c1=8),
        ),
    )
    alt1 = KitagawaScenario(
        "alt1",
        (
            StratumC("g1", l0=4, y0=2, c0=12, l1=15, y1=11, c1=24),
            StratumC("g2", l0=8, y0=4, c0=16, l1=7, y1=4, c1=20),
            StratumC("g3", l0=7, y0=3, c0=16, l1=10, y1=8, c1=20),
            StratumC("g4", l0=11, y0=5, c0=13, l1=3, y1=1, c1=8),
        ),
    )
    ks1 = solve_kitagawa_decomposition([s1], 10, method="milp").to_dict(digits=2)
    assert ks1["linked_only"]["W_C"]["pp_rounded"] == "+15.71"
    assert ks1["linked_only"]["Q_C"]["pp_rounded"] == "+6.20"
    assert ks1["linked_only"]["Delta_C"]["pp_rounded"] == "+21.90"
    assert (ks1["within_stratum_W_hull"]["lower"]["pp_rounded"], ks1["within_stratum_W_hull"]["upper"]["pp_rounded"]) == (
        "+0.22",
        "+32.07",
    )
    assert (ks1["composition_Q_hull"]["lower"]["pp_rounded"], ks1["composition_Q_hull"]["upper"]["pp_rounded"]) == (
        "-0.77",
        "+14.34",
    )
    assert (ks1["total_Delta_hull"]["lower"]["pp_rounded"], ks1["total_Delta_hull"]["upper"]["pp_rounded"]) == (
        "+6.67",
        "+33.57",
    )

    kun = solve_kitagawa_decomposition([s1, alt0, alt1], 10, method="milp").to_dict(digits=2)
    assert kun["total_allocations_across_scenarios"] == 58320
    assert (kun["within_stratum_W_hull"]["lower"]["pp_rounded"], kun["within_stratum_W_hull"]["upper"]["pp_rounded"]) == (
        "-0.36",
        "+32.12",
    )
    assert (kun["composition_Q_hull"]["lower"]["pp_rounded"], kun["composition_Q_hull"]["upper"]["pp_rounded"]) == (
        "-0.77",
        "+15.38",
    )
    assert (kun["total_Delta_hull"]["lower"]["pp_rounded"], kun["total_Delta_hull"]["upper"]["pp_rounded"]) == (
        "+6.67",
        "+33.57",
    )

    # Currie Operator D2 (3 rules)
    r1 = solve_operator_d2(S_pos=80, F_neg=76, a_known_pheno_pos_in_S=28, u_unknown_in_S=7).to_dict(digits=2)
    r2 = solve_operator_d2(S_pos=80, F_neg=76, a_known_pheno_pos_in_S=28, u_unknown_in_S=8).to_dict(digits=2)
    r3 = solve_operator_d2(S_pos=80, F_neg=76, a_known_pheno_pos_in_S=9, u_unknown_in_S=8).to_dict(digits=2)
    assert (r1["contrast_hull"]["lower"]["pp_rounded"], r1["contrast_hull"]["upper"]["pp_rounded"]) == ("-73.08", "+62.81")
    assert (r2["contrast_hull"]["lower"]["pp_rounded"], r2["contrast_hull"]["upper"]["pp_rounded"]) == ("-73.08", "+63.33")
    assert (r3["contrast_hull"]["lower"]["pp_rounded"], r3["contrast_hull"]["upper"]["pp_rounded"]) == ("-89.41", "+54.68")


def test_raw_xlsx_end_to_end_recalculation_if_configured() -> None:
    shib_p = os.environ.get("GENESIS_SHIBASAKI_XLSX")
    mash_p = os.environ.get("GENESIS_MASHIKO_XLSX")
    curr_p = os.environ.get("GENESIS_CURRIE_XLSX")
    if not (shib_p and mash_p and curr_p):
        pytest.skip(
            "Raw XLSX replay requires GENESIS_SHIBASAKI_XLSX, "
            "GENESIS_MASHIKO_XLSX and GENESIS_CURRIE_XLSX; "
            "unconfigured source access is not a passed replay."
        )
    assert Path(shib_p).is_file() and Path(mash_p).is_file() and Path(curr_p).is_file()

    s = recalculate_shibasaki_from_xlsx(shib_p)
    assert s["pooled"]["group1_totals"] == {"N": 503, "M": 368, "B": 77}
    assert s["pooled"]["group0_totals"] == {"N": 606, "M": 566, "B": 359}
    assert s["pooled"]["group1_overlap_bounds"] == [31, 77]
    assert s["pooled"]["group0_overlap_bounds"] == [319, 359]
    assert s["pooled"]["group1_rate_pct"]["lower"]["pp_rounded"] == "8.42"
    assert s["pooled"]["group1_rate_pct"]["upper"]["pp_rounded"] == "20.92"
    assert s["pooled"]["group0_rate_pct"]["lower"]["pp_rounded"] == "56.36"
    assert s["pooled"]["group0_rate_pct"]["upper"]["pp_rounded"] == "63.43"
    assert s["pooled"]["contrast_hull"]["lower"]["pp_rounded"] == "-55.00"
    assert s["pooled"]["contrast_hull"]["upper"]["pp_rounded"] == "-35.44"
    neg_exps = [e for e in s["per_experiment"] if e["direction"] == "strictly_negative"]
    assert len(neg_exps) == 23
    exp16 = next(e for e in s["per_experiment"] if e["experiment_id"] == "exp_16")
    assert (exp16["lower_pp_rounded"], exp16["upper_pp_rounded"]) == ("-22.22", "+11.11")
    assert (s["loeo_envelope"]["lower"]["pp_rounded"], s["loeo_envelope"]["upper"]["pp_rounded"]) == (
        "-55.91",
        "-33.74",
    )

    m = recalculate_mashiko_from_xlsx(mash_p)
    assert m["source_provenance"]["recorded_blastocysts"] == 194
    assert m["operator_B"]["n_feasible_allocations"] == 65
    assert m["operator_C_kitagawa_union_3_scenarios"]["total_allocations_across_scenarios"] == 58320
    assert m["operator_C_source_reconciliation"]["n_discrepant"] == 4

    c = recalculate_currie_from_xlsx(curr_p)
    assert c["source_provenance"]["S_pos"] == 80
    assert c["source_provenance"]["F_neg"] == 76
    assert c["published_broad_variant"]["contrast_hull"]["upper"]["pp_rounded"] == "+62.81"
    assert c["measurements_required_in_both_cells"]["contrast_hull"]["upper"]["pp_rounded"] == "+63.33"
    assert c["any_measured_nucleus_lt_10um"]["contrast_hull"]["lower"]["pp_rounded"] == "-89.41"
