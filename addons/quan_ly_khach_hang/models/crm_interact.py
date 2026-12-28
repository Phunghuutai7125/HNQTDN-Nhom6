from odoo import models, fields, api

class CrmInteract(models.Model):
    _name = 'crm_interact'
    _description = 'Bảng chứa thông tin tương tác'

    crm_interact_id = fields.Char("Mã tương tác", required=True)
    crm_interact_name = fields.Char("Tên tương tác")
    customer_id = fields.Many2one('customer', string="Khách hàng", required=True, ondelete='cascade')
    interaction_type = fields.Selection([
        ('call', 'Cuộc gọi'),
        ('email', 'Email'),
        ('meeting', 'Meeting')
    ], string="Loại tương tác", required=True)
    date = fields.Datetime("Ngày tương tác", required=True)
    note = fields.Text("Ghi chú về tương tác")

    # --- ĐÃ SỬA: 'employee' thành 'nhan_vien' ---
    employee_id = fields.Many2one('nhan_vien', string="Nhân viên", ondelete='set null')
    next_action_date = fields.Date("Ngày cần chăm sóc tiếp")
    next_action_note = fields.Char("Nội dung chăm sóc tiếp")

    @api.model_create_multi
    def create(self, vals_list):
        employee = self.env["nhan_vien"].sudo().search(
            [("user_id", "=", self.env.user.id), ("employment_status", "=", "active")],
            limit=1,
        )
        for vals in vals_list:
            if not vals.get("employee_id") and employee:
                vals["employee_id"] = employee.id
        interactions = super().create(vals_list)
        for interaction in interactions.filtered("next_action_date"):
            self.env["project_task"].create({
                "project_task_id": f"TASK-INT-{interaction.id}",
                "customer_id": interaction.customer_id.id,
                "name": interaction.next_action_note or (
                    f"Chăm sóc tiếp khách hàng {interaction.customer_id.customer_name}"
                ),
                "deadline": interaction.next_action_date,
                "nhan_vien_id": interaction.employee_id.id,
                "source_interaction_id": interaction.id,
            })
        return interactions

    @api.depends('crm_interact_id', 'crm_interact_name')
    def _compute_display_name(self):
        for record in self:
            record.display_name = (
                f"[{record.crm_interact_id or ''}] {record.crm_interact_name or ''}"
            ).strip()