# Reproduce the preserved results and local policy tools

Use a trusted full checkout containing P0-D, the [Windows setup](setup_and_deployment.md) and authorized local data. A source checkout supplies the code and ten repository assets. Access to the other 1,825 files must come from the data custodian. The tool does no acquisition. SHA-256 confirms a byte match with the local reference, without establishing original authorship, measurement accuracy or permission to redistribute.

## Verify before installation

All commands start at the repository root. The asset and Git checks use the Python standard library. `-S` disables site packages.

```powershell
py -3.10 -S scripts/verify_setup.py baseline
py -3.10 -S scripts/assets.py verify --scope dashboard
py -3.10 -S scripts/assets.py verify --report artifacts/generated/first-check.json
```

The first command checks the original `03515bd` Git tree and all 56 committed blobs against [baseline.json](../manifests/baseline.json). It also checks the 32 historical source records in the [16 December snapshot](baseline-03515bd.json). One matched committed bytes directly. The other 31 matched the recorded Windows checkout after LF to CRLF conversion. A shallow clone lacking these objects needs an authorized complete local history. These checks do not require the current development source to equal the old implementation.

The separate historical rehearsal used a disposable detached `03515bd` checkout. It restored the 29 excluded files from the original 39-file manifest and retained the ten Git assets. The original `scripts/rtff_velachery_collector.py` workstation hash matched the LF blob. This one script needed the unchanged committed bytes in the disposable checkout while the other 31 source records matched CRLF. The 71 hashes were checked before and after testing. The [test log](testing.md) records the stricter historical warning.

`verify` and `restore` default to `--scope full`. An empty clone returns 1 with 10 verified and 1,825 missing restricted assets. The dashboard check returns 1 with two verified and four missing. The console gives totals and an example per issue type, access class and location. Use an unused `--report` JSON path for the complete list. Reports in the project belong under `artifacts/generated/`. An external private destination is also supported. Existing reports stay intact.

## Choose the required inputs

[assets.csv](../manifests/assets.csv) lists the exact relative path, access class, byte count, SHA-256, [schema](../manifests/schemas.json) and applicable record count. Preserve Unicode, spaces, directory names and file bytes. A source folder has `Datasets/` and, for the complete run, `knowledge_base/` directly beneath it.

| Collection | Files | Bytes | Use and recovery |
|---|---:|---:|---|
| `Datasets/raw/` | 1,774 | 102,956,687 | Original tiles, logs, manifests, historical CSV, spatial evidence and other raw records. Authorized copy. |
| `Datasets/metadata/` | 17 | 69,092 | Station, quality, model and trigger metadata. Authorized copy. |
| `Datasets/processed/` | 9 | 54,218,242 | Original archived outputs, including stored predictions. Authorized copy. |
| `Datasets/research/p0c/` | 20 | 10,253,041 | Exact P0-C reference captures. Authorized copy of the [registered versions](p0c/sources.json). |
| `knowledge_base/` | 5 | 141,307,709 | Authorized policy PDFs for provenance and optional search. |
| `models/` | 4 | 56,257 | XGBoost model, feature order, metadata and opaque logistic archive. Git checkout. |
| `artifacts/plots/` | 4 | 200,991 | Preserved plots from Git. |
| `artifacts/replay/` | 2 | 12,208 | Preserved replay windows from Git. |

The six dashboard inputs are `Datasets/metadata/trigger_config.json`, `Datasets/processed/model_predictions.csv`, `Datasets/processed/rtff_arg_day_records.csv`, `Datasets/processed/canonical_reservoir.csv`, `models/xgboost_model.json` and `models/model_metadata.json`. The first four come from the custodian. Without policy PDFs the dashboard shows the corpus as pending. The complete inventory includes those PDFs. Restoration copies files without extraction. A separate Phase II-A build creates the private search snapshot.

## Restore only authorized files

Select a local folder you may use. An existing authorized installation can supply the same relative paths. Keep the source and destination stable throughout the operation. Use an ordinary local directory with no links or Windows junctions inside the evidence tree.

```powershell
$source = (Resolve-Path (Read-Host 'Authorized source root')).Path
$scope = 'dashboard'
py -3.10 -S scripts/assets.py restore --scope $scope --source "$source" --dry-run
if ($LASTEXITCODE) { throw 'Resolve the listed issues before copying' }
py -3.10 -S scripts/assets.py restore --scope $scope --source "$source"
if ($LASTEXITCODE) { throw 'Review the restoration result' }
py -3.10 -S scripts/assets.py verify --scope $scope
```

For a full research checkout, set `$scope = 'full'` and repeat the three commands. A dashboard-only checkout then needs 1,821 additional files. Repeating a successful restoration copies zero. A dry run counts valid potential copies as `ready` and writes no assets. A requested report is a separate output.

The loader validates the inventory digests and cross-checks the 39 original artifact records, all 20 P0-C captures and the [profile contract](../manifests/profiles.json). It validates existing destinations and every needed donor file before writing. Only missing listed restricted files are eligible. Extra donor files, credentials, prior audits, applications and virtual environments are never copied. Each candidate is independently copied to a temporary sibling, reverified and published with an exclusive same-directory hard link. The temporary name is removed. The destination is independent of the donor. Existing files are never replaced.

Preflight failure leaves all inputs untouched. A later interruption can leave completed, verified files. Publication is atomic per file. Check the reported path, keep conflicting evidence separately, and rerun after resolving the cause. A hard termination can leave an unlisted `.cie-` temporary file. Preserve and inspect it before retrying. The restore command performs no repair by deletion or overwrite.

| Result | Meaning and next step |
|---|---|
| `missing` and `restricted` | Request the exact authorized relative-path copy. A missing source entry specifies `location=source`. |
| `missing` and `repository` | Recover a verified checkout with [the pinned line endings](../.gitattributes). |
| `corrupt` | Size or SHA-256 differs. Preserve the variant separately. Check transfer mode, line endings and reference version. |
| `invalid_schema` | Bytes matched but structural or semantic checks failed. Review the schema and snapshot together. |
| `unsupported` or `unreadable` | Check type, links, reparse points, directories and local permissions. |
| `unlisted` | A full check found unexpected destination evidence. Review it outside the frozen inventory. Generated runs are excluded. |
| `copy_failed` | Check disk space, permissions, source changes and hard-link support. Rerun verification before resuming. |

Exit 0 indicates success for the requested scope. Exit 1 means findings or an interrupted restoration. Exit 2 indicates a command, manifest or report error. Read the full result before using any restored data. Do not regenerate hashes from suspect bytes to make a failure disappear.

## What verification establishes

Asset bytes are checked before parsing. CSV checks include exact headers, widths and counts. The archived RTFF acquisition log has six 22-field rows followed by four 7-field rows. Predictions require strictly increasing dates, next-day targets, known splits, binary labels and probabilities in [0, 1]. JSON checks cover object fields, arrays, encoded arrays, feature counts, ordered model features, objective and recorded settings. KML checks cover the 2.2 root and placemark counts. Text and HTML checks are structural. PDF and PNG checks inspect their envelopes. The archived Joblib file is hash-only and never deserialized. The scientific limits in [data quality](data_quality.md) and [measurement definitions](measurement_dictionary.md) still apply.

Git normalizes selected text files. The pinned checkout uses CRLF for the original model JSON, replay CSV files and P0-C source register. Manifests, the lock and the P0-C comparison CSVs use LF. Full preflight checks the source register and four comparison-table hashes against `docs/p0c/protocol.json`. Newly added attributes apply on checkout. An existing working copy with older line endings can still differ. Compare in a fresh checkout before changing any evidence. Do not normalize custodian files.

## Regenerate into a private run

Install the [locked environment](setup_and_deployment.md) first. The default command checks its 1,806 required inputs, creates `artifacts/generated/<run-id>/` and writes `complete.json` last. It records the input and output digests. The 43 outputs exclude that completion record. Use a new name for every run.

```powershell
$run = "review-" + (New-Guid).Guid
.\venv\Scripts\python.exe -W error scripts/regenerate.py --run-id $run
if ($LASTEXITCODE) { throw 'The comparison run is incomplete' }
Get-Content "artifacts/generated/$run/complete.json" -Raw | ConvertFrom-Json | Select-Object stage, replay, audit, research
```

| Option | Inputs | Verified outputs |
|---|---|---|
| `--stage replay` | Two stored CSVs for daily gauge records and predictions, plus the three model JSON files | 10 files. Rebuild 1,136 feature rows and rescore 1,135 eligible rows. Compare XGBoost at float32 precision. Reproduce both full trigger histories, two [archived windows](replay-interpretations.json) and their sidecars. The demo history also matches the preserved CSV. |
| `--stage audit` | 1,774 raw files and five policy PDFs | 19 tables plus `quality.json` in `p0b/`. The approved quality comparison normalizes only the two run timestamps and dependent checksum. |
| `--stage all` | Both sets, 20 research captures, `stations.csv` and `model_evaluation.json` | Both preceding groups and 13 P0-C files. Check the measurement, spatial and protocol summaries and all nine associated table hashes against reviewed records. |

A missing `complete.json` indicates an incomplete run. Resolve the issue and choose a fresh name. Regeneration never installs output over the archived input tree. The stored multi-model prediction archive, original processed tables and model bundle remain required preservation evidence for full verification. The original training and acquisition commands can overwrite evidence. Do not use them as a restoration shortcut. Development-only P0-C fits are discarded. Regeneration leaves the rainfall model and its deployment unchanged.

The [offline acceptance record](offline_acceptance.md) gives the tested procedure and its limits. The individual P0-B and P0-C commands remain available below.

## P0-B local inputs

The expanded tests also require the original `Datasets/raw/rtff/arg/` and `Datasets/raw/rtff/reservoir/` directory trees, their `_manifest.csv` files, nested unlisted tiles and the single original historical CSV under `Datasets/raw/rainfall/`. Restore the remaining local raw assets and policy PDFs to match the complete inventory. Follow the [audit command and trace procedure](data_provenance.md).

The P0-B run uses a fresh directory under `Datasets/audits/`. It leaves the 39 original artifact hashes intact. Compare the local `quality.json` with the [review summary](p0b-quality.json) by metrics. Timestamps and the hash of the timestamped historical quality CSV vary across runs.

## P0-C batch checks

Use the same project root, authorized inputs and [prepared environment](setup_and_deployment.md). The three commands are independent. `--output` must name an unused directory. No acquisition or service startup is required.

```powershell
$run = "artifacts/generated/p0c-" + (New-Guid).Guid
.\venv\Scripts\python.exe -W error scripts/measurement_audit.py --output "$run/measurement_audit"
.\venv\Scripts\python.exe -W error scripts/spatial_audit.py --output "$run/spatial_audit"
.\venv\Scripts\python.exe -W error scripts/reassessment.py --output "$run/reassessment"
```

| Command | Required evidence | Result |
|---|---|---|
| Measurement | `Datasets/audits/p0b/arg_days.csv` and `canonical_rainfall.csv` matching [P0-B](p0b-quality.json) | `measurements.json` and local `arithmetic_differences.csv` |
| Spatial | 13 original KML files below `Datasets/raw/flood/`, `Datasets/metadata/stations.csv`, four `Datasets/raw/rtff/arg/_meta/arg_layer_*.json` captures and matched GCC evidence | `spatial.json`, `hotspots.csv` and `geometry_issues.csv` |
| Reassessment | Baseline `rtff_arg_day_records.csv`, `model_predictions.csv`, `model_evaluation.json`, `model_metadata.json` and `xgboost_model.json`. The geographic ranking uses the same station and boundary evidence. | `predictions.csv`, `station_scores.csv`, `evaluation.json`, `protocol.json` and four aggregate CSVs |

If the P0-B run has a different name, pass `--audit Datasets/audits/p0b_review` to the measurement command. It still requires matching input hashes. To reproduce public-source checks, obtain authorized copies of the captures listed in [sources.json](p0c/sources.json) and place the exact bytes in `Datasets/research/p0c/<filename>`. The register provides the actual retrieval URLs and dates. A fresh response can differ, especially for live dashboards. Preserve changed responses separately for review. The scripts do not fetch, execute or silently accept replacements.

A measurement run returns 1 if R1 or R2 is absent or changed, while retaining the local comparison. The spatial command returns 1 for missing essential map or station evidence or an incomplete layer inventory. Review `source_integrity` for the status of every reference, including context-only pages. Geometry exceptions in a complete inventory are reported even on exit 0. Reassessment can compute statistical results with `geography.status` set to `BLOCKED` if geographic evidence is missing. A hash failure on required baseline inputs stops that run. An existing destination or malformed required input is an error. Investigate the message and use a fresh name. An absent final JSON report indicates an incomplete run.

The main local runs are `artifacts/generated/p0c-review/` and `artifacts/generated/p0c-repeat/`. A fresh GUID run and an in-process check in `artifacts/generated/p0c-verified/` matched them. The [measurement](p0c/measurements.json), [spatial](p0c/spatial.json) and [protocol](p0c/protocol.json) records include SHA-256 of the generated tables. These hashes refer to the original output bytes. Git line-ending normalization or a different numerical environment can change byte equality. Compare contents, confusion counts, dates and tolerances before interpreting differences. The later [P0-D checks](offline_acceptance.md) cover a clean local clone.

## Reproduce policy retrieval

Use the [first-build instructions](policy_rag.md) in a separate checkout containing the Phase II-A files. Restore the authorized originals from the full source and build with the reviewed external reader. A second build in the same location checks the existing snapshot. An independent extraction needs a fresh destination. Keep the private JSON out of Git.

```powershell
.\venv\Scripts\python.exe -W error scripts/policy_index.py evaluate --check
if ($LASTEXITCODE) { throw 'Review policy evidence before using the results' }
```

The [reference record](policy-evaluation.json) contains the register and snapshot hashes, digest per document, query file digests with LF endings, page ranks and control outcomes. Two Windows builds produced identical snapshot bytes and measurements. The `generation` value identifies the canonical snapshot content, while `page_snapshot_sha256` hashes the serialized file. Phase I regeneration and its 43 output hashes remain independent of this procedure.

## Reproduce Phase II-B

Two checks answer different questions. Receipt replay checks a saved selection against the same evidence without inference. The live evaluation makes fresh selections through the [local model](ollama_integration.md) and compares them with the [recorded results](answer-evaluation.json). The reference model, prompt, generation options, source generation, question-set digests and measured case results must match.

```powershell
.\venv\Scripts\python.exe -W error scripts/policy_answer_eval.py --check
if ($LASTEXITCODE) { throw 'Investigate model identity, prompt, source or answer changes' }
```

`--check` verifies the SHA-256 of the complete canonical measurement for the running server version and compares each case with the reviewed outcomes. The verification record preserves the original 0.40.23 measurement. Independent measurements on 0.40.24 and 0.40.25 differed from 0.40.23 only by the runtime version. Each has a separate digest. Matching aggregate counts alone cannot hide a changed claim ID. Fixture hashes use LF endings. The comparison excludes per-run timestamps and receipt IDs.

The [receipt procedure](claim_verification.md) requires the exact question and audit ID. A changed prompt can invalidate old receipts even when search has the same snapshot. Use the corresponding historical source checkout and matching private files for historical verification. Never re-sign an edited receipt or replace a measured reference just to make acceptance pass. Keep receipts private. The tests of historical rainfall, scores and replay remain independent of live model selection.

## Reproduce Phase II-C

Restore the same policy assets and rebuild the index. Verify [the generation model](ollama_integration.md#phase-ii-c-generator) with the prescribed tag, digest and runtime. Run from the checkout root with the approved Python environment. The first command checks the live service and private storage end to end. The second adds the retrieval comparison and offline test suite specific to explanations. Each command makes a new series of local requests.

```powershell
.\venv\Scripts\python.exe -W error scripts/policy_explanation_eval.py --check
if ($LASTEXITCODE) { throw 'Investigate the explanation measurements' }
.\venv\Scripts\python.exe -W error scripts/offline_acceptance.py --scope explanations
if ($LASTEXITCODE) { throw 'Check the offline explanation environment and tests' }
```

The [reference](explanation-evaluation.json) ties source generation, settings, local model identity, question files, decisions and per-statement source and trace hashes to a specific test run. The [comparison](model-comparison.json) records the model selection exercise separately. The 18 synthetic reviews test the deployed reviewer without adding material to the real archive. Neither live evaluation uses exact elapsed time, timestamps or audit IDs as a stability test.

[Receipt replay](policy_explanations.md#replay-a-private-record) checks a past result without inference. A new run can differ even with the same seed, runtime and temperature. Inspect the first differing case and original evidence before accepting drift. Do not edit a reference solely to make a test pass. Local predictions and the 43-output Phase I comparison are independent of model installation and explanation quality.

The reference binds the runtime in the model metadata and each nonempty trace. The two 0.40.24 runs differed only on a relevance vote for the same withheld statement. `withheld_variants` records that complete second hash and the one changed trace. For 0.40.25, `additional_runtimes` supplies the exact new trace commitments. The verifier reconstructs each reviewed result from the prior one. A changed citation, released claim, new runtime or unknown trace must be investigated.

The following optional diagnostic is separate from the benchmark. The six questions were selected by inspecting related candidates with missing facts. Each reached the model in the 0.40.25 check. The original 21 controls can be rejected before inference.

```powershell
$python = '.\venv\Scripts\python.exe'
$cases = (Get-Content docs/explanation-evaluation.json -Raw | ConvertFrom-Json).supplemental_controls.cases
foreach ($case in $cases) {
  $reply = & $python -W error scripts/policy_explain.py ask $case.question | ConvertFrom-Json
  if ($LASTEXITCODE -or !$reply.model -or $reply.claims.Count -or $reply.status -ne 'insufficient_evidence') { throw "Review $($case.id)" }
  $receipt = & $python -W error scripts/policy_explain.py review $reply.audit_id $case.question | ConvertFrom-Json
  if ($LASTEXITCODE -or $receipt.audit_id -ne $reply.audit_id) { throw "Check replay $($case.id)" }
  "$($case.id) $($reply.reason)"
}
```

## Reproduce Phase II-D

Use a new checkout, the [same offline application environment](setup_and_deployment.md) and a full restore. The asset tool supports `dashboard` and `full`. The policy-related names below are acceptance scopes. Follow [the build steps](policy_quality.md#prepare-the-local-files) to establish the original and extended snapshots. Use an isolated interpreter for extraction and the project environment for all other commands. The reference snapshot is [registered here](../manifests/policy-quality.json).

```powershell
$python = '.\venv\Scripts\python.exe'
& $python -W error scripts/policy_quality.py build --extractor-python "$reader" --recheck
if ($LASTEXITCODE) { throw 'Supplement changed' }
& $python -W error scripts/policy_quality_eval.py --check
if ($LASTEXITCODE) { throw 'Investigate page, rank or citation changes' }
& $python -W error scripts/policy_quality.py status --models
if ($LASTEXITCODE) { throw 'Check local service, models and index identities' }
& $python -W error scripts/policy_quality_eval.py --live --check
if ($LASTEXITCODE) { throw 'Inspect the individual live comparisons' }
```

The last command requires both registered model digests and the recorded runtime behavior. It writes private receipts, replays the same questions, verifies individual votes and compares the canonical measurements with [the stored reference](policy-quality-evaluation.json). The [offline acceptance scopes](offline_acceptance.md) wrap these comparisons with socket checks and regression tests. The local result may depend on GPU, runtime and build details. Retain mismatches for review. Regenerating the reference to remove a mismatch would lose evidence.

### Optional third-reader diagnostic

This is an independent extraction diagnostic for 50 citation occurrences on 48 physical pages. It is outside the release logic. It ran on 23 December with the separate reader's existing `pdfplumber==0.11.9` and `pdfminer.six==20251230`. Use a verified original snapshot. The procedure reads each designated PDF page twice with the same library, once in spatial order and once following the document's text flow. It counts unique normalized matches and prints only counts and case IDs.

```powershell
@'
import hashlib, json, logging, re, unicodedata
from pathlib import Path
import pdfplumber

logging.disable(logging.WARNING)

def read(path):
    return json.loads(Path(path).read_bytes())

def normalize(text):
    clean = unicodedata.normalize("NFC", text)
    return " ".join(re.sub(r"[\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]", " ", clean).split())

def sha(value):
    return hashlib.sha256(value).hexdigest()

ref = read("docs/policy-quality-evaluation.json")
for path in Path("artifacts/generated/policy").glob("*.json"):
    original = read(path)
    checksum = original.pop("sha256")
    data = json.dumps(original, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    if sha(data.encode()) == checksum == ref["retrieval"]["base"]:
        break
else:
    raise ValueError("Registered index required")
pages = {(p["source"], p["page"]): p["text"] for p in original["pages"]}
checks = [(name, bool(case["released"]), q) for group in ref["returns"]["sets"].values()
          for name, case in group["cases"].items() for q in case["locations"]]
counts = {False: [0, 0, 0], True: [0, 0, 0]}
missed = []
for doc in read("manifests/policy.json"):
    key = doc["identifier"]
    assert sha(Path(doc["path"]).read_bytes()) == doc["sha256"]
    rows = [row for row in checks if row[2]["source"] == key]
    numbers = sorted({row[2]["page"] for row in rows})
    if not numbers:
        continue
    with pdfplumber.open(doc["path"], pages=numbers) as pdf:
        for page in pdf.pages:
            n = page.page_number
            spatial = normalize(page.extract_text())
            flow = normalize(page.extract_text(use_text_flow=True))
            for name, shown, q in rows:
                if q["page"] != n:
                    continue
                text = pages[key, n][q["start"]:q["end"]]
                assert sha(text.encode()) == q["quote_sha256"]
                counts[shown][0] += 1
                counts[shown][1] += spatial.count(text) == 1
                counts[shown][2] += flow.count(text) == 1
                if flow.count(text) != 1:
                    missed.append(name)
assert sum(v[0] for v in counts.values()) == len(checks)
print("released, withheld, flow misses", counts[True], counts[False], sorted(missed))
'@ | & $reader -I -X utf8 -
if ($LASTEXITCODE) { throw 'Investigate the third reading' }
```

Each triple gives the total, unique spatial matches and unique text-flow matches. Observed released totals were `[25, 2, 25]` and withheld totals were `[25, 1, 21]`. Spatial ordering interleaved columns and moved running headers on inspected pages. With text flow, CH3, H05 and R11 differed at a hyphen. P07 differed in header capitalization. These four cases were already withheld. No spelling, case or hyphen repair was used to count them. Agreement among extractors can still preserve an error in a shared text layer.
