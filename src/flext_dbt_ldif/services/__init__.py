# AUTO-GENERATED FILE — Regenerate with: make check
"""Flext Dbt Ldif.services package.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from flext_core.lazy import install_lazy_exports

if TYPE_CHECKING:
    from flext_dbt_ldif.services.client import FlextDbtLdifClient
    from flext_dbt_ldif.services.service import FlextDbtLdifService
    from flext_dbt_ldif.services.unified_service import FlextDbtLdifUnifiedService


_LAZY_IMPORTS: dict[str, str | tuple[str, str]] = {
    "FlextDbtLdifClient": ".client",
    "FlextDbtLdifService": ".service",
    "FlextDbtLdifUnifiedService": ".unified_service",
}
__all__ = ("FlextDbtLdifClient", "FlextDbtLdifService", "FlextDbtLdifUnifiedService")

install_lazy_exports(__name__, globals(), _LAZY_IMPORTS)
