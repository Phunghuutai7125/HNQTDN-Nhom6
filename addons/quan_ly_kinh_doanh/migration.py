import logging


_logger = logging.getLogger(__name__)


def post_init_hook(env):
    """Create standard CRM/Sales records for existing legacy QLKD data."""
    customers = env["customer"].sudo().search([])
    for customer in customers:
        if customer.partner_id:
            partner = customer.partner_id
        else:
            partner = env["res.partner"].sudo().create({
                "name": customer.customer_name,
                "email": customer.email,
                "phone": customer.phone,
                "street": customer.address,
                "is_company": customer.customer_type == "company",
                "company_id": customer.company_id.id,
                "vat": customer.tax_code,
            })
            customer.partner_id = partner
        partner.write({
            "name": customer.customer_name,
            "email": customer.email,
            "phone": customer.phone,
            "street": customer.address,
            "is_company": customer.customer_type == "company",
            "company_id": customer.company_id.id,
            "vat": customer.tax_code,
        })

    migrated_leads = 0
    for legacy in env["crm_lead"].sudo().search([]):
        if not legacy.crm_lead_id:
            continue
        standard = env["crm.lead"].sudo().search([
            ("qlkd_legacy_id", "=", legacy.crm_lead_id),
        ], limit=1)
        if standard:
            continue

        customer = legacy.customer_id
        partner = customer.partner_id if customer and customer.partner_id else False
        stage = env["crm.stage"].sudo().search([
            ("name", "=", legacy.stage_id.name),
        ], limit=1)
        if not stage:
            stage = env["crm.stage"].sudo().search([], limit=1)

        env["crm.lead"].sudo().create({
            "name": legacy.crm_lead_name or legacy.crm_lead_id,
            "type": "opportunity",
            "partner_id": partner.id if partner else False,
            "partner_name": customer.customer_name if customer else False,
            "expected_revenue": legacy.expected_revenue,
            "stage_id": stage.id if stage else False,
            "user_id": (
                legacy.nhan_vien_id.user_id.id
                if legacy.nhan_vien_id and legacy.nhan_vien_id.user_id
                else env.user.id
            ),
            "company_id": customer.company_id.id if customer else env.company.id,
            "qlkd_customer_id": customer.id if customer else False,
            "qlkd_legacy_id": legacy.crm_lead_id,
        })
        migrated_leads += 1

    migrated_orders = 0
    for legacy in env["sale_order"].sudo().search([]):
        if not legacy.sale_order_id:
            continue
        standard = env["sale.order"].sudo().search([
            ("qlkd_legacy_id", "=", legacy.sale_order_id),
        ], limit=1)
        if standard:
            continue

        customer = legacy.customer_id
        partner = customer.partner_id if customer and customer.partner_id else False
        if not partner:
            continue
        env["sale.order"].sudo().create({
            "partner_id": partner.id,
            "partner_invoice_id": partner.id,
            "partner_shipping_id": partner.id,
            "user_id": (
                legacy.nhan_vien_id.user_id.id
                if legacy.nhan_vien_id and legacy.nhan_vien_id.user_id
                else env.user.id
            ),
            "company_id": customer.company_id.id,
            "state": "draft",
            "date_order": legacy.date_order,
            "qlkd_customer_id": customer.id,
            "qlkd_legacy_id": legacy.sale_order_id,
        })
        migrated_orders += 1

    env.cr.commit()
    _logger.info(
        "Migrated %s legacy CRM leads and %s legacy sale orders",
        migrated_leads,
        migrated_orders,
    )
