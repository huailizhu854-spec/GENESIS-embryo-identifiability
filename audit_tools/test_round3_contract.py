"""Policy tests use synthetic labels only; they do not code any pending paper."""
import copy
import importlib.util
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("round3_contract", ROOT / "scripts/round3_contract.py")
contract = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(contract)


def c_state(source="ready", batch="applicable_missing_inputs", top="applicable_missing_inputs"):
    return {"execution_status": top,
            "submode_status": {"source_reconciliation": source, "batch_decomposition": batch},
            "batches_and_strata": []}


class Round3ContractTests(unittest.TestCase):
    def test_schema_frozen_digest(self):
        contract.verify_schema_lock(ROOT)

    def test_source_only_ready_must_not_make_top_ready(self):
        operator = c_state(top="ready")
        with self.assertRaisesRegex(ValueError, "batch_decomposition"):
            contract.validate_round3_c(operator)

    def test_batch_ready_requires_nonempty_inputs(self):
        operator = c_state(batch="ready", top="ready")
        with self.assertRaisesRegex(ValueError, "anchored strata"):
            contract.validate_round3_c(operator)
        operator["batches_and_strata"] = [{"stratum_id": "synthetic_shape_only"}]
        contract.validate_round3_c(operator)

    def test_unavailable_batch_always_missing_inputs_top(self):
        for state in ("not_applicable", "applicable_missing_inputs"):
            operator = c_state(batch=state)
            before = copy.deepcopy(operator)
            contract.validate_round3_c(operator)
            self.assertEqual(before, operator)

    def test_missing_submode_never_inferred(self):
        with self.assertRaises(ValueError):
            contract.c_submode_states({"execution_status": "ready"})
        with self.assertRaises(ValueError):
            contract.c_submode_states({"submode_status": {"batch_decomposition": "ready"}})

    def test_aggregation_ignores_inconsistent_legacy_top_labels(self):
        documents = [{"operator_inputs": {contract.OPERATOR_C: c_state(top=top)}}
                     for top in ("ready", "applicable_missing_inputs")]
        self.assertEqual(contract.aggregate_c_submode_states(documents), {
            "source_reconciliation": {"ready": 2},
            "batch_decomposition": {"applicable_missing_inputs": 2}})

    def test_exact_pending_set_rejects_replacement_or_rank_drift(self):
        rows = [{"pmcid": pmcid, "shortlist_rank": str(rank), "formal_audit_status": "pending",
                 "evidence_channel": "supplement_xlsx_csv", "in_original_methodology_paper": "False"}
                for pmcid, rank in contract.ROUND3_EXPECTED.items()]
        contract.verify_pending_registry(rows)
        changed = copy.deepcopy(rows)
        changed[0]["shortlist_rank"] = "70"
        with self.assertRaises(ValueError):
            contract.verify_pending_registry(changed)
        with self.assertRaises(ValueError):
            contract.verify_pending_registry(rows[:-1])

    def test_identity_channel_and_external_status_are_locked(self):
        document = {"metadata": {"pmcid": "PMC13627692", "evidence_channel": "supplement_xlsx_csv",
                                 "in_original_methodology_paper": False},
                    "operator_inputs": {contract.OPERATOR_C: c_state()}}
        contract.validate_new_audit_identity_and_c(document)
        document["metadata"]["evidence_channel"] = "body_jats_table_wrap"
        with self.assertRaises(ValueError):
            contract.validate_new_audit_identity_and_c(document)


if __name__ == "__main__":
    unittest.main()
