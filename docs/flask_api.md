# Local Flask API

Start `python app.py` on `http://127.0.0.1:5000`. The existing data routes use GET. Two search modes, exact answers, explanations and cross-checks use separate POST routes. Supply the same optional `profile` parameter on each risk request. For example, `/api/replay?date=2024-10-13&profile=phase1_demo_v1` returns HIGH, count 3 and an active trigger. Selecting `legacy_trigger_v1` returns BELOW_HIGH, count 0 and inactive.

| Route | Response |
|---|---|
| `/api/risk-config` | Runtime status, effective config and prediction file SHA-256 |
| `/api/current-risk` | Latest stored feature date, score, trigger severity, count, activation and reason |
| `/api/risk-history?days=90` | Last 1–2,000 dates with corresponding scores, severities and activation flags |
| `/api/replay` | All stored dates and total active days under this profile |
| `/api/replay?date=YYYY-MM-DD` | Also returns latest row on or before the date with station and reservoir observations |
| `/api/system-status` | Stage list reflecting trigger availability under this selection |

The first four endpoints include `status` and `config`. Check `status == "ok"` and absence of `error` before consuming a decision. `config` reports the profile ID, version, source, thresholds, gap and count policy, score column, rationale and nested `inference` identity. API `severity` is trigger severity. Model replay uses `trigger_severity` for this field and reserves `severity` for inference.

Missing or malformed risk configuration or prediction inputs produce HTTP 200 with `status` set to `degraded` and an error. Invalid selection yields null config. A valid config can remain visible during prediction failure. Activation is unavailable, never inferred from an old history file. For an invalid replay date inspect `error`. Before the first observation the returned activation is null. Always check the returned feature date.

Other routes remain `/api/summary`, `/api/rainfall`, `/api/reservoirs` and `/api/policy-status`.

## P0-B observations

`GET /api/rainfall?days=30` returns dates, available-station means, configured station count and daily `available_counts`. Replay station entries expose the original daily text, exclusion reason, source versions, raw pointers and available negative-hour count. A missing analytical value is null. Inspect `available` before using it.

`GET /api/reservoirs?date=2023-12-05T12:00` and `GET /api/replay?date=2023-12-05&cutoff=2023-12-05T12:00` give the same reservoir rows for this date. The optional `cutoff` applies only to reservoir observations. Replay scores and station totals retain daily semantics. An intraday selection does not provide a historical intraday forecast.

- The reservoir route accepts a source date or source datetime in `date` or `cutoff`. The replay route needs a feature date with its cutoff. Supported forms are YYYY-MM-DD, YYYY-MM-DDTHH:MM and YYYY-MM-DDTHH:MM:SS. No timezone suffix is accepted. Invalid cutoffs return HTTP 400.
- A date includes that entire source calendar day. A supplied time is inclusive. Use the earlier of the requested cutoff and the end of the effective replay row's day. A standalone reservoir query with neither limit returns the latest timed rows.
- Results include `observation_timestamp`, `time`, `time_labels`, null `timezone`, `quality_status`, `version_count`, `sources`, `conflicts_through_cutoff` and `waterlevel_review`. The original clock label is returned when unambiguous. A reservoir without a valid observation by the cutoff is omitted.
- `conflicting_source_versions` withholds all measurements. `waterlevel_unverified` withholds only the flagged water level, with original text in `waterlevel_raw`. A later unambiguous observation can be displayed. Consult the [quality report](data_quality.md) for excluded labels and conflict counts.
- `/api/summary` includes `rainfall_excluded_rows`, `reservoir_invalid_timestamps`, `reservoir_conflict_rows` and `reservoir_waterlevel_reviews`. These count project rows in the runtime files, before any replay cutoff. The isolated audit is the record of source-wide exclusions.

## Local policy search

`GET /api/policy-status` retains the PDF inventory in `documents` and `corpus_state`. File availability alone cannot establish search readiness. `retrieval_state` is `PENDING` for a missing build, `DEGRADED` for failed verification and `READY` for a usable snapshot. When ready, `index` contains document, page, indexed and chunk counts, exclusions by reason and the snapshot generation. Otherwise it is null. `llm_state` is `ON_DEMAND` when search is ready and `PENDING` otherwise. This is a capability signal. A model check occurs on demand. `verification_state` follows retrieval readiness for quote checks. The fifth through seventh stages of `GET /api/system-status` are `Policy search`, `Local LLM` and `Quote checks`.

Send only a JSON object with the `query` field to `POST /api/policy-search`. All five policy POST routes require a declared body length of at most 2,048 bytes and reject duplicate fields. Use 1–240 characters with no ASCII control codes below 32. At most 16 distinct retained terms of at most 64 characters each are allowed. The query stays out of the request URL. Do not include private personal data.

```powershell
$base = 'http://127.0.0.1:5000'
Invoke-RestMethod "$base/api/policy-status"
$body = @{query = 'rain gardens'} | ConvertTo-Json -Compress
$response = Invoke-RestMethod "$base/api/policy-search" -Method Post -ContentType 'application/json' -Body $body
$response.hits | Select-Object source, title, page, chunk_id
```

| HTTP | Response | Meaning |
|---|---|---|
| 200 | `matched` | One to five distinct source pages and a generation ID. |
| 200 | `insufficient_evidence` | No eligible match. Empty `hits`. |
| 400 | `invalid_request` | Invalid JSON, unexpected fields or invalid query. |
| 405 | Method not allowed | GET cannot run a search. |
| 413 | `invalid_request` | Missing content length or oversized request. |
| 503 | `unavailable` | A verified search snapshot is unavailable. Empty `hits`. |

A search response includes `status`, `notice` and `hits`, with `Cache-Control: no-store` on 200 and 503 responses. Each hit has `source`, `title`, `filename`, `page`, `chunk_id`, `document_sha256`, `page_sha256`, `content_sha256`, `start`, `end` and `excerpt`. See [citation identity](policy_rag.md) for the one-based PDF page and zero-based, end-exclusive offsets. No route serves the underlying PDF or executes document instructions. Search operates independently of the rainfall profile and date.

## Local policy answers

`POST /api/policy-answer` accepts a single JSON string field named `question`. The question has the same length and term limits as policy search. No request field can choose a model, send a file, set a prompt or override the source register. Use a non-sensitive question. The local service must be running for model selection.

```powershell
$base = 'http://127.0.0.1:5000'
$question = 'How do rain gardens capture runoff from impervious areas?'
$body = @{question = $question} | ConvertTo-Json -Compress
$answer = Invoke-RestMethod "$base/api/policy-answer" -Method Post -ContentType 'application/json' -Body $body
$answer | Select-Object status, reason, applicability, checked_at, audit_id
$answer.claims | Select-Object role, label, source, page, start, end, claim_id
```

| HTTP | Status | Consumer action |
|---|---|---|
| 200 | `answered` | Show the lead quotation and any context, each with its attribution. |
| 200 | `insufficient_evidence` | Show `notice`. The claims list is empty. |
| 200 | `conflict` | Display the alternatives together for review. Do not choose a winner. |
| 400, 405 or 413 | Request error | Correct the payload, method or body size. |
| 503 | `unavailable` | Show the failure notice and no claims. Do not reuse the last successful answer. |

A 200 response includes `status`, `reason`, `notice`, `generation`, `claims`, `applicability`, `checked_at`, `model` and `audit_id`. Model metadata is null for a pre-inference abstention. Otherwise it carries `model`, `digest`, `version` and `request_sha256`. The status and reason fields distinguish scope filters, no search match, no eligible statement, model abstention and a failed relevance check.

Each claim includes `text`, `role`, `label`, `claim_id`, `quote_sha256`, `source`, `title`, `filename`, `page`, `chunk_id`, `document_sha256`, `page_sha256`, `content_sha256`, `start` and `end`. The offsets identify the selected quotation on the normalized page. `content_sha256` identifies the containing passage. Treat document content as plain text. HTTP 200 and 503 responses set `Cache-Control: no-store`.

The API exposes no receipt browser or model administration route. Use the [private review CLI](claim_verification.md) to verify a receipt with the original question. No policy route automatically passes a replay profile or date to a model.

## Structured explanations

`POST /api/policy-explain` takes exactly one JSON string field, `question`, under the same limits as the answer route. Use the local [generation prerequisites](policy_explanations.md). The server chooses the model, source register, requests and checks. No caller-supplied evidence is accepted.

```powershell
$base = 'http://127.0.0.1:5000'
$body = @{question='How do rain gardens capture runoff from impervious areas?'} | ConvertTo-Json
$result = Invoke-RestMethod "$base/api/policy-explain" -Method Post -ContentType 'application/json' -Body $body
$result | Select-Object status, reason, applicability, checked_at, audit_id
$result.claims | Select-Object claim_id, label, statement, evidence_id
$result.evidence | Select-Object claim_id, role, source, page, start, end
$result.checks | Select-Object claim_id, model_label, relevant, label, reason
```

| HTTP | Status | Handling |
|---|---|---|
| 200 | `explained` | Display only `claims`. Resolve each `evidence_id` to the quote's `claim_id` in `evidence`. |
| 200 | `insufficient_evidence` | No generated claims. A failed content check can include attributable quotations and check results. |
| 200 | `conflict` | Show the quotations marked `alternative` side by side or in sequence. No generated conclusion. |
| 400 / 413 | `invalid_request` | Invalid JSON or question / missing or excessive declared length. |
| 503 | `unavailable` | Discard previous content. Empty claims, evidence and checks. Use `notice` and `reason`. |

200 and 503 responses set `Cache-Control: no-store`. A 200 response includes `generation`, `checked_at` (UTC), `audit_id`, `notice`, `reason`, `applicability` (`Unverified`), `model` (null for pre-inference abstention), `claims`, `evidence` and `checks`. No rejected draft is returned. Evidence uses the same locators as exact answers. Two separately verified claims may contain identical wording when linked to different citations. Render the wording once if desired and preserve each citation and check. Its `Supported` label describes quotation fidelity. A generated claim has its own ID and support label. Each check gives both IDs, `model_label`, `relevant`, final `label`, `reason` and nullable `opposing_evidence_id`. Do not treat a successful HTTP response as proof of a claim. [Private review](claim_verification.md) is available only from the CLI.

## Extended retrieval and Cross-check

`GET /api/policy-status` adds `quality_state` and `quality_index`. When ready, the latter includes the extended coverage, generation, `scanned` page count and `reader_matches` candidate count. Otherwise it is null. `PENDING` indicates missing prerequisites and `DEGRADED` indicates failed verification. Check `retrieval_state` separately. The endpoint never prompts a model.

| Route | Sole JSON field | 200 result |
|---|---|---|
| `POST /api/policy-discover` | `query` | `matched` or `insufficient_evidence` with `notice`, `generation` and `hits`. |
| `POST /api/policy-crosscheck` | `question` | The explanation response contract with the additional fields below. |

Both routes use the same request-size and term limits as original search. Malformed fields return 400, missing or oversized declared length returns 413 and an unavailable dependency returns 503. Responses for 200 and 503 specify `Cache-Control: no-store`. A client cannot request an arbitrary model, supply a path, switch on OCR generation or submit review sheets over HTTP.

```powershell
$api = 'http://127.0.0.1:5000/api'
$searchBody = @{query='Tamil Nadu revenue divisions taluks villages'} | ConvertTo-Json
$found = Invoke-RestMethod "$api/policy-discover" -Method Post -ContentType 'application/json' -Body $searchBody
$found.hits | Select-Object source,page,kind,match,omitted
$body = @{question='How do rain gardens capture runoff from impervious areas?'} | ConvertTo-Json
$checked = Invoke-RestMethod "$api/policy-crosscheck" -Method Post -ContentType 'application/json' -Body $body
$checked | Select-Object status,reason,applicability,audit_id
$checked.checks | Select-Object first_label,second_label,complete,reader_match,label,reason
```

Discovery hits retain original citation fields. `kind` is `native` or a reviewed scan category. `match` is `literal`, `expanded` or `related`. `omitted` identifies a dropped term on a partial match. Use `scripts/policy_quality.py cite` to resolve an extended chunk. Scan text is unavailable to every answer path.

A successful cross-check response adds `reviewer`, which is null when no independent draft assessment was requested. Each checked quotation's nullable `reader` gives `start`, `end` and `reader_page_sha256` for its second reading. A check adds `first_label`, `first_reason`, `second_label`, `complete`, `reader_match`, `second_opposing_ids` and `comparison_count`. A first-pass or second-pass veto withholds all generated claims. Text agreement or a model's completeness flag can still miss errors. Only the local [review procedure](policy_quality.md) can inspect an audit or prepare blind assessments.
