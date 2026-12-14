"""Behavior contract for the flext-dbt-ldif console entry point.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import flext_infra

import flext_dbt_ldif
import tests


class TestsFlextDbtLdifCli:
    """The console script dispatches through the inherited dbt ``cli_main``."""

    @staticmethod
    def test_unknown_subcommand_exits_with_failure() -> None:
        """An unsupported dbt subcommand propagates the base failure exit."""
        with flext_infra.FlextInfraTestRunner.nodes.raises(SystemExit) as exit_info:
            flext_dbt_ldif.main(["not-a-dbt-command"])

        tests.tm.that(exit_info.value.code, eq=1)
