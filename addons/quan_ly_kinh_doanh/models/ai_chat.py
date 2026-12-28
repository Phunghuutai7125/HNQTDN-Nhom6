from odoo import api, models
from odoo.exceptions import UserError


class DnuAiChat(models.AbstractModel):
    _inherit = "dnu.ai.chat"

    @api.model
    def _get_chat_scopes(self):
        scopes = super()._get_chat_scopes()
        scopes["business"] = {
            "label": self.env._("Kinh doanh"),
            "groups": (
                "sales_team.group_sale_salesman",
                "sales_team.group_sale_manager",
                "base.group_system",
            ),
            "handler": "_ask_business",
        }
        return scopes

    @api.model
    def _ask_business(self, question):
        wizard = self.env["qlkd.ai.query"].create({"question": question})
        wizard.action_ask()
        return {
            "answer": wizard.answer,
            "query": wizard.generated_domain,
        }

    @api.model
    def get_coaching_leads(self):
        self._check_chat_scope("business")
        leads = self.env["crm.lead"].search(
            [("type", "=", "opportunity"), ("active", "=", True)],
            order="write_date desc, id desc",
            limit=100,
        )
        return [{"id": lead.id, "name": lead.display_name} for lead in leads]

    @api.model
    def prepare_coaching(self, lead_id):
        self._check_chat_scope("business")
        if type(lead_id) is not int or lead_id < 1:
            raise UserError(self.env._("Choose a valid business opportunity."))
        lead = self.env["crm.lead"].browse(lead_id).exists()
        if not lead:
            raise UserError(self.env._("The selected opportunity no longer exists."))
        lead.ensure_one()
        lead.check_access("write")
        wizard = self.env["qlkd.ai.suggestion"].create({"lead_id": lead.id})
        return {
            "wizard_id": wizard.id,
            "lead_name": lead.display_name,
            "prompt_preview": wizard.prompt_preview,
        }

    @api.model
    def send_coaching(self, wizard_id, prompt_preview):
        self._check_chat_scope("business")
        if type(wizard_id) is not int or wizard_id < 1:
            raise UserError(self.env._("The AI coaching preview is invalid."))
        if not isinstance(prompt_preview, str):
            raise UserError(self.env._("Review the AI coaching preview before sending it."))
        wizard = self.env["qlkd.ai.suggestion"].browse(wizard_id).exists()
        if not wizard:
            raise UserError(self.env._("The AI coaching preview has expired. Create it again."))
        wizard.ensure_one()
        wizard.write({"prompt_preview": prompt_preview})
        wizard.action_generate_suggestion()
        return {
            "wizard_id": wizard.id,
            "answer": wizard.suggestion,
        }

    @api.model
    def decide_coaching(self, wizard_id, decision):
        self._check_chat_scope("business")
        if type(wizard_id) is not int or wizard_id < 1:
            raise UserError(self.env._("The AI coaching decision is invalid."))
        wizard = self.env["qlkd.ai.suggestion"].browse(wizard_id).exists()
        if not wizard:
            raise UserError(self.env._("The AI coaching suggestion has expired."))
        wizard.ensure_one()
        if decision == "approved":
            wizard.action_approve_suggestion()
        elif decision == "rejected":
            wizard.action_reject_suggestion()
        else:
            raise UserError(self.env._("Choose whether to accept or reject the suggestion."))
        return {"decision": decision}
