# -*- coding: utf-8 -*-
{
    'name': "Trợ lý AI nhân sự",
    'summary': "Hỏi đáp dữ liệu nhân sự bằng tiếng Việt",
    'author': "My Company",
    'category': 'Uncategorized',
    'license': 'LGPL-3',
    'version': '20.0.1.0.0',
    'depends': ['dnu_ai_base', 'nhan_su'],
    'data': [
        'security/ir.access.csv',
        'views/nhan_su_ai_hoi.xml',
    ],
    'application': False,
}
