# -*- coding: utf-8 -*-
from odoo import fields, models

class ResCompany(models.Model):
    _inherit = 'res.company'

    # DIAN Payroll Settings
    dian_software_id = fields.Char(string='Software ID (DIAN Payroll)')
    dian_software_pin = fields.Char(string='Software PIN (DIAN Payroll)')
    dian_test_set_id = fields.Char(string='Test Set ID (DIAN Payroll)')
    
    # Certificate
    certificate_file_payroll = fields.Binary(string='Digital Certificate (.p12/.pfx)')
    certificate_key_payroll = fields.Char(string='Certificate Password')
    
    # Environment
    dian_environment = fields.Selection([
        ('1', 'Production'),
        ('2', 'Test / Habilitation')
    ], string='DIAN Environment', default='2')
    
    # Legacy/Compatibility fields (if needed by original code, but we are replacing it)
    # Keeping them just in case some other logic checks them, but typically we use the new ones.
