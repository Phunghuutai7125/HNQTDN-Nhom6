from odoo import models, fields, api

class SaleOrder(models.Model):
    _name = 'sale_order'
    _table = 'qlkh_legacy_sale_order'
    _description = 'Bảng chứa thông tin lịch sử giao dịch'

    sale_order_id = fields.Char("Mã lịch sử giao dịch", required=True)
    sale_order_name = fields.Char("Tên lịch sử giao dịch")
    customer_id = fields.Many2one('customer', string="Khách hàng", required=True, ondelete='cascade')

    # --- THÊM MỚI: Nhân viên kinh doanh ---
    nhan_vien_id = fields.Many2one('nhan_vien', string="Nhân viên kinh doanh")

    date_order = fields.Datetime("Ngày đặt hàng", required=True)
    amount_total = fields.Float("Tổng giá trị đơn hàng", required=True)

    @api.depends('sale_order_id', 'sale_order_name')
    def _compute_display_name(self):
        for record in self:
            record.display_name = (
                f"[{record.sale_order_id or ''}] {record.sale_order_name or ''}"
            ).strip()