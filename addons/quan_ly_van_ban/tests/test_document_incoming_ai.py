from odoo.addons.base.tests.common import BaseCommon
from odoo.exceptions import UserError
from odoo.tests import tagged


@tagged("post_install", "-at_install")
class TestDocumentIncomingAi(BaseCommon):
    def test_incoming_document_cannot_be_processed_without_processor_or_result(self):
        register = self.env["document_register"].search([], limit=1)
        document_type = self.env["document_type"].search([], limit=1)
        if not register or not document_type:
            self.skipTest("Document demo data is required")

        document = self.env["document_incoming"].create({
            "name": "TEST/CORE",
            "register_id": register.id,
            "incoming_number": "900001",
            "document_number": "900001",
            "document_notation": "TEST",
            "received_date": "2026-01-10",
            "issue_date": "2026-01-09",
            "summary": "Tài liệu kiểm thử",
            "document_type_id": document_type.id,
        })

        with self.assertRaisesRegex(UserError, "chưa có người xử lý"):
            document.write({"state": "processed"})

    def test_contract_confirmation_creates_linked_records_once(self):
        customer = self.env["customer"].create({
            "customer_name": "Contract Link Customer",
            "email": "contract-link@example.com",
            "phone": "0910000001",
        })
        contract = self.env["contract"].create({
            "contract_id": "LINK-CONTRACT-1",
            "contract_name": "Linked contract",
            "customer_id": customer.id,
            "start_date": "2026-01-01",
            "end_date": "2026-12-31",
            "state": "draft",
        })
        register = self.env["document_register"].search([], limit=1)
        document_type = self.env["document_type"].search([], limit=1)
        if not register or not document_type:
            self.skipTest("Document demo data is required")

        contract.action_ky_ket_hop_dong()
        contract.action_ky_ket_hop_dong()

        self.assertEqual(contract.state, "active")
        self.assertEqual(
            self.env["project_task"].search_count([
                ("project_task_id", "=", "TASK-LINK-CONTRACT-1"),
            ]),
            1,
        )
        self.assertEqual(
            self.env["document_incoming"].search_count([
                ("document_number", "=", "LINK-CONTRACT-1"),
                ("document_notation", "=", "HĐ-KH"),
            ]),
            1,
        )

    def test_low_feedback_creates_linked_records_once(self):
        customer = self.env["customer"].create({
            "customer_name": "Feedback Link Customer",
            "email": "feedback-link@example.com",
            "phone": "0910000002",
        })
        feedback = self.env["feedback"].create({
            "feedback_id": "LINK-FEEDBACK-1",
            "feedback_name": "Duplicate prevention",
            "customer_id": customer.id,
            "feedback": "Dịch vụ bị gián đoạn.",
            "feedback_date": "2026-01-01 10:00:00",
            "rating": "1",
        })

        feedback._trigger_emergency_workflow()

        self.assertEqual(
            self.env["project_task"].search_count([
                ("project_task_id", "=", f"TASK-SOS-{feedback.id}"),
            ]),
            1,
        )
        self.assertEqual(
            self.env["document_incoming"].search_count([
                ("document_number", "=", f"SOS-{feedback.id}"),
                ("document_notation", "=", "SOS"),
            ]),
            1,
        )

    def test_signer_position_handles_employee_without_work_history(self):
        employee = self.env["nhan_vien"].create({
            "ma_dinh_danh": "AI-NV-NO-HISTORY",
            "ho_ten_dem": "AI",
            "ten": "NhanVien",
        })
        document = self.env["document_outgoing"].new({"signer_id": employee})

        self.assertFalse(document.signer_position)

    def test_analysis_rejects_non_public_documents_before_selecting_a_file(self):
        for security_level in ("internal", "confidential", "ultra_classified", "top_secret"):
            document = self.env["document_incoming"].new({"security_level": security_level})
            wizard = self.env["document.incoming.ai"].new({"document_id": document})

            with self.subTest(security_level=security_level):
                with self.assertRaisesRegex(UserError, "Only public documents can be sent to Gemini"):
                    wizard.action_analyze()

    def test_suggestion_validation_rejects_unknown_categories(self):
        wizard = self.env["document.incoming.ai"].new()
        with self.assertRaises(UserError):
            wizard._validate_suggestions({
                "document_number": "01",
                "document_notation": "TB",
                "issue_date": "2026-01-01",
                "summary": "Test",
                "document_type": "Unknown category",
                "document_field": "",
                "processing_unit": "",
                "priority_level": "normal",
            })

    def test_suggestion_validation_rejects_invalid_date_and_priority(self):
        wizard = self.env["document.incoming.ai"].new()
        base_result = {
            "document_number": "01",
            "document_notation": "TB",
            "issue_date": "2026-13-40",
            "summary": "Test",
            "document_type": "",
            "document_field": "",
            "processing_unit": "",
            "priority_level": "critical",
        }
        with self.assertRaises(UserError):
            wizard._validate_suggestions(base_result)

        base_result["issue_date"] = ""
        with self.assertRaises(UserError):
            wizard._validate_suggestions(base_result)
