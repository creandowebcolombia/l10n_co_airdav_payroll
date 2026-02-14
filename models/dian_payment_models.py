# -*- coding: utf-8 -*-
from odoo import models, fields

class PaymentForms(models.Model):
    _name = 'l10n_co_edi_jorels.payment_forms'
    _description = 'DIAN Payment Forms'

    name = fields.Char(required=True)
    code = fields.Char(required=True)

class PaymentMethods(models.Model):
    _name = 'l10n_co_edi_jorels.payment_methods'
    _description = 'DIAN Payment Methods'

    name = fields.Char(required=True)
    code = fields.Char(required=True)

class TypeEnvironments(models.Model):
    _name = 'l10n_co_edi_jorels.type_environments'
    _description = 'DIAN Environment Types'

    name = fields.Char(required=True)
    code = fields.Char(required=True)
