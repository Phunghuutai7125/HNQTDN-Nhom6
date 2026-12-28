from odoo import api, fields, models
from odoo.exceptions import ValidationError


class LichSuCongTac(models.Model):
    _name = 'lich_su_cong_tac'
    _description = 'Bảng chứa thông tin lịch sử công tác'
    _order = "ngay_hieu_luc desc, id desc"

    chuc_vu_id = fields.Many2one("chuc_vu", string="Chức vụ")
    don_vi_id = fields.Many2one("don_vi", string="Đơn vị")
    chuc_vu_cu_id = fields.Many2one("chuc_vu", string="Chức vụ trước")
    don_vi_cu_id = fields.Many2one("don_vi", string="Đơn vị trước")
    loai_bien_dong = fields.Selection(
        [
            ("appointment", "Bổ nhiệm"),
            ("promotion", "Thăng chức"),
            ("transfer", "Điều chuyển"),
            ("confirmation", "Kết thúc thử việc"),
        ],
        string="Loại biến động",
        required=True,
        default="appointment",
    )
    ngay_hieu_luc = fields.Date(
        "Ngày hiệu lực",
    )
    so_quyet_dinh = fields.Char("Số quyết định")
    ghi_chu = fields.Text("Ghi chú")
    trang_thai = fields.Selection(
        [
            ("draft", "Nháp"),
            ("pending", "Chờ duyệt"),
            ("approved", "Đã duyệt"),
            ("effective", "Có hiệu lực"),
            ("cancelled", "Đã hủy"),
        ],
        string="Trạng thái",
        required=True,
        default="effective",
    )
    loai_chuc_vu = fields.Selection(
        [
            ("Chính", "Chính"), 
            ("Kiêm nhiệm", "Kiêm nhiệm")
        ], 
        string="Loại chức vụ", default="Chính"
    )
    nhan_vien_id = fields.Many2one(
        "nhan_vien",
        string="Nhân viên",
        required=True,
        ondelete="cascade",
        index=True,
    )
    ma_nhan_vien = fields.Char(
        "Mã nhân viên",
        related="nhan_vien_id.ma_dinh_danh",
        store=True,
    )

    @api.constrains("ngay_hieu_luc", "trang_thai")
    def _check_effective_date(self):
        today = fields.Date.today()
        for record in self:
            if (
                record.trang_thai == "effective"
                and record.ngay_hieu_luc
                and record.ngay_hieu_luc > today
            ):
                raise ValidationError(
                    "Biến động chỉ được đánh dấu có hiệu lực từ ngày hiệu lực trở về trước."
                )
