from odoo import models, fields, api

class CrmLead(models.Model):
    _name = 'crm_lead'
    _table = 'qlkh_legacy_crm_lead'
    _description = 'Bảng chứa thông tin cơ hội'

    crm_lead_id = fields.Char("Mã cơ hội", required=True)
    crm_lead_name = fields.Char("Tên cơ hội")
    stage_id = fields.Many2one('crm_stage', string="Giai đoạn")
    customer_id = fields.Many2one('customer', string="Khách hàng")

    # --- THÊM MỚI: Nhân viên phụ trách ---
    nhan_vien_id = fields.Many2one('nhan_vien', string="Nhân viên phụ trách")

    probability = fields.Float("Xác suất thành công (%)", compute='_compute_probability', store=True)
    expected_revenue = fields.Float("Doanh thu dự kiến")

    @api.depends('stage_id')
    def _compute_probability(self):
        for record in self:
            if record.stage_id:
                record.probability = record.stage_id.probability