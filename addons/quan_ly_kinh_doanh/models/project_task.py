from odoo import fields, models


class ProjectTask(models.Model):
    _inherit = "project_task"

    sale_order_id = fields.Many2one(
        "sale.order",
        string="Đơn bán",
        ondelete="set null",
        copy=False,
    )
