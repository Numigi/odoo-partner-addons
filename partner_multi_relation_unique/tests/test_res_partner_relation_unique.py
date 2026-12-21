# Copyright 2026 (tm) and all its contributors (https://numigi.com/r/home)
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).


from datetime import timedelta

import pytest

from odoo import fields
from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase


class TestResPartnerRelationUnique(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        partner_model = cls.env["res.partner"]
        cls.customer = partner_model.create({"name": "Customer"})
        cls.supplier = partner_model.create({"name": "Supplier"})
        cls.third_sponsor = partner_model.create({"name": "Third Sponsor"})
        cls.partner_4444 = partner_model.create({"name": "4444"})
        cls.partner_rrrr = partner_model.create({"name": "rrrr"})
        cls.sponsor_type = cls.env["res.partner.relation.type"].create(
            {
                "name": "Sponsor of",
                "name_inverse": "is sponsored by",
                "is_unique_right": True,
                "handle_invalid_onchange": "restrict",
            }
        )

    def test_second_sponsor_for_same_partner_raises_error(self):
        self._create_sponsorship(self.customer, self.partner_4444)
        with pytest.raises(ValidationError, match="4444"):
            self._create_sponsorship(self.supplier, self.partner_4444)

    def test_same_sponsor_for_multiple_partners_is_allowed(self):
        first = self._create_sponsorship(self.customer, self.partner_4444)
        second = self._create_sponsorship(self.customer, self.partner_rrrr)
        assert first.exists() and second.exists()

    def test_duplicate_created_from_relation_all_inverse_raises_error(self):
        self._create_sponsorship(self.customer, self.partner_4444)
        inverse_selection = self._get_inverse_type_selection()
        with pytest.raises(ValidationError, match="is sponsored by"):
            self._create_inverse_relation_all(inverse_selection)

    def test_unique_left_blocks_second_direct_relation(self):
        self.sponsor_type.write({"is_unique_left": True, "is_unique_right": False})
        self._create_sponsorship(self.customer, self.partner_4444)
        with pytest.raises(ValidationError, match="Customer"):
            self._create_sponsorship(self.customer, self.partner_rrrr)

    def test_non_overlapping_periods_allow_new_sponsor(self):
        first = self._create_sponsorship(self.customer, self.partner_4444)
        first.write({"date_end": "2025-12-31"})
        second = self._create_dated_sponsorship(self.supplier, "2026-01-01")
        assert second.exists()

    def test_symmetric_unique_type_blocks_partner_on_opposite_side(self):
        married_type = self._create_symmetric_unique_type()
        self._create_typed_relation(married_type, self.customer, self.partner_4444)
        with pytest.raises(ValidationError, match="Customer"):
            self._create_typed_relation(married_type, self.supplier, self.customer)

    def test_onchange_restrict_raises_on_existing_duplicates(self):
        self._prepare_existing_duplicates("restrict")
        with pytest.raises(ValidationError, match="4444"):
            self.sponsor_type.write({"is_unique_right": True})

    def test_onchange_ignore_keeps_existing_duplicates_and_blocks_new(self):
        first, second = self._prepare_existing_duplicates("ignore")
        self.sponsor_type.write({"is_unique_right": True})
        assert first.exists() and second.exists()
        with pytest.raises(ValidationError, match="4444"):
            self._create_sponsorship(self.third_sponsor, self.partner_4444)

    def test_onchange_delete_unlinks_extra_duplicate_relations(self):
        first, second = self._prepare_existing_duplicates("delete")
        self.sponsor_type.write({"is_unique_right": True})
        assert first.exists() and not second.exists()

    def test_onchange_end_sets_date_end_today_on_ongoing_duplicates(self):
        today = fields.Date.context_today(self.sponsor_type)
        first, second = self._prepare_existing_duplicates("end")
        self.sponsor_type.write({"is_unique_right": True})
        assert not first.date_end and second.date_end == today

    def test_onchange_end_deletes_future_duplicate_relations(self):
        tomorrow = fields.Date.context_today(self.sponsor_type) + timedelta(days=1)
        first = self._prepare_single_unchecked_sponsorship("end")
        future_duplicate = self._create_dated_sponsorship(self.supplier, tomorrow)
        self.sponsor_type.write({"is_unique_right": True})
        assert first.exists() and not future_duplicate.exists()

    def _prepare_existing_duplicates(self, policy):
        first = self._prepare_single_unchecked_sponsorship(policy)
        second = self._create_sponsorship(self.supplier, self.partner_4444)
        return first, second

    def _prepare_single_unchecked_sponsorship(self, policy):
        self.sponsor_type.write(
            {"is_unique_right": False, "handle_invalid_onchange": policy}
        )
        return self._create_sponsorship(self.customer, self.partner_4444)

    def _create_sponsorship(self, sponsor, sponsored):
        return self._create_typed_relation(self.sponsor_type, sponsor, sponsored)

    def _create_dated_sponsorship(self, sponsor, date_start):
        return self.env["res.partner.relation"].create(
            {
                "type_id": self.sponsor_type.id,
                "left_partner_id": sponsor.id,
                "right_partner_id": self.partner_4444.id,
                "date_start": date_start,
            }
        )

    def _create_typed_relation(self, relation_type, left_partner, right_partner):
        return self.env["res.partner.relation"].create(
            {
                "type_id": relation_type.id,
                "left_partner_id": left_partner.id,
                "right_partner_id": right_partner.id,
            }
        )

    def _create_symmetric_unique_type(self):
        return self.env["res.partner.relation.type"].create(
            {
                "name": "is married to",
                "is_symmetric": True,
                "is_unique_left": True,
            }
        )

    def _create_inverse_relation_all(self, inverse_selection):
        return self.env["res.partner.relation.all"].create(
            {
                "this_partner_id": self.partner_4444.id,
                "type_selection_id": inverse_selection.id,
                "other_partner_id": self.supplier.id,
            }
        )

    def _get_inverse_type_selection(self):
        return self.env["res.partner.relation.type.selection"].search(
            [
                ("type_id", "=", self.sponsor_type.id),
                ("name", "=", "is sponsored by"),
            ],
            limit=1,
        )

    def test_copy_relation_all_to_other_partner_is_allowed(self):
        relation = self._get_relation_all(
            self._create_sponsorship(self.customer, self.partner_4444),
        )
        new_relation = relation.copy({"other_partner_id": self.partner_rrrr.id})
        assert new_relation.res_id != relation.res_id
        assert new_relation.this_partner_id == self.customer
        assert new_relation.other_partner_id == self.partner_rrrr

    def _get_relation_all(self, relation):
        return self.env["res.partner.relation.all"].search(
            [
                ("res_model", "=", "res.partner.relation"),
                ("res_id", "=", relation.id),
                ("is_inverse", "=", False),
            ]
        )
