=============================
Partner Multi Relation Unique
=============================

This module extends ``partner_multi_relation`` to enforce directional uniqueness
on partner relations.

It prevents a partner from holding the same direct or inverse relation multiple
times during overlapping validity periods (for instance, preventing a sponsored
partner from having two active sponsors simultaneously while still allowing a
sponsor to sponsor multiple partners).

**Table of contents**

.. contents::
   :local:

Usage
=====

To configure a unique relation (for example, *Sponsor of* / *is sponsored by*):

1. Go to **Contacts > Configuration > Relation Types**.
2. Create or open the relation type:

   * **Name** (Left side): ``Sponsor of``
   * **Inverse name** (Right side): ``is sponsored by``
   * Check **Unique Inverse Relation** on the right side (leave **Unique Direct
     Relation** unchecked so a sponsor can sponsor multiple partners).

3. Go to **Contacts > Relations** and create a relation where ``Customer`` is
   ``Sponsor of`` ``4444``.
4. Attempt to create a second relation where ``Supplier`` is ``Sponsor of``
   ``4444`` (or ``4444`` ``is sponsored by`` ``Supplier``): Odoo blocks the
   operation with a validation error stating that ``4444`` cannot have the
   relation ``is sponsored by`` more than once.

Credits
=======

Authors
-------

* Numigi

Contributors
------------

* OCA Contributors

Maintainers
-----------
