{
    "name": "Quản lý kinh doanh",
    "summary": "Quản lý pipeline cơ hội, báo giá và đơn hàng bằng CRM/Sales chuẩn Odoo",
    "author": "FIT-DNU",
    "category": "Sales/CRM",
    "version": "20.0.1.0.0",
    "license": "LGPL-3",
    "depends": ["crm", "sale_management", "sale_crm", "dnu_ai_base"],
    "data": [
        "security/ir.access.csv",
        "views/menus.xml",
        "views/crm_lead_views.xml",
        "views/ai_audit_views.xml",
        "views/res_config_settings_views.xml",
        "wizard/ai_suggestion_views.xml",
    ],
    "application": True,
    "installable": True,
}
