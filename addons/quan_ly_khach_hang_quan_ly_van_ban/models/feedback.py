from datetime import date

from odoo import models
from odoo.exceptions import UserError


class Feedback(models.Model):
    _inherit = 'feedback'

    def _trigger_emergency_workflow(self):
        if not self:
            return self.env["project_task"]
        result = super()._trigger_emergency_workflow()
        register = self.env['document_register'].search([], limit=1)
        document_type = self.env['document_type'].search([], limit=1)
        if not register or not document_type:
            raise UserError(self.env._(
                "Configure a document register and document type before processing urgent feedback."
            ))

        for feedback in self:
            document_number = f"SOS-{feedback.id}"
            document = self.env['document_incoming'].search([
                ('document_number', '=', document_number),
                ('document_notation', '=', 'SOS'),
            ], limit=1)
            if document:
                continue
            self.env['document_incoming'].create({
                'name': f"BC/SOS/{feedback.id}",
                'document_number': document_number,
                'document_notation': 'SOS',
                'issue_date': date.today(),
                'register_id': register.id,
                'document_type_id': document_type.id,
                'summary': (
                    f"Báo cáo sự cố khẩn cấp: Khách hàng "
                    f"{feedback.customer_id.customer_name} phàn nàn. "
                    f"Chi tiết: {feedback.feedback}"
                ),
                'customer_id': feedback.customer_id.id,
                'priority_level': 'express',
            })
        return result
