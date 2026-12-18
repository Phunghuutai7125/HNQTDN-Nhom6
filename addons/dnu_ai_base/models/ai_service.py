import base64
import json
import os
import random
import re
import time

import requests

from odoo import models
from odoo.exceptions import UserError


GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent"
DEFAULT_MODEL = "gemini-3.5-flash-lite"
SUPPORTED_FILE_TYPES = {
    "application/pdf",
    "image/jpeg",
    "image/png",
    "image/webp",
}
MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_RETRIES = 1
REQUEST_TIMEOUT = (10, 30)


class DnuAiService(models.AbstractModel):
    _name = 'dnu.ai.service'
    _description = 'DNU Gemini AI service'

    def _get_api_key(self):
        parameters = self.env["ir.config_parameter"].sudo()
        return (
            os.environ.get("GEMINI_API_KEY")
            or parameters.get_str("dnu_ai_base.gemini_api_key")
            or parameters.get_str("nhan_su_ai.gemini_key")
        )

    def _get_model(self, model=None):
        parameters = self.env["ir.config_parameter"].sudo()
        model_name = model or parameters.get_str("dnu_ai_base.gemini_model") or DEFAULT_MODEL
        if not isinstance(model_name, str) or not re.fullmatch(r"[A-Za-z0-9._-]{1,100}", model_name):
            raise UserError(self.env._("The configured Gemini model name is invalid."))
        return model_name

    def _generate_content(self, system, parts, json_mode=False, max_output_tokens=2048, model=None):
        api_key = self._get_api_key()
        if not api_key:
            raise UserError(self.env._(
                "Configure GEMINI_API_KEY or the dnu_ai_base.gemini_api_key system parameter."
            ))

        model_name = self._get_model(model)
        for attempt in range(MAX_RETRIES + 1):
            try:
                response = requests.post(
                    GEMINI_URL % model_name,
                    headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
                    json={
                        "systemInstruction": {"parts": [{"text": system}]},
                        "contents": [{"role": "user", "parts": parts}],
                        "generationConfig": {
                            "maxOutputTokens": max_output_tokens,
                            "temperature": 0,
                            **({"responseMimeType": "application/json"} if json_mode else {}),
                        },
                    },
                    timeout=REQUEST_TIMEOUT,
                )
            except requests.Timeout as error:
                raise UserError(self.env._(
                    "Gemini did not respond within the time limit. Please try again."
                )) from error
            except requests.RequestException as error:
                raise UserError(self.env._("Could not connect to Gemini: %s", str(error))) from error

            if not 500 <= response.status_code < 600 or attempt == MAX_RETRIES:
                break
            time.sleep(2**attempt + random.uniform(0, 0.25))

        if response.status_code == 429:
            raise UserError(self.env._("Gemini rate limit reached. Wait and try again."))
        if response.status_code == 503:
            raise UserError(self.env._(
                "Gemini is temporarily unavailable (HTTP 503). Please try again shortly."
            ))
        if response.status_code != 200:
            raise UserError(self.env._("Gemini returned HTTP %s.", response.status_code))
        try:
            payload = response.json()
        except ValueError as error:
            raise UserError(self.env._("Gemini returned an unreadable response.")) from error
        if not isinstance(payload, dict):
            raise UserError(self.env._("Gemini returned an invalid response."))

        candidates = payload.get("candidates") or []
        if not candidates:
            raise UserError(self.env._("Gemini did not return a response. Try a different file or prompt."))
        response_parts = (candidates[0].get("content") or {}).get("parts") or []
        text = "".join(part.get("text", "") for part in response_parts)
        if not text.strip():
            raise UserError(self.env._("Gemini returned an empty response."))
        return text

    def _generate_text(self, system, prompt, max_output_tokens=2048, model=None):
        return self._generate_content(
            system,
            [{"text": prompt}],
            max_output_tokens=max_output_tokens,
            model=model,
        )

    def _generate_json(self, system, prompt, max_output_tokens=2048, model=None):
        text = self._generate_content(
            system,
            [{"text": prompt}],
            json_mode=True,
            max_output_tokens=max_output_tokens,
            model=model,
        )
        try:
            result = json.loads(text)
        except json.JSONDecodeError as error:
            raise UserError(self.env._("Gemini returned invalid JSON.")) from error
        if not isinstance(result, dict):
            raise UserError(self.env._("Gemini JSON response must be an object."))
        return result

    def _file_parts(self, prompt, content, mimetype):
        if mimetype not in SUPPORTED_FILE_TYPES:
            raise UserError(self.env._("Only PDF, JPEG, PNG, and WebP files can be analyzed."))
        if not isinstance(content, bytes) or not content:
            raise UserError(self.env._("The selected attachment is empty or unreadable."))
        if len(content) > MAX_FILE_SIZE:
            raise UserError(self.env._("The selected attachment exceeds the 10 MB limit."))
        return [
            {"text": prompt},
            {
                "inline_data": {
                    "mime_type": mimetype,
                    "data": base64.b64encode(content).decode("ascii"),
                },
            },
        ]

    def _generate_text_with_file(
        self, system, prompt, content, mimetype, max_output_tokens=2048, model=None
    ):
        return self._generate_content(
            system,
            self._file_parts(prompt, content, mimetype),
            max_output_tokens=max_output_tokens,
            model=model,
        )

    def _generate_json_with_file(
        self, system, prompt, content, mimetype, max_output_tokens=2048, model=None
    ):
        text = self._generate_content(
            system,
            self._file_parts(prompt, content, mimetype),
            json_mode=True,
            max_output_tokens=max_output_tokens,
            model=model,
        )
        try:
            result = json.loads(text)
        except json.JSONDecodeError as error:
            raise UserError(self.env._("Gemini returned invalid JSON.")) from error
        if not isinstance(result, dict):
            raise UserError(self.env._("Gemini JSON response must be an object."))
        return result

    def _generate_json_with_attachment(
        self, system, prompt, attachment, max_output_tokens=2048, model=None
    ):
        attachment.ensure_one()
        if attachment.file_size > MAX_FILE_SIZE:
            raise UserError(self.env._("The selected attachment exceeds the 10 MB limit."))
        return self._generate_json_with_file(
            system,
            prompt,
            bytes(attachment.raw),
            attachment.mimetype,
            max_output_tokens=max_output_tokens,
            model=model,
        )
