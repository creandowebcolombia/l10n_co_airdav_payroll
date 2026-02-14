# -*- coding: utf-8 -*-

{
    'name': 'Nomina Electronica AIRDAV',
    'summary': 'Emisión de Nómina Electrónica DIAN (Colombia) para Odoo Community',
    'version': '18.0.1.0.0',
    'category': 'Human Resources/Payroll',
    'author': 'Aldair Florez Acuña',
    'website': 'https://github.com/creandowebcolombia/l10n_co_airdav_payroll',
    "license": "AGPL-3",
    'application': False,
    'installable': True,
    'depends': [
        'hr',
        'hr_payroll',
        ],
    'description': '''

========================

''',    
    'data': [
        'security/ir.model.access.csv',
        'wizard/hr_epayslips_by_employees_view.xml',
        'views/hr_payslip_view.xml',
        'views/res_company_view.xml',
        'data/epayslip_bach_data.xml'
    ],
    'qweb': [
    ]
}
