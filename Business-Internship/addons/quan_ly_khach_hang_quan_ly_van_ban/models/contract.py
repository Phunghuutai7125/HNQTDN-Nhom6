from odoo import models
from odoo.exceptions import UserError


class Contract(models.Model):
    _inherit = 'contract'

    def action_ky_ket_hop_dong(self):
        draft_contracts = self.filtered(lambda contract: contract.state == "draft")
        result = super().action_ky_ket_hop_dong()
        registers = self.env['document_register']
        document_types = self.env['document_type']
        documents = self.env['document_incoming']

        register = registers.search([], limit=1)
        document_type = document_types.search([('name', 'ilike', 'Hợp đồng')], limit=1)
        if not document_type:
            document_type = document_types.search([], limit=1)
        if not register or not document_type:
            raise UserError(self.env._(
                "Configure a document register and document type before confirming contracts."
            ))

        for contract in draft_contracts:
            document_number = contract.contract_id or f"HD-{contract.id}"
            document = documents.search([
                ('document_number', '=', document_number),
                ('document_notation', '=', 'HĐ-KH'),
            ], limit=1)
            if document:
                continue
            documents.create({
                'name': f"{document_number}/HĐ-KH",
                'document_number': document_number,
                'document_notation': 'HĐ-KH',
                'register_id': register.id,
                'document_type_id': document_type.id,
                'issue_date': contract.start_date,
                'summary': (
                    f"Hồ sơ lưu trữ Hợp đồng: {contract.contract_name}. "
                    f"Khách hàng: {contract.customer_id.display_name}."
                ),
                'customer_id': contract.customer_id.id,
                'priority_level': 'urgent',
            })
        return result
