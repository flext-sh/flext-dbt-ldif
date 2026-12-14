"""Service base for flext-dbt-ldif tests.

Copyright (c) 2026 FLEXT Team. All rights reserved.
tests/base
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import override

from flext_tests import FlextTestsServiceBase

import tests
from tests import p


class TestsFlextDbtLdifServiceBase(FlextTestsServiceBase):
    """DBT LDIF test service base with source and test settings namespaces."""

    # NOTE (multi-agent, bead mro-wfc8): fetch_settings is delivered by the flext_tests
    # base via MRO (resolves TestsFlextDbtLdifSettings from runtime_bootstrap_options).
    # The prior override returned the FlextDbtLdifSettings production singleton — a
    # type mismatch (bad-return) and a settings atravessador.
    @classmethod
    @override
    def runtime_bootstrap_options(cls) -> p.RuntimeBootstrapOptions:
        return tests.m.RuntimeBootstrapOptions(
            settings_type=tests.TestsFlextDbtLdifSettings
        )


s = TestsFlextDbtLdifServiceBase

__all__: list[str] = ["TestsFlextDbtLdifServiceBase", "s"]
