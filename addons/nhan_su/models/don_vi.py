from odoo import api, fields, models


class DonVi(models.Model):
    _name = 'don_vi'
    _description = 'Bảng chứa thông tin đơn vị'
    _rec_name = 'ten_don_vi'

    ma_don_vi = fields.Char("Mã đơn vị", required=True)
    ten_don_vi = fields.Char("Tên đơn vị", required=True)
    manager_id = fields.Many2one(
        "nhan_vien",
        string="Trưởng đơn vị",
        ondelete="set null",
    )
    email = fields.Char("Email đơn vị")
    extension = fields.Char("Số máy lẻ")
    capacity = fields.Integer("Định biên", default=0)
    focus_areas = fields.Char("Lĩnh vực phụ trách")
    active = fields.Boolean("Đang hoạt động", default=True)
    employee_ids = fields.One2many(
        "nhan_vien",
        "current_don_vi_id",
        string="Nhân viên hiện tại",
    )
    employee_count = fields.Integer(
        "Nhân sự hiện tại",
        compute="_compute_employee_count",
    )

    @api.depends("employee_ids")
    def _compute_employee_count(self):
        for record in self:
            record.employee_count = len(record.employee_ids)