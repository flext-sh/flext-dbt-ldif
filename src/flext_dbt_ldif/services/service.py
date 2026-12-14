"""Service mixin for dbt-ldif utilities.

Copyright (c) 2026 FLEXT Team. All rights reserved.
src/flext_dbt_ldif/services/service
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import flext_dbt_ldif
from flext_dbt_ldif import p, services, t, u


class FlextDbtLdifService:
    """Mixin providing Service for dbt-ldif utilities."""

    logger = u.fetch_logger(__name__)

    class Service:
        """Orchestrates parsing, validation, model generation, and transformations."""

        def __init__(
            self,
            settings: p.Settings | None = None,
            project_dir: Path | None = None,
        ) -> None:
            """Initialize service dependencies with optional injected settings.

            The client owns the canonical settings resolution (injected
            override, foreign payload revalidation, or the global singleton);
            the resolved instance is shared with the model generator.

            Args:
                settings: Settings contract to honor; the global settings
                    singleton is used when omitted.
                project_dir: Project directory for generated artifacts;
                    derived from the configured LDIF path when omitted.

            """
            self.client = services.FlextDbtLdifClient.Client(settings)
            resolved_settings = self.client.settings
            self.project_dir = project_dir or Path(
                resolved_settings.DbtLdif.ldif_file_path or ".",
            )
            self.model_generator = services.FlextDbtLdifUnifiedService.UnifiedService(
                settings=resolved_settings,
                project_dir=self.project_dir,
            )

        def generate_and_write_models(
            self,
            entries: Sequence[t.JsonMapping],
            *,
            overwrite: bool = False,
        ) -> p.Result[p.DbtLdif.ModelGenerationResult]:
            """Generate staging and analytics models for entries.

            Args:
                entries: Parsed LDIF entries to derive models from.
                overwrite: Whether to overwrite existing artifacts.

            Returns:
                Result wrapping the generation summary, or a failure when
                staging or analytics generation fails.

            """
            _ = overwrite
            staging_payload: Sequence[t.JsonMapping] = [
                {"dn": str(entry.get("dn", ""))} for entry in entries
            ]
            staging = self.model_generator.generate_staging_models(staging_payload)
            if staging.failure:
                return flext_dbt_ldif.r[p.DbtLdif.ModelGenerationResult].from_failure(
                    staging
                )
            analytics = self.model_generator.generate_analytics_models(staging.value)
            if analytics.failure:
                return flext_dbt_ldif.r[p.DbtLdif.ModelGenerationResult].from_failure(
                    analytics
                )
            all_models = [*staging.value, *analytics.value]
            return flext_dbt_ldif.r[p.DbtLdif.ModelGenerationResult].ok(
                flext_dbt_ldif.m.DbtLdif.ModelGenerationResult(
                    models_generated=len(all_models),
                    model_names=[model.name for model in all_models],
                ),
            )

        def parse_and_validate_ldif(
            self,
            ldif_file: Path | str,
        ) -> p.Result[p.DbtLdif.ParseValidationResult]:
            """Parse and validate LDIF file in one operation.

            Args:
                ldif_file: Path to the LDIF file to process.

            Returns:
                Result wrapping the parse and validation summary, or a
                failure when parsing or validation fails.

            """
            parse_result = self.client.parse_ldif_file(ldif_file)
            if parse_result.failure:
                return flext_dbt_ldif.r[p.DbtLdif.ParseValidationResult].from_failure(
                    parse_result
                )
            entries = u.json_mapping_sequence_adapter().validate_python(
                parse_result.value,
            )
            validation = self.client.validate_ldif_data(entries)
            if validation.failure:
                return flext_dbt_ldif.r[p.DbtLdif.ParseValidationResult].from_failure(
                    validation
                )
            return flext_dbt_ldif.r[p.DbtLdif.ParseValidationResult].ok(
                flext_dbt_ldif.m.DbtLdif.ParseValidationResult(
                    entry_count=len(entries),
                    quality_score=validation.value.quality_score,
                    validation_status=validation.value.validation_status,
                ),
            )

        def run_complete_workflow(
            self,
            ldif_file: Path | str,
            *,
            generate_models: bool = True,
            run_transformations: bool = True,
            model_names: Sequence[str] | None = None,
        ) -> p.Result[p.DbtLdif.WorkflowResult]:
            """Execute complete LDIF to DBT workflow.

            Args:
                ldif_file: Path to the LDIF file to process.
                generate_models: Whether to generate DBT models.
                run_transformations: Whether to run DBT transformations.
                model_names: Model names for the transformation step;
                    defaults to the canonical models when omitted.

            Returns:
                Result wrapping the workflow summary, or a failure when
                any stage fails.

            """
            parse_result = self.client.parse_ldif_file(ldif_file)
            if parse_result.failure:
                return flext_dbt_ldif.r[p.DbtLdif.WorkflowResult].from_failure(
                    parse_result
                )
            entries = u.json_mapping_sequence_adapter().validate_python(
                parse_result.value,
            )
            validation = self.client.validate_ldif_data(entries)
            if validation.failure:
                return flext_dbt_ldif.r[p.DbtLdif.WorkflowResult].from_failure(
                    validation
                )
            models_generated = 0
            transformation_status = ""
            if generate_models:
                model_result = self.generate_and_write_models(entries)
                if model_result.failure:
                    return flext_dbt_ldif.r[p.DbtLdif.WorkflowResult].from_failure(
                        model_result
                    )
                models_generated = model_result.value.models_generated
            if run_transformations:
                transform_payload: Sequence[t.JsonMapping] = [
                    {"dn": str(entry.get("dn", ""))} for entry in entries
                ]
                transform = self.client.transform_with_dbt(
                    transform_payload,
                    model_names,
                )
                if transform.failure:
                    return flext_dbt_ldif.r[p.DbtLdif.WorkflowResult].from_failure(
                        transform
                    )
                transformation_status = transform.value.status
            FlextDbtLdifService.logger.info("Completed DBT LDIF workflow")
            return flext_dbt_ldif.r[p.DbtLdif.WorkflowResult].ok(
                flext_dbt_ldif.m.DbtLdif.WorkflowResult(
                    ldif_file=str(ldif_file),
                    entry_count=len(entries),
                    validation_status=validation.value.validation_status,
                    models_generated=models_generated,
                    transformation_status=transformation_status,
                    workflow_status=flext_dbt_ldif.c.DbtLdif.WORKFLOW_STATUS_COMPLETED,
                ),
            )

        def run_data_quality_assessment(
            self,
            ldif_file: Path | str,
        ) -> p.Result[p.DbtLdif.ParseValidationResult]:
            """Run quality assessment focused workflow.

            Args:
                ldif_file: Path to the LDIF file to assess.

            Returns:
                Result wrapping the parse and validation summary, or a
                failure when parsing or validation fails.

            """
            return self.parse_and_validate_ldif(ldif_file)


__all__: list[str] = ["FlextDbtLdifService"]
