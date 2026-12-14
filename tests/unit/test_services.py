"""Behavior contract for FlextDbtLdif services — public API only.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import flext_infra

import tests
from flext_dbt_ldif import FlextDbtLdif
from tests import c, t


@flext_infra.FlextInfraTestRunner.nodes.fixture
def svc(tmp_path: Path) -> FlextDbtLdif.Service:
    """Create a service backed by a real project directory.

    Returns:
        The resulting ``FlextDbtLdif.Service``.

    """
    return FlextDbtLdif.Service(project_dir=tmp_path)


@flext_infra.FlextInfraTestRunner.nodes.fixture
def entries() -> Sequence[t.JsonMapping]:
    """Provide a minimal LDIF entry payload accepted by the public API.

    Returns:
        The resulting ``Sequence[t.JsonMapping]``.

    """
    return [{"dn": "cn=test,dc=example,dc=org"}]


class TestsFlextDbtLdifs:
    """Behavior contract for FlextDbtLdif.Service workflows."""

    @staticmethod
    def test_run_data_quality_assessment(
        svc: FlextDbtLdif.Service,
        tmp_path: Path,
    ) -> None:
        """Data quality assessment parses, validates, and reports entry metrics."""
        target = tmp_path / "f.ldif"
        target.write_text(
            "dn: cn=test,dc=example,dc=org\nobjectClass: top\n\n",
            encoding="utf-8",
        )

        result = svc.run_data_quality_assessment(target)

        tests.tm.ok(result)
        data = result.unwrap()
        tests.tm.that(data, none=False)
        tests.tm.that(data.entry_count, eq=1)
        tests.tm.that(data.quality_score, eq=c.DbtLdif.DEFAULT_QUALITY_SCORE)
        tests.tm.that(data.validation_status, eq=c.DbtLdif.VALIDATION_STATUS_PASSED)

    @staticmethod
    def test_parse_and_validate_ldif_returns_quality_metrics(
        svc: FlextDbtLdif.Service,
        tmp_path: Path,
    ) -> None:
        """A valid LDIF path yields a passed validation with a quality score."""
        result = svc.parse_and_validate_ldif(tmp_path / "f.ldif")

        tests.tm.ok(result)
        data = result.unwrap()
        tests.tm.that(data.entry_count, eq=1)
        tests.tm.that(data.quality_score, eq=c.DbtLdif.DEFAULT_QUALITY_SCORE)
        tests.tm.that(data.validation_status, eq=c.DbtLdif.VALIDATION_STATUS_PASSED)

    @staticmethod
    def test_parse_and_validate_ldif_is_idempotent(
        svc: FlextDbtLdif.Service,
        tmp_path: Path,
    ) -> None:
        """Repeated calls with the same input return equal public state."""
        target = tmp_path / "f.ldif"

        first = svc.parse_and_validate_ldif(target)
        second = svc.parse_and_validate_ldif(target)

        tests.tm.ok(first)
        tests.tm.ok(second)
        tests.tm.that(first.unwrap().model_dump(), eq=second.unwrap().model_dump())

    @staticmethod
    def test_parse_and_validate_ldif_empty_path_fails(
        svc: FlextDbtLdif.Service,
    ) -> None:
        """An empty path surfaces a required-path failure via the result channel."""
        result = svc.parse_and_validate_ldif("")

        error = tests.tm.fail(result)
        tests.tm.that(error.lower(), has="required")

    @staticmethod
    def test_run_data_quality_assessment_equals_parse_and_validate(
        svc: FlextDbtLdif.Service,
        tmp_path: Path,
    ) -> None:
        """Quality assessment exposes the same contract as parse+validate."""
        target = tmp_path / "f.ldif"

        assessed = svc.run_data_quality_assessment(target)
        parsed = svc.parse_and_validate_ldif(target)

        tests.tm.ok(assessed)
        tests.tm.ok(parsed)
        tests.tm.that(assessed.unwrap().model_dump(), eq=parsed.unwrap().model_dump())

    @staticmethod
    def test_generate_and_write_models_produces_staging_and_analytics(
        svc: FlextDbtLdif.Service,
        entries: Sequence[t.JsonMapping],
    ) -> None:
        """Model generation yields one staging and one analytics model."""
        result = svc.generate_and_write_models(entries)

        tests.tm.ok(result)
        data = result.unwrap()
        tests.tm.that(data.models_generated, eq=2)
        tests.tm.that(data.model_names, has=c.DbtLdif.STAGING_MODEL_NAME)
        tests.tm.that(data.model_names, has=c.DbtLdif.ANALYTICS_MODEL_NAME)

    @staticmethod
    def test_generate_and_write_models_empty_entries_yields_no_models(
        svc: FlextDbtLdif.Service,
    ) -> None:
        """No entries produce an empty, well-formed generation result."""
        result = svc.generate_and_write_models([])

        tests.tm.ok(result)
        data = result.unwrap()
        tests.tm.that(data.models_generated, eq=0)
        tests.tm.that(data.model_names, eq=[])

    @staticmethod
    def test_run_complete_workflow_all_stages_completes(
        svc: FlextDbtLdif.Service,
        tmp_path: Path,
    ) -> None:
        """The full workflow reports completion with model and transform state."""
        result = svc.run_complete_workflow(
            tmp_path / "f.ldif",
            generate_models=True,
            run_transformations=True,
        )

        tests.tm.ok(result)
        data = result.unwrap()
        tests.tm.that(data.workflow_status, eq=c.DbtLdif.WORKFLOW_STATUS_COMPLETED)
        tests.tm.that(data.entry_count, eq=1)
        tests.tm.that(data.validation_status, eq=c.DbtLdif.VALIDATION_STATUS_PASSED)
        tests.tm.that(data.models_generated, eq=2)
        tests.tm.that(
            data.transformation_status, eq=c.DbtLdif.TRANSFORMATION_STATUS_SUCCESS
        )

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.parametrize(
        ("generate_models", "run_transformations", "expected_models"),
        [(True, False, 2), (False, True, 0), (False, False, 0)],
    )
    def test_run_complete_workflow_honors_stage_flags(
        svc: FlextDbtLdif.Service,
        tmp_path: Path,
        *,
        generate_models: bool,
        run_transformations: bool,
        expected_models: int,
    ) -> None:
        """Optional stages are skipped when their flags are disabled."""
        result = svc.run_complete_workflow(
            tmp_path / "f.ldif",
            generate_models=generate_models,
            run_transformations=run_transformations,
        )

        tests.tm.ok(result)
        data = result.unwrap()
        tests.tm.that(data.workflow_status, eq=c.DbtLdif.WORKFLOW_STATUS_COMPLETED)
        tests.tm.that(data.models_generated, eq=expected_models)
        expected_status = (
            c.DbtLdif.TRANSFORMATION_STATUS_SUCCESS if run_transformations else ""
        )
        tests.tm.that(data.transformation_status, eq=expected_status)

    @staticmethod
    def test_run_complete_workflow_records_source_file(
        svc: FlextDbtLdif.Service,
        tmp_path: Path,
    ) -> None:
        """The workflow result echoes the LDIF source path it processed."""
        target = tmp_path / "source.ldif"

        result = svc.run_complete_workflow(target)

        tests.tm.ok(result)
        tests.tm.that(result.unwrap().ldif_file, eq=str(target))
