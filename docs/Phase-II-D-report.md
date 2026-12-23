# Phase II-D engineering report

**23 December 2026 · Prepared for owner review · Parent `1457cd5`**

## A. Stage summary

Phase II-D implements and tests retrieval quality, extraction and independent automated evidence checks for the five-document local archive. The owner approved II-C and authorized a tested commit and GitHub push for this increment. The work stops at this review.

- **Search.** Top-five coverage on 12 additional questions rose from 3 to 10. Coverage on the previous challenge rose from 8/10 to 9/10. Development remained 14/14.
- **Extraction.** Reviewed selections on 17 previously excluded pages bring searchable coverage to 1,014 of 1,366. Native answers still use the 997-page text set. The original snapshot remains reproducible.
- **Evidence.** Cross-check showed 24 explanations on 48 target rows. Twenty-one included a designated span. All 35 controls abstained. The 83 rows contain 82 different questions. All 25 released sentence-to-source links matched a second reader. One answer had the same wording in two documents.
- **Limits.** One engineering assessment found five partially responsive answers and four scope concerns, with one overlap. No independent human or legal validation was available. The stage provides a blind assessment procedure for an authorized panel. Full OCR, external policy monitoring, emergency guidance and later phases are outside scope.

Use the [operator guide](policy_quality.md) for setup, the [observations](policy-quality-evaluation.json) for individual results and [the test record](testing.md) for reproduction.

## B. Changes made

The proposed revision contains 51 files. The private PDFs, generated records, original model files and unrelated local changes are excluded.

### Created files (21)

| File | Change | Reason |
|---|---|---|
| `docs/Phase-II-D-report.md` | Record scope, changed files, tests and remaining risks. | Support the owner decision. |
| `docs/policy-quality-evaluation.json` | Record case-level observations, hashes and caveats. | Bind comparisons without publishing private source passages. |
| `docs/policy_quality.md` | Provide the operator and independent reader guide. | Make search, replay and review reproducible. |
| `manifests/policy-quality.json` | Register crop, page and snapshot commitments. | Pin selected content without publishing the transcription. |
| `scripts/policy_crosscheck.py` | Combine native evidence, two reviews and replay. | Require every check before release. |
| `scripts/policy_discovery.py` | Rank direct, expanded and bounded partial results. | Recover alternate wording with visible limits. |
| `scripts/policy_ocr.ps1` | Run local Windows English OCR over piped image regions. | Avoid network recognition and persistent temporary image files. |
| `scripts/policy_panels.py` | Export blind packets and compare independent review sheets. | Expose disagreements without changing the machine decision. |
| `scripts/policy_quality.py` | Provide build, lookup, status, review and panel commands. | Keep administrative operations local. |
| `scripts/policy_quality_eval.py` | Compare rankings, individual releases, records and synthetic votes. | Make drift and abstention measurable. |
| `scripts/policy_readers.py` | Isolate rendering, cropping and second-reader extraction. | Keep the application environment and server independent of build packages. |
| `scripts/policy_second_review.py` | Add separate support, completeness and pairwise comparison requests. | Give the second model a veto without exposing the writer verdict. |
| `scripts/policy_supplement.py` | Verify the registration, scans, secondary offsets and derived snapshot. | Prevent unreviewed, contact or mismatched evidence from entering the extension. |
| `tests/fixtures/policy_crosscheck_challenge.json` | Add 12 designated targets and eight controls. | Compare on additional questions with disjoint target pages. |
| `tests/fixtures/policy_crosscheck_probes.json` | Add 14 synthetic proposals. | Separate entailment, completeness and conflict. |
| `tests/fixtures/policy_methods.json` | Add 12 method and reason cases. | Check six incomplete and six complete responses separately. |
| `tests/fixtures/policy_scans.json` | Add 17 page locators and search queries. | Check each reviewed selection. |
| `tests/test_policy_crosscheck.py` | Exercise cross-checks, replay, packets, CLI, browser and HTTP. | Test acceptance, refusal and isolated failure paths. |
| `tests/test_policy_discovery.py` | Test ranking, filtering, input bounds and deduplication. | Guard the original locators and native-only selection. |
| `tests/test_policy_quality_eval.py` | Check data splits, label scoring, controls and digests. | Detect incomplete or inconsistent evaluations. |
| `tests/test_policy_supplement.py` | Exercise OCR restrictions, identity checks and independent matching. | Detect unsafe or inconsistent evidence. |

### Modified files (30)

| File | Change | Reason |
|---|---|---|
| `CHANGELOG.md` | Record the release changes and measurements. | Preserve development history. |
| `DECISIONS.md` | Record five II-D choices and reversal conditions. | Document trade-offs and preservation boundaries. |
| `ReadMe.md` | Describe optional setup and first checks. | Provide a contributor entry point. |
| `app.py` | Expose discovery and cross-check POST handlers. | Reuse single-field input and response handling. |
| `docs/architecture.md` | Trace supplement, index, review and receipt flows. | Explain dependency and lock boundaries. |
| `docs/claim_verification.md` | Explain extraction, model votes, conflict checks and blind review. | Clarify what a supported label means. |
| `docs/dashboard.md` | Document optional controls and examples. | Explain scan and review feedback. |
| `docs/data_provenance.md` | Track offsets, hashes, private records and ownership limits. | Separate extraction agreement from source authority. |
| `docs/data_sources.md` | List selected physical pages and exclusions. | Keep the source scope explicit. |
| `docs/flask_api.md` | Describe fields, methods, validation and failure responses. | Support compatible local clients. |
| `docs/offline_acceptance.md` | List seven scopes and prerequisites. | Separate live model checks from full regression. |
| `docs/ollama_integration.md` | Record second model, digest, hardware and response timings. | Make the laptop setup repeatable. |
| `docs/policy_explanations.md` | Distinguish original Explain from Cross-check. | Compare the same 36 target questions. |
| `docs/policy_rag.md` | Document ranking, coverage and paired retrieval results. | Preserve the II-A comparison. |
| `docs/reproducibility.md` | Give build, reference and optional third-reader procedures. | Allow independent repetition without sharing private text. |
| `docs/setup_and_deployment.md` | State isolated reader and browser requirements. | Document the verified cache workaround. |
| `docs/testing.md` | Record timings, failure investigations and manual checks. | Provide test evidence for this revision. |
| `policy_service.py` | Add supplement verification, cache, status, discovery and citation lookup. | Isolate a missing or invalid supplement from original search. |
| `scripts/offline_acceptance.py` | Add quality and crosscheck scopes. | Run fixed comparisons under the socket guard. |
| `scripts/policy_audit.py` | Register cross-check receipts and blind packets. | Separate private formats and permit identical packet re-export. |
| `scripts/policy_corpus.py` | Share normalization and safe snapshot publication. | Apply common text rules and prevent overwrites. |
| `scripts/policy_explain.py` | Share evidence records and the inference, recheck and publication sequence. | Keep the original Explain path compatible. |
| `scripts/policy_generation.py` | Share structured schemas and a model-specific request builder. | Use consistent constraints with different pinned roles. |
| `scripts/policy_search.py` | Allow internal filtering before literal results are limited. | Preserve direct native hits when scans rank above them. |
| `static/css/dashboard.css` | Style the extra mode, scan markers and match labels. | Fit narrow and wide panels. |
| `static/js/policy.js` | Show coverage, source kind, missing terms, second reading and review outcome. | Expose qualification and review details without showing rejected drafts. |
| `status.md` | Record approval, current evidence, gaps and checkpoint. | Keep current capabilities distinct from open questions. |
| `templates/index.html` | Add the extended-search control and Cross-check button. | Keep optional features hidden until verification. |
| `tests/test_dashboard_profiles.py` | Exercise a real scan then restore original search. | Catch mode and browser regressions with and without the supplement. |
| `tests/test_offline.py` | Cover both new routes and missing prerequisites. | Check all 14 API routes. |

### Deleted files

None.

## C. Technical explanation

### Retrieval and extraction

The original search required every retained term and used only embedded text. This missed variants and excluded pages whose text layer was blank, short or unreadable. Replacing that index would have changed existing evidence identifiers and comparisons. The new index is an optional overlay. It ranks direct hits first, then explicit variants. A bounded relaxation can omit one unprotected concept for sufficiently long queries without a complete hit. The interface shows the omission. All original search modes remain reachable. See [the retrieval analysis](policy_rag.md).

The source registration restricts OCR to approved noncontact pages. An initial whole-table trial interleaved columns. The selected implementation reads 31 cropped regions at 200 dpi and binds cell order, pixel hashes and final selected text hashes. The selections were inspected against independent page renders. They include headings and partial tables. They confer no approval on unselected text or map geometry. The 352 remaining exclusions are 22 blank, seven short and 323 contact pages. OCR content is available for discovery only.

A separate pypdf reading covers all 997 original indexed pages. Among 10,115 candidate occurrences constructed per chunk, 7,691 have a unique second-reader match at the same physical page. Overlap reduces these to 7,355 distinct second-reader positions across 741 pages. These counts describe candidate text extraction. They do not measure answer accuracy. The optional [third-reader exercise](reproducibility.md#optional-third-reader-diagnostic) assessed the 50 observed quotation positions separately.

### Verification, independence and privacy

In II-C the writer also reviews its proposal. The added path first uses the existing selection, drafting, vote and deterministic rules. It requests another assessment from a different pinned model that has no access to the first verdict. Separate comparisons of retrieved different-source text can flag a disagreement while distinguishing a change of time or scope. Duplicate wording alone cannot establish independent corroboration. The second reader and reviewer can prevent release. Neither can recover a rejected draft.

The automation requires complete agreement and a second extraction match for every released claim. H06 had one positive check and one rejection, so the whole draft was withheld. H07 failed the second completeness review. Source, generation, structured response and storage checks fail closed. Blind packets are local and can include rejected proposals. Sheets are checked for case identity, distinct reviewer codes, valid dates and complete assessments. The procedure reports disagreements without authorizing publication. Self-declared codes cannot prove human independence.

The deployment uses the existing 42-package application environment and installed models. Extraction uses a separately provisioned interpreter and English Windows OCR. The two inference roles run serially on the 8 GB laptop. Request latency increases. No new service or network dependency was introduced. The optional diagnostic uses a third, already installed reader outside the application.

### What changed in measured quality

| Paired page retrieval | Original top five | Extended top five | Original MRR@5 | Extended MRR@5 |
|---|---:|---:|---:|---:|
| Development | 14/14 | 14/14 | 0.881 | 0.881 |
| Previous challenge | 8/10 | 9/10 | 0.670 | 0.770 |
| Additional targets | 3/12 | 10/12 | 0.208 | 0.750 |
| Deliberately selected scans | 0/17 | 17/17 | 0.000 | 0.941 |

C03, P03 and P07 still missed. The 12 additional target pages were selected from a separate reading and checked against previous registered target and quote locations. All questions are now known regression cases. The scan queries were selected to check the reviewed crops. No estimate of generalization follows.

| Cross-check group | Target rows | Target span retrieved | Explained | Designated span cited | Controls withheld |
|---|---:|---:|---:|---:|---:|
| Earlier development | 14 | 13 | 8 | 7 | 8/8 |
| Earlier challenge | 10 | 7 | 3 | 3 | 5/5 |
| Earlier additional set | 12 | 9 | 6 | 5 | 8/8 |
| New set | 12 | 10 | 7 | 6 | 8/8 |
| Related text with requested fact missing | 0 | 0 | 0 | 0 | 6/6 |
| **Total** | **48** | **39** | **24** | **21** | **35/35** |

The page and span tables use different tasks and splits. The original 36 answer targets produced 17 explanations in each mode. Fifteen overlapped. C09 and R04 became visible, H06 and H07 were withheld, and designated citations rose from 14 to 15. FL3, R03 and P02 cited outside the designated span. B02 repeats the earlier negative Z08. Of the 35 controls, 29 stopped before inference and six reached the model. No control produced an answer.

On a single engineering reading, CH2, CH5, TN2, C06 and P02 gave incomplete responses. R02, R12, P02 and P10 need stronger geographic, temporal or service scope. P02 in particular can imply a training time that the quotation does not establish. Nineteen answers addressed their question and 20 were fully supported under this reading. These judgments cover different dimensions. Every result remains unverified for current use.

## D. Testing and verification

All application suites used the project interpreter with warnings as errors. The seven scopes overlap. Their test counts must not be summed. Working checkout times include pytest only.

| Test | Result | Evidence |
|---|---|---|
| Original II-C regression | Passed | 653 tests before changes. Original policy, answers and explanations passed 52, 143 and 358. |
| Historical artifacts | Passed | 56 original Git blobs and 32 historical source checkout hashes at `03515bd`. Original preservation and replay tests passed. |
| Restricted restore | Passed | Ten tracked inputs and 1,825 missing on a new clone. Restored four for the dashboard and 1,821 more for full coverage. Repeat copied zero. Verified 1,835 files and regenerated 43 outputs. |
| Clean package environment | Passed | Offline install with required hashes, 42 application wheels, two bootstrap packages, dependency check and Chromium revision 1243. See media exception below. |
| Dashboard | 16 passed in 10.26 s | Both profiles, HTTP routes and optional panel. Dashboard-only restoration separately passed 16 in 6.11 s. |
| Original search | 52 passed in 12.91 s | 4,780 citations. Original search without a supplement separately passed 52 in 11.96 s. |
| Extended search | 227 passed in 19.86 s | 4,797 citations, four paired sets and exact retrieval digest. A missing supplement correctly failed the new comparison. |
| Original Ask | 143 passed in 13.44 s | 37 live questions and existing answer checks. |
| Original Explain | 358 passed in 20.34 s | 57 live questions and 18 synthetic review cases. |
| Cross-check | 533 passed in 28.57 s | 83 live records replayed, 50 claims checked, 39 passage comparisons and 44 synthetic proposals. Includes six related controls. |
| Full regression | 828 passed in 76.64 s | All 653 previous tests and 175 added cases. Separate live scopes required. |
| New test modules | Passed | Supplement 43, discovery 25, cross-check 84 and quality evaluation 23. Coverage includes corruption, changed sources, tampering, stale state, unavailable models, private review and drift. |
| Extraction repeat | Passed | 997 native pages, 17 additional scan selections, 4,797 chunks and identical registered supplement on independent builds and recheck. |
| Third reader | Investigated differences | On 48 pages and 50 quotation occurrences, pdfplumber spatial ordering matched 3/50. Document text flow matched 46/50 including all released occurrences. Three hyphen differences and one heading case difference remained on withheld text. |
| Manual browser and API | Passed | Tested 390 × 844 and 1,440 × 940, scan table, missing term, original search, release, withheld result, multiple citations, source refusal and original Explain. No overflow, stale results, external page requests or console errors observed. Current-risk response stayed identical. |
| Private CLI assessment | Passed with simulations | Resolved a table citation, replayed a real receipt, exported a blind case, flagged the simulated disagreement and rejected duplicate reviewer identity. No actual human grades claimed. |
| Static checks | Passed | Python compile and Ruff lint on 22 files, formatting check on 19, JavaScript syntax, PowerShell parse and whitespace checks. |

The reference measurement ran on 22 December. The guarded live comparison reproduced both SHA-256 measurements in [the recorded JSON](policy-quality-evaluation.json). The replay process compares the original receipt and the reconstructed record, including the receipt time. The benchmark excludes only that time from the trace comparison across fresh calls. The Python guard reported zero blocked non-loopback attempts in every successful scope. It does not observe all traffic from native libraries, Windows services or the separate Ollama daemon.

The 23 December clean-install run repeated all seven scopes successfully, including 828 full regression tests in 90.00 s and 533 cross-check tests in 27.00 s after the live comparison. All recorded hashes matched. The second live scope took 790.78 s including model work and tests. The documented PowerShell API examples also passed against a temporary loopback server. See [the repeat timings](testing.md#repeat-on-the-independent-checkout).

### Reviewer performance and failure history

| Synthetic inputs | Writer label correct | Second label correct | Expected acceptances allowed | Expected rejections blocked |
|---|---:|---:|---:|---:|
| Earlier 18 | 17/18 | 15/18 | 5/5 | 13/13 |
| Additional 14 | 14/14 | 13/14 | 5/5 | 9/9 |
| Method and reason 12 | 12/12 | 9/12 | 6/6 | 6/6 |

Individual label scores measure support. Final decisions additionally require completeness, deterministic checks and no conflict. All 19 unsupported proposals were blocked. Both expected conflicts were detected, with no extra conflicts on these examples. The synthetic proposals bypass retrieval and PDF reading. These small tests and the live results show why repeated model agreement is insufficient for domain approval.

- A first conflict prompt confused changed scope and punctuation with contradictions. Separate passage comparisons and explicit scope distinctions resolved the development cases. Retrieval can still omit a conflicting source.
- In the first synthetic pass X10 was accepted despite giving timing in place of method. The added restatement rule rejects this known failure. The 12 separate method cases were added after the correction. There is no claim of blind performance on X10. The rule misses some incomplete archive answers and can reject short useful replies.
- A regression reproduced scan headings crowding a direct native match out of the result window. Native filtering now runs before the limit. The first dashboard run failed the previous empty-message assertion. The product message was restored and the test extended. Both passed on rerun.
- The initial used browser cache failed strict verification because of an extra 270-byte `debug.log`. All 292 other files matched a second installation. An isolated copy passed the original lock. The source installations and strict check were left unchanged. Use a verified browser root.
- A rehearsal used the unsupported asset scope `policy`. The parser rejected it. Restoring `full` supplied the correct inputs. No asset command or manifest was loosened.

## E. Scientific integrity

**Preserved.** The historical dataset, model bundle, original positive labels, rainfall-stress target, configuration profiles, replay archives and separate classifier, severity and persistence thresholds are unchanged. No score, model parameter or trigger was tuned on the previously examined 171-day test. The demo trigger remains 0.15 for three consecutive observed days. The legacy trigger remains 0.70. The document system supplies no forecast, alert or policy instruction to the risk engine.

**Verified within scope.** The historical Git and source hashes verified. With the authorized original data, comparison regeneration reproduced the 43 expected outputs. The local text, crop identities, attribution, model identities and finite comparison results are reproducible on the tested setup. The original rainfall and replay baseline remains reproducible under its documented constraints.

**Model change.** The II-C generator `qwen3.5:4b-q4_K_M` and the II-B quotation selector remain installed and unchanged. Cross-check adds the existing `qwen3:8b` as a separate reviewer. It can withhold a proposed answer. No new model weights or application packages were installed. No rainfall model or threshold changed.

**BLOCKED or unverified.** Physical units, acquisition and availability times, measurement discrepancies, historical applicability of the geography, station representativeness, drainage relationships, latency and independent prospective performance retain the limitations in [status](../status.md). There is no flood-occurrence target. Document completeness, source rights, supersession, current authority and independent expert validation remain open. Matching text does not resolve them.

## F. Documentation

The following documentation files were reviewed with this stage.

- [ReadMe.md](../ReadMe.md) — Describe optional setup and first checks.
- [status.md](../status.md) — Record approval, current evidence, gaps and checkpoint.
- [CHANGELOG.md](../CHANGELOG.md) — Record the release changes and measurements.
- [DECISIONS.md](../DECISIONS.md) — Record five II-D choices and reversal conditions.
- [docs/architecture.md](architecture.md) — Trace supplement, index, review and receipt flows.
- [docs/dashboard.md](dashboard.md) — Document optional controls and examples.
- [docs/flask_api.md](flask_api.md) — Describe fields, methods, validation and failure responses.
- [docs/policy_rag.md](policy_rag.md) — Document ranking, coverage and paired retrieval results.
- [docs/policy_explanations.md](policy_explanations.md) — Distinguish original Explain from Cross-check.
- [docs/claim_verification.md](claim_verification.md) — Explain extraction, model votes, conflict checks and blind review.
- [docs/ollama_integration.md](ollama_integration.md) — Record second model, digest, hardware and response timings.
- [docs/data_sources.md](data_sources.md) — List selected physical pages and exclusions.
- [docs/data_provenance.md](data_provenance.md) — Track offsets, hashes, private records and ownership limits.
- [docs/reproducibility.md](reproducibility.md) — Give build, reference and optional third-reader procedures.
- [docs/setup_and_deployment.md](setup_and_deployment.md) — State isolated reader and browser requirements.
- [docs/offline_acceptance.md](offline_acceptance.md) — List seven scopes and prerequisites.
- [docs/testing.md](testing.md) — Record timings, failure investigations and manual checks.
- [docs/policy_quality.md](policy_quality.md) — Provide the operator and independent reader guide.
- [docs/Phase-II-D-report.md](Phase-II-D-report.md) — Record scope, changed files, tests and remaining risks.
- [docs/policy-quality-evaluation.json](policy-quality-evaluation.json) — Record case-level observations, hashes and caveats.

The project entry point reflects the optional build and the existing modes. The status matrix distinguishes tested software, verified local evidence and outstanding independent work. The changelog includes the observed failures and corrections. The technical guides match the service and CLI. Decision records II-D01–II-D05 cover alternatives, consequences and conditions for reconsideration. Earlier reports and reference measurements are preserved.

## G. Git and repository state

The development branch is `main`. The inspected pre-commit HEAD and remote parent were [1457cd5f61ef058a17dd06f1507007713fce8694](https://github.com/Murali-KrishnaM/flood_crisis_intelligence_engine/commit/1457cd5f61ef058a17dd06f1507007713fce8694). The stage consists of the 30 modified and 21 created files listed in Section B. An unrelated local `.gitignore` edit is excluded. The original historical evidence and private generated data stay outside this change.

At report preparation the new revision had not yet been committed or pushed. The owner authorized a single tested commit and publication on GitHub before review. The commit adding this report identifies that revision. The handoff records the actual publication, final hash and post-push status. Resolve and compare them with the following commands.

```powershell
git log -1 --diff-filter=A --format=%H -- docs/Phase-II-D-report.md
git log -1 --format="%H %P %T"
git status --short --branch
git ls-remote --exit-code origin refs/heads/main
```

## H. Remaining work and risks

- A qualified independent panel and new questions from a separate custodian are required to assess generalization and applicability. No one has provided an independent expert sign-off.
- OCR is deliberately selective. Unseen conditions, omitted pages, ambiguous headers, table order, context and lowercase names can change a reading. The four scope concerns and five partial responses need particular attention in review.
- Both models can agree on an error. They share a family and read the same sources. Disagreement does not establish which publication governs. Different runtime versions, GPU conditions or reader packages can change outputs. Keep the pinned reference for comparison.
- Restrict access to documents, private snapshots, drafts, packets and receipts. Content digests do not provide authentication, retention guarantees or confidentiality. The used Chromium cache has an extra file and should be reverified before use.
- All earlier scientific limitations remain in force. No live warning, legal or operational capability is implied.

## I. Review checkpoint

**Phase II-D meets the implementation, local testing and documentation criteria for the archive research scope.** Independent automated checks and the human review workflow are implemented. External human validation, policy authority and the outstanding scientific evidence are unresolved. This increment is ready for the owner's acceptance decision. Any next stage requires separate authorization. No later work has begun.
