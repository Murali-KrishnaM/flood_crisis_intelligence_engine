# Phase II-A engineering review · Offline policy search

**18 December 2026 · Local candidate on `b85f47f` · Ready for review**

## A. Stage summary

The owner requested publication of completed work followed by the start of Phase II. Phase I through P0-D was committed and pushed first. This review uses **Phase II-A** for the first working part of Phase II. It covers local PDF ingestion, page extraction, retrieval, evaluation, source citations and an independent dashboard search panel.

| Finding | Evidence | Assessment |
|---|---|---|
| Five registered documents produced 997 searchable pages out of 1,366. | [Source register](../manifests/policy.json), [per-document counts](policy-evaluation.json) | **Supported** |
| All 4,780 citations resolve to exact spans on normalized pages. Two builds agree byte for byte. | [Evaluation record](policy-evaluation.json), [rebuild procedure](policy_rag.md) | **Supported** for identity |
| Ranking generalizes to unfamiliar questions. | 14/14 development targets and 8/10 separate challenge targets in the first five pages. C03 and C09 returned no hits. | **Partially supported** on these small local samples |
| The city plan filename accurately identifies its year. | GCC PDF pages 1 and 3 show 2025. The filename contains 2018–2030. [Source notes](data_sources.md) | **Contradicted** |
| Current authority, comprehensive coverage, operational relevance or answer quality is established. | No independent assessment. Exclusions and search misses are recorded. | **Unverified** |

Generated answers, Ollama explanations, claim verification and durable per-answer audit trails remain outside this increment. No model was installed, selected or invoked for policy search.

## B. Changes made

### Created

| File | Change | Reason |
|---|---|---|
| `manifests/policy.json` | Register IDs, titles, page locators and digests. | Distinguish document identity from filenames. |
| `scripts/policy_corpus.py` | Validate sources and construct the private snapshot. | Preserve evidence and detect stale or incomplete builds. |
| `scripts/policy_extract.py` | Extract text with an isolated local reader. | Keep PDF parsing outside web requests. |
| `scripts/policy_search.py` | Segment pages, build an in-memory index and resolve stable citation IDs. | Return exact excerpts with source locations. |
| `scripts/policy_evaluation.py` | Check all passages and measure page ranks and empty controls. | Separate retrieval quality from claim support. |
| `scripts/policy_index.py` | Provide build, status, search, cite and evaluate commands. | Allow repeatable offline verification. |
| `static/js/policy.js` | Render status, examples, results and citation details. | Keep PDF text inert and clear obsolete results. |
| `tests/fixtures/policy_queries.json` | Record 14 development targets and five controls. | Compare initial and revised retrieval. |
| `tests/fixtures/policy_challenge.json` | Record ten distinct challenge targets and three controls. | Expose errors beyond the development questions. |
| `tests/test_policy_search.py` | Add 24 corpus, retrieval, CLI and evaluation tests. | Catch drift, duplicates and missing or altered evidence. |
| `tests/test_policy_service.py` | Add 12 service, API and browser tests. | Exercise unavailable data, concurrent use, malformed requests and rendering. |
| `docs/policy_rag.md` | Document build, query, recovery and evaluation. | Support independent reproduction. |
| `docs/policy-evaluation.json` | Preserve digests, page ranks, counts and controls. | Give acceptance a comparable reference without passages. |
| `docs/Phase-II-A-report.md` | Record this review. | Identify the scope, evidence and outstanding decisions. |

### Modified

| File | Change | Reason |
|---|---|---|
| `app.py` | Add bounded local search POST and supply policy status. | Keep queries out of URLs and report availability. |
| `policy_service.py` | Retain inventory, revalidate evidence, reuse the in-memory index and withhold stale results. | Isolate search failure from rainfall services. |
| `data_service.py` | Separate policy inventory and search states. | Avoid conflating PDF presence with search readiness. |
| `scripts/offline_acceptance.py` | Add policy scope and reference comparison. | Make retrieval drift visible while preserving the minimal dashboard. |
| `templates/index.html`, `static/css/dashboard.css`, `static/js/dashboard.js` | Add an accessible responsive search panel and load its script separately. | Display coverage, provenance and no-match states. |
| `tests/test_dashboard_profiles.py`, `tests/test_offline.py` | Exercise prepared and absent search and the new POST alongside all nine GET routes. | Check compatibility and the real dashboard. |
| `ReadMe.md`, `status.md`, `CHANGELOG.md`, `DECISIONS.md` | Update entry point, status, milestone and decisions. | Distinguish published and local capabilities. |
| `docs/architecture.md`, `docs/data_sources.md`, `docs/data_provenance.md` | Map components and passage lineage. | Trace results to the exact PDFs and preserve conflicting metadata. |
| `docs/flask_api.md`, `docs/dashboard.md` | Describe the API and panel. | Make expected behavior inspectable. |
| `docs/setup_and_deployment.md`, `docs/reproducibility.md`, `docs/offline_acceptance.md`, `docs/testing.md` | Record prerequisites, recovery, commands and observed tests. | Separate the optional reader from the application environment. |

### Deleted

None. The original inputs, replay archives, model bundle, trigger configuration and package lock are unchanged.

## C. Technical explanation

The previous service could enumerate local filenames. It had no trusted path from a query to a specific passage. A missing index therefore meant there was no source-level evidence for an answer. The first increment implements and measures that path.

The catalog cross-checks five files against the existing preservation inventory. A separate version-checked reader extracts embedded text page by page. The builder records 30 blank pages, 323 possible contact pages, one unreadable page and 15 short pages as excluded. It pins an independently reproduced digest per document and publishes a private snapshot without replacing existing files. The console and web service verify this data before use.

SQLite FTS5 ranks overlapping passages within page boundaries. A passage carries the source and title, PDF page, normalized span and document, page and excerpt hashes. The [search guide](policy_rag.md) describes ID generation and all evaluation criteria. Returned text never becomes instructions. The [decision log](../DECISIONS.md) records the choice of a lexical baseline, local extraction and the independent search path.

Compatibility is preserved for the original dashboard inputs and GET routes. The fifth system stage now reads **Policy search**. Inventory can be available while retrieval is pending. A missing or invalid index yields no search results and cannot change the model score. The extra reader is a build-only prerequisite. SQLite FTS5 is required to search.

## D. Testing and verification

The [test record](testing.md) gives the environment, exact pytest commands and timings. All results refer to 18 December 2026 for this increment. The [acceptance runbook](offline_acceptance.md) distinguishes dashboard, policy and full scope. Counts overlap.

| Test | Result | Evidence |
|---|---|---|
| Existing application before Phase II | Passed | 311 tests with warnings as errors. |
| Unmodified published commit | Passed | Clean local clone at `b85f47f`, 311 guarded tests, 43 regenerated outputs, 1,835 verified files afterward and no Git changes. |
| Minimum restoration | Passed | Four external dashboard files. 16 tests passed on the published source and again after applying the candidate without an index. The policy scope correctly refused missing evidence. |
| First build, rebuild and recovery | Passed | Missing reader prevented publication. An isolated reader rebuilt identical normalized bytes in a separate checkout. Repeat builds reused the validated snapshot. |
| Added tests | Passed | 36 focused cases, including concurrent requests, rejection of altered evidence, stale-file detection with preserved size and timestamp, query limits, overlap and inert rendering of untrusted markup. |
| Policy acceptance | Passed | 52 tests in each checkout. `evaluate --check` matched all 4,780 citation checks, query digests, page ranks and controls. |
| Full regression | Passed | 347 tests in the direct run and in both guarded runs. Zero blocked non-loopback Python socket attempts. All 1,835 assets still matched. |
| PowerShell and browser | Passed | Local HTTP POST, three example buttons, real page 78 result for `rain gardens`, exact excerpt and ID, cleared results and no match at 390 and 1,440 pixels. Date, score and trigger stayed fixed. The temporary server closed. |
| Git checkout conversion | Passed | Windows and LF materializations agreed on register, question digests and measured rankings. All 286 local documentation links resolved. |
| Baseline and code quality | Passed within scope | Original 56 Git blobs and 32 source checks, 42 packages, dependency check, compilation and Ruff lint on changed Python files. Ruff formatting checked the policy modules, offline runner and associated tests. |
| Page retrieval | Partial | 11/14 in first place, 14/14 in top five on development questions. Separate challenge 6/10 first, 8/10 top five. All eight controls returned no hits. |

The first lexical trial found 12/14 development targets in five results. Page-boundary and title handling, joined words and stop words were examined. Title matching and token handling were revised. An unlabeled fixed-line contact triggered a stricter page exclusion and re-extraction. A schema check caught a new POST in an old GET-only test. A deeply nested request reproduced HTTP 500 before the fix. It now returns 400. The acceptance test also proved that a changed rank or snapshot digest fails comparison.

**Unresolved.** The first 14 questions informed retrieval changes. On the separate challenge, C03 and C09 missed their designated pages because the required terms `together` and `affect` were absent. MRR at five was 0.8810 on the development questions and 0.6700 on the challenge. These are retrieval measurements. There is no answer-quality score. [Per-query evidence](policy-evaluation.json) preserves the misses.

## E. Scientific integrity

**Supported.** The original target remains next-day high local rainfall stress. No features, model artifacts, score columns, validation windows, thresholds, persistence rules or replay data changed. The original Git evidence remains reproducible on the reference system with the authorized local inputs. The published Phase I reconstruction and the Phase II-A regressions rechecked this distinction.

**Unverified and BLOCKED.** Physical measurement semantics, hydrological connectivity, geographic representativeness, current policy applicability and operational validity still require independent evidence. The model has no flood-occurrence target. Search cannot provide a current warning, establish legal authority or confirm the truth of an extracted statement. A historical replay date does not determine the applicable policy edition.

## F. Documentation

| Document | Review |
|---|---|
| [ReadMe.md](../ReadMe.md) | Current capabilities, optional search and commands. |
| [status.md](../status.md) | Published base, local status, known limitations and next checkpoint. |
| [CHANGELOG.md](../CHANGELOG.md) | Publication and Phase II-A milestone. |
| [DECISIONS.md](../DECISIONS.md) | Retrieval method, private snapshots, separation from risk and conditions for reconsideration. |
| [architecture.md](architecture.md) | Independent policy and rainfall paths. |
| [data_sources.md](data_sources.md) | Source IDs, pagination and conflicting filename. |
| [data_provenance.md](data_provenance.md) | Passage-to-PDF lineage. |
| [policy_rag.md](policy_rag.md) | Extraction, ranking, exclusions, commands, recovery and evaluation. |
| [policy-evaluation.json](policy-evaluation.json) | Machine-readable reference and limitations. |
| [flask_api.md](flask_api.md) | Status fields, POST schema, response codes and citation metadata. |
| [dashboard.md](dashboard.md) | Interactive checks and expected results. |
| [setup_and_deployment.md](setup_and_deployment.md) | Separate PDF build dependency and SQLite probe. |
| [reproducibility.md](reproducibility.md) | Rebuild and fingerprint comparison. |
| [offline_acceptance.md](offline_acceptance.md) | Scope requirements and separate retrieval verification. |
| [testing.md](testing.md) | Actual runs, failures, fixes and remaining misses. |
| `Phase-II-A-report.md` | This engineering review. |

The entry point, live status, changelog, design decisions and technical guides were checked against the local implementation. Prior P0 reports describe their original review dates.

## G. Git and repository state

The working branch is `main`. The owner authorized publishing the completed work and starting Phase II. Commit [b85f47fcaeb4190570f4e5478bb4180759aaf9a1](https://github.com/Murali-KrishnaM/flood_crisis_intelligence_engine/commit/b85f47fcaeb4190570f4e5478bb4180759aaf9a1) contains the completed P0-D changes. GitHub `refs/heads/main` matched this local HEAD. The working tree was clean immediately after that push.

The Phase II-A candidate has **22 modified tracked files and 14 new files** listed in section B. No deletions or staged changes. This candidate remains local, uncommitted and unpushed. Tests in the independent checkout used the published base with the proposed files applied separately. The private PDFs, extracted text, cache, test environments, model data and installation media remain outside the candidate.

## H. Remaining work and risks

- The external reader and authorized data must be supplied locally. The reader version is checked separately from the project wheel lock. Validation covers a Windows reference environment. Network observations are limited to the tested Python and browser paths.
- Contact detection is heuristic. Keep the originals, extracted pages, queries and excerpts private. Some documents include scans, tables or joined text. Excluded pages may contain relevant information.
- Lexical search is sensitive to wording. Broader, independently judged retrieval cases and a comparison of alternative retrieval methods would be useful before relying on automatic evidence selection.
- Answer generation, structured local explanations, claim verification, reviewable answer histories and operational integration remain pending. No local model is assumed to be suitable.

## I. Review checkpoint

**Phase II-A is ready for owner review.** Local ingestion, repeatable indexing, passage lookup, measured retrieval, dashboard integration and regression coverage are complete for this increment. Two recorded challenge misses, document authority and incomplete extraction limit what can be inferred. The full Phase II objective remains open. The next decision is whether to proceed to evidence-grounded answers and claim-level evaluation. This review stops at retrieval and citation inspection.
