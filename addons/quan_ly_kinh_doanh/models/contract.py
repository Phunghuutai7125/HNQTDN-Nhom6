from odoo import fields, models


class Contract(models.Model):
    _inherit = "contract"
    _sale_order_unique = models.Constraint(
        "UNIQUE(sale_order_id)",
        "Một đơn bán chỉ được liên kết với một hợp đồng!",
    )

    sale_order_id = fields.Many2one(
        "sale.order",
        string="Đơn bán nguồn",
        ondelete="set null",
        copy=False,
    )

    def action_ky_ket_hop_dong(self):
        result = super().action_ky_ket_hop_dong()
        for contract in self.filtered("sale_order_id"):
            task = self.env["project_task"].sudo().search(
                [("contract_id", "=", contract.id)],
                limit=1,
            )
            if task:
                task.write({"sale_order_id": contract.sale_order_id.id})
        return result
