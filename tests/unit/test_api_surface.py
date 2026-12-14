"""Behavioral contract tests for the FLEXT DBT LDIF public API surface.

Exercises observable behavior through the public facades only: parse /
validate / transform results, ``r[T]`` success and failure outcomes, and
public model state via ``model_dump``. No private attributes, no internal
collaborator spying.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import flext_infra

import tests
from flext_dbt_ldif import FlextDbtLdif, FlextDbtLdifSettings, __version__
from tests import c

if TYPE_CHECKING:
    from pathlib import Path


class TestsFlextDbtLdifApiSurface:
    """Behavior contract for the public DBT LDIF API surface."""

    @flext_infra.FlextInfraTestRunner.nodes.fixture
    @staticmethod
    def client() -> FlextDbtLdif.Client:
        """Client bound to the canonical settings singleton.

        Returns:
            The resulting ``Client``.

        """
        return FlextDbtLdif.Client(FlextDbtLdifSettings())

    @staticmethod
    def test_version_is_nonempty_string() -> None:
        """The package advertises a non-empty version string."""
        tests.tm.that(__version__, is_=str)
        tests.tm.that(__version__, truth=True)

    @staticmethod
    def test_parse_prefers_explicit_path_over_settings() -> None:
        """An explicit path overrides the configured default."""
        client = FlextDbtLdif.Client(
            FlextDbtLdifSettings.model_validate({"DbtLdif": {"ldif_file_path": ""}}),
        )
        result = client.parse_ldif_file("/data/other.ldif")

        tests.tm.ok(result)
        tests.tm.that(result.value[0]["source"], eq="/data/other.ldif")

        result = client.parse_ldif_file()

        tests.tm.fail(result)
        tests.tm.that(result.error, eq="LDIF file path is required")

    @staticmethod
    def test_validate_reports_quality_for_populated_entries(
        client: FlextDbtLdif.Client,
    ) -> None:
        """Validation of one entry passes with the default quality score."""
        result = client.validate_ldif_data([
            {"dn": c.DbtLdif.SAMPLE_LDIF_DN, "source": "x"},
        ])

        tests.tm.ok(result)
        tests.tm.that(
            result.value.model_dump(),
            eq={
                "total_entries": 1,
                "quality_score": c.DbtLdif.DEFAULT_QUALITY_SCORE,
                "validation_status": c.DbtLdif.VALIDATION_STATUS_PASSED,
            },
        )

    @staticmethod
    def test_validate_fails_on_empty_entries(client: FlextDbtLdif.Client) -> None:
        """Validation of an empty payload is a failure, not an empty success."""
        result = client.validate_ldif_data([])

        tests.tm.fail(result)
        tests.tm.that(result.error, eq="No LDIF entries found")

    @staticmethod
    def test_validate_passes_at_maximum_threshold_boundary(
        tmp_path: Path,
    ) -> None:
        """Threshold equal to the achievable score is the passing boundary.

        ``min_quality_threshold`` is capped at 1.0 by the settings contract
        (``le=1.0``), so the "threshold not met" branch is unreachable through
        the public API; equality with DEFAULT_QUALITY_SCORE is the boundary and
        must still pass.
        """
        client = FlextDbtLdif.Client(
            FlextDbtLdifSettings.model_validate({
                "DbtLdif": {
                    "ldif_file_path": str(tmp_path / "sample.ldif"),
                    "min_quality_threshold": 1.0,
                },
            }),
        )

        result = client.validate_ldif_data([{"dn": "cn=a"}])

        tests.tm.ok(result)
        tests.tm.that(result.value.quality_score, eq=c.DbtLdif.DEFAULT_QUALITY_SCORE)

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        ("model_names", "expected_models"),
        [
            (None, ["stg_ldif_entries", "analytics_ldif_insights"]),
            (["only_model"], ["only_model"]),
            (["a", "b", "c"], ["a", "b", "c"]),
        ],
    )
    def test_transform_reports_records_and_selected_models(
        client: FlextDbtLdif.Client,
        model_names: list[str] | None,
        expected_models: list[str],
    ) -> None:
        """Transform echoes record count and the selected model names."""
        entries = [{"dn": "cn=a"}, {"dn": "cn=b"}]

        result = client.transform_with_dbt(entries, model_names)

        tests.tm.ok(result)
        payload = result.value
        tests.tm.that(payload.records, eq=len(entries))
        tests.tm.that(list(payload.models), eq=expected_models)
        tests.tm.that(payload.status, eq=c.DbtLdif.TRANSFORMATION_STATUS_SUCCESS)

    @staticmethod
    def test_service_parse_and_validate_reports_entry_count(
        settings: FlextDbtLdifSettings,
        tmp_path: Path,
    ) -> None:
        """The service one-shot parse+validate reports counts and status."""
        service = FlextDbtLdif.Service(settings)

        result = service.parse_and_validate_ldif(tmp_path / "sample.ldif")

        tests.tm.ok(result)
        tests.tm.that(
            result.value.model_dump(),
            eq={
                "entry_count": 1,
                "quality_score": c.DbtLdif.DEFAULT_QUALITY_SCORE,
                "validation_status": c.DbtLdif.VALIDATION_STATUS_PASSED,
            },
        )

    @staticmethod
    def test_facade_execute_returns_settings(settings: FlextDbtLdifSettings) -> None:
        """The facade ``execute`` yields a successful settings result."""
        facade = FlextDbtLdif(settings)

        result = facade.execute()

        tests.tm.ok(result)
        tests.tm.that(result.value, is_=FlextDbtLdifSettings)

    @staticmethod
    def test_facade_service_is_bound_workflow_service(
        settings: FlextDbtLdifSettings,
        tmp_path: Path,
    ) -> None:
        """The facade exposes a usable bound Service via its public property."""
        facade = FlextDbtLdif(settings)

        result = facade.service.parse_and_validate_ldif(tmp_path / "sample.ldif")

        tests.tm.ok(result)
        tests.tm.that(result.value.entry_count, eq=1)

    @staticmethod
    def test_fetch_global_is_shared_singleton() -> None:
        """``fetch_global`` returns the same shared facade each call."""
        tests.tm.that(FlextDbtLdif.fetch_global() is FlextDbtLdif.fetch_global())

    @staticmethod
    def test_process_ldif_file_runs_end_to_end_workflow(
        settings: FlextDbtLdifSettings,
        tmp_path: Path,
    ) -> None:
        """Processing a file drives the end-to-end workflow to a result."""
        facade = FlextDbtLdif(settings)

        result = facade.process_ldif_file(tmp_path / "sample.ldif")

        tests.tm.ok(result)
        payload = result.value.model_dump()
        tests.tm.that(payload["entry_count"], eq=1)
        tests.tm.that(
            payload["validation_status"], eq=c.DbtLdif.VALIDATION_STATUS_PASSED
        )
