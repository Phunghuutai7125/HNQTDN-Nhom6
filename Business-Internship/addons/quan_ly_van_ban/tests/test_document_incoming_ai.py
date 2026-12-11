from odoo.addons.base.tests.common import BaseCommon
from odoo.exceptions import UserError
from odoo.tests import tagged


@tagged("post_install", "-at_install")
class TestDocumentIncomingAi(BaseCommon):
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
