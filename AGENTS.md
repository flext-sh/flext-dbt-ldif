# AGENTS.md — flext-dbt-ldif

Law: `~/.agents/rules/law.md`. Workspace contract: the branch-matched
[FLEXT root](https://github.com/flext-sh/flext/blob/0.12.0-dev/AGENTS.md)
(`../AGENTS.md` inside the workspace). This file holds only this package's facts.

**Package:** `flext_dbt_ldif` · deps: `flext-core`, `flext-ldif`, `flext-meltano`

## Overview

dbt models for LDIF data transformation. Thin driver over `flext-meltano` dbt runner
(ADR-006).

## Structure

```text
src/flext_dbt_ldif/
├── api.py            # FlextDbtLdif — generate_ldif_models / process_ldif_file
├── base.py           # FlextDbtLdifServiceBase (.connection_profile)
├── cli.py            # console script → inherited dbt cli_main
├── services/         # client.py, service.py, unified_service.py
├── constants.py typings.py protocols.py models.py utilities.py   # AUTO-GENERATED facets
```

## Code Map

| Symbol           | Kind  | Location                      | Role                                                   |
| ---------------- | ----- | ----------------------------- | ------------------------------------------------------ |
| `FlextDbtLdif`   | class | `api.py`                      | facade: `generate_ldif_models`, `process_ldif_file`    |
| `UnifiedService` | class | `services/unified_service.py` | `generate_staging_models`, `generate_analytics_models` |

## Conventions (specific to this package)

- Model generation emits typed `m.DbtLdif.DbtModel` instances for staging and analytics
  artifacts (no dict roundtrip).
- Config/settings canonical pattern: ADR-005 (SSOT) and ADR-024 (DI config contract).
- Codemod governance (ast-grep + make mod): ADR-014.

## Commands

```bash
make check
make test # tests/unit
```
