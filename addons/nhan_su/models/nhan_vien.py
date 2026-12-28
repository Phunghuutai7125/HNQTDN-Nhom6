import base64
import json
import re
import unicodedata
from datetime import date

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

EMAIL_RE = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")
PHONE_RE = re.compile(r"^(\+84|0)[1-9]\d{8,9}$")
CCCD_RE = re.compile(r"^\d{12}$")
HR_FIELD_GROUPS = "nhan_su.group_nhan_su_user,nhan_su.group_nhan_su_manager"


class NhanVien(models.Model):
    _name = 'nhan_vien'
    _description = 'Bảng chứa thông tin nhân viên'
    _rec_name = 'ho_va_ten'
    _order = 'ten asc, tuoi desc'

    ma_dinh_danh = fields.Char("Mã định danh", required=True)
    user_id = fields.Many2one(
        "res.users",
        string="Tài khoản Odoo",
        ondelete="set null",
        index=True,
    )
    company_id = fields.Many2one(
        "res.company",
        string="Công ty",
        default=lambda self: self.env.company,
        required=True,
    )
    employment_status = fields.Selection(
        [
            ("active", "Đang làm việc"),
            ("on_leave", "Nghỉ phép"),
            ("inactive", "Đã nghỉ việc"),
        ],
        string="Trạng thái làm việc",
        default="active",
        required=True,
    )
    date_start = fields.Date("Ngày bắt đầu làm việc")
    manager_id = fields.Many2one(
        "nhan_vien",
        string="Quản lý trực tiếp",
        ondelete="set null",
    )
    work_location = fields.Selection(
        [
            ("ha_noi", "Trụ sở Hà Nội"),
            ("ho_chi_minh", "Chi nhánh TP. Hồ Chí Minh"),
            ("da_nang", "Chi nhánh Đà Nẵng"),
            ("remote", "Làm việc từ xa"),
        ],
        string="Địa điểm làm việc",
        default="ha_noi",
    )
    current_don_vi_id = fields.Many2one(
        "don_vi",
        string="Đơn vị hiện tại",
        compute="_compute_current_assignment",
        store=True,
        index=True,
    )
    current_chuc_vu_id = fields.Many2one(
        "chuc_vu",
        string="Chức vụ hiện tại",
        compute="_compute_current_assignment",
        store=True,
        index=True,
    )

    ho_ten_dem = fields.Char("Họ tên đệm", required=True)
    ten = fields.Char("Tên", required=True)
    ho_va_ten = fields.Char("Họ và tên", compute="_compute_ho_va_ten", store=True)

    ngay_sinh = fields.Date("Ngày sinh", groups=HR_FIELD_GROUPS)
    que_quan = fields.Char("Quê quán", groups=HR_FIELD_GROUPS)
    email = fields.Char("Email")
    so_dien_thoai = fields.Char("Số điện thoại")
    lich_su_cong_tac_ids = fields.One2many(
        "lich_su_cong_tac",
        inverse_name="nhan_vien_id",
        string="Danh sách lịch sử công tác",
    )
    tuoi = fields.Integer("Tuổi", compute="_compute_tuoi", store=True)
    anh = fields.Binary("Ảnh")
    danh_sach_chung_chi_bang_cap_ids = fields.One2many(
        "danh_sach_chung_chi_bang_cap",
        inverse_name="nhan_vien_id",
        string="Danh sách chứng chỉ bằng cấp",
    )
    so_nguoi_bang_tuoi = fields.Integer(
        "Số người bằng tuổi", compute="_compute_so_nguoi_bang_tuoi"
    )
    so_cccd = fields.Char("Số CCCD", groups=HR_FIELD_GROUPS)
    anh_cccd = fields.Binary("Ảnh CCCD", groups=HR_FIELD_GROUPS)

    _ma_dinh_danh_unique = models.Constraint(
        'UNIQUE(ma_dinh_danh)', 'Mã định danh phải là duy nhất!'
    )
    _user_id_unique = models.Constraint(
        'UNIQUE(user_id)', 'Một tài khoản Odoo chỉ được liên kết với một hồ sơ nhân viên!'
    )
    _so_cccd_unique = models.Constraint(
        'UNIQUE(so_cccd)', 'Số CCCD phải là duy nhất!'
    )

    @staticmethod
    def _normalize_optional_fields(vals):
        vals = dict(vals)
        for key in ("so_cccd", "email", "so_dien_thoai"):
            if key in vals and isinstance(vals[key], str):
                cleaned = vals[key].strip()
                vals[key] = cleaned or False
        return vals

    @api.model_create_multi
    def create(self, vals_list):
        cleaned = [self._normalize_optional_fields(vals) for vals in vals_list]
        return super().create(cleaned)

    def write(self, vals):
        return super().write(self._normalize_optional_fields(vals))

    @api.depends('tuoi', 'ma_dinh_danh')
    def _compute_so_nguoi_bang_tuoi(self):
        for record in self:
            record.so_nguoi_bang_tuoi = self.search_count([
                ('tuoi', '=', record.tuoi),
                ('ma_dinh_danh', '!=', record.ma_dinh_danh),
            ]) if record.tuoi else 0

    @api.depends("ho_ten_dem", "ten")
    def _compute_ho_va_ten(self):
        for record in self:
            record.ho_va_ten = ' '.join(filter(None, (record.ho_ten_dem, record.ten)))

    @api.depends(
        "lich_su_cong_tac_ids.chuc_vu_id",
        "lich_su_cong_tac_ids.don_vi_id",
        "lich_su_cong_tac_ids.ngay_hieu_luc",
        "lich_su_cong_tac_ids.trang_thai",
        "lich_su_cong_tac_ids.create_date",
    )
    def _compute_current_assignment(self):
        today = fields.Date.today()
        for record in self:
            effective_history = record.lich_su_cong_tac_ids.filtered(
                lambda history: history.trang_thai == "effective"
                and (
                    not history.ngay_hieu_luc
                    or history.ngay_hieu_luc <= today
                )
            )
            current_history = max(
                effective_history,
                key=lambda history: (
                    history.ngay_hieu_luc
                    or (history.create_date.date() if history.create_date else date.min),
                    history.id,
                ),
                default=False,
            )
            record.current_don_vi_id = current_history.don_vi_id if current_history else False
            record.current_chuc_vu_id = current_history.chuc_vu_id if current_history else False

    @api.onchange("ten", "ho_ten_dem")
    def _default_ma_dinh_danh(self):
        def bo_dau(chuoi):
            chuoi = chuoi.replace("đ", "d").replace("Đ", "D")
            return "".join(
                c for c in unicodedata.normalize("NFD", chuoi)
                if unicodedata.category(c) != "Mn"
            )

        for record in self:
            if record.ho_ten_dem and record.ten and not record.ma_dinh_danh:
                chu_cai_dau = ''.join([tu[0] for tu in bo_dau(record.ho_ten_dem).lower().split()])
                record.ma_dinh_danh = bo_dau(record.ten).lower().replace(" ", "") + chu_cai_dau

    @api.depends("ngay_sinh")
    def _compute_tuoi(self):
        today = date.today()
        for record in self:
            if record.ngay_sinh:
                dob = record.ngay_sinh
                record.tuoi = (
                    today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
                )
            else:
                record.tuoi = 0

    @api.constrains('ngay_sinh', 'tuoi')
    def _check_tuoi(self):
        for record in self:
            if record.ngay_sinh and record.tuoi < 18:
                raise ValidationError("Tuổi không được bé hơn 18!")

    @api.constrains("manager_id")
    def _check_manager(self):
        for record in self:
            if record.manager_id == record:
                raise ValidationError("Nhân viên không thể tự quản lý chính mình.")

    @api.constrains('so_cccd')
    def _check_so_cccd(self):
        for record in self:
            if record.so_cccd and not CCCD_RE.fullmatch(record.so_cccd):
                raise ValidationError("Số CCCD phải gồm đúng 12 chữ số!")

    @api.constrains('email')
    def _check_email(self):
        for record in self:
            if record.email and not EMAIL_RE.fullmatch(record.email):
                raise ValidationError(f"Email không hợp lệ: {record.email}")

    @api.constrains('so_dien_thoai')
    def _check_so_dien_thoai(self):
        for record in self:
            if record.so_dien_thoai and not PHONE_RE.fullmatch(record.so_dien_thoai):
                raise ValidationError("Số điện thoại không hợp lệ!")

    def action_read_cccd_ai(self):
        """Đọc thông tin CCCD khi người dùng HR chủ động bấm nút."""
        self.ensure_one()
        if not (
            self.env.su
            or self.env.user.has_group("nhan_su.group_nhan_su_user")
            or self.env.user.has_group("nhan_su.group_nhan_su_manager")
        ):
            raise AccessError("Chỉ nhân sự được cấp quyền mới có thể đọc ảnh CCCD bằng AI.")
        if not self.anh_cccd:
            raise UserError("Vui lòng tải lên ảnh CCCD trước khi bấm đọc bằng AI.")
        if "nhan_su_ai_hoi" not in self.env:
            raise UserError("Cần cài module nhan_su_ai để đọc CCCD bằng AI.")

        goc = self.anh_cccd
        if isinstance(goc, str):
            du_lieu = goc.encode()
        elif isinstance(goc, (bytes, bytearray)):
            du_lieu = bytes(goc)
        else:
            du_lieu = bytes(goc)
        if du_lieu[:2] == b"\xff\xd8" or du_lieu[:4] == b"\x89PNG":
            du_lieu = base64.b64encode(du_lieu)
        anh = du_lieu.decode("ascii")
        mime = "image/png" if anh.startswith("iVBOR") else "image/jpeg"
        yeu_cau = (
            "Đây là ảnh căn cước công dân Việt Nam. Trích thông tin và chỉ trả về "
            "một JSON hợp lệ, không giải thích, với các khóa: "
            "ho_va_ten (viết hoa chữ cái đầu mỗi từ, có dấu), "
            "ngay_sinh (định dạng YYYY-MM-DD), que_quan, so_cccd. "
            "Thông tin nào không đọc được thì để chuỗi rỗng."
        )
        van_ban = self.env["nhan_su_ai_hoi"]._ocr_anh(anh, mime, yeu_cau)
        van_ban = re.sub(r"^```(?:json)?|```$", "", van_ban.strip(), flags=re.M).strip()
        try:
            ket_qua = json.loads(van_ban)
        except ValueError:
            raise UserError("Không đọc được CCCD, AI trả về: %s" % van_ban[:200])

        vals = {}
        ho_va_ten = (ket_qua.get("ho_va_ten") or "").strip().split()
        if len(ho_va_ten) >= 2:
            vals["ten"] = ho_va_ten[-1]
            vals["ho_ten_dem"] = " ".join(ho_va_ten[:-1])
        elif ho_va_ten:
            vals["ten"] = ho_va_ten[0]
        if ket_qua.get("ngay_sinh"):
            try:
                vals["ngay_sinh"] = fields.Date.from_string(ket_qua["ngay_sinh"])
            except (ValueError, TypeError):
                pass
        if ket_qua.get("que_quan"):
            vals["que_quan"] = ket_qua["que_quan"].strip()
        if ket_qua.get("so_cccd"):
            vals["so_cccd"] = ket_qua["so_cccd"].strip()
        if vals:
            self.write(vals)
        return {
            "type": "ir.actions.act_window",
            "res_model": self._name,
            "res_id": self.id,
            "view_mode": "form",
            "target": "current",
        }
