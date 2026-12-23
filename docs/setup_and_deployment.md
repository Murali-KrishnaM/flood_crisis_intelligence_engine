# Local setup and deployment

Use a trusted checkout containing P0-D and the original Git history. Run PowerShell from the checkout root. The tested system was Windows 11 build 26200 on x86-64, PowerShell 7.6.9, Git 2.51.1.windows.1 and CPython 3.10.10. The [environment record](../manifests/environment.json) gives the verified versions and media hashes. Other platforms and Python versions need separate validation.

## Before installation

A fresh checkout needs an authorized local copy of the data. The [restore guide](reproducibility.md) lists the exact scopes. The verifier works before project packages are installed.

```powershell
py -3.10 --version
py -3.10 -S scripts/verify_setup.py baseline
py -3.10 -S scripts/assets.py verify --scope dashboard
```

The baseline check requires Git and the local `03515bd` objects. A new checkout without data reports four missing restricted files for the dashboard and returns 1. Obtain permission from the custodian for the scope you need. Use an ordinary local NTFS directory with enough space for the runtime, 309 MB of inputs, private runs and temporary test data. Use a fresh checkout to recover safely if existing evidence differs.

## Install from verified offline media

Use an existing verified `venv` or create one in a clean checkout. The [lock](../requirements-win-py310.lock) pins one compatible wheel for each of 42 packages. [requirements.txt](../requirements.txt) describes the broader dependency ranges. The Python distribution supplied pip 22.3.1 and setuptools 65.5.0 via `venv`. The media root must contain `wheels/` and `browsers/chromium_headless_shell-1243/`. Keep both outside version control. Set the variable to your actual absolute media location. The review workstation has a prepared local copy under `artifacts/generated/p0d-local/`. A new clone needs separately supplied media.

```powershell
$media = (Resolve-Path (Read-Host 'Local offline media folder')).Path
$env:PLAYWRIGHT_BROWSERS_PATH = Join-Path $media 'browsers'
py -3.10 -S scripts/verify_setup.py media --wheels "$media/wheels" --browsers "$env:PLAYWRIGHT_BROWSERS_PATH"
if ($LASTEXITCODE) { throw 'Check the offline media before continuing' }
py -3.10 -m venv venv
$python = '.\venv\Scripts\python.exe'
& $python -m pip --isolated --disable-pip-version-check install --no-index --no-cache-dir --find-links "$media/wheels" --only-binary=:all: --require-hashes -r requirements-win-py310.lock
if ($LASTEXITCODE) { throw 'Wheel installation failed' }
& $python -m pip --isolated --disable-pip-version-check check
& $python scripts/verify_setup.py environment
```

The media check verifies all 42 wheel names and hashes plus the 290 files under the Chromium executable directory. The environment check compares interpreter, architecture, isolation, pinned packages and bootstrap tools. It leaves unrelated packages alone. `pip check` covers installed dependency constraints. Require successful checks before running the [offline acceptance procedure](offline_acceptance.md). Set `PLAYWRIGHT_BROWSERS_PATH` again in new shells when the browser cache is outside Playwright's default location.

## Prepare media on an approved connected system

Skip this step on the offline machine. A custodian can supply existing matching media. An authorized builder can use a separate CPython 3.10.10 Windows x64 environment with Playwright 1.63.0 installed and a fresh private destination. The local acceptance run used matching, already-installed browser files. These optional commands describe how to populate another cache.

```powershell
$media = Join-Path $PWD ("artifacts/generated/media-" + (New-Guid).Guid)
$env:PLAYWRIGHT_BROWSERS_PATH = Join-Path $media 'browsers'
.\venv\Scripts\python.exe -m pip download --only-binary=:all: --require-hashes -r requirements-win-py310.lock -d "$media/wheels"
.\venv\Scripts\python.exe -m playwright install --only-shell chromium
.\venv\Scripts\python.exe -S scripts/verify_setup.py media --wheels "$media/wheels" --browsers "$env:PLAYWRIGHT_BROWSERS_PATH"
```

Preserve the folder structure and verify again at the destination. Resolve mismatches with the media custodian. Changing the lock, browser revision or hashes requires a new reviewed environment and regression run. No package or browser binary is included in Git.

## Run locally

After [asset restoration](reproducibility.md), Flask uses the stored model scores and local HTML, CSS and JavaScript. The test browser is needed for automation. An ordinary local browser is sufficient for viewing the dashboard.

```powershell
.\venv\Scripts\python.exe -S scripts/assets.py verify --scope dashboard
if ($LASTEXITCODE) { throw 'Verify the dashboard inputs first' }
.\venv\Scripts\python.exe app.py
```

Open [the loopback dashboard](http://127.0.0.1:5000/). Stop Flask with Ctrl+C. Base replay and page search need no credentials, external API, Ollama process or live GIS service. Only the local development server was tested. Public deployment, production hardening and operational warning use remain outside this acceptance.

## Research dependencies

The tested numerical environment includes NumPy 2.2.6, pandas 2.3.3, scikit-learn 1.7.2 and XGBoost 3.2.0. P0-C uses Shapely 2.1.2 with GEOS 3.13.1 and pyproj 3.7.1 with PROJ 9.5.1. Poppler supported the earlier manual map review. The automated checks require no PDF renderer or GeoPandas. Keep `Datasets/`, `knowledge_base/` and `artifacts/generated/` private.

## Optional policy search

Phase II-A keeps the base runtime and wheel lock unchanged. Search uses Python's SQLite with FTS5. The review used SQLite 3.39.4. To confirm that the installed Python supports the index, run this local probe.

```powershell
.\venv\Scripts\python.exe -c "import sqlite3; c=sqlite3.connect(':memory:'); c.execute('CREATE VIRTUAL TABLE t USING fts5(body)'); c.close(); print(sqlite3.sqlite_version)"
```

First-time extraction uses a separately provisioned local Python interpreter with `pypdfium2==5.13.0` in isolated mode. The acceptance machine already had this reader under CPython 3.12.14. The 42-wheel installation does not supply it. The worker verifies the binding version and the caller compares the extracted page digests with the reviewed register. The external interpreter and native reader binaries are outside the project wheel lock. No reader, embeddings, Ollama process or online service is needed for the dashboard to query an already verified snapshot.

Follow the [private build and recovery guide](policy_rag.md) before running [policy acceptance](offline_acceptance.md). Keep the search application on the local loopback interface. No authentication, multi-user access control or public hosting has been validated.

## Optional policy answers

Phase II-B uses the Python standard library to call a separately installed local Ollama service. The reference machine already held `dolphin3:8b`. The command below checks the snapshot and local model without submitting a question. It does not install or download anything.

```powershell
.\venv\Scripts\python.exe -W error scripts/policy_answer.py status
```

Use the [model identity, setup and troubleshooting guide](ollama_integration.md) for the reviewed digest, server versions and example. Provide writable private storage with hard-link support under `artifacts/generated/policy-answers/`. The directory is created on the first successful answer or abstention. The dashboard, search checks and ordinary pytest suite need no running model. The explicit `answers` acceptance scope does. Separate approved media are required to reproduce the reader, service and model on a disconnected machine. They are outside the Python lock.

## Optional local explanations

Once the index is ready, provision the [pinned Qwen3.5 model and local service](ollama_integration.md#phase-ii-c-generator). The review installation used Ollama 0.40.24, then 0.40.25, and the 3.3 GB `qwen3.5:4b-q4_K_M` tag. Allocate writable private storage with hard-link support under `artifacts/generated/policy-explanations/`. The application creates it on the first checked result. No Python package, model file, GPU tool or download is added to application startup.

```powershell
.\venv\Scripts\python.exe -W error scripts/policy_explain.py status
.\venv\Scripts\python.exe -W error scripts/offline_acceptance.py --scope explanations
```

Use the [walkthrough](policy_explanations.md) for a single question, recorded decision and replay. Neither Dolphin nor the trial-only Qwen3 8B is required for this path. Keep model weights, prompts containing private user data, raw PDF extracts and records out of Git. Use an approved local account and loopback-only service for this research demonstration.

## Optional extended retrieval and Cross-check

Use the [Phase II-D setup and walkthrough](policy_quality.md#prepare-the-local-files) after provisioning the original files. Preparing the supplement requires a separate trusted Python interpreter with `pypdfium2==5.13.0`, `pypdf==6.21.4` and `Pillow==13.0.0`. The tested reader was CPython 3.12.14. The local worker invokes Windows PowerShell 5.1 with the installed `en-US` recognizer. The reference OS reported build 26200, with Windows.Media.Ocr.dll 10.0.26100.9278. Follow local script-execution policy. The procedure has no remote OCR fallback. Do not add build packages to the locked application environment.

Once both private snapshots verify, search needs no OCR engine or LLM. For Cross-check, provision the [two pinned models](ollama_integration.md#phase-ii-d-dual-model-checks) in the authorized local service. Test one live scope at a time on the 8 GB laptop. Keep the service and Flask on loopback. The optional third-reader diagnostic is separate from installation and runtime.

**Browser media drift.** The strict media check detected one extra Chromium `debug.log` in an already used cache. All 292 remaining files matched the separate installation. For acceptance a private copy of the clean `chromium_headless_shell-1243` directory was placed under an isolated browser root. The original caches were left in place. If reproducing this situation, point `PLAYWRIGHT_BROWSERS_PATH` at the root holding a verified copy and rerun `scripts/verify_setup.py media` with the existing wheels and that root. Preserve the manifest and investigate unexpected files. Do not silently ignore changes.
