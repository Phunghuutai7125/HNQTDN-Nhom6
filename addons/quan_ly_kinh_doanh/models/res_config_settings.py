from odoo import fields, models


DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    qlkd_gemini_api_key = fields.Char(
        string="Gemini API key",
        config_parameter="dnu_ai_base.gemini_api_key",
        groups="base.group_system",
    )
    qlkd_gemini_model = fields.Char(
        string="Gemini model",
        default=DEFAULT_GEMINI_MODEL,
        config_parameter="dnu_ai_base.gemini_model",
        groups="base.group_system",
    )
