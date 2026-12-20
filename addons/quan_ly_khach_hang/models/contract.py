import logging

import requests

from odoo import fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class Contract(models.Model):
    _name = 'contract'
    _description = 'Bảng chứa thông tin hợp đồng'

    contract_id = fields.Char("Mã hợp đồng", required=True)
    contract_name = fields.Char("Tên hợp đồng")
    customer_id = fields.Many2one('customer', string="Khách hàng", required=True, ondelete='cascade')
    start_date = fields.Date("Ngày bắt đầu hợp đồng", required=True)
    end_date = fields.Date("Ngày kết thúc hợp đồng", required=True)

    # --- NÂNG CẤP: Bổ sung trạng thái 'Nháp' làm mặc định để có luồng duyệt ---
    state = fields.Selection([
        ('draft', 'Nháp / Chờ ký'),
        ('active', 'Đang hoạt động'),
        ('ended', 'Đã kết thúc')
    ], string="Trạng thái hợp đồng", default='draft', required=True)

    def name_get(self):
        result = []
        for record in self:
            name = f"[{record.contract_id}] {record.contract_name}"
            result.append((record.id, name))
        return result

    # =========================================================================
    # KỊCH BẢN "TAM GIÁC VÀNG": CHỐT HỢP ĐỒNG LIÊN THÔNG 3 MODULE + TELEGRAM BOT
    # =========================================================================
    def action_ky_ket_hop_dong(self):
        """Hàm này kích hoạt khi Sales bấm chốt hợp đồng"""
        for record in self:
            if record.state != 'draft':
                continue
            # 1. Đổi trạng thái hợp đồng thành "Đang hoạt động"
            record.write({'state': 'active'})

            # 2. TÁC VỤ NHÂN SỰ & CÔNG VIỆC: Giao nhiệm vụ triển khai
            nhan_vien_phu_trach_name = "Chưa có người nhận"

            if 'project_task' in self.env and 'nhan_vien' in self.env:
                # Quét tự động: Tìm 1 nhân viên đang có trạng thái "Đang làm việc" để giao việc
                nhan_vien_phu_trach = self.env['nhan_vien'].sudo().search([], limit=1)

                if nhan_vien_phu_trach:
                    nhan_vien_phu_trach_name = nhan_vien_phu_trach.ho_va_ten

                task_id = f"TASK-{record.contract_id}"
                task = self.env['project_task'].sudo().search([
                    ('project_task_id', '=', task_id),
                ], limit=1)
                if not task:
                    self.env['project_task'].sudo().create({
                        'project_task_id': task_id,
                        'customer_id': record.customer_id.id,
                        'name': f"[Bắt đầu triển khai] Hợp đồng: {record.contract_name}",
                        'deadline': record.end_date,
                        'nhan_vien_id': nhan_vien_phu_trach.id if nhan_vien_phu_trach else False,
                    })

            # TÁC VỤ THÔNG BÁO: Gửi tiến độ hợp đồng tới nhóm Telegram nếu đã cấu hình.
            config = self.env['ir.config_parameter'].sudo()
            bot_token = config.get_str('quan_ly_khach_hang.telegram_bot_token')
            chat_id = config.get_str('quan_ly_khach_hang.telegram_chat_id')
            if not bot_token or not chat_id:
                _logger.warning(
                    "Telegram notification is not configured for contract %s",
                    record.display_name,
                )
                continue

            message = (
                f"<b>THÔNG BÁO DỰ ÁN MỚI</b>\n\n"
                f"Phòng Sales vừa chốt thành công hợp đồng: <b>{record.contract_name}</b>\n"
                f"Khách hàng: {record.customer_id.display_name}\n"
                f"Deadline: {record.end_date}\n"
                f"Nhân sự được phân công: <b>{nhan_vien_phu_trach_name}</b>\n\n"
                f"Hệ thống Odoo đã tự động khởi tạo task liên quan."
            )
            try:
                response = requests.post(
                    f"https://api.telegram.org/bot{bot_token}/sendMessage",
                    data={'chat_id': chat_id, 'text': message, 'parse_mode': 'HTML'},
                    timeout=5,
                )
                response.raise_for_status()
            except requests.exceptions.RequestException as error:
                _logger.error(
                    "Telegram notification failed for contract %s (%s)",
                    record.display_name,
                    type(error).__name__,
                )
                raise UserError(self.env._("Telegram notification failed; check the server log."))
