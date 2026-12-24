# AUTO-GENERATED FILE — Regenerate with: make check
"""Flext Dbt Ldif. Models package.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from flext_core.lazy import install_lazy_exports

if TYPE_CHECKING:
    from flext_dbt_ldif._models.base import FlextDbtLdifModelsBase
    from flext_dbt_ldif._models.dbt import FlextDbtLdifModelsDbt


_LAZY_IMPORTS: dict[str, str | tuple[str, str]] = {
    "FlextDbtLdifModelsBase": ".base",
    "FlextDbtLdifModelsDbt": ".dbt",
}
__all__ = ("FlextDbtLdifModelsBase", "FlextDbtLdifModelsDbt")

install_lazy_exports(__name__, globals(), _LAZY_IMPORTS)
