# Copyright 2026 (tm) and all its contributors (https://numigi.com/r/home)
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import api, fields, models, _


class ResPartnerRelationType(models.Model):
    _inherit = "res.partner.relation.type"

    is_unique_left = fields.Boolean(
        string="Unique Direct Relation",
        help=(
            "If checked, a partner on the left side cannot have this relation "
            "more than once during overlapping periods."
        ),
    )
    is_unique_right = fields.Boolean(
        string="Unique Inverse Relation",
        help=(
            "If checked, a partner on the right side cannot have this inverse "
            "relation more than once during overlapping periods."
        ),
    )

    _sql_constraints = [
        (
            "name_inverse_uniq",
            "UNIQUE(name, name_inverse)",
            "A relation type with the same name and inverse name already exists.",
        ),
    ]

    def copy_data(self, default=None):
        vals_list = super().copy_data(default=default)
        return [
            dict(
                vals,
                name=_("%s (copy)", record.name),
                name_inverse=record._get_copied_inverse_name(),
            )
            for record, vals in zip(self, vals_list)
        ]

    def _get_copied_inverse_name(self):
        if self.is_symmetric or not self.name_inverse:
            return _("%s (copy)", self.name)
        return _("%s (copy)", self.name_inverse)

    @api.onchange("is_symmetric", "is_unique_left")
    def _onchange_symmetric_uniqueness(self):
        for record in self.filtered("is_symmetric"):
            record.is_unique_right = record.is_unique_left

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records._sync_symmetric_uniqueness()
        return records

    def write(self, vals):
        res = super().write(vals)
        self._sync_symmetric_uniqueness()
        return res

    @api.constrains("is_unique_left", "is_unique_right", "is_symmetric")
    def _check_existing_relations_uniqueness(self):
        self._sync_symmetric_uniqueness()
        records_to_check = self.filtered(self._should_enforce_existing_uniqueness)
        for record in records_to_check:
            record._handle_duplicate_existing_relations()

    def _sync_symmetric_uniqueness(self):
        mismatched = self.filtered(self._has_symmetric_uniqueness_mismatch)
        for record in mismatched:
            record.is_unique_right = record.is_unique_left

    def _has_symmetric_uniqueness_mismatch(self, record):
        return record.is_symmetric and record.is_unique_right != record.is_unique_left

    def _should_enforce_existing_uniqueness(self, record):
        has_uniqueness = record.is_unique_left or record.is_unique_right
        return has_uniqueness and record.handle_invalid_onchange != "ignore"

    def _handle_duplicate_existing_relations(self):
        duplicates = self._find_duplicate_relations()
        if not duplicates:
            return
        self._apply_invalid_handling_policy(duplicates)

    def _find_duplicate_relations(self):
        relations = self.env["res.partner.relation"].search(
            self._get_active_relations_domain()
        )
        ordered_relations = relations.sorted(self._get_relation_priority_key)
        return ordered_relations._get_extra_duplicate_records()

    def _get_relation_priority_key(self, relation):
        return (bool(relation.date_start), relation.date_start, relation.id)

    def _get_active_relations_domain(self):
        domain = [("type_id", "=", self.id)]
        if self._is_end_policy():
            today = fields.Date.context_today(self)
            return domain + ["|", ("date_end", "=", False), ("date_end", ">", today)]
        return domain

    def _apply_invalid_handling_policy(self, duplicates):
        if self._is_delete_policy():
            duplicates.unlink()
        elif self._is_end_policy():
            self._end_or_delete_future_duplicates(duplicates)
        else:
            duplicates._validate_unique_partner_relation()

    def _is_delete_policy(self):
        return self.handle_invalid_onchange == "delete"

    def _is_end_policy(self):
        return self.handle_invalid_onchange == "end"

    def _end_or_delete_future_duplicates(self, duplicates):
        today = fields.Date.context_today(self)
        future_relations = duplicates.filtered(self._is_future_relation)
        ongoing_relations = duplicates - future_relations
        future_relations.unlink()
        ongoing_relations.with_context(skip_unique_relation_check=True).write(
            {"date_end": today}
        )

    def _is_future_relation(self, relation):
        today = fields.Date.context_today(self)
        return bool(relation.date_start and relation.date_start > today)
