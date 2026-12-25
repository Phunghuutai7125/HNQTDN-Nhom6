from odoo import models


class CrmLead(models.Model):
    _inherit = "crm.lead"

    def action_qlkd_open_ai_suggestion(self):
        self.ensure_one()
        self.check_access("write")
        wizard = self.env["qlkd.ai.suggestion"].create({"lead_id": self.id})
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("AI gợi ý chăm sóc cơ hội"),
            "res_model": "qlkd.ai.suggestion",
            "res_id": wizard.id,
            "view_mode": "form",
            "target": "new",
        }
