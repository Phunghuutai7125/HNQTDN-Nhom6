from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError


class SaleOrder(models.Model):
    _inherit = "sale.order"
    _qlkd_legacy_id_unique = models.Constraint(
        "UNIQUE(qlkd_legacy_id)",
        "Mã giao dịch legacy đã được liên kết với một đơn hàng chuẩn!",
    )

    qlkd_customer_id = fields.Many2one(
        "customer",
        string="Khách hàng QLKH",
        ondelete="set null",
        index=True,
        groups="base.group_system,quan_ly_khach_hang.group_qlkh_user,quan_ly_khach_hang.group_qlkh_manager",
    )
    qlkd_legacy_id = fields.Char(
        "Mã giao dịch legacy",
        copy=False,
        index=True,
    )
    contract_ids = fields.One2many(
        "contract",
        "sale_order_id",
        string="Hợp đồng",
        groups="base.group_system,quan_ly_khach_hang.group_qlkh_user,quan_ly_khach_hang.group_qlkh_manager",
    )

    @api.model_create_multi
    def create(self, vals_list):
        can_set_customer = (
            self.env.su
            or self.env.user.has_group("base.group_system")
            or self.env.user.has_group("quan_ly_khach_hang.group_qlkh_user")
            or self.env.user.has_group("quan_ly_khach_hang.group_qlkh_manager")
        )
        linked_customers = []
        for vals in vals_list:
            customer_id = vals.get("qlkd_customer_id")
            if customer_id:
                customer = self.env["customer"].sudo().browse(customer_id).exists()
                if not customer:
                    raise UserError(self.env._("The selected QLKH customer no longer exists."))
                if customer and customer.partner_id and not vals.get("partner_id"):
                    vals["partner_id"] = customer.partner_id.id
            elif vals.get("partner_id"):
                customer = self.env["customer"].sudo().search(
                    [("partner_id", "=", vals["partner_id"])],
                    limit=1,
                )
                if customer:
                    vals["qlkd_customer_id"] = customer.id
            linked_customers.append(vals.get("qlkd_customer_id"))
            if not can_set_customer:
                vals.pop("qlkd_customer_id", None)
        orders = super().create(vals_list)
        if not can_set_customer:
            for order, customer_id in zip(orders, linked_customers):
                if customer_id:
                    order.sudo().write({"qlkd_customer_id": customer_id})
        return orders

    def write(self, vals):
        vals = dict(vals)
        can_set_customer = (
            self.env.su
            or self.env.user.has_group("base.group_system")
            or self.env.user.has_group("quan_ly_khach_hang.group_qlkh_user")
            or self.env.user.has_group("quan_ly_khach_hang.group_qlkh_manager")
        )
        customer_id = vals.get("qlkd_customer_id")
        if "qlkd_customer_id" in vals and not can_set_customer:
            vals.pop("qlkd_customer_id")
        result = super().write(vals)
        if customer_id and not can_set_customer:
            self.sudo().write({"qlkd_customer_id": customer_id})
        if "partner_id" in vals and "qlkd_customer_id" not in vals:
            for order in self:
                customer = (
                    self.env["customer"].sudo().search(
                        [("partner_id", "=", order.partner_id.id)],
                        limit=1,
                    )
                    if order.partner_id
                    else self.env["customer"]
                )
                order.sudo().write({"qlkd_customer_id": customer.id or False})
        if customer_id:
            for order in self:
                customer = self.env["customer"].sudo().browse(customer_id).exists()
                if not customer:
                    raise UserError(self.env._("The selected QLKH customer no longer exists."))
                if customer.partner_id and order.partner_id != customer.partner_id:
                    super(SaleOrder, order).write({"partner_id": customer.partner_id.id})
        return result

    def action_qlkd_create_contract(self):
        self.ensure_one()
        if not (
            self.env.su
            or self.env.user.has_group("base.group_system")
            or self.env.user.has_group("quan_ly_khach_hang.group_qlkh_user")
            or self.env.user.has_group("quan_ly_khach_hang.group_qlkh_manager")
        ):
            raise AccessError(self.env._("You do not have permission to create a QLKH contract."))
        if self.state not in ("sale", "done"):
            raise UserError(self.env._("Confirm the sales order before creating a contract."))
        customer = self.qlkd_customer_id
        if not customer:
            raise UserError(
                self.env._("Link this order to a QLKH customer before creating a contract.")
            )
        if self.contract_ids:
            return {
                "type": "ir.actions.act_window",
                "res_model": "contract",
                "res_id": self.contract_ids[0].id,
                "view_mode": "form",
                "target": "current",
            }
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Tạo hợp đồng từ đơn bán"),
            "res_model": "contract",
            "view_mode": "form",
            "target": "current",
            "context": {
                "default_contract_id": f"HD-{self.name}",
                "default_contract_name": self.name,
                "default_customer_id": customer.id,
                "default_owner_id": self.user_id.id or self.env.user.id,
                "default_company_id": self.company_id.id,
                "default_sale_order_id": self.id,
            },
        }
