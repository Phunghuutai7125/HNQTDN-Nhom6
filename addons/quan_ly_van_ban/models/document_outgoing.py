from odoo import models, fields, api
from odoo.exceptions import ValidationError

class DocumentOutgoing(models.Model):
    _name = 'document_outgoing'
    _description = 'Văn bản đi'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    # --- 1. LIÊN KẾT KHÁCH HÀNG (NƠI NHẬN) ---
    customer_id = fields.Many2one('customer', string='Gửi đến Khách hàng', tracking=True,
                                 help="Chọn khách hàng nếu văn bản này gửi cho đối tác/khách hàng")

    name = fields.Char(string='Số, ký hiệu', required=True, tracking=True)
    out_number = fields.Char(
        string='Số đi',
        required=True,
        tracking=True,
        default=lambda self: self._get_next_out_number(),
        readonly=True,
    )
    outgoing_number = fields.Integer(string='Số thứ tự', tracking=True)
    document_number = fields.Char(string='Số văn bản', required=True, tracking=True)
    document_notation = fields.Char(string='Ký hiệu', required=True, tracking=True)
    register_id = fields.Many2one('document_register', string='Sổ văn bản đi', required=True)
    document_type_id = fields.Many2one('document_type', string='Loại văn bản', required=True)

    signing_date = fields.Date(string='Ngày ký', required=True, default=fields.Date.today)
    issue_date = fields.Date(string='Ngày ban hành', required=True)
    document_field_id = fields.Many2one('document_field', string='Lĩnh vực')
    summary = fields.Text(string='Trích yếu', required=True)
    document_year_id = fields.Many2one('document_year', string='Năm văn bản đi')

    # --- 2. LIÊN KẾT NHÂN SỰ (NGƯỜI KÝ NỘI BỘ) ---
    signer_id = fields.Many2one('nhan_vien', string='Người ký', required=True)
    signer_position = fields.Many2one('chuc_vu', string='Chức vụ', compute='_compute_signer_position', store=True)

    issuing_agency_id = fields.Many2one('document_external_agency', string='Cơ quan ban hành', required=True)

    drafting_unit_id = fields.Many2one('document_internal_department', string='Đơn vị soạn thảo')
    drafter_id = fields.Many2one('nhan_vien', string='Người soạn thảo')

    copy_number = fields.Integer(string='Số bản')
    page_number = fields.Integer(string='Số trang')
    archive_number = fields.Integer(string='Số bản lưu')

    priority_level = fields.Selection([('normal', 'Bình thường'), ('urgent', 'Khẩn'), ('very_urgent', 'Thượng khẩn'), ('express', 'Hỏa tốc')], string='Độ khẩn', default='normal')
    security_level = fields.Selection([('public', 'Công khai'), ('internal', 'Nội bộ'), ('confidential', 'Mật'), ('ultra_classified', 'Tuyệt mật'), ('top_secret', 'Tối mật')], string='Độ mật', default='public')
    sending_method = fields.Selection([('email', 'Email'), ('post', 'Bưu điện'), ('direct', 'Gửi trực tiếp')], string='Phương thức gửi')

    creator_id = fields.Many2one('nhan_vien', string='Người nhập')

    is_reply_required = fields.Boolean(string='Cần trả lời')
    is_qppl = fields.Boolean(string='Là văn bản QPPL')

    attachment_ids = fields.Many2many('ir.attachment', string='Tệp đính kèm')

    state = fields.Selection([('pending', 'Chờ xử lý'), ('processing', 'Đang xử lý'), ('processed', 'Đã xử lý'), ('rejected', 'Từ chối')], string='Trạng thái', default='pending', tracking=True)
    processed_datetime = fields.Datetime(string='Ngày hoàn thành')

    @api.depends('signer_id', 'signer_id.lich_su_cong_tac_ids')
    def _compute_signer_position(self):
        for record in self:
            history = record.signer_id.lich_su_cong_tac_ids[:1]
            record.signer_position = history.chuc_vu_id if history else False

    def _get_next_out_number(self):
        last = self.search([], order="id desc", limit=1)
        return str(int(last.out_number) + 1) if last and str(last.out_number).isdigit() else "1"

    @api.onchange('document_type_id', 'issuing_agency_id')
    def _onchange_document_notation(self):
        if self.document_type_id and self.issuing_agency_id:
            self.document_notation = f"{self.document_type_id.short_name}-{self.issuing_agency_id.short_name}"

    @api.onchange('document_number', 'document_notation')
    def _onchange_name(self):
        if self.document_number and self.document_notation:
            self.name = f"{self.document_number}/{self.document_notation}"

    @api.onchange('signing_date')
    def _onchange_signing_date(self):
        if self.signing_date:
            year = str(self.signing_date.year)
            dy = self.env['document_year'].search([('name', '=', year)], limit=1)
            self.document_year_id = dy.id if dy else False

    @api.constrains('signing_date', 'issue_date')
    def _check_outgoing_dates(self):
        for record in self:
            if record.signing_date and record.issue_date and record.issue_date < record.signing_date:
                raise ValidationError("Ngày ban hành không được trước ngày ký.")

    def action_open_status_wizard(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Cập nhật trạng thái',
            'res_model': 'document_outgoing_status_wizard',
            'view_mode': 'form',
            'view_id': self.env.ref('quan_ly_van_ban.view_document_outgoing_status_wizard_form').id,
            'target': 'new',
            'context': {'default_document_id': self.id},
        }

    # --- ACTION CHO SMART BUTTON ---
    def action_view_customer(self):
        self.ensure_one()
        if self.customer_id:
            return {
                'type': 'ir.actions.act_window',
                'res_model': 'customer',
                'view_mode': 'form',
                'res_id': self.customer_id.id,
                'target': 'current',
            }
        return {'type': 'ir.actions.act_window_close'}

    # --- LOGIC XỬ LÝ LỊCH SỬ ĐÃ TỐI ƯU ---
    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        self.env['document_outgoing_history'].create([
            {
                'document_id': record.id,
                'state': record.state,
                'note': 'Khởi tạo',
            }
            for record in records
        ])
        return records

    def write(self, vals):
        # Chỉ gọi lệnh tạo lịch sử khi trạng thái THỰC SỰ thay đổi
        if 'state' in vals:
            for record in self:
                if record.state != vals['state']:
                    self.env['document_outgoing_history'].create({
                        'document_id': record.id,
                        'state': vals['state'],
                        'note': 'Cập nhật trạng thái'
                    })
        return super(DocumentOutgoing, self).write(vals)