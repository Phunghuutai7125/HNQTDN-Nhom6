from unittest.mock import patch

from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, tagged
from odoo.tests.common import new_test_user


@tagged("post_install", "-at_install")
class TestHRAiChat(TransactionCase):
    def test_shared_chat_routes_hr_questions_to_the_existing_local_query(self):
        user = new_test_user(
            self.env,
            "ai-chat-hr-user",
            groups="nhan_su.group_nhan_su_user",
        )
        with patch(
            "odoo.addons.dnu_ai_base.models.ai_service.DnuAiService._generate_json",
            return_value={"hop_le": False, "ghi_chu": "Câu hỏi thử nghiệm"},
        ):
            result = self.env["dnu.ai.chat"].with_user(user).ask(
                "Tìm nhân sự mẫu",
                "hr",
            )

        self.assertEqual(result["answer"], "Câu hỏi thử nghiệm")
        self.assertEqual(result["query"], "")

    def test_shared_chat_rejects_users_without_hr_access(self):
        user = new_test_user(self.env, "ai-chat-no-hr", groups="base.group_user")

        with self.assertRaises(AccessError):
            self.env["dnu.ai.chat"].with_user(user).ask("Tìm nhân sự", "hr")
