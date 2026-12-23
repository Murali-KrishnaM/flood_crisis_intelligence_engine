# Find and cross-check archived policy evidence

**Phase II-D · Local research guide · 23 December 2026**

Use **Search pages** to locate a page. Choose **Cross-check** to request an explanation with a second reading of the cited text and a separate model assessment. Always read the full source in context. The archive cannot determine current authority, give emergency advice or change the rainfall display.

| Task | Evidence used | What to expect |
|---|---|---|
| Search pages, option off | Original PDF text on 997 pages | Up to five literal results from the original index. |
| Search pages, option on | Original PDF text plus 17 reviewed scans | Up to five pages with match type, omitted wording and source details. No model required. |
| Ask locally | Original retrieval and a local selector | Verbatim quotations from the first extraction. |
| Explain | Original retrieval, local writer and its own review | A checked proposal with archived text or an abstention. |
| Cross-check | Extended retrieval restricted to native text, two PDF readers, two local models | A proposed explanation only if all checks pass. A failed check can leave useful source passages to read. |

## Prepare the local files

Use the [Windows setup](setup_and_deployment.md), [authorized restoration](reproducibility.md) and [original index procedure](policy_rag.md). Run commands from the repository root. The full asset restore provides the five originals. Both snapshots are private derived files. They stay outside Git. Flask startup performs no extraction or download.

If both snapshots already exist, use `status` first. The build interpreter, Windows OCR and Ollama are unnecessary for a verified page search.

```powershell
$python = '.\venv\Scripts\python.exe'
& $python -W error scripts/policy_quality.py status
```

For a first build, the separate reader used here was CPython 3.12.14 with `pypdfium2==5.13.0`, `pypdf==6.21.4` and `Pillow==13.0.0`. The OCR worker uses Windows PowerShell 5.1 and the installed English (United States) recognizer. The application stays on CPython 3.10.10 with its existing 42 wheels. Supply an approved local interpreter that already has the three reader packages.

```powershell
$reader = (Resolve-Path -LiteralPath (Read-Host 'Absolute path to reader python.exe')).Path
& $reader -I -c "from importlib.metadata import version; print({p:version(p) for p in ('pypdfium2','pypdf','Pillow')})"
if ($LASTEXITCODE) { throw 'Check the separate reader' }
& $python -W error scripts/policy_index.py build --extractor-python "$reader"
if ($LASTEXITCODE) { throw 'Check the five originals and base index' }
& $python -W error scripts/policy_quality.py build --extractor-python "$reader"
if ($LASTEXITCODE) { throw 'Check the reader, English OCR and review manifest' }
& $python -W error scripts/offline_acceptance.py --scope quality
```

A repeated build validates the stored result. To re-extract all approved regions and recheck the second reading, run `& $python -W error scripts/policy_quality.py build --extractor-python "$reader" --recheck`. Existing evidence is never overwritten. A change in rendering, recognition, reader versions or private data can prevent the exact match. Investigate in a separate authorized checkout. Preserve the old files and review the sources before proposing a new manifest.

## Find the source

Start `.\venv\Scripts\python.exe app.py` and open [the dashboard](http://127.0.0.1:5000/). Under **Policy evidence**, **Include related wording and reviewed scans** appears checked when the supplement verifies. Search for `Tamil Nadu revenue divisions taluks villages`. The first result is a selected table on physical PDF page 2. Open **Citation details**. Turn off the option to recover the original ranking and page counts. A mode change or edit clears previous results.

```powershell
$lookup = & $python -W error scripts/policy_quality.py search "Tamil Nadu revenue divisions taluks villages" | ConvertFrom-Json
if ($LASTEXITCODE -or $lookup.status -ne 'matched') { throw 'Check the supplement' }
$hit = $lookup.hits[0]
$hit | Select-Object source,page,kind,match,omitted,chunk_id
& $python -W error scripts/policy_quality.py cite $hit.chunk_id
```

Read the **physical PDF page** using the filename and document digest. Page labels printed in the document may differ. A scan citation points into the selected transcription. Text positions are zero-based, half-open character offsets in the normalized local reading. They are unsuitable for slicing PDF bytes.

- **Direct match** uses the original [SQLite FTS5](https://www.sqlite.org/fts5.html) literal query and BM25 ordering. A title can narrow the result. At least one retained word must occur in the passage.
- **Related wording** uses the [23 explicit groups](../scripts/policy_discovery.py) of abbreviations, spelling variants and related terms. Expanded results follow direct hits. Expansions never change a quote.
- **Partial match** allows at most one omitted concept when there are at least four concepts, every concept occurs somewhere, and no complete hit exists. The missing word is displayed. Numbers, capitalized tokens, grouped variants and selected qualifiers cannot be dropped. Lowercase names and unlisted qualifiers can still be missed. A related passage may fail to address the question.

Each physical page appears at most once. A no-match result says little about omitted sections or other sources. For Cross-check, scan passages are excluded **before** the five-page limit. Scans cannot supply a model prompt, a corroborating quotation or a released answer.

## Check an explanation

Use [the model setup](ollama_integration.md) with the reviewed local writer and second reviewer. The runtime must expose the expected model digests on loopback. No service, download or remote fallback is started by these commands. Avoid personal information in all questions.

```powershell
& $python -W error scripts/policy_quality.py status --models
if ($LASTEXITCODE) { throw 'Check both local model identities' }
$q = 'How do rain gardens capture runoff from impervious areas?'
$result = & $python -W error scripts/policy_quality.py ask $q | ConvertFrom-Json
if ($LASTEXITCODE -or -not $result.audit_id) { throw 'No reviewable answer' }
$result | Select-Object status,reason,applicability,audit_id
& $python -W error scripts/policy_quality.py review $result.audit_id $q
```

On the dashboard choose **Cross-check** and press **Check**. Read the source beneath the sentence and open **Verification record**. The example returned an explanation backed by the urban flooding document on PDF page 78. Changing the question, archive, prompts, recorded votes or source reading can invalidate replay. The exact question and audit ID are required. Replay uses no model request.

| Result | Meaning |
|---|---|
| `explained` | Every displayed claim passed the configured automated checks. Equal draft sentences can be shown once with multiple source links. Repeated wording can reflect a shared source. |
| `insufficient_evidence` | The query is excluded, a source is missing from the eligible results, the writer abstained or at least one check failed. No generated claim is shown. |
| `conflict` | The system detected a possible disagreement. Read the cited passages, including their conditions and dates. The tool does not decide priority. |
| `unavailable` | A dependency, source check, response or receipt failed, or another model query is in progress. Verify status and retry. No less restrictive mode runs automatically. |

**Supported** is an automated label. The related question, full page and surrounding clauses can still change how the sentence should be read. No automated result establishes real-world applicability.

## Arrange two independent readings

The local packet workflow supports an authorized custodian who can recruit two independent readers. It does not authenticate them. The exercise here used simulated sheets to test the software. **No independent human panel has been completed.** Protect both the originals and the derived material.

Use the preceding `$q` and `$result` for a case with a draft. Run the following command as the custodian.

```powershell
$packet = & $python -W error scripts/policy_quality.py packet $result.audit_id $q | ConvertFrom-Json
if ($LASTEXITCODE) { throw 'A replayable draft is required' }
$packet | Select-Object private_file,drafts
```

The new private file under `artifacts/generated/policy-blind-review/` contains the question, proposed statements, citations and a blank `sheet` object. It omits model identities, votes and the automated decision. **It can contain rejected wording.** A no-draft abstention has no packet. Re-exporting the same verified packet reuses its content-addressed file.

1. Give each authorized reader access to the same packet and original documents in a protected local workspace. Keep the decision and other reader's findings hidden until both finish. Record qualifications, conflicts of interest and independent handling separately.
2. Each reader copies the `sheet` object alone to a separate UTF-8 JSON file. Preserve `case`, ordered item IDs and field names. Use a distinct `reviewer` code starting with an ASCII letter and totaling 2–32 letters, digits, underscores or hyphens. The UTC `date` must be `YYYY-MM-DD` from the receipt date through today.
3. Inspect the original file digest, PDF page, neighboring clauses, any relevant definitions, other applicable passages and the exact question. For every item set `checked_original` to `true` only after inspection. If the source is unavailable, leave the assessment incomplete. Use the following rubric.
4. The custodian compares both completed sheets locally. Do not put notes, drafts, names or sheets in Git. Keep any explanation of a disagreement in the protected case file. An authorized subject specialist must resolve material disagreements separately.

| Field | Accepted values and interpretation |
|---|---|
| `support` | `Supported` for all material details and restrictions, `Partially supported` for an incomplete match, `Contradicted` for incompatible facts, `Unverified` when evidence is inadequate. |
| `responsive` | `Full` answers the question in scope, `Partial` addresses some of it, `None` does not address it. A date alone seldom explains how or why. |
| `conflict` | Boolean true for incompatible evidence under the same conditions. Check dates, actors and scope before calling a discrepancy a conflict. |

```powershell
$first = (Resolve-Path -LiteralPath (Read-Host 'First completed sheet')).Path
$second = (Resolve-Path -LiteralPath (Read-Host 'Second completed sheet')).Path
& $python -W error scripts/policy_quality.py compare $result.audit_id $q "$first" "$second"
```

Each file is limited to 32,768 bytes. The result includes sheet digests, exact item agreement count, disagreeing item IDs, `flagged_releases` where either reader objects and `withheld_supported` where both would accept. Agreement can include two rejections. Neither output changes an answer. Inspect case identity and review dates before interpreting agreement.

## Understand the safeguards

**Extraction.** The [approved region manifest](../manifests/policy-quality.json) fixes 31 crops on 17 pages at 200 dpi. Coordinates are left, top, right and bottom in the rendered image. Crop endpoints and OCR line ranges are exclusive at the upper bound. PDFium renders each page, Pillow selects the pixels and [Windows OCR](https://learn.microsoft.com/en-us/uwp/api/windows.media.ocr.ocrengine?view=winrt-26100) reads each region. Pixel hashes, ordered cells and the final transcription digest must match the registration. The table display separates cells with a vertical bar. The approval covers only the selected text. Map headings convey no map geometry. Covers, tables and prefaces do not establish current policy.

**Quotation checks.** A second reader, [pypdf](https://pypdf.readthedocs.io/en/stable/user/extract-text.html), separately reads all 997 native pages. Both readings use Unicode NFC, control filtering and whitespace normalization. An eligible quote must occur once at the correct physical page in the second reading, outside excluded contact text. The record carries offsets and the second page digest. A shared PDF text layer can contain a common error. Column order, ligatures and hyphenation can prevent an exact match. No approximate replacement is made.

**Assessment.** The first model selects, drafts and reviews. The second assesses each proposed sentence against its citation and question without receiving the first vote. It separately compares the cited text with distinct wording from other retrieved documents, without the draft. The comparison distinguishes agreement, contradiction, different scope and unrelated text. It cannot find contradictions outside the retrieved candidates. Duplicate text is skipped. Both models belong to the Qwen family and can make correlated mistakes.

A second opinion can veto a proposal. It cannot override a first rejection. A short rule also rejects certain how or why responses that repeat the premise after removing a short terminal time or place phrase. Four-character word prefixes are a conservative approximation. Some incomplete statements still pass and useful ones can be rejected. One veto withholds the whole draft. Receipt writing and read-back must succeed before return.

## Reproduce the comparison

Run these scopes separately with the pinned browser. The live run also requires both models, a trusted local Ollama service and private writable storage. A full laptop run can take many minutes.

```powershell
& $python -W error scripts/offline_acceptance.py --scope quality
if ($LASTEXITCODE) { throw 'Investigate source or retrieval drift' }
& $python -W error scripts/offline_acceptance.py --scope crosscheck
if ($LASTEXITCODE) { throw 'Investigate model, vote, trace or release drift' }
```

[The measurements](policy-quality-evaluation.json) separate page rank, target citation, actual release, negative controls and synthetic proposals. The [engineering report](Phase-II-D-report.md) covers misses, the first failed probe, model errors and limits. The [offline procedure](offline_acceptance.md) describes other scopes and network boundaries.

For an unexpected result, preserve its local receipt. Check the authorized originals, both snapshots and `status --models`. An unavailable supplement leaves original search, Ask and Explain usable when their own dependencies verify. A missing model leaves verified search usable. If locks or runtime versions differ, compare the recorded individual outcomes before changing any reference. Hashes detect changes against a trusted reference. They supply no confidentiality or authenticated authorship.
