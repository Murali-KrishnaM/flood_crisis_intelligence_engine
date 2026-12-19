# Phase II-B engineering review · Auditable local answers

**19 December 2026 · Ready for owner review · Parent `d82e799`**

## A. Stage summary

The owner approved Phase II-A, requested its publication and authorized publication of the tested Phase II-B implementation before review. Phase II-B adds an extractive answer path to the policy search. A local Ollama model selects numbered statements. The application checks their provenance and wording before showing them. Users can inspect each source and recheck an individual answer without inference.

| Finding | Assessment | Evidence |
|---|---|---|
| All 22 selected quotations matched the cited normalized PDF spans. | **Supported** | [Attribution and location record](answer-evaluation.json), 20 distinct PDF pages |
| A verified quotation necessarily answers the question fully. | **Contradicted** | Six returned answers were partial, including H07. |
| The model selected the designated fact for new questions. | **Partially supported** | 6 of 10 challenge questions. All five challenge controls abstained. |
| Base dashboard use and page search remain possible without local inference. | **Supported** | [Minimum restoration, mock service and browser checks](testing.md) |
| The sources establish current legal applicability or permit operational action. | **Unverified** | No independent current-authority or operational assessment. |

The scope includes question handling, structured local model selection, a conflict path, quotation checks, private receipts, CLI replay, a Flask endpoint, dashboard controls and live evaluation. It excludes unrestricted model prose, automated risk explanations, independent legal interpretation, emergency advice and production deployment.

## B. Changes made

### Created

| File | Change | Reason |
|---|---|---|
| `scripts/policy_answer.py` | Coordinate retrieval, inference, release and replay. Add status, ask and review commands. | Expose the same checked result through CLI and Flask. |
| `scripts/policy_claims.py` | Build bounded spans and check IDs, minimum overlap and attribution. | Keep wording and locations traceable to the document. |
| `scripts/policy_ollama.py` | Pin the local model, request structured IDs and reject invalid responses. | Isolate the model from source editing and external endpoints. |
| `scripts/policy_audit.py` | Write and verify private digest-addressed receipts. | Preserve individual decisions without recording full input or document text. |
| `scripts/policy_answer_eval.py` | Compare retrieval, lead statements, all answer statements and abstentions. | Detect case-level drift, including changes concealed by identical aggregate scores. |
| `tests/fixtures/policy_answers.json` | Freeze 14 answerable cases and eight controls. | Establish a development comparison. |
| `tests/fixtures/policy_answer_challenge.json` | Freeze ten additional targets on disjoint pages and five controls. | Examine transfer to other questions. |
| `tests/test_policy_answers.py` | Exercise service, API, conflict, tampering, unavailable sources and receipt behavior. | Prevent release when attribution or persistence fails. |
| `tests/test_policy_claims.py` | Test candidate boundaries and altered or unsuitable statements. | Verify the output independently of model choices. |
| `tests/test_policy_ollama.py` | Simulate local model identity and transport failures. | Keep ordinary tests independent of the installed model. |
| `tests/test_policy_answer_eval.py` | Test target validation, measurement, runtime and reference drift. | Prevent outages and changed quotations from passing acceptance. |
| `docs/answer-evaluation.json` | Store benchmarks, selected IDs, source locators and review results. | Support reproducible comparison without private text. |
| `docs/ollama_integration.md` | Document local setup and failure handling. | Identify the separately managed runtime and model. |
| `docs/claim_verification.md` | Explain support labels, attribution and replay. | Let reviewers distinguish a verified quotation from an applicable claim. |
| `docs/Phase-II-B-report.md` | Record this checkpoint. | Preserve decisions, testing and unresolved limitations. |

### Modified

| File | Change | Reason |
|---|---|---|
| `app.py` | Add the answer POST and shared, bounded JSON validation. | Reject duplicate fields, oversized input and unsupported options. |
| `policy_service.py`, `data_service.py` | Report on-demand model use and quote-check readiness. | Separate model execution from index availability. |
| `scripts/offline_acceptance.py` | Add an explicit live answer scope. | Exercise real inference while leaving other scopes independent. |
| `templates/index.html`, `static/js/policy.js`, `static/css/dashboard.css` | Add separate search and answer modes, citations, audit details and mobile presentation. | Support inspection and discard late results after edits. |
| `tests/test_offline.py`, `tests/test_policy_service.py` | Extend route and browser checks. | Retain original functionality while testing the extra mode. |
| `ReadMe.md`, `status.md`, `CHANGELOG.md`, `DECISIONS.md` | Update entry point, status, milestone and design choices. | Identify the published baseline and review scope. |
| `docs/architecture.md`, `docs/data_sources.md`, `docs/data_provenance.md`, `docs/policy_rag.md` | Connect the unchanged retrieval pipeline to answer selection and evidence lineage. | Clarify which sources support the result. |
| `docs/dashboard.md`, `docs/flask_api.md` | Document user and application contracts. | Explain scope, examples and response states. |
| `docs/setup_and_deployment.md`, `docs/offline_acceptance.md`, `docs/reproducibility.md`, `docs/testing.md` | Record operating requirements and verified procedures. | Permit separate installation, comparison and replay. |

### Deleted

None. The original research inputs, configuration, model files and lock are unchanged.

## C. Technical explanation

Phase II-A returned ranked pages. It could not select a concise statement, record why a request abstained or verify a saved selection. Phase II-B keeps the earlier search rankings and uses a separate POST. The reviewed service is `dolphin3:8b` on loopback. The machine did not contain the historical `llama3.2` tags. The existing model and standard-library HTTP client avoided new installations. The [model guide](ollama_integration.md) identifies the exact digest.

A valid model decision contains only a decision type and ordinal IDs. CIE retrieves the source passages again, checks all selected spans and re-reads the private receipt before releasing the response. The model cannot introduce wording or change citations. A possible conflict presents alternatives. A valid but weak selection yields an abstention. A service, integrity or audit failure yields an unavailable status and no claims.

The original nine GET routes and search POST remain available. Both policy POST routes reject duplicate fields. The system panel now separates **Local LLM** from **Quote checks**. Loading a dashboard cannot trigger inference. The model receives neither rainfall observations nor replay state. [Decisions II-B01 through II-B04](../DECISIONS.md) describe alternatives and trade-offs.

## D. Testing and verification

The [test record](testing.md) contains exact commands, timings and failure investigations. Counts overlap. All results are for the Windows x64 reference environment.

| Test | Result | Evidence |
|---|---|---|
| Pre-change regression | Passed | 347 tests and 52 policy-scope tests on Phase II-A before implementation. |
| New tests | Passed | 91 cases with warnings as errors, including two-source API conflict replay, a rewritten claim with recalculated hashes, malformed JSON, stale sources and storage failure. |
| Direct and guarded full suites | Passed | 438 tests directly, 438 under the Python socket guard and 438 in the separate checkout. Zero blocked non-loopback socket attempts in guarded runs. |
| Live acceptance | Passed | 37 real evaluation requests including abstentions, receipt replay and 143 tests in each checkout. Exact result fingerprints for 0.40.23 and 0.40.24 recorded independently. |
| Dashboard and search | Passed | 16 dashboard and 52 policy tests. Clean dashboard worked after restoring only four private files. A required missing snapshot was correctly rejected. |
| Recovery | Passed | A first build with no reader failed safely. The approved reader reproduced the verified snapshot in a separate checkout. |
| CLI and HTTP | Passed | The documented PowerShell commands produced a cited answer and verified the receipt. A different question and an incompatible prompt were rejected. |
| Browser | Passed | Chromium at 390 and 1,440 pixels checked three real examples, receipt and citation details, input changes, late responses, abstention and stable rainfall state. No external requests or console errors were observed. |
| PDF evidence | Passed with a documented normalization difference | PDFium verified all 22 selected spans and page hashes. A secondary reader matched 21 after whitespace and case normalization. A visible wrap hyphen explained the TN page 72 difference. |
| Preservation and code quality | Passed | 1,835 inputs matched after regeneration of 43 outputs. The original 56 Git blobs, 32 source checks and 42 packages matched. Python compilation, dependency checks and scoped Ruff checks passed. |

### Quality findings

| Question set | Retrieval includes target | First quote includes target | Any quote includes target | Controls with no claim |
|---|---:|---:|---:|---:|
| Development | 12/14 | 10/14 | 11/14 | 8/8 |
| Separate challenge | 7/10 | 6/10 | 6/10 | 5/5 |

Nineteen of the 24 target questions received answers. A single engineering review judged 13 directly responsive and six partial. The [question-level evidence](answer-evaluation.json) keeps the designated-span metric separate from this judgment. H06 gave a relevant alternate passage. H07 matched its designated span but omitted the requested method. Four questions lacked retrieval matches and one was withheld by the relevance check.

### Failures investigated

An additional browser check found a stale `READY` badge after a synthetic PDF changed. CIE withheld the answer correctly. The panel now reports `RECHECK` for a failed source check, returns to `READY` on successful recovery and keeps the snapshot available during a model outage. The browser regression covers all three transitions.

The original 45-second chat socket timeout was exceeded during a cold load. Metadata calls retain a two-second timeout and chat now allows 120 seconds. The first selection instructions over-abstained and produced a same-source conflict, which was rejected. A well-formed but unrelated selection in H10 initially stopped evaluation. It now produces a recorded abstention. The challenge was therefore used to diagnose failure handling. It is not an untouched external validation set.

An update from Ollama 0.40.23 to 0.40.24 initially failed the exact version check. Remeasurement reproduced the same model digest, all question decisions and all claim IDs. Acceptance now recognizes both exact measurements. Unreviewed versions remain outside strict acceptance.

## E. Scientific integrity

**Preserved and verified.** Historical inputs, the next-day high local rainfall-stress target, model scores, feature and trigger definitions, threshold profiles and golden replay cases are unchanged. The independent reconstruction rechecked the historical output comparisons. The original Git baseline remains reproducible with authorized source data and the reviewed environment.

**Unverified and BLOCKED.** Measurement conventions, hydrological relationships, station representativeness, prospective operational performance and independent policy applicability are unresolved. The model has no flood-occurrence target. A model-selected passage cannot establish a present flood condition, public warning, legal obligation or recommendation for a specific person. Source attribution does not establish the truth of the source.

## F. Documentation

| Document | Verified content |
|---|---|
| [ReadMe.md](../ReadMe.md) | Current capabilities, prerequisites and entry points. |
| [status.md](../status.md) | Approved base, current checkpoint, test state and limits. |
| [CHANGELOG.md](../CHANGELOG.md) | Phase II-B milestone, fixes and remaining gaps. |
| [DECISIONS.md](../DECISIONS.md) | Model choice, extractive answers, receipts and evaluation. |
| [architecture.md](architecture.md) | Process and service boundaries. |
| [data_sources.md](data_sources.md) | Unchanged policy source set. |
| [data_provenance.md](data_provenance.md) | Quote and receipt lineage. |
| [policy_rag.md](policy_rag.md) | Search behavior and separate answer path. |
| [ollama_integration.md](ollama_integration.md) | Runtime, options, local model checks and CLI. |
| [claim_verification.md](claim_verification.md) | Attribution rules, limitations and replay. |
| [answer-evaluation.json](answer-evaluation.json) | Versioned measurements, locators and relevance review. |
| [flask_api.md](flask_api.md) | Request, response and failure contracts. |
| [dashboard.md](dashboard.md) | Both policy modes and manual checks. |
| [setup_and_deployment.md](setup_and_deployment.md) | Optional service and storage. |
| [reproducibility.md](reproducibility.md) | Live comparison and saved selection replay. |
| [offline_acceptance.md](offline_acceptance.md) | Four acceptance scopes. |
| [testing.md](testing.md) | Executed tests, results and exceptions. |
| `Phase-II-B-report.md` | This review checkpoint. |

## G. Git and repository state

Branch `main` was clean after the approved Phase II-A commit [d82e799b85e98e23b09e90b3ddc18f99dd9a629b](https://github.com/Murali-KrishnaM/flood_crisis_intelligence_engine/commit/d82e799b85e98e23b09e90b3ddc18f99dd9a629b) was pushed and independently checked against GitHub. That commit is the Phase II-B parent. The earlier P0-D base is `b85f47f`.

At pre-publication review the Phase II-B change set contained **23 modified files and 15 new files**, with no deletions. Section B enumerates them. The owner authorized committing and pushing the tested candidate to `main` before review. The commit adding this report identifies that exact revision. Use `git log -1 --diff-filter=A --format=%H -- docs/Phase-II-B-report.md` to resolve it. The final GitHub and local verification results accompany the handoff. No PDFs, extracted text, local receipts, environment, model weights, credentials or other restricted inputs are part of the release.

## H. Remaining work and risks

- Missing text, segmentation, abbreviations, lexical retrieval and English scope filters can produce incomplete or irrelevant results. Contact screening cannot guarantee anonymization.
- The system verifies textual attribution. It cannot independently determine semantic truth, detect all disagreements or establish current legal effect.
- Local model performance, hardware and service availability can vary. The reviewed environments share one machine. The Python guard does not instrument the Ollama process or measure every host connection.
- Receipt replay depends on the original question and compatible sources and configuration. Records need private storage and do not provide independent signatures or deletion protection.
- Wider evaluation would require independently labeled questions and subject-matter review. Automatic advice and trigger-linked explanations remain outside the verified scope.

## I. Review checkpoint

**The Phase II-B implementation, testing and documentation criteria are satisfied for the reviewed local research scope.** The results support exact quotations and reproducible attribution. Partial answers and the stated scientific limits remain open. The next increment is ready for the owner to consider after this review. No later stage is authorized or underway.
