"""Automated execution of ready operators directly from GENESIS v2.0.0 .audit.json files."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .operator_a import StratumA, solve_operator_a, solve_operator_a_loeo
from .operator_b import GroupB, compute_subtotal_recovery_profile, solve_operator_b
from .operator_c import (
    BatchRecordC,
    KitagawaScenario,
    StratumC,
    solve_batch_omission,
    solve_kitagawa_decomposition,
)
from .operator_d import solve_operator_d1, solve_operator_d2
from .sensitivity import solve_d1_gamma_sensitivity


def evaluate_audit_document(
    document: dict[str, Any], *, digits: int = 2
) -> dict[str, Any]:
    """Run all executable (ready) operators in a validated GENESIS .audit.json document."""
    meta = document.get("metadata", {})
    pmcid = meta.get("pmcid") or document.get("paper_id")
    op_in = document.get("operator_inputs", {})
    outputs: dict[str, Any] = {
        "paper_id": document.get("paper_id"),
        "pmcid": pmcid,
        "primary_claim_direction": meta.get("primary_claim_direction"),
        "operators": {},
    }

    # 1. Operator A
    op_a = op_in.get("operator_A_unpaired_margins", {})
    if op_a.get("execution_status") == "ready" and op_a.get("strata"):
        strata_a = [
            StratumA(
                stratum_id=str(s["stratum_id"]),
                group=str(s["group"]),
                N=int(s["N"]),
                M=int(s["M"]),
                B=int(s["B"]),
                experiment_id=str(s["experiment_id"])
                if s.get("experiment_id") is not None
                else None,
                subtype_id=str(s["subtype_id"])
                if s.get("subtype_id") is not None
                else None,
            )
            for s in op_a["strata"]
        ]
        has_exp = any(s.experiment_id is not None for s in strata_a)
        outputs["operators"]["A"] = (
            solve_operator_a_loeo(strata_a, digits=digits)
            if has_exp
            else solve_operator_a(strata_a).to_dict(digits=digits)
        )
    else:
        outputs["operators"]["A"] = {
            "execution_status": op_a.get("execution_status"),
            "executed": False,
        }

    # 2. Operator B
    op_b = op_in.get("operator_B_unlinked_failures", {})
    if (
        op_b.get("execution_status") == "ready"
        and op_b.get("H_unlinked_known_failures") is not None
        and len(op_b.get("groups", [])) >= 2
    ):
        H_b = int(op_b["H_unlinked_known_failures"])
        groups_b = [
            GroupB(
                group_id=str(g["group_id"]),
                l_linked=int(g["l_linked"]),
                y_success=int(g["y_success"]),
                c_unlinked_capacity=int(g["c_unlinked_capacity"]),
            )
            for g in op_b["groups"]
        ]
        gids = [g.group_id for g in groups_b]
        f1 = "1" if "1" in gids else gids[0]
        f0 = "0" if "0" in gids else gids[1]
        res_b = solve_operator_b(groups_b, H_b, focal_group_1=f1, focal_group_0=f0)
        b_dict = res_b.to_dict(digits=digits)
        if res_b.feasible and res_b.defined:
            b_dict["subtotal_recovery_profile"] = compute_subtotal_recovery_profile(
                groups_b, H_b, recover_group_id=f1, focal_group_1=f1, focal_group_0=f0, digits=digits
            )
        outputs["operators"]["B"] = b_dict
    else:
        outputs["operators"]["B"] = {
            "execution_status": op_b.get("execution_status"),
            "executed": False,
        }

    # 3. Operator C (Kitagawa batch decomposition when batches_and_strata carries executable inputs)
    op_c = op_in.get("operator_C_batch_and_reconciliation", {})
    submode_c = op_c.get("submode_status", {})
    c_records = op_c.get("batches_and_strata", [])
    if c_records and submode_c.get("batch_decomposition") == "ready":
        # Schema v2.0.0 does not have a top-level C failure-total field. Only an
        # explicitly scoped complete reported table is executable through this
        # adapter. A missing field is never treated as an observed zero.
        scope = "".join(op_c.get("reason", "").split())
        if "H=0" not in scope:
            raise ValueError("Ready C audit needs an explicit H=0 complete-table scope; unresolved-failure C requires separately anchored solver inputs")
        if any(row.get(key, 0) != 0 for row in c_records for key in ("c0", "c1", "d_capacity")):
            raise ValueError("Nonzero C capacities cannot be combined with the complete-table H=0 adapter")
        H_c = 0  # Declared analysis restriction, not a count inferred from silence.
        strata_c: list[StratumC] = []
        batches_c: list[BatchRecordC] = []
        for row in c_records:
            if all(k in row for k in ("stratum_id", "l0", "y0", "l1", "y1")):
                strata_c.append(
                    StratumC(
                        stratum_id=str(row["stratum_id"]),
                        l0=int(row["l0"]),
                        y0=int(row["y0"]),
                        c0=int(row.get("c0", 0)),
                        l1=int(row["l1"]),
                        y1=int(row["y1"]),
                        c1=int(row.get("c1", 0)),
                    )
                )
            elif all(k in row for k in ("batch_id", "period", "l_linked", "y_success")):
                batches_c.append(
                    BatchRecordC(
                        batch_id=str(row["batch_id"]),
                        period=int(row["period"]),
                        l_linked=int(row["l_linked"]),
                        y_success=int(row["y_success"]),
                        d_capacity=int(row.get("d_capacity", 0)),
                    )
                )
        c_out: dict[str, Any] = {
            "executed": False,
            "submode_status": submode_c,
            "completion_scope": "Explicit H=0 analysis of the complete reported table; no assertion of zero unreported outcomes in the entire study.",
        }
        if strata_c:
            scen = KitagawaScenario(
                scenario_id="primary",
                strata=tuple(strata_c),
                external_capacity=0,
            )
            res_k = solve_kitagawa_decomposition(
                [scen], H_c, method="dp", restrict_to_defined_denominators=True, digits=digits
            )
            c_out["kitagawa"] = res_k.to_dict(digits=digits)
            c_out["executed"] = True
        if batches_c:
            res_bo = solve_batch_omission(batches_c, H_c)
            c_out["batch_omission"] = res_bo.to_dict(digits=digits)
            c_out["executed"] = True
        outputs["operators"]["C"] = c_out
    else:
        outputs["operators"]["C"] = {
            "execution_status": op_c.get("execution_status"),
            "submode_status": submode_c,
            "kitagawa_executed": False,
        }

    # 4. Operator D (D1_masking and/or D2_missing_phenotype)
    op_d = op_in.get("operator_D_selection_and_missing_phenotype", {})
    d_sub = op_d.get("submode")
    d_out: dict[str, Any] = {
        "execution_status": op_d.get("execution_status"),
        "submode": d_sub,
        "meta_analysis_eligibility": op_d.get("meta_analysis_eligibility"),
    }
    if op_d.get("execution_status") == "ready":
        if d_sub in ("D1_masking", "both") and len(op_d.get("D1_arms", [])) == 2:
            arms = op_d["D1_arms"]
            # Identify intervention vs control role, as well as group_id "1" vs "0"
            by_role = {a["group_role"]: a for a in arms}
            arm_int = by_role["intervention"]
            arm_ctl = by_role["control"]
            res_d1 = solve_operator_d1(
                n1=int(arm_int["n_total"]),
                y1=int(arm_int["y_success"]),
                n0=int(arm_ctl["n_total"]),
                y0=int(arm_ctl["y_success"]),
                digits=digits,
            )
            d1_dict = res_d1.to_dict(digits=digits)
            d1_dict["intervention_label"] = arm_int.get("group_label")
            d1_dict["control_label"] = arm_ctl.get("group_label")
            d1_dict["unit"] = arm_int.get("unit") or op_d.get("unit")
            d1_dict["endpoint"] = arm_int.get("endpoint")
            if res_d1.kappa_id is not None and res_d1.kappa_id_witness is not None:
                aud_in = res_d1.kappa_id_witness["auditor_inputs"]
                d1_dict["gamma_sensitivity_at_kappa_id"] = solve_d1_gamma_sensitivity(
                    y1=aud_in["y1"],
                    l1=aud_in["l1"],
                    y0=aud_in["y0"],
                    l0=aud_in["l0"],
                    H=aud_in["H"],
                    gamma="inf",
                ).to_dict(digits=digits)
            d_out["D1"] = d1_dict

        d2_c = op_d.get("D2_counts", {})
        if (
            d_sub in ("D2_missing_phenotype", "both")
            and d2_c.get("S_pos") is not None
            and d2_c.get("F_neg") is not None
        ):
            known_f = d2_c.get("known_in_F") or {}
            res_d2 = solve_operator_d2(
                S_pos=int(d2_c["S_pos"]),
                F_neg=int(d2_c["F_neg"]),
                a_known_pheno_pos_in_S=int(d2_c["a_known_pheno_pos_in_S"]),
                u_unknown_in_S=int(d2_c["u_unknown_in_S"]),
                known_pheno_pos_in_F=int(known_f.get("known_pheno_pos_in_F", 0)),
                known_pheno_neg_in_F=int(known_f.get("known_pheno_neg_in_F", 0)),
                restrict_to_defined_denominators=True,
            )
            d_out["D2"] = res_d2.to_dict(digits=digits)
            if op_d.get("D2_additional_rules"):
                extra_rules: dict[str, Any] = {}
                for rname, rcfg in op_d["D2_additional_rules"].items():
                    kf = rcfg.get("known_in_F") or {}
                    extra_rules[rname] = solve_operator_d2(
                        S_pos=int(rcfg["S_pos"]),
                        F_neg=int(rcfg["F_neg"]),
                        a_known_pheno_pos_in_S=int(rcfg["a_known_pheno_pos_in_S"]),
                        u_unknown_in_S=int(rcfg["u_unknown_in_S"]),
                        known_pheno_pos_in_F=int(kf.get("known_pheno_pos_in_F", 0)),
                        known_pheno_neg_in_F=int(kf.get("known_pheno_neg_in_F", 0)),
                        restrict_to_defined_denominators=True,
                    ).to_dict(digits=digits)
                d_out["D2_additional_rules"] = extra_rules

    outputs["operators"]["D"] = d_out
    return outputs


def evaluate_audit_file(path: str | Path, *, digits: int = 2) -> dict[str, Any]:
    """Load a GENESIS .audit.json file and run all ready operators."""
    p = Path(path)
    doc = json.loads(p.read_text(encoding="utf-8"))
    return evaluate_audit_document(doc, digits=digits)
