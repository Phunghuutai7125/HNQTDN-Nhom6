from dateutil.relativedelta import relativedelta

from odoo import fields
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestHrDirectory(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.unit = cls.env["don_vi"].create(
            {"ma_don_vi": "TEST-HR", "ten_don_vi": "Đơn vị kiểm thử"}
        )
        cls.other_unit = cls.env["don_vi"].create(
            {"ma_don_vi": "TEST-HR-2", "ten_don_vi": "Đơn vị kiểm thử 2"}
        )
        cls.position = cls.env["chuc_vu"].create(
            {"ma_chuc_vu": "TEST-HR", "ten_chuc_vu": "Chức vụ kiểm thử"}
        )
        cls.employee = cls.env["nhan_vien"].create(
            {
                "ma_dinh_danh": "test.hr.directory",
                "ho_ten_dem": "Nguyễn Văn",
                "ten": "Kiểm Thử",
            }
        )

    def test_current_assignment_uses_latest_effective_history(self):
        history_model = self.env["lich_su_cong_tac"]
        history_model.create(
            {
                "nhan_vien_id": self.employee.id,
                "don_vi_id": self.unit.id,
                "chuc_vu_id": self.position.id,
                "ngay_hieu_luc": fields.Date.today(),
                "trang_thai": "effective",
            }
        )
        self.assertEqual(self.employee.current_don_vi_id, self.unit)
        self.assertEqual(self.unit.employee_count, 1)

        history_model.create(
            {
                "nhan_vien_id": self.employee.id,
                "don_vi_id": self.other_unit.id,
                "chuc_vu_id": self.position.id,
                "ngay_hieu_luc": fields.Date.today() + relativedelta(days=1),
                "trang_thai": "approved",
            }
        )
        self.assertEqual(self.employee.current_don_vi_id, self.unit)

    def test_certificate_status_tracks_expiry_date(self):
        certificate_type = self.env["chung_chi_bang_cap"].create(
            {
                "ma_chung_chi_bang_cap": "TEST-HR",
                "ten_chung_chi_bang_cap": "Chứng chỉ kiểm thử",
            }
        )
        certificate = self.env["danh_sach_chung_chi_bang_cap"].create(
            {
                "nhan_vien_id": self.employee.id,
                "chung_chi_bang_cap_id": certificate_type.id,
                "ngay_het_han": fields.Date.today() + relativedelta(days=30),
            }
        )
        self.assertEqual(certificate.trang_thai, "expiring")

        certificate.ngay_het_han = fields.Date.today() - relativedelta(days=1)
        self.assertEqual(certificate.trang_thai, "expired")

        certificate.ngay_het_han = False
        self.assertEqual(certificate.trang_thai, "unknown")
        certificate.thoi_han = "permanent"
        self.assertEqual(certificate.trang_thai, "permanent")
