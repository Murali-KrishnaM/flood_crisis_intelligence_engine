# Local policy answers and explanations with Ollama

Phase II-B adds **Ask locally** to the policy panel. A model selects and orders quotations from the existing page search. CIE supplies the display text from the verified index. The model has no route to change a score, choose a file, invoke a tool or issue a current warning. Use this feature for document research. [Claim verification](claim_verification.md) defines exactly what the quotation label means.

**Explain** uses a separate [generator](#phase-ii-c-generator). Installing its model is sufficient for explanations. **Ask locally** continues to use the existing selector and its own audit format. There is no automatic substitution between models.

## Run an answer

Use a checkout containing Phase II-B, the [base environment](setup_and_deployment.md) and a verified [private snapshot](policy_rag.md). The search panel and historical replay work with no model installed. The answer path uses a separately provisioned local Ollama service. The project does not install, download, start or upgrade it.

From the repository root, open PowerShell and check the local installation.

```powershell
$python = '.\venv\Scripts\python.exe'
ollama --version
ollama list
& $python -W error scripts/policy_answer.py status
if ($LASTEXITCODE) { throw 'Review the registered PDFs, local index and model identity' }
```

The status command reads the local tags and runtime version without generating an answer. Require `retrieval` equal to `READY` and `status` equal to `ready`. The model name alone is insufficient. The client checks the full manifest digest and requires a single local GGUF entry. It rejects a remote host, remote model or changed digest. Use a trusted local service. The API-reported digest cannot authenticate a hostile local server.

| Setting | Reviewed value |
|---|---|
| Endpoint | `127.0.0.1:11434` via HTTP on loopback |
| Model tag | `dolphin3:8b` |
| Manifest SHA-256 | `d5ab9ae8e1f22619a6be52e5694df422b7183a3883990a000188c363781ecb78` |
| Tested runtime versions | 0.40.23 on 18 December 2026 and 0.40.24 on 19 December 2026 |
| Sampling | Temperature 0, seed 42, context 4,096 tokens, at most 96 generated tokens |
| Resource limits | One active inference per application process, 2 seconds per metadata socket operation, 120 seconds for chat socket operations and a two-minute keep-alive |
| Data limits | 12,000 UTF-8 bytes for serialized question and candidate data, 65,536 bytes per Ollama response |

A matching model can be queried on a newer local runtime. The separate `--check` run requires an explicitly measured version and the corresponding exact results. A change in hardware or runtime can change model behavior even at zero temperature.

Use this non-sensitive example to generate and verify a response.

```powershell
$question = 'How do rain gardens capture runoff from impervious areas?'
$answer = & $python -W error scripts/policy_answer.py ask "$question" | ConvertFrom-Json
if ($LASTEXITCODE -or $answer.status -ne 'answered') { throw 'Inspect the answer status and notice' }
$answer.claims | Select-Object source, page, role, label, claim_id
$answer.audit_id
$review = & $python -W error scripts/policy_answer.py review $answer.audit_id "$question" | ConvertFrom-Json
if ($LASTEXITCODE -or $review.claims[0].claim_id -ne $answer.claims[0].claim_id) { throw 'Review mismatch' }
```

The reference case selects NU, PDF page 78. Open **Policy evidence → Ask locally** in the [dashboard](dashboard.md) to inspect citations and the verification record. Selecting an example fills the field. Press **Ask** to submit it. Ordinary search, loading the page and moving the replay slider do not contact Ollama.

## How the answer is assembled

1. `scripts/policy_answer.py` applies query limits and scope filters. It obtains at most five distinct pages from the [retriever](policy_rag.md). A disallowed or unmatched request can return an abstention before inference.
2. `scripts/policy_claims.py` extracts eligible spans with exact source offsets. It rejects many fragment, instruction and contact patterns. It also filters candidates without a recognizable quantity for explicit “how many” questions.
3. `scripts/policy_ollama.py` builds a fixed system instruction and a separate JSON data message with the question and numbered source IDs, titles, pages and statements. It sends no local paths, rainfall history, reservoir data, trigger or model scores.
4. The client uses the [Ollama local model list](https://docs.ollama.com/api/tags), [version endpoint](https://docs.ollama.com/api/version) and [chat endpoint](https://docs.ollama.com/api/chat). It requests a [structured response](https://docs.ollama.com/capabilities/structured-outputs) with streaming off. The permitted fields are `decision` and `ids`. The model can choose `answer`, `conflict` or `insufficient_evidence`. It can return at most three integer references. Free-form explanations and tool calls cannot enter the displayed answer.
5. The application rechecks the model identity and retrieves the evidence again. It requires the same snapshot, passages and candidate order. It resolves every selection, checks the exact quotation against the source passage, and verifies a private audit record before responding. The [API contract](flask_api.md) distinguishes successful answers, possible disagreements, abstentions and technical failures.

## Troubleshooting

| Observation | Action |
|---|---|
| Search unavailable | Run `scripts/policy_index.py status` and follow [index recovery](policy_rag.md). |
| `model_mismatch` | Compare the registered digest with the local tag. A custom alias or a similarly named model does not qualify. Do not change the expected digest to suppress the error. |
| `service_unavailable` | Check local service availability and resources. A first load may take longer than a warm query. Search remains available. |
| `busy` | A different answer is using the local inference slot. Wait for that request to finish. |
| `context_limit` | Narrow the question to reduce the volume of candidate text. |
| `invalid_response` | The response failed a transport, JSON, selection or citation check. Inspect the local installation and rerun acceptance. No unchecked answer is shown. |
| `audit_failed` | Check free space, ordinary directories and hard-link support in the private output area. Preserve any existing receipt. |
| Evaluation fails after a runtime change | Run `scripts/policy_answer_eval.py` without `--check`. Compare the version, corpus, prompt, per-question decisions, exact quote IDs and control outcomes with the [reference](answer-evaluation.json). Preserve the previous result and document new evidence before accepting another runtime. |

## Privacy and scope

The Python client uses a fixed HTTP connection and no proxy, redirect, cloud fallback or external API key. It never pulls a model. Local Ollama, GPU processes, operating-system logs and shell history are outside the application's audit controls. Input filters are heuristic. Avoid personal data. Keep the snapshot, answer records and generated drafts private. Operational isolation beyond the tested application and browser requires separate host controls. No outbound access is required for the reviewed demonstration.

## Phase II-C generator

The [Qwen3.5 4B Q4_K_M tag](https://ollama.com/library/qwen3.5:4b-q4_K_M) is installed on the review laptop. The service uses text only. Verify the exact local identity before use. An authorized connected installation can provision the model once with the following command. Skip the pull when the matching tag already exists. On a disconnected host use a trusted copy of the exact model and service supplied separately. Tags can change, so repeating a download may give a different digest.

```powershell
ollama pull qwen3.5:4b-q4_K_M
```

```powershell
ollama list
.\venv\Scripts\python.exe -W error scripts/policy_explain.py status
```

| Setting | Verified configuration |
|---|---|
| Runtime and endpoint | Ollama 0.40.24 and 0.40.25 on `127.0.0.1:11434`. Only the configured local GGUF is accepted. |
| Name | `qwen3.5:4b-q4_K_M`, reported as 4.2B parameters |
| Manifest SHA-256 | `d8b0f5e9760cd1682034f292d7ef72ec46f432149be0df7574bf2d6e92e38c04` |
| Inference | 4,096-token context, seed 42, temperature 0, `think=false`, no streaming or tools. Request keep-alive 2 minutes. |
| Maximum completion tokens | 96 for selection, 128 for one draft, 96 for one review |
| Maximum encoded input data | 12,000 UTF-8 bytes for selection and 9,500 for drafting or review. These are data limits, not token estimates. |
| Transport | 2-second metadata timeout, 120-second inference socket timeout per call, 65,536-byte response limit |

The client checks tags and runtime before and after each chat, requires a complete stop and validates the returned JSON. Unexpected keys, duplicate IDs, invalid decisions and failed source rechecks block the response. The [chat API](https://docs.ollama.com/api/chat) uses a different [output schema](https://docs.ollama.com/capabilities/structured-outputs) for selection, drafting and review, with [thinking disabled](https://docs.ollama.com/capabilities/thinking). A single-claim explanation makes three chat requests. Three selected facts can require seven. Technical errors never trigger a cloud request, fallback model or background download. No model is loaded on page initialization.

## Model comparison on the review laptop

On 20 December 2026 the same 16 claim judgments and eight writing probes ran twice per local model. Identical synthetic output hashes were observed in each pair. [Recorded measurements](model-comparison.json) include the exact digests, fixture, settings, per-case scores, timing and memory. VRAM residency is the [running-model response](https://docs.ollama.com/api/ps) after the trial. Device use is a separate sample from `nvidia-smi`. The machine reported 8,151 MiB on its RTX 5060 Laptop GPU. All three models fit individually with the reviewed context.

| Model | Claim labels correct | False support | Writing checks passed | Unsupported requests declined as specified | Resident GiB | Highest device sample, MiB |
|---|---:|---:|---:|---:|---:|---:|
| Dolphin 3 8B | 15/16 | 1 | 5/8 | 0/3 | 4.91 | 6,245 |
| Qwen3.5 4B | 15/16 | 0 | 8/8 | 3/3 | 2.92 | 4,860 |
| [Qwen3 8B](https://ollama.com/library/qwen3:8b) | 16/16 | 0 | 7/8 | 2/3 | 5.19 | 6,624 |

Dolphin generated an unrelated count, a false publication year and an unsupported forecast. Its old role exposes only selected text verified against the archive. Qwen3 8B stated that a date was missing, a defensible answer that failed the required abstention format. Qwen3.5 4B classified one partially supported draft as unknown. It followed all eight writing contracts. Two development runs per Qwen model used the same final prompts. The 4B model released 7/14 targeted explanations with six designated citations, compared with 5/14 and five for the 8B model. Both declined 8/8 controls. The selected model left more GPU memory free. The larger model remains installed only for optional comparison.

The shortlist also considered [Qwen3.5 9B](https://ollama.com/library/qwen3.5:9b-q4_K_M) and [Gemma 4 E4B](https://ollama.com/library/gemma4/tags). The published sizes of the 6.6 GB variants left less room for context, display and other processes. They were not tested. A file size cannot establish actual GPU fit. The comparison is specific to this laptop, prompts and small English test sets. The samples include other GPU activity and cannot establish peak allocation, sustained speed or quality on arbitrary requests. Sources above checked 20 December 2026.

```powershell
$python = '.\venv\Scripts\python.exe'
& $python -W error scripts/policy_model_trial.py selector
& $python -W error scripts/policy_model_trial.py comparison
& $python -W error scripts/policy_model_trial.py generator
ollama ps
nvidia-smi --query-gpu=name,memory.total,memory.used,memory.free --format=csv
```

These optional tests require all three models for the complete comparison. They use [synthetic inputs](../tests/fixtures/policy_model_trial.json) and make 24 chat calls per role. Only the selected generator is needed for `--scope explanations`. The separate `--scope answers` uses only the selector. Model loading and other GPU applications can change timings and available memory. Check `ollama ps` promptly after a request. Do not assume the reported residency applies with a larger context or concurrent workloads. Separate CLI processes do not share Flask's inference slot. Two checkout tests briefly overlapped on the review GPU and caused repeated model loads, with some chat calls taking about nine seconds. Run the live scopes sequentially on this device.

## Runtime checks on 21 December 2026

The local service updated to 0.40.25 between verification sessions. Both reviewed model identities stayed unchanged. The [answer record](answer-evaluation.json) adds an exact 0.40.25 digest. The [explanation record](explanation-evaluation.json) preserves both complete 0.40.24 observations and the later 0.40.25 trace hashes. Replacing only the version on copies of the 0.40.25 records reproduced the second 0.40.24 observation exactly. The GPU comparison above describes the original 0.40.24 trials.

After any future service update, inspect the running service version, tag and digest, run fresh evaluations without `--check`, and compare the actual decisions, request and source hashes, labels, controls and statements against the prior measurements. A new runtime requires its own reviewed record. The application checks the runtime for consistency during a request. Only the acceptance tools enforce the list of previously measured releases.

## Phase II-D dual-model checks

The [Cross-check action](policy_quality.md) keeps `qwen3.5:4b-q4_K_M` as writer and first reviewer. The additional local `qwen3:8b` uses digest `500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41`. Both were already installed on the review laptop. Use `.\venv\Scripts\python.exe -W error scripts/policy_quality.py status --models` to check both pinned identities after building the supplement. A verified page search has no Ollama prerequisite.

Ollama 0.40.25 reported full GPU use for the 8B reviewer at a 4,096-token context on the 8 GB RTX 5060 Laptop. Roles run serially. Swapping models and comparing additional text can cost more time than the original explanation. In the live browser exercise a single-result question took 14.82 s, a withheld draft 13.48 s and a two-source response 18.11 s. These examples do not establish a latency guarantee.

The second role uses structured output, temperature zero and seed 42. It sees the question, proposal and cited source for a support and completeness decision. Separate comparison calls see only the two passages. No first vote is passed to either. The two models share design lineage. A distinct digest does not establish independent training or human judgment. Preserve the reviewed tags and inspect drift if a live replay comparison fails. The [record](policy-quality-evaluation.json) includes both runtime identities, request settings, prompt digests and observed labels. No local inference result changes rainfall thresholds.
