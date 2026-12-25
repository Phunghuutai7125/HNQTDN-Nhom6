from odoo import models, fields, api

class CrmInteract(models.Model):
    _name = 'crm_interact'
    _description = 'Bảng chứa thông tin tương tác'

    crm_interact_id = fields.Char("Mã tương tác", required=True)
    crm_interact_name = fields.Char("Tên tương tác")
    customer_id = fields.Many2one('customer', string="Khách hàng", required=True, ondelete='cascade')
    interaction_type = fields.Selection([
        ('call', 'Cuộc gọi'),
        ('email', 'Email'),
        ('meeting', 'Meeting')
    ], string="Loại tương tác", required=True)
    date = fields.Datetime("Ngày tương tác", required=True)
    note = fields.Text("Ghi chú về tương tác")

    # --- ĐÃ SỬA: 'employee' thành 'nhan_vien' ---
    employee_id = fields.Many2one('nhan_vien', string="Nhân viên", ondelete='set null')

    @api.depends('crm_interact_id', 'crm_interact_name')
    def _compute_display_name(self):
        for record in self:
            record.display_name = (
                f"[{record.crm_interact_id or ''}] {record.crm_interact_name or ''}"
            ).strip()