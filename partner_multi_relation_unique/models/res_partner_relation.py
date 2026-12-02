# Copyright 2026 (tm) and all its contributors (https://numigi.com/r/home)
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).


from odoo import _, api, models
from odoo.exceptions import ValidationError
from odoo.osv import expression


class ResPartnerRelation(models.Model):
    _inherit = "res.partner.relation"

    @api.constrains(
        "type_id",
        "left_partner_id",
        "right_partner_id",
        "date_start",
        "date_end",
    )
    def _check_unique_partner_relation(self):
        if self.env.context.get("skip_unique_relation_check"):
            return
        self._validate_unique_partner_relation()

    def _validate_unique_partner_relation(self):
        for record in self:
            record._validate_record_uniqueness()

    def _get_extra_duplicate_records(self):
        kept_relations = self.browse()
        extra_relations = self.browse()
        for relation in self:
            if relation._conflicts_with_kept_relations(kept_relations):
                extra_relations |= relation
            else:
                kept_relations |= relation
        return extra_relations

    def _conflicts_with_kept_relations(self, kept_relations):
        same_type_kept = kept_relations.filtered(lambda r: r.type_id == self.type_id)
        overlapping_kept = same_type_kept.filtered(self._overlaps_with_relation)
        return self._has_side_conflict_in_records(overlapping_kept)

    def _overlaps_with_relation(self, other):
        starts_after_end = (
            self.date_end and other.date_start and other.date_start > self.date_end
        )
        ends_before_start = (
            self.date_start and other.date_end and other.date_end < self.date_start
        )
        return not (starts_after_end or ends_before_start)

    def _has_side_conflict_in_records(self, candidates):
        left_conflict = self._matches_left_conflict_in_records(candidates)
        right_conflict = self._matches_right_conflict_in_records(candidates)
        return left_conflict or right_conflict

    def _matches_left_conflict_in_records(self, candidates):
        if not self.type_id.is_unique_left:
            return False
        return any(self._shares_left_partner(other) for other in candidates)

    def _matches_right_conflict_in_records(self, candidates):
        if not self.type_id.is_unique_right:
            return False
        return any(self._shares_right_partner(other) for other in candidates)

    def _shares_left_partner(self, other):
        if self.type_id.is_symmetric:
            return self.left_partner_id in (
                other.left_partner_id | other.right_partner_id
            )
        return other.left_partner_id == self.left_partner_id

    def _shares_right_partner(self, other):
        if self.type_id.is_symmetric:
            return self.right_partner_id in (
                other.left_partner_id | other.right_partner_id
            )
        return other.right_partner_id == self.right_partner_id

    def _validate_record_uniqueness(self):
        self._validate_left_partner_uniqueness()
        self._validate_right_partner_uniqueness()

    def _validate_left_partner_uniqueness(self):
        if self._has_left_uniqueness_conflict():
            raise ValidationError(
                _(
                    "Partner '%(partner)s' cannot have the relation "
                    "'%(relation)s' more than once.",
                    partner=self.left_partner_id.display_name,
                    relation=self.type_id.name,
                )
            )

    def _validate_right_partner_uniqueness(self):
        if self._has_right_uniqueness_conflict():
            raise ValidationError(
                _(
                    "Partner '%(partner)s' cannot have the relation "
                    "'%(relation)s' more than once.",
                    partner=self.right_partner_id.display_name,
                    relation=self.type_id.name_inverse or self.type_id.name,
                )
            )

    def _has_left_uniqueness_conflict(self):
        if not self.type_id.is_unique_left:
            return False
        domain = expression.AND(
            [
                self._get_base_conflict_domain(),
                self._get_left_partner_domain(),
            ]
        )
        return bool(self.search_count(domain))

    def _has_right_uniqueness_conflict(self):
        if not self.type_id.is_unique_right:
            return False
        domain = expression.AND(
            [
                self._get_base_conflict_domain(),
                self._get_right_partner_domain(),
            ]
        )
        return bool(self.search_count(domain))

    def _get_base_conflict_domain(self):
        return expression.AND(
            [
                [("id", "!=", self.id), ("type_id", "=", self.type_id.id)],
                self._get_date_start_overlap_domain(),
                self._get_date_end_overlap_domain(),
            ]
        )

    def _get_date_start_overlap_domain(self):
        if not self.date_end:
            return []
        return ["|", ("date_start", "=", False), ("date_start", "<=", self.date_end)]

    def _get_date_end_overlap_domain(self):
        if not self.date_start:
            return []
        return ["|", ("date_end", "=", False), ("date_end", ">=", self.date_start)]

    def _get_left_partner_domain(self):
        if self.type_id.is_symmetric:
            return self._get_any_side_partner_domain(self.left_partner_id)
        return [("left_partner_id", "=", self.left_partner_id.id)]

    def _get_right_partner_domain(self):
        if self.type_id.is_symmetric:
            return self._get_any_side_partner_domain(self.right_partner_id)
        return [("right_partner_id", "=", self.right_partner_id.id)]

    def _get_any_side_partner_domain(self, partner):
        return [
            "|",
            ("left_partner_id", "=", partner.id),
            ("right_partner_id", "=", partner.id),
        ]
