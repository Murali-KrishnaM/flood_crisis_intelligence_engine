# Local Flask API

Start `python app.py` on `http://127.0.0.1:5000`. The existing data routes use GET. Policy search uses POST. Supply the same optional `profile` parameter on each risk request. For example, `/api/replay?date=2024-10-13&profile=phase1_demo_v1` returns HIGH, count 3 and an active trigger. Selecting `legacy_trigger_v1` returns BELOW_HIGH, count 0 and inactive.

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

`GET /api/policy-status` retains the PDF inventory in `documents` and `corpus_state`. File availability alone cannot establish search readiness. `retrieval_state` is `PENDING` for a missing build, `DEGRADED` for failed verification and `READY` for a usable snapshot. When ready, `index` contains document, page, indexed and chunk counts, exclusions by reason and the snapshot generation. Otherwise it is null. `llm_state` and `verification_state` remain `PENDING`. The fifth stage of `GET /api/system-status` is now named `Policy search` and uses this retrieval state.

Send only a JSON object with the `query` field to `POST /api/policy-search`. The body must have a declared length of at most 2,048 bytes. Use 1–240 characters with no ASCII control codes below 32. At most 16 distinct retained terms of at most 64 characters each are allowed. The query stays out of the request URL. Do not include private personal data.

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
