# Offline policy search

Phase II-A covers the retrieval step of retrieval-augmented generation. Search returns passages from a fixed local collection. The user can inspect the original PDF page before interpreting the passage. Phase II-B adds [model-selected answers](ollama_integration.md) and [quotation checks](claim_verification.md) as a separate action. Phase II-C adds [generated explanations](policy_explanations.md) with a separate release decision for the proposed wording. Those three original paths keep the same ranking and page references. Phase II-D adds [optional extended search and Cross-check](policy_quality.md). Clear the related wording option to run the original dashboard search described here.

## Try it locally

Run PowerShell from a checkout with the Phase II-A files. Follow [setup](setup_and_deployment.md) for Python and the browser and [restoration](reproducibility.md) for the authorized inputs. Search requires the five exact PDFs in the [policy register](../manifests/policy.json). The dashboard separately needs its four external data files. A full restoration supplies both sets. A Git checkout alone contains neither set.

First check for a usable local snapshot.

```powershell
$python = '.\venv\Scripts\python.exe'
& $python -W error scripts/policy_index.py status
```

If this succeeds, skip extraction. Otherwise check the registered inputs. For a **first build** use a trusted local interpreter with `pypdfium2==5.13.0` available in isolated mode. The verified reader was Windows x64 CPython 3.12.14. Its installation is separate from the 42 project wheels. Use an approved local reader installation, with the interpreter path supplied at the prompt.

```powershell
$reader = (Resolve-Path (Read-Host 'Absolute path to the PDF reader Python executable')).Path
& $reader -I -c "from importlib.metadata import version; print(version('pypdfium2'))"
if ($LASTEXITCODE) { throw 'Check the local reader environment' }
& $python -W error scripts/policy_index.py build --extractor-python "$reader"
if ($LASTEXITCODE) { throw 'Check the registered PDFs and reader before continuing' }
```

The reader is only used when the snapshot is absent. A second build validates the existing file. The application never launches the reader. To exercise a query, resolve its first passage and check the full collection, run these commands.

```powershell
$result = & $python -W error scripts/policy_index.py search 'rain gardens' | ConvertFrom-Json
if ($LASTEXITCODE -or $result.status -ne 'matched') { throw 'Check the local search index' }
$result.hits | Select-Object source, page, title, chunk_id
& $python -W error scripts/policy_index.py cite $result.hits[0].chunk_id
& $python -W error scripts/policy_index.py evaluate --check
if ($LASTEXITCODE) { throw 'Review the input fingerprints and retrieval results' }
```

The citation command displays private text. Keep its output local. It exits with code 1 for an unknown ID. A valid search without a match returns `insufficient_evidence` and no passages. For interactive use start `.\venv\Scripts\python.exe app.py` and open [the dashboard](http://127.0.0.1:5000/). See the [panel checks](dashboard.md) and [API contract](flask_api.md).

## Evidence and coverage

**Supported for the registered files on 18 December 2026.** The register links each source ID and display title to a relative path, PDF SHA-256, one-based title page, page count and digest of its normalized page records. The title checks used rendered pages from the local files. The GCC filename says 2018–2030. Its cover and PDF page 3 identify the city plan as 2025. Search displays the printed identity and preserves the filename in citation details. TN is a different state document. See [source notes](data_sources.md).

| ID | Title evidence, PDF page | Total pages | Indexed | Passages |
|---|---:|---:|---:|---:|
| GZ | 1 | 1 | 1 | 3 |
| GCC | 3 | 805 | 477 | 2,777 |
| NF | 2 | 168 | 157 | 584 |
| NU | 3 | 190 | 177 | 703 |
| TN | 3 | 202 | 185 | 713 |
| Total | | 1,366 | 997 | 4,780 |

`scripts/policy_corpus.py` requires the register to agree with the existing asset inventory. It checks the file location, PDF envelope and hash before extraction and again before publication. `scripts/policy_extract.py` reads one file per isolated Python process with a 180-second timeout. It extracts embedded text, without OCR. Each page keeps its original PDF number, even when excluded.

Normalization applies Unicode NFC, replaces control and directional override characters and joins whitespace. Exclusions are evaluated in this order.

| Reason | Pages | Rule |
|---|---:|---|
| `blank` | 30 | No extracted text after normalization. Scans may still contain information. |
| `contact` | 323 | A phone, email or contact-label pattern matched. The whole page is withheld. |
| `unreadable` | 1 | Over 2% replacement characters, more than 100,000 characters or a run of 120 non-space characters. |
| `short` | 15 | Fewer than 40 alphabetic characters after the earlier checks. |

Excluded records contain the reason and an empty text field. Contact detection can both miss personal material and suppress relevant content. It provides no assurance of anonymization. Page layout, columns, tables and glyphs can lose meaning during extraction.

## Private snapshot and retrieval

The private JSON file is `artifacts/generated/policy/<key>.json`. The key covers the ordered register, including reviewed page digests, reader version and `policy-pages-v2`. The builder verifies every document's ordered page records, writes and checks a temporary sibling, then publishes with an exclusive hard link. This needs a filesystem that supports hard links. Existing files remain intact. Loading verifies the snapshot signature, pinned page digests, source bytes, page order, text eligibility and coverage. An altered snapshot cannot authenticate itself by recomputing its own checksum.

`scripts/policy_search.py` builds SQLite FTS5 in memory from the verified text. Each passage spans at most 130 whitespace-separated words with 25 words of overlap on the same page. Its ID is the SHA-256 of a compact UTF-8 JSON array containing source ID, PDF digest, PDF page, start, end and excerpt digest, in order. Offsets count Unicode characters on the normalized page, starting at zero and excluding the end. PDF pages start at one and may differ from printed pagination.

- Queries allow up to 240 characters and 16 distinct retained terms of up to 64 characters. Normalization uses NFKC, case folding, token extraction and an English stop list. Only literal terms reach a bound FTS expression.
- FTS uses `porter unicode61`. All retained terms must match in the passage or its title, with at least one in the passage. Some joined words are split at lower-to-upper case transitions only in the searchable text. The returned excerpt remains an exact normalized span.
- SQLite BM25 uses weights 1.0 for text and 0.25 for title. Lower scores rank first, then insertion order breaks ties. Only the first passage per source and page survives. Search returns up to five pages. Ranking has no confidence or safety interpretation.
- Flask reuses the in-memory index under a lock, rechecking the snapshot and source hashes. A missing build, changed input or failed validation withholds search results. No earlier index supplies fallback passages. Other PDFs can appear in inventory but cannot enter search.

## Evaluate and reproduce

`evaluate` resolves every indexed citation against its normalized source page, checks the text, offsets and hashes and requires coverage of all indexed pages. It reports rankings separately for [development questions](../tests/fixtures/policy_queries.json) and [challenge questions](../tests/fixtures/policy_challenge.json). `evaluate --check` also compares the register hash, snapshot hash and complete measured result, including fixture digests, with [the reference record](policy-evaluation.json). A mismatch exits with code 1. Investigate differences before changing a reference. The [acceptance command](offline_acceptance.md) runs this comparison.

Each positive query has one designated source and PDF page. The 14 development questions use 13 distinct pages because two refer to the single-page gazette. All ten challenge target pages are distinct and disjoint from the development pages. Recall at k is the fraction with that page among the first k distinct pages. MRR at five averages the reciprocal rank over **all** positive queries, counting misses as zero. Controls measure the absence of any hit separately. The pre-search inventory could only return an empty list. Its zero recall is a capability baseline.

| Run | Rank 1 | Top 5 | MRR at 5 | Empty controls |
|---|---:|---:|---:|---:|
| Inventory only | 0/14 | 0/14 | 0.0000 | 5/5 |
| Initial lexical search | 9/14 | 12/14 | 0.7381 | 5/5 |
| Revised search, development questions | 11/14 | 14/14 | 0.8810 | 5/5 |
| Revised search, separate challenge | 6/10 | 8/10 | 0.6700 | 3/3 |

**Partially supported retrieval quality.** Development questions informed the handling of title terms, question words and joined PDF words. The separate challenge uses different target pages and was run after those changes. C03 missed NF page 105 and C09 missed TN page 149. The target pages lacked matches for the required query terms `together` and `affect` respectively. Both searches returned no hits. The two failures remain in the record. A small locally curated set cannot establish coverage of new questions. A hit may be incidental. An empty result cannot establish that the collection lacks the requested information.

## Recovery and limits

Use `status`, [file verification](reproducibility.md) and the reader version check to diagnose failures. Preserve a suspect snapshot privately. A fresh authorized checkout and first build allow comparison without replacing it. For a new document revision, review the source and title, update both inventories together, independently recompute page checksums and evaluate the new snapshot. Never overwrite the original PDF to make a check pass. A changed source identity selects a separate snapshot.

**Unverified** items include document currency and legal applicability, redistribution permissions, extraction fidelity on every page, OCR coverage, general answer quality and operational use. The [answer](answer-evaluation.json) and [explanation](explanation-evaluation.json) measurements apply to fixed questions only. Keep the PDFs, snapshot, queries and excerpts local. Treat retrieved content as untrusted text. Passage identity alone cannot verify a claim. No model, rainfall score, reservoir observation or historical trigger changes as a result of a search.

## Phase II-D extended retrieval

An optional [supplement](policy_quality.md) retains the previous index intact. The service rebuilds an additional in-memory FTS5 table from the native pages and approved scan regions. Query terms stay literal in SQL. Direct matches rank first. A bounded expansion stage tries grouped variants and, where eligible, a one-concept relaxation. The result identifies an omitted word. Page deduplication follows the mode-specific eligibility filter. Adding documents to FTS5 can alter BM25 scores, including the ranking of native passages.

| Same query set, same originals | Original top five | Extended top five | Original MRR@5 | Extended MRR@5 |
|---|---:|---:|---:|---:|
| Development | 14/14 | 14/14 | 0.881 | 0.881 |
| Previous challenge | 8/10 | 9/10 | 0.670 | 0.770 |
| Additional target pages | 3/12 | 10/12 | 0.208 | 0.750 |
| Selected scan lookups | 0/17 | 17/17 | 0.000 | 0.941 |

MRR@5 averages reciprocal rank, assigning zero for a miss. C03, P03 and P07 still missed. The scan lookups deliberately target reviewed regions. The new questions were prepared in this project and are regression fixtures. Neither result estimates coverage of arbitrary wording. The release benchmark separately checks designated spans. See the [record](policy-quality-evaluation.json) for ranks, misses, controls and additional context.
