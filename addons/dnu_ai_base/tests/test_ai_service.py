import os
from unittest.mock import patch

import requests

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

    def test_temporary_gemini_503_is_retried(self):
        self.env["ir.config_parameter"].sudo().set_str("dnu_ai_base.gemini_api_key", "test-key")
        unavailable = type("Response", (), {"status_code": 503})()
        success = type("Response", (), {
            "status_code": 200,
            "json": lambda self: {
                "candidates": [{"content": {"parts": [{"text": "OK"}]}}],
            },
        })()
        with (
            patch(
                "odoo.addons.dnu_ai_base.models.ai_service.requests.post",
                side_effect=[unavailable, success],
            ) as post,
            patch("odoo.addons.dnu_ai_base.models.ai_service.time.sleep") as sleep,
            patch("odoo.addons.dnu_ai_base.models.ai_service.random.uniform", return_value=0),
        ):
            result = self.service._generate_text("system", "prompt")
        self.assertEqual(result, "OK")
        self.assertEqual(post.call_count, 2)
        sleep.assert_called_once_with(1)

    def test_persistent_gemini_503_reports_temporary_unavailability(self):
        self.env["ir.config_parameter"].sudo().set_str("dnu_ai_base.gemini_api_key", "test-key")
        unavailable = type("Response", (), {"status_code": 503})()
        with (
            patch(
                "odoo.addons.dnu_ai_base.models.ai_service.requests.post",
                return_value=unavailable,
            ) as post,
            patch("odoo.addons.dnu_ai_base.models.ai_service.time.sleep"),
            patch("odoo.addons.dnu_ai_base.models.ai_service.random.uniform", return_value=0),
        ):
            with self.assertRaisesRegex(UserError, "temporarily unavailable"):
                self.service._generate_text("system", "prompt")
        self.assertEqual(post.call_count, 2)

    def test_gemini_timeout_is_reported(self):
        self.env["ir.config_parameter"].sudo().set_str("dnu_ai_base.gemini_api_key", "test-key")
        with patch(
            "odoo.addons.dnu_ai_base.models.ai_service.requests.post",
            side_effect=requests.Timeout,
        ):
            with self.assertRaisesRegex(UserError, "did not respond within the time limit"):
                self.service._generate_text("system", "prompt")

    def test_file_validation_rejects_unsupported_and_oversized_content(self):
        with self.assertRaises(UserError):
            self.service._generate_json_with_file("system", "prompt", b"data", "text/plain")
        with self.assertRaises(UserError):
            self.service._generate_json_with_file(
                "system", "prompt", b"x" * (10 * 1024 * 1024 + 1), "application/pdf"
            )
