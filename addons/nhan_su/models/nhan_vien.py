from odoo import models, fields, api
from datetime import date

from odoo.exceptions import ValidationError

class NhanVien(models.Model):
    _name = 'nhan_vien'
    _description = 'Bảng chứa thông tin nhân viên'
    _rec_name = 'ho_va_ten'
    _order = 'ten asc, tuoi desc'

    ma_dinh_danh = fields.Char("Mã định danh", required=True)

    ho_ten_dem = fields.Char("Họ tên đệm", required=True)
    ten = fields.Char("Tên", required=True)
    ho_va_ten = fields.Char("Họ và tên", compute="_compute_ho_va_ten", store=True)
    
    ngay_sinh = fields.Date("Ngày sinh")
    que_quan = fields.Char("Quê quán")
    email = fields.Char("Email")
    so_dien_thoai = fields.Char("Số điện thoại")
    lich_su_cong_tac_ids = fields.One2many(
        "lich_su_cong_tac", 
        inverse_name="nhan_vien_id", 
        string = "Danh sách lịch sử công tác")
    tuoi = fields.Integer("Tuổi", compute="_compute_tuoi", store=True)
    anh = fields.Binary("Ảnh")
    danh_sach_chung_chi_bang_cap_ids = fields.One2many(
        "danh_sach_chung_chi_bang_cap", 
        inverse_name="nhan_vien_id", 
        string = "Danh sách chứng chỉ bằng cấp")
    so_nguoi_bang_tuoi = fields.Integer(
        "Số người bằng tuổi", compute="_compute_so_nguoi_bang_tuoi"
    )

    _ma_dinh_danh_unique = models.Constraint(
        'UNIQUE(ma_dinh_danh)', 'Mã định danh phải là duy nhất'
    )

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
    
    
    
                
    @api.onchange("ten", "ho_ten_dem")
    def _default_ma_dinh_danh(self):
        for record in self:
            if record.ho_ten_dem and record.ten:
                import unicodedata

                def bo_dau(chuoi):
                    chuoi = chuoi.replace("đ", "d").replace("Đ", "D")
                    return "".join(
                        c for c in unicodedata.normalize("NFD", chuoi)
                        if unicodedata.category(c) != "Mn"
                    )

                chu_cai_dau = ''.join([tu[0] for tu in bo_dau(record.ho_ten_dem).lower().split()])
                record.ma_dinh_danh = bo_dau(record.ten).lower().replace(" ", "") + chu_cai_dau
    
    @api.depends("ngay_sinh")
    def _compute_tuoi(self):
        for record in self:
            record.tuoi = date.today().year - record.ngay_sinh.year if record.ngay_sinh else 0

    @api.constrains('tuoi')
    def _check_tuoi(self):
        for record in self:
            if record.tuoi < 18:
                raise ValidationError("Tuổi không được bé hơn 18")

    so_cccd = fields.Char("Số CCCD")
    anh_cccd = fields.Binary("Ảnh CCCD")

    @api.onchange("anh_cccd")
    def _onchange_anh_cccd(self):
        import json
        import re
        for record in self:
            if not record.anh_cccd:
                continue
            if "nhan_su_ai_hoi" not in self.env:
                raise ValidationError("Cần cài module nhan_su_ai để đọc CCCD.")
            import base64
            goc = record.anh_cccd
            if isinstance(goc, str):
                du_lieu = goc.encode()
            elif isinstance(goc, (bytes, bytearray)):
                du_lieu = bytes(goc)
            else:
                du_lieu = None
                for ten in ("content", "data", "value", "raw"):
                    v = getattr(goc, ten, None)
                    if isinstance(v, (str, bytes, bytearray)):
                        du_lieu = v.encode() if isinstance(v, str) else bytes(v)
                        break
                if du_lieu is None:
                    du_lieu = bytes(goc)
            # bytes ảnh thô (JPEG/PNG) thì mã hóa base64, còn lại coi như đã là base64
            if du_lieu[:2] == b"\xff\xd8" or du_lieu[:4] == b"\x89PNG":
                du_lieu = base64.b64encode(du_lieu)
            anh = du_lieu.decode()
            mime = "image/png" if anh.startswith("iVBOR") else "image/jpeg"
            yeu_cau = (
                "Đây là ảnh căn cước công dân Việt Nam. Trích thông tin và chỉ trả về "
                "một JSON hợp lệ, không giải thích, với các khóa: "
                "ho_va_ten (viết hoa chữ cái đầu mỗi từ, có dấu), "
                "ngay_sinh (định dạng YYYY-MM-DD), que_quan, so_cccd. "
                "Thông tin nào không đọc được thì để chuỗi rỗng."
            )
            van_ban = self.env["nhan_su_ai_hoi"].sudo()._ocr_anh(anh, mime, yeu_cau)
            van_ban = re.sub(r"^```(?:json)?|```$", "", van_ban.strip(), flags=re.M).strip()
            try:
                du_lieu = json.loads(van_ban)
            except ValueError:
                raise ValidationError("Không đọc được CCCD, AI trả về: %s" % van_ban[:200])

            ho_va_ten = (du_lieu.get("ho_va_ten") or "").strip().split()
            if len(ho_va_ten) >= 2:
                record.ten = ho_va_ten[-1]
                record.ho_ten_dem = " ".join(ho_va_ten[:-1])
            elif ho_va_ten:
                record.ten = ho_va_ten[0]
            if du_lieu.get("ngay_sinh"):
                try:
                    record.ngay_sinh = fields.Date.from_string(du_lieu["ngay_sinh"])
                except (ValueError, TypeError):
                    pass
            if du_lieu.get("que_quan"):
                record.que_quan = du_lieu["que_quan"]
            if du_lieu.get("so_cccd"):
                record.so_cccd = du_lieu["so_cccd"]
