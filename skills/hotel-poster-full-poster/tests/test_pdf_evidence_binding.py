"""Source evidence survives relocation, never changes to source facts."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from verify_pdf_content import evidence_binding_errors, plan_evidence_errors


class PdfEvidenceBindingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.pdf = Path(self.temp.name) / "relocated.pdf"
        self.pdf.write_bytes(b"source PDF bytes")
        self.contract = {"pdf_claims": [
            {"id": "p1", "text": "PDF original", "page": 1, "bbox": [1, 2, 3, 4]}
        ]}
        self.report = {
            "source_pdf": "/old/missing.pdf",
            "source_pdf_sha256": hashlib.sha256(self.pdf.read_bytes()).hexdigest(),
            "content_contract": "/old/contract.json",
            "content_contract_sha256": "old-effective-content",
            "claims": [{**self.contract["pdf_claims"][0], "layout_match": True,
                        "raw_match": True, "rendered_page_exists": True}],
        }

    def check(self):
        return evidence_binding_errors(self.report, self.pdf, self.contract)

    def test_moved_pdf_and_contract_reuse_existing_report(self):
        self.assertEqual(self.check(), [])

    def test_effective_user_changes_in_both_themes_preserve_source_evidence(self):
        for theme in ("standard", "oriental"):
            with self.subTest(theme=theme):
                self.contract.update(theme=theme, hero={"price": "new user price"},
                                     rooms=[{"id": "second", "layout": "stack"}])
                self.assertEqual(self.check(), [])

    def test_changed_pdf_at_same_path_fails(self):
        self.report["source_pdf"] = str(self.pdf)
        self.pdf.write_bytes(b"different bytes")
        self.assertTrue(self.check())

    def test_missing_pdf_fails(self):
        self.pdf.unlink()
        self.assertTrue(self.check())

    def test_missing_hash_fails(self):
        del self.report["source_pdf_sha256"]
        self.assertTrue(self.check())

    def test_each_changed_claim_field_fails(self):
        for field, value in (("id", "p2"), ("text", "new"), ("page", 2),
                             ("bbox", [2, 3, 4, 5])):
            with self.subTest(field=field):
                changed = copy.deepcopy(self.contract)
                changed["pdf_claims"][0][field] = value
                self.assertTrue(evidence_binding_errors(self.report, self.pdf, changed))

    def test_missing_or_added_claim_fails(self):
        for claims in ([], self.contract["pdf_claims"] * 2):
            self.assertTrue(evidence_binding_errors(self.report, self.pdf, {"pdf_claims": claims}))

    def test_old_report_without_proven_claims_fails(self):
        self.report.pop("claims")
        self.assertTrue(self.check())

    def test_each_failed_proof_channel_fails(self):
        for field in ("layout_match", "raw_match", "rendered_page_exists"):
            with self.subTest(field=field):
                report = copy.deepcopy(self.report)
                report["claims"][0][field] = False
                self.assertTrue(evidence_binding_errors(report, self.pdf, self.contract))

    def test_plan_report_guards_and_changed_source(self):
        report_path = Path(self.temp.name) / "report.json"
        contract_path = Path(self.temp.name) / "contract.json"
        self.report["status"] = "passed"
        report_path.write_text(json.dumps(self.report))
        contract_path.write_text(json.dumps(self.contract))
        plan = {"source_wireframe": str(self.pdf), "content_contract": str(contract_path),
                "pdf_content_evidence": {"report": str(report_path), "status": "passed",
                    "report_sha256": hashlib.sha256(report_path.read_bytes()).hexdigest()}}
        self.assertEqual(plan_evidence_errors(plan), [])
        for status in ("failed", None):
            changed = copy.deepcopy(plan)
            changed["pdf_content_evidence"]["status"] = status
            self.assertTrue(plan_evidence_errors(changed))
        changed = copy.deepcopy(plan)
        changed["pdf_content_evidence"]["report_sha256"] = "stale"
        self.assertTrue(plan_evidence_errors(changed))
        self.pdf.write_bytes(b"changed after freeze")
        self.assertTrue(plan_evidence_errors(plan))

    def test_missing_report_blocks_and_non_pdf_is_unaffected(self):
        self.assertTrue(plan_evidence_errors({"source_wireframe": str(self.pdf)}))
        self.assertEqual(plan_evidence_errors({"source_wireframe": "wireframe.xlsx"}), [])


if __name__ == "__main__":
    unittest.main()
