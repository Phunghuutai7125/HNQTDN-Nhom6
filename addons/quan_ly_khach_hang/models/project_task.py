from odoo import api, fields, models


class ProjectTask(models.Model):
    _name = 'project_task'
    _description = 'Bảng chứa thông tin nhiệm vụ'
    _project_task_id_unique = models.Constraint(
        'UNIQUE(project_task_id)', 'Mã nhiệm vụ phải là duy nhất!'
    )

    project_task_id = fields.Char("Mã nhiệm vụ", required=True)
    customer_id = fields.Many2one('customer', string="Khách hàng", required=True, ondelete='cascade')
    name = fields.Char("Tên nhiệm vụ", required=True)
    deadline = fields.Date("Hạn chót", required=True)
    actual_completion_date = fields.Date("Thời gian hoàn thành thực tế")

    # --- SỬA ĐỔI: Liên kết với module Nhân sự ---
    nhan_vien_id = fields.Many2one('nhan_vien', string="Nhân viên phụ trách", ondelete='set null')

    is_overdue = fields.Boolean("Quá hạn", compute="_compute_is_overdue", store=True)

    @api.depends('deadline', 'actual_completion_date')
    def _compute_is_overdue(self):
        today = fields.Date.today()
        for record in self:
            if not record.deadline:
                record.is_overdue = False
            elif record.actual_completion_date:
                record.is_overdue = record.actual_completion_date > record.deadline
            else:
                record.is_overdue = record.deadline < today

    @api.model
    def _cron_update_overdue_tasks(self):
        tasks = self.search([('actual_completion_date', '=', False)])
        tasks._compute_is_overdue()

    @api.depends('project_task_id', 'name')
    def _compute_display_name(self):
        for record in self:
            record.display_name = f"[{record.project_task_id or ''}] {record.name or ''}".strip()