# Offline acceptance

## What is being accepted

The target is a local Windows x64 research demonstration with historical observations, next-day rainfall-stress scores and two research trigger profiles. An empty checkout should explain missing assets, an authorized dashboard restore should serve the demonstration, and a full restore should reproduce the review evidence. The [engineering report](P0-D-report.md) records the scope and exceptions. Use the [acceptance data](p0d-acceptance.json) for the observed counts.

## Rehearse in a fresh checkout

1. Use a trusted source containing the P0-D files, a complete Git history, a new local directory, approved offline installation media and a separate authorized data source. Keep the media and source outside the destination. Leave the original checkout intact.
2. Check the [baseline and missing assets](reproducibility.md) before installation. In a new working checkout expect `verify` to return 1 and identify 1,825 missing restricted files. Ten tracked assets should match. A corrupt or unsupported repository file needs investigation.
3. Create a new `venv` using the [offline install procedure](setup_and_deployment.md). Keep the same PowerShell session with `PLAYWRIGHT_BROWSERS_PATH` set. Require successful media, package and environment checks. No network download belongs in this rehearsal.
4. Run the [dry run, restore and verification](reproducibility.md) for `dashboard`. Require four copied files and six verified. No policy corpus is required. Run the dashboard acceptance command below.
5. For complete acceptance, repeat the restore procedure with `full`. Expect 1,821 additional files after a dashboard restore or 1,825 from an empty checkout. Repeat the restore and require zero copies. Run the full checks and regeneration below.

A local source checkout containing the reviewed work can supply a new clone once the work has been committed. Uncommitted changes are absent from `git clone`. The following example uses a trusted local repository path and an unused sibling directory.

```powershell
$repository = (Resolve-Path (Read-Host 'Trusted local repository')).Path
$destination = Join-Path (Split-Path -Parent $repository) ("cie-check-" + (New-Guid).Guid)
git clone --local --no-hardlinks "$repository" "$destination"
if ($LASTEXITCODE) { throw 'Clone failed' }
Set-Location -LiteralPath $destination
git status --short --branch
py -3.10 -S scripts/verify_setup.py baseline
py -3.10 -S scripts/assets.py verify --report artifacts/generated/first-check.json
```

## Run the checks

From the checkout root, use the prepared virtual environment. The acceptance process clears its own `CIE_TRIGGER_PROFILE` override for deterministic startup. Explicit profile selection is still exercised. These commands do not edit the parent shell's configuration.

```powershell
.\venv\Scripts\python.exe -W error scripts/offline_acceptance.py --scope dashboard
```

The 16 dashboard tests include the Flask contract, static assets, Chromium and the socket guard. The page must render both profile settings, the score chart, replay dates and the disputed 13 October 2024 state. Demo is active that day and legacy is clear. The first demo trigger is 4 November 2022. The UI must show exclusions, withhold disputed reservoir values at the tested cutoff and report a degraded invalid profile. Console errors, page exceptions, external requests and unexpected WebSockets fail the browser check. The project serves nine GET routes and five policy POST routes. Run the policy and model scopes below to cover retrieval, failure handling and individual live comparisons.

Run the following with the full source inventory.

```powershell
.\venv\Scripts\python.exe -W error scripts/offline_acceptance.py --scope full
if ($LASTEXITCODE) { throw 'Investigate the failing test or input' }
$run = "review-" + (New-Guid).Guid
.\venv\Scripts\python.exe -W error scripts/regenerate.py --run-id $run
if ($LASTEXITCODE) { throw 'Regeneration incomplete' }
.\venv\Scripts\python.exe -S scripts/assets.py verify
```

Require a successful regression, zero non-loopback Python socket attempts, a private `complete.json` with 43 output hashes and 1,835 verified inputs after regeneration. Failure modes and retry rules are in [reproducibility](reproducibility.md). The CLI verifies the scope before launching pytest. Test results remain separate from model performance.

## Network boundary

The Python audit hook starts before application and test imports. It rejects non-loopback name lookups, connections, binds and addressed sends through the covered Python socket operations. The process fails even if a caller catches the refusal. The acceptance process disables PROJ network access, the pip index and automatic third-party pytest plugin loading. Chromium disables background networking and proxy use, blocks service workers and routes browser-context HTTP requests only to the specific loopback test origin. The server uses an ephemeral port and closes afterward.

These are application-level checks. Native libraries, subprocesses and all operating-system traffic are outside the Python hook's coverage. No machine firewall was changed and no physical air gap was measured. The browser and package files must already be available locally. A strict machine isolation requirement would need separate host-level controls and observation.

## Evidence from 17 December 2026

The local clones came from `main` at `7335b12`. The proposed P0-D changes were applied to disposable checkouts because they had no commit. A temporary Git index in a scratch clone materialized the candidate with automatic line-ending conversion enabled and disabled. Both exports matched all ten repository assets, the P0-C source register and four P0-C comparison hashes. One real checkout exercised the four-file path without raw data or policy PDFs. Another exercised a full one-step restore using a fresh virtual environment, local wheels, the hash lock and the separate headless shell installation. Full acceptance passed in both clean environments. The [test record](testing.md) distinguishes these checks from the original historical baseline.

The result applies to the reviewed candidate and available authorized data. At the time of that check, a clone of `7335b12` lacked the P0-D candidate. P0-D was subsequently pushed as `b85f47f`. The excluded inputs still require authorized restoration. There is no production deployment claim.

## Phase II-A policy acceptance · 18 December 2026

Use a checkout containing Phase II-A and the dashboard data, then verify the five registered PDFs and create the [private snapshot](policy_rag.md). From the same environment as the dashboard checks, run the following command.

```powershell
.\venv\Scripts\python.exe -W error scripts/offline_acceptance.py --scope policy
if ($LASTEXITCODE) { throw 'Review the policy index, results and local test output' }
```

The policy scope checks the six dashboard assets, requires a current snapshot and all its original PDFs, resolves every citation and compares measured results with [the recorded reference](policy-evaluation.json). It then runs the dashboard and policy tests. Require 997 indexed pages out of 1,366, 4,780 verified citations, 52 passing tests and zero blocked non-loopback Python socket attempts. The challenge has two recorded misses. Reproducing those results establishes continuity of a measured baseline. It does not certify answer quality.

The asset CLI still accepts only `dashboard` and `full`. The `policy`, `answers` and `explanations` scopes belong to the acceptance runner. A dashboard-only restoration must run without a reader or any PDF. Full regression verifies 1,835 assets and permits a missing private snapshot. Use a policy or live-model scope to check an actual snapshot. Building the index is a separate preparation step outside the socket guard. See the [review report](Phase-II-A-report.md) for the independent reconstruction.

## Phase II-B answer acceptance · 19 December 2026

Run the live scope only on a trusted machine with a prepared snapshot and the [reviewed local model](ollama_integration.md). Ensure there is writable private storage for receipts. The commands below exercise the real answer integration and the full regression separately.

```powershell
.\venv\Scripts\python.exe -W error scripts/offline_acceptance.py --scope answers
if ($LASTEXITCODE) { throw 'Investigate the local model and answer measurements' }
.\venv\Scripts\python.exe -W error scripts/offline_acceptance.py --scope full
if ($LASTEXITCODE) { throw 'Investigate the full regression' }
```

| Scope | Required material | Current checks |
|---|---|---|
| `dashboard` | Six dashboard files, local Chromium | 16 tests. No PDF, snapshot or model required. |
| `policy` | Dashboard, five PDFs and verified snapshot | Full retrieval comparison with 4,780 citations, then 52 tests. Model calls are mocked. |
| `answers` | Policy prerequisites and reviewed local Ollama model | Retrieval comparison, 37 live evaluation cases including abstentions, receipt replay, then 143 tests. |
| `explanations` | Policy prerequisites and the reviewed generator | Retrieval comparison, 57 policy questions, 18 synthetic reviews, then 358 tests. |
| `full` | All 1,835 registered assets and local Chromium | 653 tests using fixtures for model behavior. No installed model required. |

The live scope validates 14 development targets and eight controls, then ten challenge targets and five controls. [Reference outcomes](answer-evaluation.json) include missed targets. Expect 11 and six designated answer hits respectively, no claims on controls and 22 checked quote attributions. Audit files remain in `artifacts/generated/policy-answers/`. Repeating the evaluation creates new receipts without overwriting prior records.

Require zero blocked non-loopback Python socket attempts. The live scope contacts the local Ollama endpoint through the guarded Python process. The separate Ollama process, native libraries and other system traffic are outside that instrumentation. See [Phase II-B acceptance evidence](Phase-II-B-report.md).

## Phase II-C explanation acceptance · 20–21 December 2026

Use the same private snapshot, the [reviewed generator](ollama_integration.md#phase-ii-c-generator) and a writable receipt directory. Keep the test service on loopback. Run this scope separately from `answers` so both models need not reside in GPU memory at once.

```powershell
.\venv\Scripts\python.exe -W error scripts/policy_explain.py status
if ($LASTEXITCODE) { throw 'Check the index and local generator' }
.\venv\Scripts\python.exe -W error scripts/offline_acceptance.py --scope explanations
if ($LASTEXITCODE) { throw 'Inspect the runtime, retrieval and explanation measurements' }
```

Check the process exit code, the [reference outcomes](explanation-evaluation.json), pytest summary and zero blocked non-loopback Python socket attempts. The command verifies the dashboard assets and the 4,780 retrieval citations before asking 57 questions, replaying the private records, rechecking each attributed passage and running 18 additional reviews with synthetic proposals. The pytest stage includes simulated outages, conflicts and source changes. Prior unavailability or an unrecognized measurement fails the run before pytest.

For the registered reference, expect 7, 5 and 5 explanations in the development, previously examined challenge and separate question sets respectively, with 6, 4 and 4 designated citations. Require all 21 controls to abstain. Thirteen stop at scope checks and eight obtain no matching passage. The separate review cases exercise model judgments even when there is an apparently relevant source. Reproducing these results does not establish operational safety or policy currency. The Python socket guard does not monitor the Ollama daemon or the operating system.

## Phase II-D acceptance · 22–23 December 2026

For a complete local acceptance run use a full authorized restore, both verified indexes, the verified browser, the original selector, Qwen writer and the additional reviewer. See [setup](policy_quality.md#prepare-the-local-files). The `quality` scope is model-free. The `crosscheck` scope calls both Qwen models and does not need the older Dolphin model for its live comparison. Earlier live scopes still need to run individually. Tests overlap across scopes.

```powershell
$python = '.\venv\Scripts\python.exe'
foreach ($scope in 'dashboard','policy','quality','answers','explanations','crosscheck','full') {
    & $python -W error scripts/offline_acceptance.py --scope $scope
    if ($LASTEXITCODE) { throw "Review failed acceptance scope $scope" }
}
```

| Scope | Reference test count | Additional requirement or check |
|---|---:|---|
| dashboard | 16 | Six dashboard files. Verified with the dashboard-only restore as well as the prepared collection. |
| policy | 52 | Five PDFs and original private snapshot. Resolve 4,780 citations. |
| quality | 227 | Both snapshots. Resolve 4,797 extended citations and compare original and extended search at fixed questions. |
| answers | 143 | Original model and quotation benchmark. |
| explanations | 358 | Original 57-question generation benchmark and 18 reviewer probes. |
| crosscheck | 533 | Both snapshots, two Qwen models, 83 decision records with replay and 44 synthetic reviewer cases. |
| full | 828 | All 1,835 files and every regression module. Live model comparisons are separate commands. |

A missing supplement must fail `quality` and `crosscheck` while original policy search remains usable with a valid base. Repeating a build with `--recheck` should reproduce the reviewed content. Inspect the [reference](policy-quality-evaluation.json) before interpreting changes. The reference requires abstention on every control, rejection of every synthetic negative and an exact measurement match. A passing run cannot establish independence of model reasoning, expert agreement or current applicability.

The original socket limitations still apply. Python and the test browser reported no external attempts in the observed paths. The local Ollama process and OS services are outside the Python guard. Keep temporary results and checked source files in authorized local storage.
