# Policy claim checks and private replay

Use this guide to distinguish **Ask locally** from [**Explain**](#generated-claims-and-their-evidence).

A Phase II-B answer consists of exact quotations selected by a local model. The unit of verification is a quotation and its attribution. **Supported · exact quote** means the displayed text matches the identified span on a normalized source page. Relevance, current legal effect, soundness of the underlying statement and application to a person or date require separate review. Every returned answer sets `applicability` to `Unverified`.

## Inspect a result

1. Open **Citation details** on each claim. Check the title, preserved filename, source ID and PDF page. A printed page number can differ from the one-based PDF number.
2. Inspect the surrounding passage with `scripts/policy_index.py cite <chunk_id>`. For tables, headings, lists, multi-column pages or apparent contradictions, also open the original PDF at the cited page. Extraction can merge headings or remove layout and line-break hyphens.
3. Use **Verification record** for the UTC time, audit ID and snapshot identity. When a model was called, it also lists the runtime, model name and manifest digest.
4. Resolve the recorded selection with the exact question and checkout used to ask it. The [worked example](ollama_integration.md) demonstrates both commands. The review command never calls Ollama. Keep the original question privately if replay is needed.

## What is verified

| Check | Evidence required | Failure behavior |
|---|---|---|
| Input | A bounded question with no additional request fields. A filter screens live, personal, contact and instruction-like requests. | Reject malformed input or abstain on an out-of-scope request. |
| Source | The registered original PDF digests, pinned normalized page data, deterministic hit order and active generation. | Withhold the response if the source changes during inference. |
| Candidate | Original passage digest and ID, same-page character positions, 28–480 characters, at least five words, a terminal punctuation boundary and no excluded pattern. | Omit ineligible text. Abstain if no usable statement remains. |
| Selection | A completed response from the reviewed local model, exact request digest, valid schema, one to three distinct integer IDs for an answer or no IDs for abstention. | Withhold invalid model output. Never keep a partially valid selection. |
| Minimum relevance | The lead quote shares a non-stop-word prefix of up to five characters with the question. Context may also overlap the lead. An explicit count question needs a recognizable quantity. | A valid selection failing this lexical check yields `weak_evidence`. Shared words alone cannot establish semantic support. |
| Attribution | The selected text independently equals a slice of the freshly retrieved passage. All document, page, passage and quotation identifiers, offsets and hashes agree. | Release no claim on a mismatch. |
| Audit | Exclusive local publication followed by a read-back and content hash check. | Withhold the answer when a receipt cannot be verified. |

The segmenter splits at punctuation followed by normalized spaces, skips the potentially clipped first fragment of later chunks, trims recognized numbering and omits an unfinished final fragment. It preserves the exact surviving substring. The model cannot edit wording, supply citations or insert new factual assertions.

A normal response marks the first selection `answer` and further selections `context`. A `conflict` needs at least two distinct sources and distinct texts. CIE displays all as alternatives for review. The model's disagreement flag is provisional. It neither settles the dispute nor proves that other contradictory evidence is absent.

## Identifiers and replay

`start` and `end` are zero-based Unicode character offsets on the normalized PDF page with the end excluded. The quote offsets differ from those of the containing retrieval chunk. The [retrieval guide](policy_rag.md) defines the chunk ID and normalization. Each claim retains `chunk_id`, `document_sha256`, `page_sha256`, `content_sha256` for the enclosing passage and `quote_sha256` for the displayed text. The claim ID hashes the compact UTF-8 JSON array `[chunk_id, start, end, quote_sha256]`.

The private path is `artifacts/generated/policy-answers/<audit_id>.json`. Records use `policy-answer-v1`. The ID is the lowercase SHA-256 of the exact stored JSON bytes, with sorted keys, compact separators and a final LF. Publication stages a sibling file, flushes it and links it exclusively. The application never overwrites a receipt.

The record includes a UTC timestamp, the SHA-256 of the UTF-8 question, generation, ranked chunk IDs, model identity and request digest when applicable, decision and ordered IDs, status, reason, applicability and individual claim locators. It stores no raw question, passage, answer wording, model transcript or absolute path. Hashes of predictable questions may be guessable. Keep the receipts restricted. Successful abstentions also have receipts. Invalid requests and technical failures release no answer.

Replay verifies the stored bytes and reconstructs the result from the current sources, the supplied question and the recorded model selection. It requires an exact match with the receipt. It does not regenerate a new selection. An incompatible prompt, question, source, or record fails replay. Preserve the corresponding checkout, authorized PDFs, snapshot and exact question for historical review. An audit ID detects changes relative to a known record. It provides no signer authentication, trusted timestamp or protection against deletion.

## Measured quality

The [record](answer-evaluation.json) links question IDs to locators, outcomes and a separate engineering review. The [development cases](../tests/fixtures/policy_answers.json) and [challenge cases](../tests/fixtures/policy_answer_challenge.json) use disjoint target pages. The target is one designated fact span or a listed alternative whose digest is checked on the original normalized page. Returning a passage from the correct page alone earns no hit. Retrieval includes a target if its full span is present in any of the five retrieved passages. Answer hits require full containment in a selected quote.

| Measure | Development | Separate challenge |
|---|---:|---:|
| Questions with designated answers | 14 | 10 |
| Retrieved the designated fact | 12 | 7 |
| Returned an answer | 12 | 7 |
| First quotation included the fact | 10 | 6 |
| Any selected quotation included the fact | 11 | 6 |
| Abstained on controls | 8/8 | 5/5 |
| Individually checked quotations | 14 | 8 |

On 18 and 19 December 2026, the two reviewed local runtimes produced the same outcomes. The engineering review judged 13 of the 19 returned answers directly responsive and six partial. In H06 a related alternate passage addresses the question but misses the designated span. H07 contains the designated span but gives little explanation. C03, C09, H04 and H05 lacked a search match. H10 failed the overlap check. The complete question-by-question record retains both strengths and failures.

The development set informed the selection instructions. The handling of an irrelevant but well-formed selection was clarified after the challenge exposed it. These small local sets and the single engineering assessment do not measure independent expert agreement, generalization or emergency decision quality. Exact text identity, question relevance and current applicability must be assessed separately.

## Generated claims and their evidence

**Explain** uses a separate model request for each selected span and a fresh review request per draft. Source selection, generation and review use the same local model. The review sees only one draft, one designated source with title and the remaining candidates for possible disagreement. The application supplies the identifiers. It does not ask the model for a file, URL, citation text, page or hash.

| Label | Meaning for a draft |
|---|---|
| Supported | Positive review, relevant to the question and no deterministic veto. Automated support is provisional. |
| Partially supported | Incomplete coverage, stronger wording, lost qualification or another unsupported part. |
| Contradicted | The reviewer found a fact incompatible with the cited text. |
| Unverified | Insufficient support, missing relevance or a failed independent wording check. |

The model vote and final judgment are recorded separately. A deterministic veto takes precedence. The application checks for new quantities and units, changes to ranges, direction, negation, named scope, common qualifiers and some actor reversals. It compares retained question and source terms with the draft using five-character prefixes. A verified publication type can identify the source. Its title cannot supply a quantity, date or place missing from the passage. The checks are conservative and incomplete. They cannot establish logical entailment, verify external truth, catch every reversal or prove a passage answers the entire question. Simple wording differences can also cause rejection.

A generated claim ID commits to the quote ID and the exact generated sentence. The quote ID commits to the source chunk, offsets and quotation hash. The service rechecks retrieval after inference and resolves citations against the current hits. A failed check withholds every draft. A possible disagreement requires distinct documents and different text with question overlap. It yields alternatives for inspection, without a decision about which is correct. A model may miss a conflict, particularly outside the five retrieved pages.

`policy-explanation-v1` records go to `artifacts/generated/policy-explanations/<audit_id>.json` and use the same exclusive publication procedure and 32 KiB limit as answer records. They contain the question hash, UTC check time, snapshot, ranked IDs, model and request hashes when used, proposed statements, reviewer votes, checks, evidence locators, released IDs and outcome. There are no raw question or original passage fields. **Drafts may repeat either**, even on a failed content check. Protect the directory as restricted data. Never publish private receipts. Recheck the original text, context, date, jurisdiction and applicability independently. See [explanation replay](policy_explanations.md) for the command and the distinction between replay and new inference.

## Independent automated checks in Phase II-D

An exact citation, independent extraction, model support, responsiveness and applicability answer different questions. `scripts/policy_crosscheck.py` retains all original checks and adds these requirements for its own path.

1. A quote must be traceable to its native page and occur uniquely in a second normalized reading by pypdf. The proof includes offsets and that page's hash. A scan cannot satisfy this rule. The same underlying PDF may contain an error common to both readers.
2. `qwen3:8b` assesses the proposed wording and completeness without seeing the original verdict. Separate requests compare different-source, nonidentical passages for agreement, contradiction, different scope or unrelated content. A detected conflict withholds the draft. The comparison is limited to the retrieved candidates.
3. An earlier veto stands. A missing, incomplete or invalid review cannot produce a released sentence. A conservative how/why restatement rule also checks for new content. The whole draft is withheld if any sentence fails.
4. The private `policy-crosscheck-v1` receipt records both roles and the evidence checks. The CLI reconstructs the prompts, source locators and release result against the current snapshots. A changed question, source, recorded vote or prompt can invalidate the record. No model call is needed for replay.

On the live questions, 50 claim checks included 39 other-source comparisons. Of the 50 quotation occurrences, 45 had second-reader matches. All 25 released occurrences had matches. One of 26 individually supported checks belonged to a withheld multi-claim result. The [independent reading exercise](reproducibility.md#optional-third-reader-diagnostic) compared another extractor. No current legal status follows from text agreement.

Blind packets omit previous decisions but can contain rejected text. Use [two local assessment sheets](policy_quality.md#arrange-two-independent-readings) to identify disagreements, flagged releases and withheld claims that both readers favor. A distinct code is a declaration. The tool cannot establish reviewer identity, independence or credentials. The published study has no completed external human review.
