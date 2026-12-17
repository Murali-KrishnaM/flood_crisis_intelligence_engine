# Local Flask API

Start `python app.py` and use GET on `http://127.0.0.1:5000`. Supply the same optional `profile` parameter on each risk request. For example, `/api/replay?date=2024-10-13&profile=phase1_demo_v1` returns HIGH, count 3 and an active trigger. Selecting `legacy_trigger_v1` returns BELOW_HIGH, count 0 and inactive.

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
