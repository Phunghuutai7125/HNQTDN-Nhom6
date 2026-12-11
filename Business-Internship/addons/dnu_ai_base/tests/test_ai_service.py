import os
from unittest.mock import patch

from odoo.addons.base.tests.common import BaseCommon
from odoo.exceptions import UserError
from odoo.tests import tagged


@tagged("post_install", "-at_install")
class TestDnuAiService(BaseCommon):
    def setUp(self):
        super().setUp()
        parameters = self.env["ir.config_parameter"].sudo()
        parameters.set_str("dnu_ai_base.gemini_api_key", "")
        parameters.set_str("nhan_su_ai.gemini_key", "")
        self.service = self.env["dnu.ai.service"]

    def test_missing_api_key_is_reported(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
            with self.assertRaises(UserError):
                self.service._generate_text("system", "prompt")

    def test_json_response_is_decoded(self):
        self.env["ir.config_parameter"].sudo().set_str("dnu_ai_base.gemini_api_key", "test-key")
        response = type("Response", (), {
            "status_code": 200,
            "json": lambda self: {
                "candidates": [{"content": {"parts": [{"text": '{"ok": true}'}]}}],
            },
        })()
        with patch("odoo.addons.dnu_ai_base.models.ai_service.requests.post", return_value=response):
            result = self.service._generate_json("system", "prompt")
        self.assertEqual(result, {"ok": True})

    def test_file_validation_rejects_unsupported_and_oversized_content(self):
        with self.assertRaises(UserError):
            self.service._generate_json_with_file("system", "prompt", b"data", "text/plain")
        with self.assertRaises(UserError):
            self.service._generate_json_with_file(
                "system", "prompt", b"x" * (10 * 1024 * 1024 + 1), "application/pdf"
            )
