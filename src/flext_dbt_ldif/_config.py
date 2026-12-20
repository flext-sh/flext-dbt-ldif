"""FlextDbtLdifConfig — frozen config singleton for flext-dbt-ldif (ADR-005 §7).

Model-less: business rules live in ``config/*.yaml`` under the ``DbtLdif:`` key and
are exposed through the open ``config.DbtLdif`` namespace (``extra="allow"``), with
no per-domain model. Access is ``config.DbtLdif.<domain>[<key>...]``.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import Annotated

from flext_meltano import FlextMeltanoConfig, m


class FlextDbtLdifConfig(FlextMeltanoConfig):
    """DbtLdif config auto-loaded model-less from ``config/*.yaml``."""

    DbtLdif: Annotated[
        m.Meltano.MeltanoNamespace,
        m.Field(
            description="Open namespace exposing ``config/*.yaml`` under ``DbtLdif``.",
        ),
    ] = m.Meltano.MeltanoNamespace()


config: FlextDbtLdifConfig
"""The process-wide frozen config singleton; resolved on first read."""


def __getattr__(name: str) -> FlextDbtLdifConfig:
    """Resolve the config singleton only when it is read.

    Returns:
        The validated process-wide singleton.

    Raises:
        AttributeError: For any other name.

    """
    if name == "config":
        return FlextDbtLdifConfig.fetch_global()
    raise AttributeError(name)


__all__: list[str] = ["FlextDbtLdifConfig", "config"]
