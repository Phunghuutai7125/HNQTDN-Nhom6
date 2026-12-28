import logging
from datetime import timedelta

import requests

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

_logger = logging.getLogger(__name__)


class Contract(models.Model):
    _name = 'contract'
    _description = 'Bảng chứa thông tin hợp đồng'
    _contract_id_unique = models.Constraint(
        'UNIQUE(contract_id)', 'Mã hợp đồng phải là duy nhất!'
    )
    contract_id = fields.Char("Mã hợp đồng", required=True)
    contract_name = fields.Char("Tên hợp đồng")
    customer_id = fields.Many2one('customer', string="Khách hàng", required=True, ondelete='cascade')
    owner_id = fields.Many2one(
        'res.users',
        string="Nhân viên phụ trách",
        default=lambda self: self.env.user,
    )
    service_name = fields.Char("Sản phẩm / dịch vụ")
    contract_value = fields.Monetary("Giá trị hợp đồng", currency_field="currency_id")
    currency_id = fields.Many2one(
        "res.currency",
        string="Tiền tệ",
        required=True,
        default=lambda self: self.env.company.currency_id,
    )
    company_id = fields.Many2one(
        'res.company',
        string="Công ty",
        default=lambda self: self.env.company,
        required=True,
    )
    start_date = fields.Date("Ngày bắt đầu hợp đồng", required=True)
    end_date = fields.Date("Ngày kết thúc hợp đồng", required=True)

    # --- NÂNG CẤP: Bổ sung trạng thái 'Nháp' làm mặc định để có luồng duyệt ---
    state = fields.Selection([
        ('draft', 'Nháp / Chờ ký'),
        ('active', 'Đang hoạt động'),
        ('ended', 'Đã kết thúc')
    ], string="Trạng thái hợp đồng", default='draft', required=True)
    expiring_soon = fields.Boolean(
        "Sắp hết hạn",
        compute="_compute_expiring_soon",
    )

    @api.constrains('start_date', 'end_date')
    def _check_contract_dates(self):
        for record in self:
            if record.start_date and record.end_date and record.end_date < record.start_date:
                raise ValidationError("Ngày kết thúc hợp đồng không được trước ngày bắt đầu.")

    @api.constrains("contract_value")
    def _check_contract_value(self):
        for record in self:
            if record.contract_value < 0:
                raise ValidationError("Giá trị hợp đồng không được âm.")

    @api.depends("state", "end_date")
    def _compute_expiring_soon(self):
        today = fields.Date.today()
        cutoff = today + timedelta(days=30)
        for record in self:
            record.expiring_soon = bool(
                record.state == "active"
                and record.end_date
                and today <= record.end_date <= cutoff
            )

    @api.depends('contract_id', 'contract_name')
    def _compute_display_name(self):
        for record in self:
            record.display_name = f"[{record.contract_id or ''}] {record.contract_name or ''}".strip()

    # =========================================================================
    # KỊCH BẢN "TAM GIÁC VÀNG": CHỐT HỢP ĐỒNG LIÊN THÔNG 3 MODULE + TELEGRAM BOT
    # =========================================================================
    def action_ky_ket_hop_dong(self):
        """Hàm này kích hoạt khi Sales bấm chốt hợp đồng"""
        for record in self:
            if record.state != 'draft':
                continue
            if not record.contract_name:
                raise UserError("Không thể kích hoạt hợp đồng khi chưa có tên hợp đồng.")
            if not record.start_date or not record.end_date:
                raise UserError("Không thể kích hoạt hợp đồng khi chưa có ngày bắt đầu và ngày kết thúc.")
            if record.end_date < record.start_date:
                raise UserError("Ngày kết thúc hợp đồng không được trước ngày bắt đầu.")
            # 1. Đổi trạng thái hợp đồng thành "Đang hoạt động"
            record.write({'state': 'active'})

            # 2. TÁC VỤ NHÂN SỰ & CÔNG VIỆC: Giao nhiệm vụ triển khai
            nhan_vien_phu_trach_name = "Chưa có người nhận"

            if 'project_task' in self.env and 'nhan_vien' in self.env:
                employee_domain = [
                    ('employment_status', '=', 'active'),
                    ('company_id', '=', record.company_id.id),
                ]
                if record.owner_id:
                    employee_domain.append(('user_id', '=', record.owner_id.id))
                else:
                    employee_domain.append(('id', '=', False))
                nhan_vien_phu_trach = self.env['nhan_vien'].sudo().search(
                    employee_domain,
                    limit=1,
                )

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
                        'contract_id': record.id,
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
