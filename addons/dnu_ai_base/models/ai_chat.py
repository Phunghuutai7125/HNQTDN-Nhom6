from odoo import api, models
from odoo.exceptions import AccessError, UserError


MAX_QUESTION_LENGTH = 4000


class DnuAiChat(models.AbstractModel):
    _name = "dnu.ai.chat"
    _description = "Shared DNU AI chat"

    @api.model
    def _get_chat_scopes(self):
        return {}

    @api.model
    def _has_chat_scope(self, scope):
        scope_spec = self._get_chat_scopes().get(scope)
        return bool(
            scope_spec
            and any(self.env.user.has_group(group) for group in scope_spec["groups"])
        )

    @api.model
    def _check_chat_scope(self, scope):
        if not self._has_chat_scope(scope):
            raise AccessError(self.env._("You do not have access to this AI assistant."))

    @api.model
    def get_chat_context(self):
        scopes = self._get_chat_scopes()
        return {
            "scopes": [
                {"id": scope, "label": spec["label"]}
                for scope, spec in scopes.items()
                if self._has_chat_scope(scope)
            ],
            "api_configured": bool(self.env["dnu.ai.service"]._get_api_key()),
            "can_configure_api": self.env.user.has_group("base.group_system"),
        }

    @api.model
    def ask(self, question, scope):
        if not isinstance(question, str) or not question.strip():
            raise UserError(self.env._("Enter a question for the AI assistant."))
        question = question.strip()
        if len(question) > MAX_QUESTION_LENGTH:
            raise UserError(self.env._("Keep AI questions under 4,000 characters."))
        if not isinstance(scope, str):
            raise UserError(self.env._("Choose an AI assistant before asking a question."))

        self._check_chat_scope(scope)
        handler = self._get_chat_scopes()[scope]["handler"]
        return getattr(self, handler)(question)

    @api.model
    def test_connection(self):
        if not self.env.user.has_group("base.group_system"):
            raise AccessError(self.env._("Only system administrators can test the Gemini connection."))
        self.env["dnu.ai.service"]._generate_text(
            "Reply with only the word OK.",
            "Connection test",
            max_output_tokens=8,
        )
        return {"message": self.env._("Gemini connection succeeded.")}
