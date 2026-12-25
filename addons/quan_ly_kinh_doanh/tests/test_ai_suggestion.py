import os
from unittest.mock import patch

from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestQlkdAiSuggestion(TransactionCase):
    def test_suggestion_is_previewed_and_does_not_change_opportunity(self):
        lead = self.env["crm.lead"].create(
            {
                "name": "Bán hàng thử nghiệm",
                "type": "opportunity",
                "description": "Liên hệ demo@example.test, gọi 0912345678 để trao đổi.",
            }
        )
        action = lead.action_qlkd_open_ai_suggestion()
        wizard = self.env["qlkd.ai.suggestion"].browse(action["res_id"])
        initial = (lead.name, lead.description, lead.stage_id)
        with patch.object(
            type(self.env["dnu.ai.service"]),
            "_get_api_key",
            return_value="test-key",
        ), patch.object(
            type(self.env["dnu.ai.service"]),
            "_get_model",
            return_value="gemini-test",
        ), patch.object(
            type(self.env["dnu.ai.service"]),
            "_generate_json",
            return_value={
                "summary": "Tóm tắt",
                "next_step": "Gọi lại",
                "risks": "Thiếu dữ liệu",
                "questions": "Hỏi nhu cầu",
            },
        ) as generate:
            wizard.action_generate_suggestion()

        self.assertIn("Gọi lại", wizard.suggestion)
        self.assertEqual(wizard.model_name, "gemini-test")
        audit = self.env["qlkd.ai.audit"].sudo().browse(wizard.audit_id)
        self.assertEqual(audit.state, "proposed")
        self.assertEqual(audit.task_type, "opportunity_coach")
        generate.assert_called_once()
        self.assertEqual(generate.call_args.args[1], wizard.prompt_preview)
        self.assertNotIn("demo@example.test", wizard.prompt_preview)
        self.assertNotIn("0912345678", wizard.prompt_preview)
        self.assertEqual((lead.name, lead.description, lead.stage_id), initial)

    def test_default_preview_redacts_email_and_long_numbers(self):
        lead = self.env["crm.lead"].create(
            {
                "name": "Cơ hội thử",
                "type": "opportunity",
                "description": "demo@example.test, số 0912345678",
            }
        )
        wizard = self.env["qlkd.ai.suggestion"].create({"lead_id": lead.id})
        preview = wizard.prompt_preview

        self.assertNotIn("demo@example.test", preview)
        self.assertNotIn("0912345678", preview)
        self.assertIn("[đã ẩn email]", preview)
        self.assertIn("[đã ẩn số]", preview)

    def test_ai_menu_can_open_without_preselected_opportunity(self):
        wizard = self.env["qlkd.ai.suggestion"].create({})

        with self.assertRaisesRegex(UserError, "chọn một cơ hội"):
            wizard.action_generate_suggestion()

    def test_api_key_is_saved_in_shared_ai_configuration(self):
        settings = self.env["res.config.settings"].create(
            {
                "qlkd_gemini_api_key": "test-key",
                "qlkd_gemini_model": "gemini-test",
            }
        )

        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
            settings.execute()
            service = self.env["dnu.ai.service"]
            self.assertEqual(service._get_api_key(), "test-key")
            self.assertEqual(service._get_model(), "gemini-test")

    def test_decision_is_recorded_without_applying_suggestion(self):
        lead = self.env["crm.lead"].create(
            {"name": "Cơ hội duyệt", "type": "opportunity"}
        )
        original_stage = lead.stage_id
        audit = self.env["qlkd.ai.audit"].sudo().create(
            {
                "name": "AI suggestion",
                "lead_id": lead.id,
                "user_id": self.env.user.id,
                "model_name": "gemini-test",
            }
        )
        wizard = self.env["qlkd.ai.suggestion"].create(
            {
                "lead_id": lead.id,
                "prompt_preview": "preview",
                "suggestion": "next step",
                "audit_id": audit.id,
            }
        )

        wizard.action_approve_suggestion()

        self.assertEqual(audit.state, "approved")
        self.assertEqual(audit.decided_by, self.env.user)
        self.assertTrue(audit.decided_at)
        self.assertEqual(lead.stage_id, original_stage)
