from odoo import api, models


class DnuAiChat(models.AbstractModel):
    _inherit = "dnu.ai.chat"

    @api.model
    def _get_chat_scopes(self):
        scopes = super()._get_chat_scopes()
        scopes["customer"] = {
            "label": self.env._("Khách hàng"),
            "groups": (
                "quan_ly_khach_hang.group_qlkh_user",
                "quan_ly_khach_hang.group_qlkh_manager",
            ),
            "handler": "_ask_customer",
        }
        return scopes

    @api.model
    def _ask_customer(self, question):
        wizard = self.env["customer.ai.query"].create({"question": question})
        wizard.action_ask()
        return {
            "answer": wizard.answer,
            "query": wizard.generated_domain,
        }
