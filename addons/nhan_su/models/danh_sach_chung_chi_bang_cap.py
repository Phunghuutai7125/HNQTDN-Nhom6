from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class DanhSachChungChiBangCap(models.Model):
    _name = 'danh_sach_chung_chi_bang_cap'
    _description = 'Bảng danh sách chứng chỉ bằng cấp'

    chung_chi_bang_cap_id = fields.Many2one("chung_chi_bang_cap", string="Chứng chỉ bằng cấp", required=True)
    nhan_vien_id = fields.Many2one("nhan_vien", string="Nhân viên", required=True)
    don_vi_cap = fields.Char("Đơn vị cấp")
    ma_chung_chi = fields.Char("Mã chứng chỉ")
    ngay_cap = fields.Date("Ngày cấp")
    ngay_het_han = fields.Date("Ngày hết hạn")
    thoi_han = fields.Selection(
        [
            ("unknown", "Chưa cập nhật"),
            ("fixed", "Có ngày hết hạn"),
            ("permanent", "Vô thời hạn"),
        ],
        string="Chế độ thời hạn",
        default="unknown",
        required=True,
    )
    trang_thai = fields.Selection(
        [
            ("valid", "Còn hiệu lực"),
            ("expiring", "Sắp hết hạn"),
            ("expired", "Đã hết hạn"),
            ("permanent", "Vô thời hạn"),
            ("unknown", "Chưa cập nhật"),
        ],
        string="Trạng thái",
        compute="_compute_trang_thai",
    )
    tep_dinh_kem = fields.Binary("Tệp chứng chỉ", attachment=True)
    ten_tep = fields.Char("Tên tệp")
    ghi_chu = fields.Char("Ghi chú")
    ma_dinh_danh = fields.Char("Mã định danh", related='nhan_vien_id.ma_dinh_danh')
    tuoi = fields.Integer("Tuổi", related='nhan_vien_id.tuoi')
    don_vi_hien_tai_id = fields.Many2one(
        "don_vi",
        string="Đơn vị hiện tại",
        related="nhan_vien_id.current_don_vi_id",
        store=True,
    )
    chuc_vu_hien_tai_id = fields.Many2one(
        "chuc_vu",
        string="Chức vụ hiện tại",
        related="nhan_vien_id.current_chuc_vu_id",
        store=True,
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("ngay_het_han") and "thoi_han" not in vals:
                vals["thoi_han"] = "fixed"
        return super().create(vals_list)

    def write(self, vals):
        vals = dict(vals)
        if "ngay_het_han" in vals and "thoi_han" not in vals:
            vals["thoi_han"] = "fixed" if vals["ngay_het_han"] else "unknown"
        return super().write(vals)

    @api.depends("ngay_het_han", "thoi_han")
    def _compute_trang_thai(self):
        today = fields.Date.today()
        expiring_limit = today + timedelta(days=60)
        for record in self:
            if record.thoi_han == "permanent":
                record.trang_thai = "permanent"
            elif not record.ngay_het_han:
                record.trang_thai = "unknown"
            elif record.ngay_het_han < today:
                record.trang_thai = "expired"
            elif record.ngay_het_han <= expiring_limit:
                record.trang_thai = "expiring"
            else:
                record.trang_thai = "valid"

    @api.onchange("ngay_het_han")
    def _onchange_ngay_het_han(self):
        for record in self:
            if record.ngay_het_han:
                record.thoi_han = "fixed"

    @api.constrains("thoi_han", "ngay_het_han")
    def _check_thoi_han(self):
        for record in self:
            if (
                record.ngay_cap
                and record.ngay_het_han
                and record.ngay_cap > record.ngay_het_han
            ):
                raise ValidationError("Ngày cấp không thể sau ngày hết hạn.")
            if record.ngay_het_han and record.thoi_han != "fixed":
                raise ValidationError("Chứng chỉ có ngày hết hạn phải dùng chế độ có thời hạn.")
            if record.thoi_han == "fixed" and not record.ngay_het_han:
                raise ValidationError("Vui lòng nhập ngày hết hạn cho chứng chỉ có thời hạn.")
            if record.thoi_han == "permanent" and record.ngay_het_han:
                raise ValidationError("Chứng chỉ vô thời hạn không thể có ngày hết hạn.")
