from odoo import api, fields, models
from odoo.exceptions import ValidationError


class MarketingCampaign(models.Model):
    _name = 'marketing_campaign'
    _description = 'Bảng chứa thông tin chiến lược marketing'
    _marketing_campaign_id_unique = models.Constraint(
        'UNIQUE(marketing_campaign_id)', 'Mã chiến lược marketing phải là duy nhất!'
    )

    marketing_campaign_id = fields.Char("Mã chiến lược marketing", required=True)
    marketing_campaign_name = fields.Char("Tên chiến lược marketing", required=True)
    start_date = fields.Date("Ngày bắt đầu", required=True)
    end_date = fields.Date("Ngày kết thúc", required=True)
    customer_ids = fields.Many2many('customer', string="Khách hàng tham gia")

    # --- SỬA ĐỔI: Liên kết với module Nhân sự ---
    nhan_vien_id = fields.Many2one('nhan_vien', string="Nhân viên phụ trách", ondelete='set null')

    @api.constrains('start_date', 'end_date')
    def _check_campaign_dates(self):
        for record in self:
            if record.start_date and record.end_date and record.end_date < record.start_date:
                raise ValidationError("Ngày kết thúc chiến dịch không được trước ngày bắt đầu.")

    @api.depends('marketing_campaign_id', 'marketing_campaign_name')
    def _compute_display_name(self):
        for record in self:
            record.display_name = (
                f"[{record.marketing_campaign_id or ''}] {record.marketing_campaign_name or ''}"
            ).strip()