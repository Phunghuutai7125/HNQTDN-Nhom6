from odoo import fields, models


class QlkdAiAudit(models.Model):
    _name = "qlkd.ai.audit"
    _description = "QLKD AI suggestion audit"
    _order = "create_date desc, id desc"

    name = fields.Char(required=True, readonly=True)
    lead_id = fields.Many2one("crm.lead", readonly=True, ondelete="set null")
    user_id = fields.Many2one(
        "res.users",
        string="Người yêu cầu",
        required=True,
        readonly=True,
        default=lambda self: self.env.user,
    )
    task_type = fields.Selection(
        [("opportunity_coach", "Gợi ý chăm sóc cơ hội")],
        string="Loại tác vụ",
        required=True,
        readonly=True,
        default="opportunity_coach",
    )
    model_name = fields.Char(string="Model", required=True, readonly=True)
    state = fields.Selection(
        [
            ("proposed", "Chờ quyết định"),
            ("approved", "Đã duyệt"),
            ("rejected", "Đã từ chối"),
        ],
        string="Kết quả",
        required=True,
        readonly=True,
        default="proposed",
    )
    decided_by = fields.Many2one("res.users", readonly=True)
    decided_at = fields.Datetime(readonly=True)
