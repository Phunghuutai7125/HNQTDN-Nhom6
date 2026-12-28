from odoo import api, fields, models


class Customer(models.Model):
    _inherit = "customer"

    qlkd_standard_lead_ids = fields.One2many(
        "crm.lead",
        "qlkd_customer_id",
        string="Cơ hội CRM",
    )
    qlkd_standard_order_ids = fields.One2many(
        "sale.order",
        "qlkd_customer_id",
        string="Báo giá và đơn hàng",
    )

    @api.depends("sale_order_ids", "qlkd_standard_order_ids")
    def _compute_total_amount(self):
        return super()._compute_total_amount()

    @api.depends("sale_order_ids", "qlkd_standard_order_ids")
    def _compute_total_sale_orders(self):
        return super()._compute_total_sale_orders()
