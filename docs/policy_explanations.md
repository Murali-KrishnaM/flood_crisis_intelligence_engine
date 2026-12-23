# Local explanations with evidence

Use **Explain** to read a short account of what an archived publication says. Open its cited page before interpreting the result. **Search pages** displays the retrieved passages. **Ask locally** returns exact quotations. These modes and [Cross-check](policy_quality.md) use the [same collection](policy_rag.md). Cross-check adds a second PDF reader and a separate local reviewer. The rest of this guide describes the original Explain mode. The historical rainfall model, trigger and map supply no input to the explanation. This feature cannot answer a live emergency, verify a current policy or predict flooding.

## Try a question

Use a verified [offline installation](setup_and_deployment.md) with the PDF collection, built index and [reviewed generator](ollama_integration.md). Keep questions non-sensitive. The CLI receives the question as an argument that can be visible in shell history. In the dashboard select **Policy evidence → Explain**, choose the rain garden example and press **Explain**. Edit the input to clear a prior result and see the examples again. The exact quotation appears under its publication title. Collapse it if desired. Open **Verification record** for the check details.

```powershell
$python = '.\venv\Scripts\python.exe'
& $python -W error scripts/policy_explain.py status
if ($LASTEXITCODE) { throw 'Check the snapshot and local generator' }
$question = 'How do rain gardens capture runoff from impervious areas?'
$result = & $python -W error scripts/policy_explain.py ask "$question" | ConvertFrom-Json
if ($LASTEXITCODE) { throw 'Check the local source, runtime and private output path' }
$result | Select-Object status, reason, applicability, checked_at, audit_id
$result.claims | Select-Object statement, label, evidence_id
$result.evidence | Select-Object claim_id, source, page, start, end
$result.checks | Select-Object claim_id, model_label, label, reason
```

`status` checks retrieval and the installed model tag and digest. It does not infer, check GPU residency or test receipt publication. The `ask` and `review` commands return 0 for a validated result, including an abstention or possible conflict, and 1 on failure. Check the result status before reading any claims. In the [HTTP interface](flask_api.md), a 200 also covers valid answers without claims.

## Read the decision

| Status | What to do |
|---|---|
| `explained` | Match each statement to its source by `evidence_id`. Verify the wording, actor, quantities, dates, conditions and location against the quotation and the surrounding page. |
| `insufficient_evidence` | Check `reason`. The request may be outside scope, lack a candidate, receive no selection or fail a content check. The application hides all drafts. A failed check may return the original text for inspection. |
| `conflict` | Compare the passages marked `alternative` in context. This is a possible disagreement. No winner is asserted. |
| `unavailable` | Check the [troubleshooting guide](ollama_integration.md). Re-query after fixing the source, model, capacity or storage problem. Do not reuse a previous result. |

**Supported** means that automatic checks passed against specified text. It cannot establish independent truth, coverage of every relevant fact or applicability today. The same local model proposes and assesses a sentence in separate requests. Its errors can be correlated. The additional checks are independent of the vote but cannot verify every inference. The system can accept incomplete summaries and withhold accurate ones. See [claim verification](claim_verification.md).

## Replay a private record

```powershell
$replay = & $python -W error scripts/policy_explain.py review $result.audit_id "$question" | ConvertFrom-Json
if ($LASTEXITCODE -or $replay.audit_id -ne $result.audit_id) { throw 'Explanation replay failed' }
$replay | Select-Object status, reason, applicability, checked_at, audit_id
```

Use the same checkout, source files, snapshot and exact question. Replay works with Ollama stopped. It rebuilds the recorded requests and all checks from the saved proposal, votes and current evidence. It detects a changed question, evidence, prompt configuration or record. It cannot prove the model would make the same choice on another request. Use [live acceptance](offline_acceptance.md) to run fresh generations.

The record is local to `artifacts/generated/policy-explanations/`. It can contain reproduced policy wording or personal data from a draft, including a withheld one. There is no automatic expiry, encryption or external backup. Restrict access to the project and the local Ollama service, follow the custodian's retention rules and keep a separately protected copy of record IDs needed for later review. The application never uploads receipts or provides a remote listing. A hash cannot authenticate the author or a local service.

## How the text is generated

1. Validate the question. Heuristic filters cover common current, personal, contact, prediction and instruction-like requests. Search up to five distinct pages from the verified snapshot. Split into complete eligible statements, omitting clipped starts, incomplete endings, some list markers, duplicates within a source and contact or instruction patterns. A count question requires a candidate with a number.
2. Ask the model to select the strongest relevant ID, abstain or flag incompatible statements from different documents. The protocol allows at most three distinct IDs. The application binds each draft to its selected source before generation. The model cannot set citation metadata.
3. Request one sentence per selected statement with the question and that excerpt alone. Each proposal must contain at least four words and 12–280 characters. Control characters, contact patterns, links, instructions and multiple sentences can cause validation failure. A short sentence may repeat the source exactly.
4. Review each proposal separately against its designated source. Other candidates are available to flag counterevidence. They cannot rescue an unsupported claim. Re-read the snapshot and retrieved passages, check support, verify all quotation offsets and publish the private record before returning a result.

If different sources yield the same sentence, both citations and both reviews are required. The API and receipt retain separate IDs per source. The dashboard displays the sentence once and opens both quotations. Repeated wording in the archive is not evidence that the publications were prepared independently.

An invalid structure, truncation or failed audit is a technical failure. A valid draft with insufficient support is instead withheld with a reason. Only one local inference runs per application process. An overlapping model request returns `busy`. An edit clears stale display content but cannot cancel work already sent to the server.

## What the local checks established

On 20–21 December 2026 the pinned model released 17 explanations for 36 questions with reference answers. Fourteen covered a designated source span. A single engineering review found 12 responsive answers and five partial ones. Two statements needed the surrounding context to make scope clear. The 21 other questions stopped before inference. In a separate test, six additional questions retrieved related text lacking the requested fact. All six reached the model and none released a statement. The 18 synthetic review cases yielded 17 correct initial labels and zero false support on 12 unsupported proposals.

See [measurements and per-question notes](explanation-evaluation.json), [tests](testing.md) and the [engineering report](Phase-II-C-report.md) for known misses. These small, examined samples cannot predict reliability on new documents or establish independent validation.

## When to use Cross-check

Choose **Cross-check** to use related wording, a separate extraction check and a second local model. The original Explain CLI, endpoint, generator and replay version remain available. The Cross-check command and private receipt have their own [walkthrough](policy_quality.md). A review ID must be paired with its original mode and exact question.

In the 36 earlier target cases both modes showed 17 explanations. The overlap was 15. Cross-check newly showed C09 and R04, withheld H06 and H07, and increased designated citations from 14 to 15. On the 12 additional targets Cross-check showed seven explanations with six designated citations. The [case review](policy-quality-evaluation.json) records all partial responses and scope concerns. Automated completeness remains fallible. Retain the question and citation with the sentence.
