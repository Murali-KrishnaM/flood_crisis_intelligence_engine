# Local policy answers with Ollama

Phase II-B adds **Ask locally** to the policy panel. A model selects and orders quotations from the existing page search. CIE supplies the display text from the verified index. The model has no route to change a score, choose a file, invoke a tool or issue a current warning. Use this feature for document research. [Claim verification](claim_verification.md) defines exactly what the quotation label means.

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

The Python client uses a fixed HTTP connection and no proxy, redirect, cloud fallback or external API key. It never pulls a model. Local Ollama, GPU processes, operating-system logs and shell history are outside the application's audit controls. Input filters are heuristic. Avoid personal data. Keep both the snapshot and answer records private. Operational isolation beyond the tested application and browser requires separate host controls. No outbound access is required for the reviewed demonstration.
