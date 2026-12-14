"""Behavioral tests for the FlextDbtLdif public contract.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

import flext_infra

import flext_dbt_ldif
import tests
from tests import c, t

if TYPE_CHECKING:
    from pathlib import Path


class TestsFlextDbtLdif:
    """Behavioral contract of FlextDbtLdif.Client public operations."""

    # ---- construction contract -------------------------------------------

    @staticmethod
    def test_default_construction_yields_usable_global_settings() -> None:
        """A client built without settings exposes usable global settings."""
        client = flext_dbt_ldif.FlextDbtLdif.Client()
        tests.tm.that(client.settings, is_=flext_dbt_ldif.FlextDbtLdifSettings)

    @staticmethod
    def test_explicit_settings_are_the_ones_used() -> None:
        """Explicit settings are the settings the client operates on."""
        client = flext_dbt_ldif.FlextDbtLdif.Client(flext_dbt_ldif.settings)
        tests.tm.that(client.settings is flext_dbt_ldif.settings)

    # ---- parse_ldif_file contract ----------------------------------------

    @staticmethod
    def test_parse_with_explicit_path_returns_entry_tagged_with_source(
        tmp_path: Path,
    ) -> None:
        """Parsing echoes the requested path as the entry source."""
        path = tmp_path / "dummy.ldif"
        result = flext_dbt_ldif.FlextDbtLdif.Client().parse_ldif_file(path)

        entries = result.unwrap()
        tests.tm.that(
            entries, eq=[{"dn": c.DbtLdif.SAMPLE_LDIF_DN, "source": str(path)}]
        )

    @staticmethod
    def test_parse_is_idempotent_for_same_path(tmp_path: Path) -> None:
        """Parsing the same path twice yields equal payloads."""
        client = flext_dbt_ldif.FlextDbtLdif.Client()
        path = tmp_path / "same.ldif"

        tests.tm.that(
            client.parse_ldif_file(path).unwrap(),
            eq=(client.parse_ldif_file(path).unwrap()),
        )

    @staticmethod
    def test_parse_without_path_and_empty_settings_fails_with_reason() -> None:
        """Absent path plus empty settings path is a required-input failure."""
        client = flext_dbt_ldif.FlextDbtLdif.Client(
            flext_dbt_ldif.FlextDbtLdifSettings.fetch_global()
        )
        result = client.parse_ldif_file()

        tests.tm.fail(result)
        tests.tm.that((result.error or "").lower(), has="required")

    # ---- validate_ldif_data contract -------------------------------------

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize("entry_count", [1, 3, 10])
    def test_validation_reports_entry_count_and_passing_status(
        entry_count: int,
    ) -> None:
        """Non-empty entries validate as passed with matching totals."""
        entries: Sequence[t.JsonMapping] = [
            {"dn": f"cn=n{i},dc=example,dc=org", "source": "in.ldif"}
            for i in range(entry_count)
        ]
        data = flext_dbt_ldif.FlextDbtLdif.Client().validate_ldif_data(entries).unwrap()

        tests.tm.that(data, is_=tests.m.DbtLdif.LdifValidationResult)
        tests.tm.that(data.total_entries, eq=entry_count)
        tests.tm.that(data.validation_status, eq=c.DbtLdif.VALIDATION_STATUS_PASSED)
        tests.tm.that(
            data.quality_score,
            eq=flext_infra.FlextInfraTestRunner.nodes.approx(
                c.DbtLdif.DEFAULT_QUALITY_SCORE
            ),
        )

    @staticmethod
    def test_validation_of_empty_entries_fails_with_reason() -> None:
        """Empty entries cannot validate and explain why."""
        result = flext_dbt_ldif.FlextDbtLdif.Client().validate_ldif_data([])

        tests.tm.fail(result)
        tests.tm.that((result.error or "").lower(), has="no ldif entries")

    # ---- transform_with_dbt contract -------------------------------------

    @staticmethod
    def test_transform_reports_record_count_and_requested_models() -> None:
        """Transform metadata reflects inputs and reports success."""
        entries: Sequence[t.JsonMapping] = [{"dn": "cn=t,dc=example,dc=org"}]
        data = (
            flext_dbt_ldif.FlextDbtLdif
            .Client()
            .transform_with_dbt(entries, ["m1", "m2"])
            .unwrap()
        )

        tests.tm.that(data.records, eq=1)
        tests.tm.that(list(data.models), eq=["m1", "m2"])
        tests.tm.that(data.status, eq=c.DbtLdif.TRANSFORMATION_STATUS_SUCCESS)

    @staticmethod
    def test_transform_without_models_uses_default_staging_and_analytics() -> None:
        """Omitting model names falls back to the default model set."""
        data = (
            flext_dbt_ldif.FlextDbtLdif.Client().transform_with_dbt([], None).unwrap()
        )

        tests.tm.that(
            list(data.models),
            eq=[c.DbtLdif.STAGING_MODEL_NAME, c.DbtLdif.ANALYTICS_MODEL_NAME],
        )
        tests.tm.that(data.records, eq=0)

    # ---- result composition contract -------------------------------------

    @staticmethod
    def test_parse_result_chains_into_validation_via_flat_map(
        tmp_path: Path,
    ) -> None:
        """Parse -> validate composes as monadic r[T] without manual unwrap."""
        client = flext_dbt_ldif.FlextDbtLdif.Client()
        chained = client.parse_ldif_file(tmp_path / "c.ldif").flat_map(
            client.validate_ldif_data,
        )

        tests.tm.ok(chained)
        tests.tm.that(chained.unwrap().total_entries, eq=1)

    @staticmethod
    def test_transform_result_serializes_public_state_via_model_dump() -> None:
        """Public model state is exposed through model_dump for consumers."""
        data = (
            flext_dbt_ldif.FlextDbtLdif
            .Client()
            .transform_with_dbt([{"dn": "cn=a"}], ["only"])
            .unwrap()
        )
        tests.tm.that(data.records, eq=1)
        tests.tm.that(list(data.models), eq=["only"])
        tests.tm.that(data.status, eq=c.DbtLdif.TRANSFORMATION_STATUS_SUCCESS)
