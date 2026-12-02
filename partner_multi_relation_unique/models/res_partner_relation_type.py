# Copyright 2026 (tm) and all its contributors (https://numigi.com/r/home)
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).

from odoo import api, fields, models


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

    def check_existing(self, vals=None):
        res = super().check_existing(vals=vals)
        if not self._has_uniqueness_vals_change(vals):
            return res
        records_to_check = self.filtered(self._should_enforce_existing_uniqueness)
        for record in records_to_check:
            record._handle_duplicate_existing_relations()
        return res

    def _sync_symmetric_uniqueness(self):
        mismatched = self.filtered(self._has_symmetric_uniqueness_mismatch)
        for record in mismatched:
            record.write({"is_unique_right": record.is_unique_left})

    def _has_symmetric_uniqueness_mismatch(self, record):
        return record.is_symmetric and record.is_unique_right != record.is_unique_left

    def _has_uniqueness_vals_change(self, vals):
        if not vals:
            return True
        watched_fields = {"is_unique_left", "is_unique_right", "is_symmetric"}
        return bool(watched_fields.intersection(vals))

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
            self._get_active_relations_domain(),
            order="date_start asc, id asc",
        )
        return relations._get_extra_duplicate_records()

    def _get_active_relations_domain(self):
        domain = [("type_id", "=", self.id)]
        if self.handle_invalid_onchange == "end":
            today = fields.Date.context_today(self)
            return domain + ["|", ("date_end", "=", False), ("date_end", ">", today)]
        return domain

    def _apply_invalid_handling_policy(self, duplicates):
        if self.handle_invalid_onchange == "delete":
            duplicates.unlink()
        elif self.handle_invalid_onchange == "end":
            self._end_or_delete_future_duplicates(duplicates)
        else:
            duplicates._validate_unique_partner_relation()

    def _end_or_delete_future_duplicates(self, duplicates):
        today = fields.Date.context_today(self)
        future_relations = duplicates.filtered(
            lambda r: r.date_start and r.date_start > today
        )
        ongoing_relations = duplicates - future_relations
        future_relations.unlink()
        ongoing_relations.with_context(skip_unique_relation_check=True).write(
            {"date_end": today}
        )