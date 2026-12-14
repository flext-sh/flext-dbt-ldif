"""Behavior contract for the dbt LDIF connection profile.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import flext_dbt_ldif
import tests


class TestsFlextDbtLdifConnectionProfile:
    """The dbt LDIF connection profile wire contract."""

    @staticmethod
    def test_connection_profile_returns_typed_ldif_wire_shape() -> None:
        """The service base exposes a typed LDIF connection profile."""
        service = flext_dbt_ldif.FlextDbtLdifServiceBase()
        profile = service.connection_profile

        tests.tm.that(profile, is_=tests.m.DbtLdif.DbtConnectionProfile)
        tests.tm.that(profile, is_=tests.p.Meltano.DbtConnectionProfile)
        tests.tm.that(
            profile.model_dump(),
            eq={
                "type": "ldif",
                "path": service.settings.DbtLdif.ldif_file_path,
                "project": service.dbt_project_name,
            },
        )
