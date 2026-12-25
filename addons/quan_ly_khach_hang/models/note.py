from odoo import models, fields, api

class Note(models.Model):
    _name = 'note'
    _description = 'Bảng chứa thông tin ghi chú'

    note_id = fields.Char("Mã ghi chú", required=True)
    note_name = fields.Char("Tên ghi chú")
    customer_id = fields.Many2one('customer', string="Khách hàng", required=True, ondelete='cascade')
    note = fields.Text("Nội dung ghi chú", required=True)
    date = fields.Datetime("Ngày tạo ghi chú", required=True)

    # --- ĐÃ SỬA: 'employee' thành 'nhan_vien' ---
    employee_id = fields.Many2one('nhan_vien', string="Nhân viên", ondelete='set null')

    @api.depends('note_id', 'note_name')
    def _compute_display_name(self):
        for record in self:
            record.display_name = f"[{record.note_id or ''}] {record.note_name or ''}".strip()