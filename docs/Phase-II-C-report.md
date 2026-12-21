# Phase II-C engineering report

**20–21 December 2026 · Structured policy explanations and evidence verification · Parent `129e5ca`**

## A. Stage summary

The owner approved Phase II-B and authorized implementing, testing, documenting, committing and publishing this increment before review. Phase II-C implements local generation, per-claim support checks, visible source text, a private replay record and the Flask dashboard integration. The selected model is Qwen3.5 4B Q4_K_M, verified on this laptop's RTX 5060 with 8 GB of VRAM. The research demonstration remains offline after provisioning.

The fixed evaluation returned 17 explanations across 36 document questions. Fourteen cited a designated reference span. A separate reading found 12 responsive answers and five partial ones. All 21 controls stopped before inference. Six supplemental questions reached the model with incomplete evidence and none produced a released claim. The reviewer blocked all 12 unsupported synthetic drafts. The small sample, incomplete coverage and contextual limitations preclude a general accuracy or operational claim.

This stage did not implement live ingestion, flood prediction, automatic advice, independent policy authority or currency checks, OCR, contact extraction or geographic analysis. It leaves **Search pages** and **Ask locally** available separately.

## B. Changes made

### Created · 17 files

| File | Change | Reason |
|---|---|---|
| `docs/Phase-II-C-report.md` | Recorded this engineering review. | Document the handoff, evidence and limits. |
| `docs/explanation-evaluation.json` | Recorded per-case hashes, outcomes, locators and engineering judgments. | Compare real runs without distributing the archive or drafts. |
| `docs/model-comparison.json` | Recorded the three model trials and two development passes per candidate. | Make the GPU and model decision inspectable. |
| `docs/policy_explanations.md` | Added a user guide to generation, withholding and private replay. | Help readers interpret automated decisions. |
| `scripts/explanation_checks.py` | Validated proposal shape and added independent content checks. | Catch changes in scope, amounts and meaning even after a positive vote. |
| `scripts/policy_explain.py` | Implemented release, source refresh, CLI and local replay. | Keep a checked claim tied to evidence through its entire lifetime. |
| `scripts/policy_explanation_eval.py` | Measured retrieval, claims, references, controls and review errors. | Detect drift in settings and individual results. |
| `scripts/policy_generation.py` | Built isolated selection, drafting and reviewer requests. | Pin inference and reconstruct each request without inference. |
| `scripts/policy_model_trial.py` | Added a repeatable synthetic trial for fixed model identities. | Compare instruction following and GPU residency on the same tasks. |
| `tests/fixtures/policy_explanation_challenge.json` | Registered 12 new targets and eight controls. | Reserve disjoint target pages for the final run. |
| `tests/fixtures/policy_model_trial.json` | Defined 16 classification and eight generation probes. | Keep model-selection judgments separate from the archive. |
| `tests/fixtures/policy_verification.json` | Defined 18 synthetic reviewer cases. | Test support, contradiction, incomplete claims and conflict timing. |
| `tests/test_explanation_checks.py` | Exercised sentence bounds, vote types and wording rules. | Guard against unsupported strengthening or substitutions. |
| `tests/test_policy_explain.py` | Exercised Flask, CLI, browser, errors, tampering and replay. | Verify real application boundaries using isolated source fixtures. |
| `tests/test_policy_explanation_eval.py` | Tested scoring, disjoint fixtures, trace commitments and reference checks. | Detect missed negatives, duplicate counts and unreviewed changes. |
| `tests/test_policy_generation.py` | Exercised the model contract and reconstructed requests. | Reject malformed outputs, altered references and identity changes. |
| `tests/test_policy_model_trial.py` | Tested synthetic scoring, pins and evidence metadata. | Keep comparisons reproducible without an installed model in pytest. |

### Modified · 29 files

| File | Change | Reason |
|---|---|---|
| `CHANGELOG.md` | Recorded Phase II-C changes, fixes and observed limits. | Maintain the milestone history. |
| `DECISIONS.md` | Added decisions II-C01 through II-C05. | Document alternatives, trade-offs and review requirements. |
| `ReadMe.md` | Added generation prerequisites, usage and measured limitations. | Provide a starting point for the new mode. |
| `app.py` | Added the bounded JSON explanation POST route. | Expose the same service as the CLI. |
| `docs/answer-evaluation.json` | Registered the separately measured 0.40.25 answer digest. | Retain exact II-B behavior after the runtime update. |
| `docs/architecture.md` | Mapped the explanation flow and shared inference slot. | Separate source checks from generation and historical decisions. |
| `docs/claim_verification.md` | Documented support labels, vetoes and receipt contents. | Clarify the scope of verification. |
| `docs/dashboard.md` | Described the new controls, states and verification record. | Guide inspection on desktop and mobile. |
| `docs/data_provenance.md` | Traced generated statements to document and page hashes. | Preserve attribution and privacy. |
| `docs/data_sources.md` | Distinguished real sources from synthetic fixtures. | Prevent generated text from being treated as evidence. |
| `docs/flask_api.md` | Added the third POST contract and response fields. | Keep clients aware of checked, withheld and unavailable responses. |
| `docs/offline_acceptance.md` | Documented the fifth scope and current test counts. | Separate model-free regression from live inference. |
| `docs/ollama_integration.md` | Added pinned deployment details, trials and runtime history. | Explain the tested choice and provisioning limits. |
| `docs/policy_rag.md` | Connected the generator to existing verified retrieval. | Keep the source collection and ranking boundary explicit. |
| `docs/reproducibility.md` | Added live remeasurement, version checks and related-passage controls. | Distinguish new inference from receipt replay. |
| `docs/setup_and_deployment.md` | Added local generator and private storage setup. | Allow disconnected provisioning without changing the package lock. |
| `docs/testing.md` | Recorded executed checks, failures, fixes and remaining risks. | Support independent inspection of the results. |
| `scripts/offline_acceptance.py` | Added the guarded explanations scope. | Run live checks separately from regression fixtures. |
| `scripts/policy_answer.py` | Shared input validation, evidence retrieval and the inference slot. | Keep both models subject to the same bounds. |
| `scripts/policy_answer_eval.py` | Shared the target-span containment function. | Compare the same citation metric across modes. |
| `scripts/policy_audit.py` | Separated audit formats and strengthened bounded read-back. | Protect II-B records and reject incorrect or partial writes. |
| `scripts/policy_claims.py` | Separated reference validation from quotation assembly. | Reuse the ordered ID and conflict checks. |
| `scripts/policy_ollama.py` | Generalized pinned loopback calls with pre- and post-call validation. | Support the generator while preserving selector behavior. |
| `static/css/dashboard.css` | Styled explanation cards, review labels and citations. | Keep checks legible at narrow widths. |
| `static/js/policy.js` | Rendered generated text and grouped matching claims by sentence. | Show all source evidence, avoid stale data and preserve plain text. |
| `status.md` | Updated the status matrix, version evidence and review checkpoint. | Distinguish delivered capabilities from blocked validation. |
| `templates/index.html` | Added the Explain mode button. | Offer explicit local generation on demand. |
| `tests/test_offline.py` | Covered the additional POST and its unavailable state. | Check local-only use and dashboard-only restoration. |
| `tests/test_policy_answer_eval.py` | Bound the additional reviewed runtime and tested rejection of another. | Prevent acceptance of unmeasured II-B runs. |

### Deleted

No files were deleted. No dependencies were added. External model installations, private working files and test environments are outside this inventory.

## C. Technical explanation

### What changed

The previous model chose numbered statements. The application could prove exactly where a quotation came from. A new sentence can change its actor, date, amount, unit, qualification or intended scope. Source identity alone does not check the meaning of a paraphrase. The new flow therefore keeps the raw evidence separate from generated language.

1. The service validates a bounded question. Search verifies the registered originals and snapshot, ranks up to five pages and constructs eligible statement spans. Common live, personal, prediction and instruction-like requests stop before model use.
2. The pinned generator selects references, abstains or points to conflicting passages. It receives separate untrusted data messages. The service assigns each draft a reference and sends only that excerpt and the question for composition. Each proposed sentence is limited to 12–280 characters and at least four words.
3. A fresh request reviews one draft against its designated source. Remaining candidates serve only as possible counterevidence. Independent rules check wording, quantities, some unit and rate expressions, assigned roles, source overlap and other qualifiers. The release labels are Supported, Partially supported, Contradicted and Unverified. A negative review or veto withholds all draft text. A disagreement preserves original alternatives without resolving the issue.
4. After inference the service repeats retrieval, rechecks each attribution and verifies the private receipt before responding. The original question and a known record ID reconstruct requests, checks and decisions without another model call. Private drafts can reproduce part of the question or the evidence. Records do not authenticate the server or provide a trusted timestamp.
5. The new POST route and CLI share the same service. The UI groups identical wording with independent source checks, shows original text by default and clears results when input changes. One local inference slot is shared by both model modes. A failure never invokes an alternate model or changes a rainfall decision.

### Model selection and compatibility

The [comparison](model-comparison.json) used fixed synthetic tasks, then only development questions for model and prompt choices. The existing Dolphin model correctly classified 15/16 synthetic cases but failed all three abstention instructions during writing. One answer used the start of a survey as its publication year. Another turned an archived measurement into a forecast. The exact-quotation path continues to constrain Dolphin to selecting IDs.

| Candidate | Labels correct | Writing probes passed | Controls declined as specified | Model GiB at 4,096 tokens | Highest sampled total GPU use |
|---|---:|---:|---:|---:|---:|
| Dolphin 3 8B | 15/16 | 5/8 | 0/3 | 4.91 | 6,245 MiB |
| Qwen3 8B | 16/16 | 7/8 | 2/3 | 5.19 | 6,624 MiB |
| Qwen3.5 4B | 15/16 | 8/8 | 3/3 | 2.92 | 4,860 MiB |

Each pair of synthetic runs had the same output hash. The missed Qwen3 8B writing case correctly mentioned that a date was absent but did not follow the empty-response protocol. In two matched development passes, the 4B model released seven of 14 targeted results, six with designated citations. The 8B model released five with five designated citations. Both declined all eight controls. The selected quantization left more GPU memory free and met the writing contract more often. Prompt development used the 4B model, so this comparison reflects the particular application.

Ollama reported 3,135,273,696 resident bytes for the selected model with full GPU placement. Board samples include Windows and other processes and cannot establish a continuous peak. The [model guide](ollama_integration.md) lists exact identities, commands, official model references and alternatives screened for memory. The second candidate remains installed for optional comparison. Neither application startup nor the test suite downloads models. Live scopes require compatible local services and weights.

## D. Testing and verification

Testing ran on Windows 11 x64, PowerShell 7.6.9, CPython 3.10.10, the project's pinned environment, Chromium headless shell 1243, NVIDIA driver 621.40 and Ollama 0.40.24 then 0.40.25. Warnings were errors. [Test commands](testing.md), [offline procedure](offline_acceptance.md), [source lineage](data_provenance.md) and [case-level measurements](explanation-evaluation.json) give reproduction details.

| Test | Result | Evidence |
|---|---|---|
| Before implementation | Passed | II-B full suite 438 in 56.81 s. Answer scope 143 in 13.52 s after the 37 live cases. |
| Baseline and environment | Passed | `03515bd`, 56 original Git objects, 32 source checks, 42 installed packages, two bootstrap packages. `pip check` found no dependency issues. |
| Fresh independent environment | Passed | Local Git clone at `129e5ca` with the reviewed changes copied and verified. Hash-checked media, isolated venv, 42 locked wheels installed without an index and pinned browser. |
| Missing and restored assets | Passed | Initial verification reported 10 present and 1,825 missing. The four-file dashboard restore worked. Explanation acceptance correctly failed without the private snapshot. Full restore copied the other 1,821. A second restore copied zero and all 1,835 verified. |
| Rebuild and preservation | Passed | Five PDFs, 997/1,366 indexed pages, 4,780 chunks. The original generation digest matched. Regeneration verified 43 outputs and a subsequent asset verification still passed. |
| Focused tests | Passed | 220 tests in 4.68 s across the five new modules and the II-B evaluation tests. Syntax checks and Ruff passed. |
| Guarded dashboard and policy | Passed | 16 dashboard tests and 52 policy tests. All 4,780 page-local citations resolved. |
| Guarded answers | Passed | 143 tests after 37 real cases. The 17 designated answer hits, 22 quotation checks and 13 abstentions matched II-B. |
| Guarded explanations | Passed | 358 tests after 57 real questions with receipt replay and 18 separate reviewer cases. |
| Guarded full suite | Passed | 653 tests, including the existing 438 and 215 new cases. The independent environment passed all five scopes with the same counts. Scope counts overlap. All five successful scopes reported zero blocked non-loopback Python socket attempts. |
| Browser and API | Passed | Live local Chromium at 390 × 844 and 1,440 × 940. Each width exercised all three examples, one two-source case, a withheld draft and a live-risk abstention. All citations and receipts resolved. No browser errors, external requests or horizontal page overflow. Replay stayed at 2025-05-09, 9.0% and CLEAR. |
| CLI and private storage | Passed | The final ask and review outputs matched as text. A historical 0.40.24 replay retained its recorded version under 0.40.25. A different question failed. Synthetic tests cover changed sources, unavailable service, concurrent use, malformed replies, attempted record edits and failed publication. |
| Independent extraction checks | Passed within scope | All 31 evidence spans on 30 pages matched normalized PDFium text and hashes. A second reader located all 31. Including reference targets gave 70 checks on 39 pages. Rendered pages GZ 1, GCC 30, NF 43, NU 78 and TN 66 were inspected visually. |
| Supplemental controls | Passed | Six queries with retrieved material missing a requested fact reached the model. Four returned no selection and two drafts failed checks. All receipts replayed. A separate reader matched both quoted spans. |

### Quality and limitations

| Question set | Targets | Retrieved designated span | Explanations | Explanations citing designated span | Controls declined |
|---|---:|---:|---:|---:|---:|
| Development | 14 | 12 | 7 | 6 | 8/8 |
| Previously examined II-B challenge | 10 | 7 | 5 | 4 | 5/5 |
| New, disjoint target pages | 12 | 8 | 5 | 4 | 8/8 |
| Combined | 36 | 27 | 17 | 14 | 21/21 |

The 17 released sentences have 18 claim-to-quote links. One sentence has two sources. Fourteen sentences differed from every linked quotation under a case-insensitive substring check. This is a wording measure. Thirteen targeted questions failed content checks, five had no retrieved passage and one had no selection. The controls split into 13 scope rejections and eight retrieval misses. They do not measure generation-time abstention.

The single engineering reading judged 12 explanations responsive and five partial. Examples include a benefit stated without its mechanism and training mentioned without its method. Fifteen sentences were supported as written. Two needed contextual scope, a city restriction in R02 and the scope of a causal account in R12. All 17 had passed the automated checks. These differences are a reason to read the quotation before using the summary. A designated-span miss can still contain relevant evidence. FL3, H06 and R03 used other passages.

The live reviewer correctly labelled 17/18 synthetic proposals before the independent rules. It detected the opposing passage in V17 but attributed contradiction to the cited passage as well. It correctly distinguished different dates in V18. No non-supported proposal received a final Supported label. This small set does not establish the false-support rate on unseen data.

### Failures investigated

- Early drafts changed qualifications and attributed a stronger responsibility to an actor. Additional rules rejected unsupported conclusions. A trial also exceeded the sentence limit. The request schema now includes the same bounds as server validation.
- The older H06 challenge produced the same sentence from different publications. The original duplicate-text rejection stopped the run. The corrected flow validates each distinct ID and checks both citations before grouping exact wording. An attempted duplicate ID still fails. The new question set was unexamined when this correction was made. No model, prompt or verification rule was selected using results from that set.
- The 0.40.24 complete runs differed only in one private relevance vote on a rejected draft. Both full digests are registered. The version change to 0.40.25 initially failed both strict checks. After replacing only the version on copies of the measured traces and metadata, all outcomes matched the reviewed second run. Two 0.40.25 observations produced identical full hashes. Changed citations, releases, unknown versions and unrecorded traces still fail.
- The first CLI serialization check found different key order under model metadata. The parsed values matched. Sorting keys made the serialized replay reproducible. A browser exercise initially tried to select a hidden example while an answer was displayed. Clearing the field as designed restored the controls.
- Conservative failures remain. Page and section numbers affected R01, noun inflection affected R06 and nearby text affected R10. The original results remain visible and these questions are now examined regression cases.

## E. Scientific integrity

**Preserved and verified.** The rainfall target is next-day high local rainfall stress. Input assets, historical labels, features, scores, station handling, trigger profiles, persistence logic and thresholds were unchanged. No model training or test-period tuning occurred. Existing historical tests, original Git checks and regeneration of 43 comparison outputs passed. Reproduction requires the authorized inputs and compatible environment. The only newly selected model is for policy generation. It cannot influence rainfall inference, scores or replay.

**Unverified and BLOCKED.** Rainfall units and accumulation endpoints, time and datum semantics, observation availability, anomaly resolution, station representativeness, drainage connectivity, elevation evidence and prospective operational validation remain unresolved. This project has no flood-occurrence target. Historical geographic records and proximity cannot establish current flood conditions. A matched passage cannot establish scientific validity, legal currency, an operational obligation or applicability to a person. The same model checks its own draft. Independent subject-matter review is still required.

## F. Documentation

The README, status matrix and changelog reflect the current scope. The decision log records the model, privacy, support checks and runtime choices. The technical guides distinguish restored data, installed model files, accepted receipts, model-free regression and live evaluation.

| File | Update |
|---|---|
| [CHANGELOG.md](../CHANGELOG.md) | Recorded Phase II-C changes, fixes and observed limits. |
| [DECISIONS.md](../DECISIONS.md) | Added decisions II-C01 through II-C05. |
| [docs/answer-evaluation.json](answer-evaluation.json) | Registered the separately measured 0.40.25 answer digest. |
| [docs/architecture.md](architecture.md) | Mapped the explanation flow and shared inference slot. |
| [docs/claim_verification.md](claim_verification.md) | Documented support labels, vetoes and receipt contents. |
| [docs/dashboard.md](dashboard.md) | Described the new controls, states and verification record. |
| [docs/data_provenance.md](data_provenance.md) | Traced generated statements to document and page hashes. |
| [docs/data_sources.md](data_sources.md) | Distinguished real sources from synthetic fixtures. |
| [docs/explanation-evaluation.json](explanation-evaluation.json) | Recorded per-case hashes, outcomes, locators and engineering judgments. |
| [docs/flask_api.md](flask_api.md) | Added the third POST contract and response fields. |
| [docs/model-comparison.json](model-comparison.json) | Recorded the three model trials and two development passes per candidate. |
| [docs/offline_acceptance.md](offline_acceptance.md) | Documented the fifth scope and current test counts. |
| [docs/ollama_integration.md](ollama_integration.md) | Added pinned deployment details, trials and runtime history. |
| `docs/Phase-II-C-report.md` | Recorded this engineering review. |
| [docs/policy_explanations.md](policy_explanations.md) | Added a user guide to generation, withholding and private replay. |
| [docs/policy_rag.md](policy_rag.md) | Connected the generator to existing verified retrieval. |
| [docs/reproducibility.md](reproducibility.md) | Added live remeasurement, version checks and related-passage controls. |
| [docs/setup_and_deployment.md](setup_and_deployment.md) | Added local generator and private storage setup. |
| [docs/testing.md](testing.md) | Recorded executed checks, failures, fixes and remaining risks. |
| [ReadMe.md](../ReadMe.md) | Added generation prerequisites, usage and measured limitations. |
| [status.md](../status.md) | Updated the status matrix, version evidence and review checkpoint. |

## G. Git and repository state

The starting branch was `main` with a clean working tree. The local and remote parent was [129e5ca055229805f94b73b9d1cb104644e0fc09](https://github.com/Murali-KrishnaM/flood_crisis_intelligence_engine/commit/129e5ca055229805f94b73b9d1cb104644e0fc09). At the pre-commit review this increment consisted of 29 modified and 17 new files, listed in Section B. The owner explicitly requested one tested commit and a push to GitHub before review. No force push, branch change, private asset publication or history rewrite is required.

The commit introducing this report identifies the published stage. Use the following commands to resolve its final hash without embedding a self-reference. The handoff records the final HEAD, working-tree and push checks.

```powershell
git log -1 --diff-filter=A --format=%H -- docs/Phase-II-C-report.md
git status --short --branch
git ls-remote --exit-code origin refs/heads/main
```

## H. Remaining work and risks

- The five-document index excludes 369 pages. Contact suppression, OCR gaps, column order and chunk boundaries can omit or distort evidence. Exact lexical retrieval can miss questions with other wording.
- The same model can make correlated generation and review errors. Some unsupported changes can pass, and useful paraphrases can be blocked. A held-out question set from another custodian and independent reviewers would be needed for broader conclusions. No benchmark here establishes live safety.
- Protect original PDFs, private snapshots, user inputs, generated drafts and receipts. Clarify retention with the custodian. Hashing cannot provide confidentiality or prevent deletion.
- The measured laptop and local service are a reference configuration. Revalidate changed models, server releases, GPU loads, context sizes and other platforms separately. The Python instrumentation cannot observe all native or daemon traffic.

## I. Review checkpoint

**Phase II-C meets the implementation, testing and documentation criteria for the local archive research scope.** No in-scope software check is outstanding. Operational use, policy authority, independent semantic validation and the scientific questions in Section E remain unverified or blocked. Review the recorded limitations and decide whether to accept this increment. Any further work requires separate authorization. No later phase has begun.
