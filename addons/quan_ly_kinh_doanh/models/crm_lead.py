from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError


class CrmLead(models.Model):
    _inherit = "crm.lead"
    _qlkd_legacy_id_unique = models.Constraint(
        "UNIQUE(qlkd_legacy_id)",
        "Mã cơ hội legacy đã được liên kết với một cơ hội chuẩn!",
    )

    qlkd_customer_id = fields.Many2one(
        "customer",
        string="Khách hàng QLKH",
        ondelete="set null",
        index=True,
        groups="base.group_system,quan_ly_khach_hang.group_qlkh_user,quan_ly_khach_hang.group_qlkh_manager",
    )
    qlkd_legacy_id = fields.Char(
        "Mã cơ hội legacy",
        copy=False,
        index=True,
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
        leads = super().create(vals_list)
        if not can_set_customer:
            for lead, customer_id in zip(leads, linked_customers):
                if customer_id:
                    lead.sudo().write({"qlkd_customer_id": customer_id})
        return leads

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
            for lead in self:
                customer = (
                    self.env["customer"].sudo().search(
                        [("partner_id", "=", lead.partner_id.id)],
                        limit=1,
                    )
                    if lead.partner_id
                    else self.env["customer"]
                )
                lead.sudo().write({"qlkd_customer_id": customer.id or False})
        if customer_id:
            for lead in self:
                customer = self.env["customer"].sudo().browse(customer_id).exists()
                if not customer:
                    raise UserError(self.env._("The selected QLKH customer no longer exists."))
                if customer.partner_id and lead.partner_id != customer.partner_id:
                    super(CrmLead, lead).write({"partner_id": customer.partner_id.id})
        return result

    def action_qlkd_create_customer(self):
        self.ensure_one()
        if not (
            self.env.su
            or self.env.user.has_group("base.group_system")
            or self.env.user.has_group("quan_ly_khach_hang.group_qlkh_user")
            or self.env.user.has_group("quan_ly_khach_hang.group_qlkh_manager")
        ):
            raise AccessError(self.env._("You do not have permission to create a QLKH customer."))
        if self.qlkd_customer_id:
            raise UserError(self.env._("This opportunity is already linked to a customer."))

        partner = self.partner_id
        name = (partner.name if partner else self.partner_name or self.contact_name or self.name).strip()
        email = (partner.email if partner else self.email_from or "").strip()
        phone = (partner.phone if partner else self.phone or "").strip()
        is_company = bool(partner.is_company) if partner else bool(self.partner_name)
        tax_code = (partner.vat if partner else "").strip()
        if not email or not phone:
            raise UserError(
                self.env._("Add the customer's email and phone before creating a QLKH record.")
            )
        if is_company and not tax_code:
            raise UserError(
                self.env._("Add the company's tax code before creating a QLKH record.")
            )

        customer = self.env["customer"].create({
            "customer_name": name,
            "email": email,
            "phone": phone,
            "customer_type": "company" if is_company else "individual",
            "company_name": name if is_company else False,
            "tax_code": tax_code or False,
            "owner_id": self.user_id.id or self.env.user.id,
            "company_id": self.company_id.id,
            "partner_id": partner.id if partner else False,
        })
        self.write({"qlkd_customer_id": customer.id})
        return {
            "type": "ir.actions.act_window",
            "res_model": "customer",
            "res_id": customer.id,
            "view_mode": "form",
            "target": "current",
        }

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
