# File: addons/ql_van_ban/models/document_agency_level.py

from odoo import models, fields

class DocumentAgencyLevel(models.Model):
    _name = 'document_agency_level'  
    _description = 'Cấp ban hành'
    
    name = fields.Char(string='Tên cấp ban hành', required=True)
    code = fields.Char(string='Mã cấp', required=True)
    description = fields.Text(string='Mô tả')