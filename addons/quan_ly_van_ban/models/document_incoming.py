from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError
from datetime import datetime

class DocumentIncoming(models.Model):
    _name = 'document_incoming'
    _description = 'Văn bản đến'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    # --- 1. LIÊN KẾT MODULE KHÁCH HÀNG ---
    customer_id = fields.Many2one('customer', string='Khách hàng/Đối tác gửi', tracking=True,
                                 help="Chọn khách hàng nếu văn bản này đến từ đối tác đã lưu trong CRM")

    # --- 2. THÔNG TIN ĐỊNH DANH ---
    name = fields.Char(string='Số / Ký hiệu', required=True, tracking=True)
    register_id = fields.Many2one('document_register', string='Sổ văn bản', required=True)
    incoming_number = fields.Char(
        string='Số đến',
        required=True,
        tracking=True,
        default=lambda self: self._get_next_incoming_number(),
        readonly=True,
    )
    document_number = fields.Char(string='Số văn bản', required=True, tracking=True)
    document_notation = fields.Char(string='Ký hiệu', required=True, tracking=True)

    issuing_agency_id = fields.Many2one('document_external_agency', string='Cơ quan ban hành')

    # --- 3. THỜI GIAN VÀ NỘI DUNG ---
    received_date = fields.Date(string='Ngày đến', required=True, tracking=True, default=fields.Date.today)
    document_year_id = fields.Many2one('document_year', string='Năm văn bản đến')
    issue_date = fields.Date(string='Ngày ban hành', required=True, tracking=True)
    summary = fields.Text(string='Trích yếu', required=True)

    # --- 4. LIÊN KẾT MODULE NHÂN SỰ ---
    signer_id = fields.Many2one('nhan_vien', string='Người ký (Bên gửi)', help="Người ký trên văn bản gốc")
    signer_position = fields.Many2one('chuc_vu', string='Chức vụ người ký',
                                     compute='_compute_signer_position', store=True)

    document_type_id = fields.Many2one('document_type', string='Loại văn bản', required=True)
    document_field_id = fields.Many2one('document_field', string='Lĩnh vực')

    priority_level = fields.Selection([
        ('normal', 'Bình thường'),
        ('urgent', 'Khẩn'),
        ('very_urgent', 'Thượng khẩn'),
        ('express', 'Hỏa tốc'),
    ], string='Độ khẩn', default='normal', tracking=True)

    security_level = fields.Selection([
        ('public', 'Công khai'),
        ('internal', 'Nội bộ'),
        ('confidential', 'Mật'),
        ('ultra_classified', 'Tuyệt mật'),
        ('top_secret', 'Tối mật'),
    ], string='Độ mật', default='public')

    receiving_method = fields.Selection([
        ('email', 'Email'),
        ('post', 'Bưu điện'),
        ('direct', 'Gửi trực tiếp')
    ], string='Phương thức nhận')

    # --- QUẢN LÝ XỬ LÝ (LIÊN KẾT NHÂN SỰ) ---
    creator_id = fields.Many2one('nhan_vien', string='Người nhập', default=lambda self: self.env.user.employee_id.id if hasattr(self.env.user, 'employee_id') else False)
    response_document_id = fields.Many2one('document_outgoing', string='Hồi đáp bằng văn bản đi')

    attachment_ids = fields.Many2many('ir.attachment', string='Tệp đính kèm')

    office_leader_id = fields.Many2one('nhan_vien', string='Lãnh đạo văn phòng')
    office_advisor_id = fields.Many2one('nhan_vien', string='Tham mưu')
    leader_id = fields.Many2one('nhan_vien', string='Lãnh đạo phê duyệt')
    leader_instruction = fields.Text(string='Chỉ đạo')

    processing_unit_id = fields.Many2one('document_internal_department', string='Đơn vị xử lý')
    processing_deadline = fields.Date(string='Hạn xử lý')
    processor_id = fields.Many2one('nhan_vien', string='Người xử lý chính')

    cooperating_unit_ids = fields.Many2many('document_internal_department', string='Đơn vị phối hợp')
    cooperating_user_ids = fields.Many2many('nhan_vien', 'doc_in_coop_user_rel', 'doc_id', 'emp_id', string='Người phối hợp')
    viewers_ids = fields.Many2many('nhan_vien', 'doc_in_view_user_rel', 'doc_id', 'emp_id', string='Người xem')

    state = fields.Selection([
        ('pending', 'Chờ xử lý'),
        ('processing', 'Đang xử lý'),
        ('processed', 'Đã xử lý'),
        ('rejected', 'Từ chối'),
    ], string='Trạng thái', default='pending', tracking=True)

    processed_datetime = fields.Datetime(string='Ngày hoàn thành')

    # --- LOGIC ---
    @api.depends('signer_id', 'signer_id.lich_su_cong_tac_ids')
    def _compute_signer_position(self):
        for record in self:
            history = record.signer_id.lich_su_cong_tac_ids[:1]
            record.signer_position = history.chuc_vu_id if history else False

    def _get_next_incoming_number(self):
        last_record = self.search([], order="id desc", limit=1)
        next_number = (int(last_record.incoming_number) + 1) if last_record and last_record.incoming_number.isdigit() else 1
        return str(next_number)

    @api.onchange('document_type_id', 'issuing_agency_id', 'customer_id')
    def _onchange_document_notation(self):
        doc_type = self.document_type_id.short_name or ''
        agency = ''
        if self.issuing_agency_id:
            agency = self.issuing_agency_id.short_name
        elif self.customer_id:
            # Lấy mã khách hàng hoặc tên viết tắt nếu có
            agency = "KH"

        if doc_type and agency:
            self.document_notation = f"{doc_type}-{agency}"

    @api.onchange('document_number', 'document_notation')
    def _onchange_name(self):
        if self.document_number and self.document_notation:
            self.name = f"{self.document_number}/{self.document_notation}"

    @api.onchange('received_date')
    def _onchange_received_date(self):
        if self.received_date:
            year = str(self.received_date.year)
            doc_year = self.env['document_year'].search([('name', '=', year)], limit=1)
            self.document_year_id = doc_year.id if doc_year else False

    @api.constrains('issue_date', 'received_date')
    def _check_incoming_dates(self):
        for record in self:
            if record.issue_date and record.received_date and record.issue_date > record.received_date:
                raise ValidationError("Ngày ban hành không được sau ngày đến.")

    def action_open_status_wizard(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Cập nhật trạng thái',
            'res_model': 'document_incoming_status_wizard',
            'view_mode': 'form',
            'view_id': self.env.ref('quan_ly_van_ban.view_document_incoming_status_wizard_form').id,
            'target': 'new',
            'context': {'default_document_id': self.id},
        }

    def action_open_ai_analysis(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("AI document analysis"),
            "res_model": "document.incoming.ai",
            "view_mode": "form",
            "target": "new",
            "context": {"default_document_id": self.id},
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
        self.env['document_incoming_history'].create([
            {
                'document_id': record.id,
                'state': record.state,
                'note': 'Khởi tạo',
            }
            for record in records
        ])
        return records

    def write(self, vals):
        if vals.get('state') == 'processed' and any(
            record.state != 'processed' for record in self
        ):
            for record in self:
                if not record.processor_id:
                    raise UserError("Không thể hoàn thành văn bản đến khi chưa có người xử lý.")
                if not record.leader_instruction and not record.response_document_id:
                    raise UserError("Không thể hoàn thành văn bản đến khi chưa có kết quả hoặc văn bản phản hồi.")
        # Chỉ gọi lệnh tạo lịch sử khi trạng thái THỰC SỰ thay đổi
        if 'state' in vals:
            for record in self:
                if record.state != vals['state']:
                    self.env['document_incoming_history'].create({
                        'document_id': record.id,
                        'state': vals['state'],
                        'note': 'Cập nhật trạng thái'
                    })
        return super(DocumentIncoming, self).write(vals)