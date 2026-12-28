{
    'name': "DNU AI Base",
    'summary': "Gemini API integration shared by DNU business apps",
    'author': "FIT-DNU",
    'license': 'LGPL-3',
    'category': 'Technical',
    'version': '20.0.1.0.0',
    'depends': ['base', 'web'],
    'external_dependencies': {'python': ['requests']},
    'assets': {
        'web.assets_backend': [
            'dnu_ai_base/static/src/ai_chat/ai_chat.js',
            'dnu_ai_base/static/src/ai_chat/ai_chat.xml',
            'dnu_ai_base/static/src/ai_chat/ai_chat.scss',
            'dnu_ai_base/static/src/ui/erp_views.scss',
        ],
    },
    'installable': True,
    'application': False,
}
