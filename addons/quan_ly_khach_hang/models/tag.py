from odoo import fields, models


class QlkhTag(models.Model):
    _name = "qlkh.tag"
    _description = "Thẻ phân loại QLKH"
    _order = "name"
    _tag_name_unique = models.Constraint(
        "UNIQUE(name)",
        "Tên thẻ QLKH phải là duy nhất!",
    )

    name = fields.Char("Tên thẻ", required=True)
    color = fields.Integer("Màu")
