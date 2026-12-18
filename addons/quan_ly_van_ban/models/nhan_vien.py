from odoo import fields, models


class NhanVien(models.Model):
    _inherit = 'nhan_vien'

    user_id = fields.Many2one(
        'res.users',
        string='Tài khoản người dùng',
        index='btree_not_null',
        ondelete='set null',
    )

    _user_id_unique = models.Constraint(
        'UNIQUE(user_id)', 'Tài khoản người dùng chỉ được liên kết với một nhân viên.'
    )
