"""Settings for DBT LDIF package.

Copyright (c) 2026 FLEXT Team. All rights reserved.
src/flext_dbt_ldif/_settings
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated

from flext_meltano import FlextMeltanoSettings, m
from pydantic_settings import SettingsConfigDict


class FlextDbtLdifSettings(FlextMeltanoSettings):
    """Runtime settings for DBT LDIF transformations."""

    model_config = SettingsConfigDict(
        env_prefix="FLEXT_DBT_LDIF_",
        env_nested_delimiter="__",
        extra="ignore",
    )

    class _DbtLdif(m.BaseModel):
        """Namespaced dbt-LDIF transformation settings."""

        ldif_file_path: Annotated[
            str, m.Field(description="Path to LDIF file for processing")
        ] = ""
        min_quality_threshold: Annotated[
            float,
            m.Field(
                ge=0.0,
                le=1.0,
                description="Minimum data quality score threshold",
            ),
        ] = 0.8

    # Why: mro-4p0t — nested namespace uses default_factory only; no build_* wrapper.

    if TYPE_CHECKING:
        DbtLdif: _DbtLdif
    else:
        DbtLdif: _DbtLdif = m.Field(
            default_factory=_DbtLdif,
            description="Namespaced dbt-LDIF settings.",
        )


settings: FlextDbtLdifSettings
"""The process-wide validated settings singleton; resolved on first read."""


def __getattr__(name: str) -> FlextDbtLdifSettings:
    """Resolve the settings singleton only when it is read.

    Returns:
        The validated process-wide singleton.

    Raises:
        AttributeError: For any other name.

    """
    if name == "settings":
        return FlextDbtLdifSettings.fetch_global()
    raise AttributeError(name)


__all__: list[str] = ["FlextDbtLdifSettings", "settings"]
