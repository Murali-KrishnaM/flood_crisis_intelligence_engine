---
name: cie-testing
description: "Pytest, integration, regression and offline testing. Use after any code change, when fixing bugs, adding tests, or before declaring a task complete."
---

# Pytest, integration, regression and offline testing

## Rules
- Find the existing test command and run it before changing code to learn the baseline.
- For a bug, write a failing regression test first.
- Unit-test logic; integration-test Flask routes, pipelines and storage using temporary directories.
- Tests must run offline: fake LLM, embedding and HTTP calls, and use small local fixtures.
- Fix seeds and clocks. Use tolerances for floats and geometries.
- Never delete, skip or weaken a test just to make the suite pass.
- Report the exact command and result, including anything not run.

## Done when
- New behaviour is covered
- Full suite run
- No network or real credentials needed
