{
    'name': 'DNU Professional Backend UI',
    'summary': 'Professional finishing styles for the Odoo backend',
    'version': '20.0.1.0.0',
    'license': 'LGPL-3',
    'category': 'Themes/Backend',
    'author': 'FIT-DNU',
    'depends': [
        'web',
        'dnu_ai_base',
        'muk_web_theme',
        'muk_web_appsbar',
        'contacts',
        'crm',
        'sale',
    ],
    'assets': {
        'web.assets_backend': [
            'dnu_ui_polish/static/src/scss/professional_backend.scss',
        ],
        'web.assets_frontend': [
            'dnu_ui_polish/static/src/scss/login.scss',
        ],
    },
    'installable': True,
    'application': False,
}
