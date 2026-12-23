# Local provenance contract

## Reproduce an isolated audit

From the project root with authorized raw inputs restored, use an unused run ID.

```powershell
.\venv\Scripts\python.exe scripts/data_audit.py --integrity --run-id p0b_review
```

Outputs go under `Datasets/audits/p0b_review/`. The completed review run is `Datasets/audits/p0b/`. Dataset paths remain ignored by Git. The [aggregate record](p0b-quality.json) contains the release-run summary and output hashes. Retain the local CSVs with `quality.json`. Do not distribute them based on checksum availability.

Run IDs accept letters, digits, underscores and hyphens. The CLI refuses existing destinations. The older audit writers also use exclusive CSV creation. They target Phase I locations and require fresh destinations. Use `--integrity` for P0-B. Running training or acquisition is unnecessary.

## How to trace a value

1. Find `source_file` in the audited row and match it to `files.csv`. An RTFF `source_record_index` is zero-based in the decoded JSON array. Decode reservoir JSON again if the first result is a string. Use `source_hour_label` to locate a rainfall slot.
2. Historical `source_data_row` is one-based, excluding the header. An analytical row carries all contributing row numbers separated by `|`. Look them up in `historical_rows.csv` and the original file.
3. Join `files.csv` to `sources.csv` on `source_id`. The source table reports file counts, requested bounds and collector endpoint references where known. The endpoints come from `hist_req` and `res_req` in `scripts/rtff_scraper.py`. They describe the collector code. Per-request origin and current ownership were not independently verified.
4. For manifest entries, use `manifest_file` and one-based `manifest_data_row`. The expected path is the station or tank directory with `sdate_edate.json`. The columns `tile_start` and `tile_end` are request boundaries. Use source dates for observation coverage.

## Integrity and unknowns

`local_sha256` is newly calculated from file bytes. `acquisition_sha256` is unknown. New RTFF record signatures are SHA-256 of complete decoded JSON objects serialized with sorted keys and compact separators. These identify equivalent decoded content. File hashes identify exact bytes. The old shortened signatures in preserved files were left intact.

`fetched_at` is the unmodified manifest text. Its timezone remains unknown. Neither filesystem times nor the separate station acquisition log are substituted. `audit_utc` identifies this run only. Physical units, licenses and redistribution rights remain unverified. Source IDs group RTFF measurements by station or tank. Auxiliary RTFF inventory is grouped separately. Other source files have path-based IDs.

| Status | Interpretation |
|---|---|
| `matched` | File present and byte count and decoded array length agree with the unique manifest entry. Same-size content changes cannot be ruled out without original hashes. |
| `unlisted_tile` | Local date-named JSON tile outside the manifests. Kept with its own path, hash and unknown acquisition details. |
| `inventory_only` | Local file outside manifest reconciliation. Includes the independent historical CSV, whose rows are audited separately. |
| `missing_file`, `byte_mismatch`, `row_mismatch`, `unreadable_tile`, `duplicate_manifest_reference` | Inspect the file-level issues. The run emits diagnostic inventories, reports degraded status and omits analytical products. |

Exit 0 means the audit ran completely, even when unresolved measurements remain. Exit 1 marks a degraded report, including parser issues. Invalid manifest structure, missing manifests, conflicting options and existing destinations return an error. Treat a missing final `quality.json` as incomplete. For successful runs every input hash is checked again after processing, and the report records each generated CSV hash. Audit timestamps can differ on rerun.

## P0-C capture and lineage

The supplemental [register](p0c/sources.json) records bytes obtained from public GCC and Chennai Flood Monitor URLs on 16–17 December 2026. `id` resolves each source citation in the [dictionary](measurement_dictionary.md) and [geographic assessment](gis_and_hydrology.md). `retrieved_on` is the retrieval date. `checked_on` records the local verification date. Neither is an observation date or the effective date of a boundary.

- Exact response bytes stay in the ignored `Datasets/research/p0c/` directory. The registered item metadata and portal response contain no usable redistribution terms. The original licence for the local KML and CSV sources also remains unknown.
- `research_evidence.verify_sources` checks the recorded length and digest. A missing or changed source remains identified. The ward parser accepts only the reviewed geometry and PDF inputs. Changed map bytes require a fresh cartographic review. Live HTML can change between requests, even on the same day.
- `spatial.json` contains individual KML hashes, available ARG layer hashes, the station metadata hash, input quality, representative paths, overlay counts and local table hashes. The original file and one-based placemark number identify each feature. Station identity uses the project ID and `argid`, independent of its descriptive name.
- `measurements.json` references the immutable P0-B daily and canonical slot tables and hashes the local mismatch list. `protocol.json` records model and data hashes, model settings, station evidence and the aggregate and local prediction-table hashes. `evaluation.json` is the detailed local completion record. Reports carry aggregate results only in `docs/p0c/`. Individual source observations, daily forecasts and the full exception lists stay local.

[Local verification commands](reproducibility.md) use fresh output directories. A newly computed hash establishes local equality only. Preserve the earlier register if a later authorized capture changes.

## P0-D preservation inventory · 17 December 2026

The [file manifest](../manifests/assets.csv) covers 1,835 files across eight collections. These local hashes were calculated after acquisition. The verifier reconciles all 39 P0-A artifact entries and the 20 registered P0-C captures. The P0-B provenance output remains the source of acquisition links, unlisted tile status and per-record lineage. The preservation inventory also includes processed archives, policy PDF names, plots and the opaque Joblib archive.

A `restricted` entry requires an authorized local copy. This access label expresses the project's handling rule while redistribution rights remain unresolved. A checksum match supplies no evidence of rights, publication timing, original accuracy or policy authority. A `repository` entry already exists in Git. No acquisition timestamps are inferred from the local filesystem. Follow [restoration and recovery](reproducibility.md) for unexpected or changed files.

## Phase II-A passage lineage · 18 December 2026

Follow a result from its source ID and PDF page to the [registered relative path and SHA-256](../manifests/policy.json). The register agrees with [the restoration catalog](../manifests/assets.csv). A second extraction from the same five files reproduced the reviewed per-document page digests. The [evaluation record](policy-evaluation.json) carries both corpus fingerprints and query-set hashes without PDF text.

`scripts/policy_index.py cite <chunk_id>` resolves the current passage with its source and content hashes. Compare the excerpt with the normalized page at `[start, end)` and the original PDF at its one-based page number. Normalization can lose layout. A match establishes passage identity. Authority, dates of validity and the truth of individual claims require separate evidence. See [retrieval and recovery](policy_rag.md).

## Phase II-B answer records · 19 December 2026

Each selected statement carries a claim ID, its original chunk ID, full PDF and page digests, passage and quote digests and normalized quote offsets. The [answer record](claim_verification.md) binds the question digest, ordered retrieval IDs, model request digest, model identity, selection and UTC verification time to that source evidence. Replaying a receipt rechecks the original selection against current verified files. A different question, source snapshot or incompatible selection prompt fails the comparison.

The [evaluation record](answer-evaluation.json) contains fixed case IDs, quote locations, outcomes and a review of answer relevance. It excludes actual PDF text. The model-selection time and the document's effective date are different facts. Effective dates remain unverified.

## Phase II-C generated statements · 20 December 2026

Follow `claim_id` in a generated result to `evidence_id`, then find the quote with that `claim_id`. Each quote resolves to a source, registered document hash, physical PDF page, normalized page hash, chunk, exact start and end, and quote hash. The [verification guide](claim_verification.md) describes the two levels of attribution. The local `policy-explanation-v1` record also commits to the question, ordered retrieval, exact requests, generated wording, votes and final decision. No part of this path writes observations, features, scores or triggers.

The [published evaluation](explanation-evaluation.json) preserves source addresses, digests and counts. Private drafts, excerpts, model files, transcripts and receipts stay outside Git. Fixture text uses LF for file hashing. Request and trace hashes use the project's deterministic JSON representation. A check date records when the text was inspected. It cannot determine whether that document is still in force.

## Phase II-D derived evidence · 23 December 2026

[The supplement registration](../manifests/policy-quality.json) binds the original generation to selected document IDs, physical pages, crop boxes, line selections, raw pixel hashes, transcription hashes and the expected supplement digest. The protected build retains selected scan text and a map from native candidate IDs to second-reader offsets and page hashes. It discards the second reader's raw pages. The extended generation incorporates both snapshot digests, the discovery procedure version and the ordered vocabulary.

For a native quote, start with the physical page and document hash. Check the primary span and exact UTF-8 text hash. Match the same wording at the recorded second-reader span after the [documented normalization](policy_quality.md#understand-the-safeguards). The two offsets can differ. The 7,691 candidate associations represent 7,355 distinct second-reader positions on 741 pages because adjacent passages can overlap. The candidate count is neither a count of documents nor a count of independent facts.

`artifacts/generated/policy-crosschecks/` holds private receipts. A record includes the question digest, generation, retrieved IDs, model roles, proposals, checks and release decision. The [public evaluation](policy-quality-evaluation.json) records locators, labels, hashes and review caveats without the raw passages, drafts or prompts from users. The reference trace comparison excludes only `checked_at`. The actual receipt identifier includes it.

Blind review packets are separate private derivatives and may contain the exact question, a rejected proposal and a source quotation. Completed sheets remain outside Git. Confirm access, consent, retention and source rights locally. Neither a matching digest nor two reviewer codes proves authenticity or independence.
