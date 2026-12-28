from odoo import models, fields, api

class Note(models.Model):
    _name = 'note'
    _description = 'Bảng chứa thông tin ghi chú'

    note_id = fields.Char("Mã ghi chú", required=True)
    note_name = fields.Char("Tên ghi chú")
    customer_id = fields.Many2one('customer', string="Khách hàng", required=True, ondelete='cascade')
    note = fields.Text("Nội dung ghi chú", required=True)
    date = fields.Datetime("Ngày tạo ghi chú", required=True)
    category = fields.Selection(
        [
            ("general", "Chung"),
            ("care", "Chăm sóc"),
            ("commercial", "Kinh doanh"),
            ("billing", "Thanh toán"),
            ("risk", "Rủi ro"),
        ],
        string="Phân loại",
        default="general",
        required=True,
    )
    priority = fields.Selection(
        [
            ("low", "Thấp"),
            ("normal", "Bình thường"),
            ("high", "Cao"),
            ("urgent", "Khẩn cấp"),
        ],
        string="Ưu tiên",
        default="normal",
        required=True,
    )
    tag_ids = fields.Many2many("qlkh.tag", string="Thẻ")
    is_pinned = fields.Boolean("Ghim ghi chú", default=False)
    requires_action = fields.Boolean("Cần xử lý", default=False)
    active = fields.Boolean("Đang hoạt động", default=True)

    # --- ĐÃ SỬA: 'employee' thành 'nhan_vien' ---
    employee_id = fields.Many2one('nhan_vien', string="Nhân viên", ondelete='set null')

    @api.depends('note_id', 'note_name')
    def _compute_display_name(self):
        for record in self:
            record.display_name = f"[{record.note_id or ''}] {record.note_name or ''}".strip()