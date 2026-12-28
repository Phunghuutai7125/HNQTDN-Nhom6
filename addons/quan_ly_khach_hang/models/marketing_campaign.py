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
    campaign_type = fields.Selection(
        [
            ("promotion", "Khuyến mãi"),
            ("content", "Nội dung"),
            ("event", "Sự kiện"),
            ("survey", "Khảo sát"),
            ("retention", "Chăm sóc khách hàng"),
            ("other", "Khác"),
        ],
        string="Loại chiến dịch",
        default="other",
        required=True,
    )
    channel = fields.Selection(
        [
            ("email", "Email"),
            ("facebook", "Facebook"),
            ("zalo", "Zalo"),
            ("sms", "SMS"),
            ("website", "Website"),
            ("event", "Sự kiện"),
            ("other", "Khác"),
        ],
        string="Kênh triển khai",
        default="other",
        required=True,
    )
    state = fields.Selection(
        [
            ("draft", "Bản nháp"),
            ("scheduled", "Đã lên lịch"),
            ("active", "Đang chạy"),
            ("completed", "Đã kết thúc"),
            ("paused", "Tạm dừng"),
        ],
        string="Trạng thái",
        default="draft",
        required=True,
    )
    target_segment = fields.Selection(
        [
            ("all", "Tất cả khách hàng"),
            ("b2b", "Doanh nghiệp"),
            ("b2c", "Cá nhân"),
            ("vip", "Khách hàng VIP"),
            ("new", "Khách hàng mới"),
        ],
        string="Phân khúc mục tiêu",
        default="all",
        required=True,
    )
    currency_id = fields.Many2one(
        "res.currency",
        string="Tiền tệ",
        required=True,
        default=lambda self: self.env.company.currency_id,
    )
    budget = fields.Monetary("Ngân sách", currency_field="currency_id", default=0)
    attributed_revenue = fields.Monetary(
        "Doanh thu ghi nhận",
        currency_field="currency_id",
        default=0,
    )
    reach = fields.Integer("Lượt tiếp cận", default=0)
    conversions = fields.Integer("Chuyển đổi", default=0)
    roi_percent = fields.Float(
        "ROI (%)",
        compute="_compute_performance",
        store=True,
        aggregator="avg",
    )
    conversion_rate = fields.Float(
        "Tỷ lệ chuyển đổi (%)",
        compute="_compute_performance",
        store=True,
        aggregator="avg",
    )

    # --- SỬA ĐỔI: Liên kết với module Nhân sự ---
    nhan_vien_id = fields.Many2one('nhan_vien', string="Nhân viên phụ trách", ondelete='set null')

    @api.depends("budget", "attributed_revenue", "reach", "conversions")
    def _compute_performance(self):
        for record in self:
            record.roi_percent = (
                ((record.attributed_revenue - record.budget) / record.budget) * 100
                if record.budget
                else 0
            )
            record.conversion_rate = (
                record.conversions / record.reach * 100
                if record.reach
                else 0
            )

    @api.model
    def workspace_can_create(self):
        return self.env.user.has_group("quan_ly_khach_hang.group_qlkh_manager")

    @api.constrains('start_date', 'end_date')
    def _check_campaign_dates(self):
        for record in self:
            if record.start_date and record.end_date and record.end_date < record.start_date:
                raise ValidationError("Ngày kết thúc chiến dịch không được trước ngày bắt đầu.")

    @api.constrains("budget", "attributed_revenue", "reach", "conversions")
    def _check_campaign_metrics(self):
        for record in self:
            if record.budget < 0 or record.attributed_revenue < 0:
                raise ValidationError("Ngân sách và doanh thu không được âm.")
            if record.reach < 0 or record.conversions < 0:
                raise ValidationError("Lượt tiếp cận và chuyển đổi không được âm.")
            if record.conversions > record.reach:
                raise ValidationError("Số lượt chuyển đổi không được vượt lượt tiếp cận.")

    @api.depends('marketing_campaign_id', 'marketing_campaign_name')
    def _compute_display_name(self):
        for record in self:
            record.display_name = (
                f"[{record.marketing_campaign_id or ''}] {record.marketing_campaign_name or ''}"
            ).strip()