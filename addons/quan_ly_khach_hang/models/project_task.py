from odoo import api, fields, models


class ProjectTask(models.Model):
    _name = 'project_task'
    _description = 'Bảng chứa thông tin nhiệm vụ'
    _project_task_id_unique = models.Constraint(
        'UNIQUE(project_task_id)', 'Mã nhiệm vụ phải là duy nhất!'
    )
    _source_interaction_unique = models.Constraint(
        'UNIQUE(source_interaction_id)',
        'Một tương tác chỉ được tạo một nhiệm vụ chăm sóc tiếp theo!',
    )
    _contract_unique = models.Constraint(
        'UNIQUE(contract_id)', 'Một hợp đồng chỉ được tạo một nhiệm vụ triển khai!',
    )

    project_task_id = fields.Char("Mã nhiệm vụ", required=True)
    customer_id = fields.Many2one('customer', string="Khách hàng", required=True, ondelete='cascade')
    name = fields.Char("Tên nhiệm vụ", required=True)
    deadline = fields.Date("Hạn chót", required=True)
    actual_completion_date = fields.Date("Thời gian hoàn thành thực tế")
    description = fields.Text("Mô tả")

    # --- SỬA ĐỔI: Liên kết với module Nhân sự ---
    nhan_vien_id = fields.Many2one('nhan_vien', string="Nhân viên phụ trách", ondelete='set null')
    priority = fields.Selection(
        [
            ("low", "Thấp"),
            ("normal", "Bình thường"),
            ("high", "Cao"),
            ("urgent", "Khẩn cấp"),
        ],
        string="Ưu tiên",
        default="normal",
        required=True,
    )
    tag_ids = fields.Many2many("qlkh.tag", string="Thẻ")
    source_interaction_id = fields.Many2one(
        "crm_interact",
        string="Tương tác nguồn",
        ondelete="set null",
        copy=False,
    )
    contract_id = fields.Many2one(
        "contract",
        string="Hợp đồng",
        ondelete="set null",
        copy=False,
    )
    state = fields.Selection(
        [
            ("todo", "Cần làm"),
            ("in_progress", "Đang thực hiện"),
            ("review", "Chờ duyệt"),
            ("done", "Hoàn thành"),
        ],
        string="Trạng thái",
        default="todo",
        required=True,
    )

    is_overdue = fields.Boolean("Quá hạn", compute="_compute_is_overdue", store=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("actual_completion_date") and "state" not in vals:
                vals["state"] = "done"
        return super().create(vals_list)

    def write(self, vals):
        vals = dict(vals)
        if vals.get("state") == "done" and not vals.get("actual_completion_date"):
            vals["actual_completion_date"] = fields.Date.today()
        elif vals.get("actual_completion_date") and "state" not in vals:
            vals["state"] = "done"
        return super().write(vals)

    def action_mark_done(self):
        self.write({"state": "done"})
        return True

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