from odoo import api, models


class DnuAiChat(models.AbstractModel):
    _inherit = "dnu.ai.chat"

    @api.model
    def _get_chat_scopes(self):
        scopes = super()._get_chat_scopes()
        scopes["hr"] = {
            "label": self.env._("Nhân sự"),
            "groups": (
                "nhan_su.group_nhan_su_user",
                "nhan_su.group_nhan_su_manager",
            ),
            "handler": "_ask_hr",
        }
        return scopes

    @api.model
    def _ask_hr(self, question):
        wizard = self.env["nhan_su_ai_hoi"].create({"cau_hoi": question})
        wizard.action_hoi()
        return {
            "answer": wizard.tra_loi,
            "query": wizard.truy_van,
        }
