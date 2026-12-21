# Copyright 2026 (tm) and all its contributors (https://numigi.com/r/home)
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).


from odoo import models, fields


class ResPartnerRelationAll(models.Model):

    _inherit = "res.partner.relation.all"

    res_model = fields.Char(copy=False)
    res_id = fields.Integer(copy=False)
    active = fields.Boolean(copy=False)
