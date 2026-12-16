---
name: cie-python-engineering
description: "Python architecture, Flask and data pipelines. Use when writing or refactoring Python modules, Flask routes, APIs, configuration or data pipelines in this project."
---

# Python architecture, Flask and data pipelines

## Rules
- Read the existing layout, dependency files and nearby code first; follow their conventions.
- Keep Flask routes thin: validate input, call a service function, format the response.
- Separate I/O from transformation so pipeline steps can be tested with in-memory data.
- Validate schemas (columns, types, nulls, units) at pipeline boundaries and fail with a clear message.
- Read secrets and paths from environment or config; never hardcode or log secrets.
- Make pipeline steps safe to rerun. Never modify raw input data in place.
- Ask before adding a dependency, changing a public interface or migrating stored data.

## Done when
- Relevant tests pass
- No bare except or silently swallowed errors
- New configuration is documented
