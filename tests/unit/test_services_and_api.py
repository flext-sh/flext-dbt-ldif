"""Behavior contract for FlextDbtLdif public API delegation.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from pathlib import Path

import flext_infra

import flext_dbt_ldif
import tests
from tests import c


class TestsFlextDbtLdifsAndApi:
    """Observable behavior of the FlextDbtLdif facade public methods."""

    @staticmethod
    def test_process_ldif_file_returns_completed_workflow(tmp_path: Path) -> None:
        """process_ldif_file yields a completed, validated workflow result."""
        api = flext_dbt_ldif.FlextDbtLdif()

        result = api.process_ldif_file(tmp_path / "f.ldif")

        tests.tm.ok(result)
        workflow = result.value
        tests.tm.that(workflow.workflow_status, eq=c.DbtLdif.WORKFLOW_STATUS_COMPLETED)
        tests.tm.that(workflow.validation_status, eq=c.DbtLdif.VALIDATION_STATUS_PASSED)
        tests.tm.that(workflow.entry_count, eq=1)
        tests.tm.that(workflow.ldif_file, eq=str(tmp_path / "f.ldif"))

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        (
            "generate_models",
            "run_transformations",
            "expected_models",
            "expected_status",
        ),
        [
            (True, False, 2, ""),
            (False, False, 0, ""),
            (True, True, 2, c.DbtLdif.TRANSFORMATION_STATUS_SUCCESS),
            (False, True, 0, c.DbtLdif.TRANSFORMATION_STATUS_SUCCESS),
        ],
    )
    def test_process_ldif_file_honors_generation_and_transformation_flags(
        tmp_path: Path,
        *,
        generate_models: bool,
        run_transformations: bool,
        expected_models: int,
        expected_status: str,
    ) -> None:
        """Model generation and transformation flags drive the workflow result."""
        api = flext_dbt_ldif.FlextDbtLdif()

        result = api.process_ldif_file(
            tmp_path / "f.ldif",
            generate_models=generate_models,
            run_transformations=run_transformations,
        )

        tests.tm.ok(result)
        workflow = result.value
        tests.tm.that(workflow.models_generated, eq=expected_models)
        tests.tm.that(workflow.transformation_status, eq=expected_status)

    @staticmethod
    def test_validate_ldif_quality_reports_passing_metrics(
        tmp_path: Path,
    ) -> None:
        """validate_ldif_quality returns the parse/validation quality contract."""
        api = flext_dbt_ldif.FlextDbtLdif()

        result = api.validate_ldif_quality(tmp_path / "f.ldif")

        tests.tm.ok(result)
        report = result.value
        tests.tm.that(report.entry_count, eq=1)
        tests.tm.that(report.quality_score, eq=c.DbtLdif.DEFAULT_QUALITY_SCORE)
        tests.tm.that(report.validation_status, eq=c.DbtLdif.VALIDATION_STATUS_PASSED)

    @staticmethod
    def test_generate_ldif_models_produces_staging_and_analytics(
        tmp_path: Path,
    ) -> None:
        """generate_ldif_models emits the staging and analytics model names."""
        api = flext_dbt_ldif.FlextDbtLdif()

        result = api.generate_ldif_models(tmp_path / "f.ldif")

        tests.tm.ok(result)
        generation = result.value
        tests.tm.that(generation.models_generated, eq=2)
        tests.tm.that(
            list(generation.model_names),
            eq=[c.DbtLdif.STAGING_MODEL_NAME, c.DbtLdif.ANALYTICS_MODEL_NAME],
        )

    @staticmethod
    def test_generate_ldif_models_dump_exposes_public_state(
        tmp_path: Path,
    ) -> None:
        """The generation result serializes its public fields via model_dump."""
        api = flext_dbt_ldif.FlextDbtLdif()

        dumped = api.generate_ldif_models(tmp_path / "f.ldif").value.model_dump()

        tests.tm.that(dumped["models_generated"], eq=2)
        tests.tm.that(dumped["model_names"], has=c.DbtLdif.STAGING_MODEL_NAME)

    @staticmethod
    def test_execute_returns_configured_settings() -> None:
        """Execute surfaces the settings the facade was constructed with."""
        # NOTE (multi-agent, bead mro-d421): DbtLdif is the typed nested model,
        # not a raw dict (U18: config/settings values are validated models,
        # no model-less payload).
        settings = flext_dbt_ldif.FlextDbtLdifSettings.model_validate({
            "DbtLdif": {"min_quality_threshold": 0.5},
        })
        api = flext_dbt_ldif.FlextDbtLdif(settings=settings)

        result = api.execute()

        tests.tm.ok(result)
        tests.tm.that(result.value, is_=flext_dbt_ldif.FlextDbtLdifSettings)
        tests.tm.that(
            result.value.DbtLdif.min_quality_threshold,
            eq=flext_infra.FlextInfraTestRunner.nodes.approx(0.5),
        )

    @staticmethod
    def test_service_property_exposes_workflow_service() -> None:
        """The service property exposes the bound workflow Service."""
        api = flext_dbt_ldif.FlextDbtLdif()

        tests.tm.that(api.service, is_=flext_dbt_ldif.FlextDbtLdif.Service)

    @staticmethod
    def test_fetch_global_returns_shared_singleton() -> None:
        """fetch_global returns the same facade instance on repeated calls."""
        first = flext_dbt_ldif.FlextDbtLdif.fetch_global()
        second = flext_dbt_ldif.FlextDbtLdif.fetch_global()

        tests.tm.that(first is second)
