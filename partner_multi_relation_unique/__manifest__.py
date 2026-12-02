# Copyright 2026 (tm) and all its contributors (https://numigi.com/r/home)
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

{
    "name": "Partner Multi Relation Unique",
    "summary": "Enforce directional uniqueness on partner relations",
    "version": "18.0.1.0.0",
    "category": "Partner Management",
    "author": "Odoo Community Association (OCA)",
    "website": "https://github.com/OCA/partner-contact",
    "license": "LGPL-3",
    "depends": [
        "partner_multi_relation",
    ],
    "data": [
        "views/res_partner_relation_type.xml",
    ],
    "installable": True,
}
