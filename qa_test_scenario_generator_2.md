# QA Test Scenario Generator — MVP Spec & Design Canvas

> Working canvas to refine requirements, architecture, and MVP plan. Local-first, modular, and practical for real-world QA.

---

## 0) Purpose & Approach

**Goal:** Ingest product/design artifacts, extract actionable requirements, and generate a comprehensive, reviewable test plan (scenarios → test cases), with exports for common QA tools.

**LLM stance:** Prefer **locally hosted, quantized models via MLX** to minimize per-token costs. Full offline is not a hard requirement; we optimize for cost and control. The design remains runtime-agnostic so we can swap backends later (e.g., add grammar-constrained node with llama.cpp for strict JSON if needed).

**Users:** QA/Engineers (primary), PMs (secondary).

**Non-goals (MVP):** Executing tests; true OpenAPI contract enforcement; repo diff awareness; flaky-test diagnosis.

---

## 1. MVP Requirements & Scope

**Objectives (v0):**

- Turn a single Google Doc PRD/spec into a structured requirements set and a reviewable test plan.
- Generate test cases that include both **success** and **error** outcomes per AC when applicable.
- Validate coverage with deterministic gates; surface gaps and low-confidence items.
- Export artifacts for downstream QA workflows (**JSON only for MVP**).

**In Scope (MVP):**

- Google Docs ingestion → normalized text.
- Requirements extraction (LLM-assisted) → feature blocks with confidence.
- Scenario-driven test generation (LLM) → minimal JSON schema (`test_cases`).
- Rule-based validation & gap hints; human-in-the-loop edits.
- Exports: **JSON only (MVP)**.

**Out of Scope (MVP):**

- Code-diff awareness; OpenAPI/GraphQL contract enforcement; test execution.
- Multi-source ingestion beyond Google Docs (Jira/Confluence/Figma) — deferred.
- Full UI beyond CLI (a lightweight UI may follow).

**Operating Constraints:**

- Local-first MLX models (quantized); low temperature; schema-validated with **≤1 repair retry**.
- Deterministic IDs/priorities assigned by the app after parsing (not by the LLM).
- Keep prompts concise and consistent with schemas; chunk long docs.
- **Prescriptive MVP input (strict):** the Google Doc **must** include a section titled *Acceptance Criteria* with list items formatted exactly `AC-###: <text>` (e.g., `AC-001: Users must provide a US ZIP when saving a card`). **No lenient or auto-numbering mode in MVP** — missing/invalid ACs are a hard error.

**Success Criteria:**

- ≥95% of runs produce schema-valid JSON on first try or via ≤1 repair.
- All ACs have at least one **success** and one **error** test case where applicable (see reviewer checks in §2.4).
- Artifacts are consumable by QA (JSON) and export without manual editing.

---

## 2) High-Level Architecture

**Modules (M#)**

- **M1 Doc Ingestion** → plaintext/markdown
- **M2 Requirement Extraction** → structured requirements JSON (+ confidence)
- **M3 Scenario/Test Generation (LLM)** → structured test cases
- **M4 Reviewer / Auditor** → lightweight checks, audit suggestions, optional bounded loop
- **M5 Export/Integration** → **JSON (MVP)**; APIs/CLI

**Runtime**

- Default: MLX-based LLM with a heuristic adapter (prefix + stop + schema validation + ≤1 repair retry).
- Swappable backend via a `StructuredOutputBackend` interface.

### 2.1 Doc Ingestion (Google Docs)

**Purpose — why this matters in MVP:**

- Reduce noise & tokens so extraction prompts are smaller and on-topic.
- Provide deterministic structure (headings/lists) for predictable parsing.
- Support chunking by headings to stay within context limits.

**MVP Input Specification (strict & simple):**

- **Required section:** A top-level heading named **“Acceptance Criteria”** (case-insensitive).
- **Required item format:** Each criterion is a bullet or numbered list item with an ID and text using pattern `AC-###: <criterion text>` (three digits, leading zeros allowed).
- **Failure policy:** If the section is missing, any item is malformed, IDs are duplicated, or the list is empty → ingestion **fails** with a clear error listing offending lines. There is **no lenient or auto-numbering path** in MVP.
- **Out of scope (MVP):** Parsing a *Scenarios* section; scenario IDs, if any, are supplied later.

**Inputs:**

- Google Doc ID/URL (+ OAuth config).

**Outputs (contract):** see **§3.1 Ingestion Artifact**.

**Operation (minimal preprocessing):**

1. **Export** Google Doc → plaintext/markdown.
2. **Normalize** headings/lists; collapse whitespace; keep order.
3. **Locate AC section** by heading match; error if missing.
4. **Parse AC items** by strict regex for `AC-###: <text>`; de-duplicate IDs; produce `acceptance_criteria[]`.
5. **Stats & provenance** (title, revision, token/section counts).



**Contract notes:**

- Deterministic: same doc → same parsed ACs.
- Non-destructive: preserve content semantics; minimal normalization only.



### 2.2 Requirement Extraction

**Purpose**: Identify functional requirements, ACs, and edge cases grouped by feature; assign confidence.

**Inputs**: **DocIngest (3.1)** artifact and project metadata.

**Outputs**: see **§3.2 Requirements Collection**.

**Operation**:

- Preprocess: split by headers/bullets.
- LLM pass (or regex + LLM) to extract feature blocks.
- Confidence heuristic + optional LLM self-rating.

**Contract notes**:

- Output must validate against §3.2 schema (with `ac_refs` optional in MVP).
- Do **not** re-parse or rewrite ACs; the AC list from ingestion is canonical.
- Ambiguous items → lower confidence.

**Decisions (MVP):**

- **ACs kept separate from requirements:** ACs remain a top-level canonical list from ingestion; Requirement Extraction produces *additional* requirements/edge cases and may reference ACs via `ac_refs`. This preserves provenance and simplifies coverage.

**Observability (MVP logging):**

- For each LLM call: record `run_id`, prompt hash, model name, params (temp/top\_p), token counts, output (raw), validation result, and any repair attempts. Write to newline-delimited JSON under `out/{artifact_id}/runs/`. Retain last N runs per artifact.

### 2.3 Scenario/Test Generation (LLM)

**Purpose**: Generate concise, executable test cases from Acceptance Criteria.

**Inputs (MVP)**: `acceptance_criteria[]` from ingestion; project metadata. *(Requirement Extraction §2.2 may be skipped in MVP; include as optional context if available.)*

**Outputs**: see **§3.3 Test Cases (v0)**.

**Operation (MVP — per-AC batching):**

- Treat each **Acceptance Criterion** as a mini-scenario; use the **AC ID** as `scenario_id`.
- For **each AC** *(batch\_size = 1)*:
  - Prompt the model to produce **up to 2 test cases** (prefer **one** "success" and **one** "error" when applicable). *(MVP cap; not configurable).*
  - Generation controls: assistant prefix `{"test_cases":[`, stop `]}`, `temperature≈0.1`.
  - Validate against schema; on failure perform **1 repair retry**, else fail with a machine‑readable error.
- Aggregate all `test_cases` across ACs; drop **exact duplicates** (hash of normalized `steps` + `expected_outcome`).

**Contract notes:**

- Do **not** invent scenario IDs; use the **AC ID** string for `scenario_id`.
- Steps must be imperative and verifiable; include `data` only when inputs are required.
- IDs/priorities are assigned later by the app (not by the LLM) in MVP.

**Decisions (MVP):**

- **Batching:** **Per‑AC** *(one call per AC)*. An "all‑at‑once" strategy is **out of scope** for MVP.
- **Max cases per AC:** **2** *(fixed for MVP; not configurable). Will reassess post‑MVP.*

## 2.4 Reviewer / Auditor

> **Keep it lightweight.** This stage reviews the generated test cases and offers minimal, actionable feedback. No complex rules, no mutation; just signal for 2.3 to optionally regenerate.

### Inputs

- **DocIngest (3.1)**
- **CaseGen v0 (3.3)** aggregated across ACs

### Outputs

- \`\` with:
  - `ok`: boolean → `false` only if (a) schema invalid **or** (b) any AC has **zero** cases.
  - `findings[]`: compact list of `{code, message, context}`.
  - optional `audit.suggested_tests[]`: `{scenario_id, expected_outcome, steps[], rationale}` (≤1 per affected AC).

### Checks (minimal)

1. **Schema** — Validate `CaseGen v0` against §3.3.\
   *Finding:* `CASE_SCHEMA_INVALID` (blocks; sets `ok=false`).
2. **Coverage** — Every AC in `DocIngest` has **≥1** case.\
   *Finding:* `COVERAGE_MISSING` (one per AC; blocks; sets `ok=false`).
3. **Polarity (advisory)** — If an AC has only success **or** only error cases, flag it.\
   *Finding:* `COVERAGE_NEEDS_POLARITY` (advisory; does **not** change `ok`).

### Auditor Suggestions - required

For each `COVERAGE_MISSING` or `COVERAGE_NEEDS_POLARITY` finding, propose **at most one** concise test under `audit.suggested_tests[]`:

- Fields: `{scenario_id, expected_outcome, steps[2..6], rationale}`.
- Must respect the **≤2 cases per AC** cap. Node **2.3** decides which existing case to drop if a replacement is needed.

### Bounded loop - required

- Flow: **2.3 Generate → 2.4 Review**, feed `audit.suggested_tests` back to 2.3 as `AUDIT_FEEDBACK` → repeat.
- Cap: \`\`. Break early if `ok=true` or no suggestions.

### Example `validation.json` (minimal)

```json
{
  "ok": false,
  "findings": [
    {"code": "COVERAGE_MISSING", "message": "No test cases found for AC.", "context": {"scenario_id": "AC-008"}},
    {"code": "COVERAGE_NEEDS_POLARITY", "message": "Missing either a 'success' or an 'error' case for AC.", "context": {"scenario_id": "AC-007", "has_success": true, "has_error": false}}
  ],
  "audit": {
    "suggested_tests": [
      {"scenario_id": "AC-008", "expected_outcome": "success", "steps": ["Open Add Card", "Enter valid ZIP 94105", "Click Save; expect 201"], "rationale": "Cover uncovered AC"},
      {"scenario_id": "AC-007", "expected_outcome": "error", "steps": ["Open Add Card", "Leave ZIP empty", "Click Save; expect 400 with ZIP required"], "rationale": "Provide missing polarity"}
    ]
  }
}
```

### 2.5 Export/Integration

**Purpose**: Serialize artifacts for QA consumption **in JSON only** for the MVP.

**Inputs**: Test cases, coverage, validation metadata.

**Outputs**: JSON only (no CSV/Gherkin/text in MVP).

- `out/<artifact_id>/test_cases.json`
- `out/<artifact_id>/coverage.json`
- `out/<artifact_id>/validation.json`

**Operation**:

- Write the canonical JSON files above under `out/<artifact_id>/`. Print a one‑line summary to stdout.
- No adapters in MVP; Gherkin/Cucumber/text exporters are **post‑MVP** plugins.

---

## 3) Data Contracts

> All components must reference these contracts; avoid redefining schemas elsewhere. Minor optional fields may be added post-MVP with backward-compatible defaults.

### 3.1 Ingestion Artifact (DocIngest)

```json
{
  "doc_id": "<google_id>",
  "title": "<doc title>",
  "revision": "<hash or etag>",
  "text": "<normalized plain text>",
  "sections": [
    {"id":"S-AC","heading":"Acceptance Criteria","body":"..."}
  ],
  "acceptance_criteria": [
    {"id":"AC-001","text":"US ZIP is required when saving a card"}
  ],
  "stats": {"tokens": 5320, "sections": 1}
}
```

**Notes:**

- **Mandatory:** `acceptance_criteria` (strict format `AC-###: <text>` in source).
- `sections` retain order; IDs are stable for a given revision.

### 3.2 Requirements Collection (ReqExtract)

```json
{
  "project": "payments",
  "artifact_id": "PRD-123",
  "items": [
    {
      "feature": "Password Reset",
      "requirements": ["User receives a reset link via email", "Reset link expires after 24h"],
      "edge_cases": ["Expired link handling", "Rate limit multiple requests"],
      "confidence": "medium",
      "ac_refs": ["AC-002"]
    }
  ]
}
```

**Notes:**

- `confidence`: "low" | "medium" | "high".
- `ac_refs` optional; reference AC IDs only (do not duplicate AC text).

### 3.3 Test Cases (CaseGen v0)

```json
{
  "type": "object",
  "required": ["test_cases"],
  "additionalProperties": false,
  "properties": {
    "test_cases": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["scenario_id", "expected_outcome", "steps"],
        "additionalProperties": false,
        "properties": {
          "scenario_id": { "type": "string", "pattern": "^AC-\\d{3}$" },
          "expected_outcome": { "type": "string", "enum": ["success", "error"] },
          "steps": { "type": "array", "minItems": 1, "items": { "type": "string", "minLength": 1 } },
          "data": { "type": ["object", "null"] },
          "tags": { "type": "array", "items": { "type": "string", "minLength": 1 }, "uniqueItems": true }
        }
      }
    }
  }
}
```

**Example instance:**

```json
{
  "test_cases": [
    {
      "scenario_id": "AC-001",
      "expected_outcome": "success",
      "steps": [
        "Open Add Card form",
        "Enter ZIP 94105",
        "Click Save; expect 201 and card appears"
      ],
      "data": {"zip": "94105"},
      "tags": ["payments", "e2e"]
    }
  ]
}
```

### 3.4 Coverage Report

```json
{
  "summary": {
    "total_acs": 12,
    "covered": 11,
    "coverage_pct": 91.67,
    "needs_polarity_count": 4,
    "total_cases_visible": 19,
    "invalid_case_count": 0
  },
  "per_ac": [
    {"scenario_id": "AC-001", "case_count": 2, "has_success": true, "has_error": true, "status": "ok"},
    {"scenario_id": "AC-007", "case_count": 1, "has_success": true, "has_error": false, "status": "needs_polarity"}
  ],
  "needs_polarity": ["AC-007"],
  "uncovered": ["AC-012"]
}
```

### 3.5 Validation Result

```json
{
  "ok": false,
  "findings": [
    {"code": "AC_SECTION_MISSING", "message": "Acceptance Criteria section not found in source document."},
    {"code": "AC_FORMAT_INVALID", "message": "One or more AC items do not match required pattern 'AC-###: <text>'.", "context": {"lines": [42]}},
    {"code": "COVERAGE_NEEDS_POLARITY", "message": "Missing either a 'success' or an 'error' case for AC.", "context": {"scenario_id":"AC-007", "has_success": true, "has_error": false}}
  ],
  "audit": {
    "suggested_tests": [
      {"scenario_id": "AC-007", "expected_outcome": "error", "steps": ["Open Add Card form", "Leave ZIP empty", "Click Save; expect 400 and validation message for ZIP"], "rationale": "Provide missing polarity to satisfy reviewer checks"}
    ]
  }
}
```

**Finding codes (initial set):**

- `AC_SECTION_MISSING`
- `AC_FORMAT_INVALID`
- `AC_DUPLICATE_ID`
- `CASE_SCHEMA_INVALID`
- `CASE_INVALID_SCENARIO_REF`
- `COVERAGE_MISSING`
- `COVERAGE_NEEDS_POLARITY`

### 3.6 Export Artifacts (MVP)

```json
{
  "files": [
    {"path": "out/<artifact_id>/test_cases.json", "type": "application/json"},
    {"path": "out/<artifact_id>/coverage.json",   "type": "application/json"},
    {"path": "out/<artifact_id>/validation.json", "type": "application/json"}
  ]
}
```

**Notes:**

- JSON is the required export for MVP. CSV/Gherkin may be added post‑MVP with separate sub‑contracts.

---

## 4) Agents & Graph - LangGraph Implementation

### Agent Nodes (type, I/O)

- **M2 Extract** — in: DocIngest → out: **ReqExtract (§3.2)**
- **M3 Generate** — in: DocIngest (+ ReqExtract optional) → out: **CaseGen v0 (§3.3)**
- **M4 Review** — in: DocIngest + CaseGen → out: **coverage (§3.4)**, **validation (§3.5)**

### Node mapping (IDs & handlers)

| Module                          | Node ID    | Implemented in               | Handler         | In → Out                                                             |
| ------------------------------- | ---------- | ---------------------------- | --------------- | -------------------------------------------------------------------- |
| **M1 Doc Ingestion**            | `ingest`   | **function (non‑LangGraph)** | `ingest_fn()`   | Google Doc → **DocIngest (§3.1)**                                    |
| **M2 Requirement Extraction**   | `extract`  | **LangGraph agent**          | `ExtractAgent`  | DocIngest → **ReqExtract (§3.2)**                                    |
| **M3 Scenario/Test Generation** | `generate` | **LangGraph agent**          | `GenerateAgent` | DocIngest (+ReqExtract?) (+AUDIT\_FEEDBACK?) → **CaseGen v0 (§3.3)** |
| **M4 Reviewer / Auditor**       | `review`   | **LangGraph agent**          | `ReviewAgent`   | DocIngest + CaseGen → **coverage (§3.4)** + **validation (§3.5)**    |
| **M5 Export/Integration**       | `export`   | **function (non‑LangGraph)** | `export_fn()`   | CaseGen + coverage + validation → **files (§3.6)**                   |

Modules M1 and M5 are not implemented in LangGraph.

### Flow contracts (edges & guards)

- **START → M1 Ingest (function)** → emits `doc_ingest` (§3.1). If ingestion emits blocking findings (`AC_SECTION_MISSING`, `AC_FORMAT_INVALID`, `AC_DUPLICATE_ID`), **STOP** (no agents run).
- **M1 → M2 Extract (agent, optional)** when `enable_extract=true`. In: `doc_ingest`. Out: `req_extract` (§3.2).
- **M1/M2 → M3 Generate (agent)**. In: `doc_ingest` + `req_extract?` + `audit_feedback?`. Out: `test_cases` (§3.3).
- **M3 → M4 Review (agent)**. In: `doc_ingest` + `test_cases`. Out: `coverage` (§3.4) + `validation` (§3.5).
  - **Guard A (loop):** if `validation.ok == false` **AND** `audit.suggested_tests.length > 0` **AND** `iter < 3` → set `audit_feedback = audit.suggested_tests` and **go to M3**.
  - **Guard B (exit):** otherwise **go to M5 Export (function)**.
- **M4 → M5 Export (function)**. In: `test_cases`, `coverage`, `validation`. Out: files (§3.6).

### State & messages

- **State keys**: `doc_ingest`, `req_extract?`, `test_cases`, `validation`, `coverage`, `iter`.
- **Signal → Generator**: `AUDIT_FEEDBACK = validation.audit.suggested_tests` (§3.5).
- **Caps/exit**: Generator enforces **≤2 cases/AC**; orchestrator stops at \`\` or when `validation.ok` or no suggestions.

### Orchestration (minimal)

```python
iter = 0
state = {"audit_feedback": None}
run(M1_ingest)
if ingest_has_blocking_findings():
    return export_empty_with_findings()
if enable_extract:
    run(M2_extract)
run(M3_generate, inputs=[doc_ingest, req_extract?, state.audit_feedback])
while iter < 3:
    run(M4_review, inputs=[doc_ingest, test_cases])
    if validation.ok or len(audit.suggested_tests) == 0:
        break
    state.audit_feedback = audit.suggested_tests
    run(M3_generate, inputs=[doc_ingest, req_extract?, state.audit_feedback])
    iter += 1
run(M4_review, inputs=[doc_ingest, test_cases])  # final
run(M5_export, inputs=[test_cases, coverage, validation])
```

## 5) Prompts (initial drafts)

### 5.1 Extraction (Requirements)

**System**

```
You are an experienced QA analyst. Output ONLY JSON that matches the schema. No prose.
```

**User**

```
Analyze the following product document and extract functional requirements, acceptance criteria, and obvious edge cases. Group them by feature. Assign a confidence level per feature based on clarity and specificity.

SCHEMA:
{"type":"object","required":["project","artifact_id","items"],"additionalProperties":false,"properties":{"project":{"type":"string"},"artifact_id":{"type":"string"},"items":{"type":"array","items":{"type":"object","required":["feature","requirements","edge_cases","confidence"],"properties":{"feature":{"type":"string"},"requirements":{"type":"array","items":{"type":"string"}},"edge_cases":{"type":"array","items":{"type":"string"}},"confidence":{"type":"string","enum":["low","medium","high"]}}}}}}

DOCUMENT:
{doc_text}

Return ONLY JSON.
```

**Optional few-shot example (use sparingly):**

```json
{"project":"payments","artifact_id":"PRD-123","items":[{"feature":"Password Reset","requirements":["User receives a reset link via email","Reset link expires after 24h"],"edge_cases":["Expired link handling","Rate limit multiple requests"],"confidence":"medium","ac_refs":["AC-002"]}]}
```

**Adapter controls (runtime):**

- Assistant prefix: `{"project":"{project}","artifact_id":"{artifact_id}","items":[`
- Stop sequence: `]}`
- Sampling: `temperature=0.1`, `top_p≈0.85`

### 5.2 Generation (Test Cases)

**System**

```
You are an experienced QA analyst. Output ONLY one JSON object matching the schema. No explanations or markdown.
```

**User**

```
Expand the single acceptance criterion into concrete, executable test cases. Prefer one "success" and one "error" when applicable. Do NOT invent new scenario IDs.

PROJECT: {project}
ACCEPTANCE CRITERION (exact text for {ac_id}):
{ac_text}
SCENARIO_ID (use exactly):
{ac_id}
AUDIT_FEEDBACK (optional; incorporate if present):
{audit_feedback_json}

SCHEMA:
{"type":"object","required":["test_cases"],"additionalProperties":false,"properties":{"test_cases":{"type":"array","items":{"type":"object","required":["scenario_id","expected_outcome","steps"],"additionalProperties":false,"properties":{"scenario_id":{"type":"string","pattern":"^AC-\d{3}$"},"expected_outcome":{"type":"string","enum":["success","error"]},"steps":{"type":"array","minItems":1,"items":{"type":"string","minLength":1}},"data":{"type":["object","null"]},"tags":{"type":"array","items":{"type":"string","minLength":1},"uniqueItems":true}}}}}}

**CONSTRAINTS (must follow):**
1) **Case cap:** ≤2 test cases for `{ac_id}`. **Do NOT exceed**; if adding from AUDIT_FEEDBACK would exceed, **replace** a lower-signal/duplicate.
2) **Steps:** 2–6 items; **imperative verbs**; **final step includes an explicit `expect ...` clause**.
3) **Output:** **Return ONE JSON object only** matching the schema—**no prose, no markdown/code fences**.

Return ONLY JSON. Example:
{"test_cases":[{"scenario_id":"AC-001","expected_outcome":"success","steps":["Open Add Card","Enter ZIP 94105","Click Save; expect 201 and card appears"],"data":{"zip":"94105"},"tags":["payments","e2e"]}]}
```

**Adapter controls (runtime):**

- Assistant prefix: `{"test_cases":[`
- Stop sequence: `]}`
- Sampling: `temperature=0.1`, `top_p≈0.85`
- **Context policy:** Pass only `{ac_text}` for the current `{ac_id}` (and optional `AUDIT_FEEDBACK`). Do not include unrelated document content.

---

### 5.3 Auditor (Review) — LLM

**System**

```
You are a meticulous QA test plan auditor. Critique for coverage, polarity, and step clarity. Output ONLY JSON per the AUDIT schema.
```

**User**

```
Review the generated test cases against the acceptance criteria. Identify polarity gaps, missing coverage, and unclear steps. Propose at most ONE missing test per affected AC. Keep within the cap of 2 cases per AC.

INPUTS:
- ACCEPTANCE CRITERIA: {acceptance_criteria_str}
- TEST CASES: {test_cases_json}
- PRIOR FINDINGS: {validation_findings_json}

AUDIT SCHEMA:
{"type":"object","required":["suggested_tests"],"additionalProperties":false,"properties":{"suggested_tests":{"type":"array","items":{"type":"object","required":["scenario_id","expected_outcome","steps","rationale"],"properties":{"scenario_id":{"type":"string","pattern":"^AC-\d{3}$"},"expected_outcome":{"type":"string","enum":["success","error"]},"steps":{"type":"array","minItems":2,"maxItems":6,"items":{"type":"string","minLength":1}},"rationale":{"type":"string"}}}}}}

Return ONLY JSON.
```

**Few-shot example (include once at end of prompt):**

```json
{"suggested_tests":[{"scenario_id":"AC-007","expected_outcome":"error","steps":["Open Add Card","Leave ZIP empty","Click Save; expect 400 \"ZIP required\""],"rationale":"Provide missing polarity"}]}
```

**Adapter controls (runtime):**

- Assistant prefix: `{"suggested_tests":[`
- Stop sequence: `]}`
- Sampling: `temperature=0.1`, `top_p≈0.85`

---









## 6) Interfaces (MVP CLI)

### Single entrypoint

`qa plan --doc <doc_id_or_url> --project <name> --artifact-id <id> [options]`

**Runs:** M1 → (M2 if `--enable-extract`) → M3 ⇄ M4 (≤3) → M5

**Required flags:** `--doc`, `--project`, `--artifact-id`

**Common options:**

- `--out <dir>` (default: `./out`)
- `--enable-extract` (default: off)
- `--max-audit-iters <n>` (default: `3`); `--no-audit` to disable loop
- `--model <mlx_model_name>` `--temperature 0.1` `--top-p 0.85` `--retries 1`
- `--prefix <json_prefix>` `--stop <json_suffix>` (adapter overrides)

**Outputs:** `out/<artifact_id>/{test_cases.json,coverage.json,validation.json}`

**Exit codes:** `0` success · `1` blocking validation/ingest failure · `2` usage/I/O error

**Examples:**

- `qa plan --doc 1A2B3C... --project payments --artifact-id PRD-123`
- `qa plan --doc https://docs.google.com/... --project payments --artifact-id PRD-123 --enable-extract --max-audit-iters 3`

## 7) Roadmap (post-MVP)

Roadmap (post-MVP)

- **Sources:** Jira/Confluence APIs; Figma OCR
- **Delta tests:** add git-diff–aware pass (DiffIngestor → ImpactAnalyzer → DeltaTestSynthesizer)
- **Contracts:** OpenAPI/GraphQL checks; status codes/field validation
- **Artifacts:** Playwright/PyTest file scaffolds
- **Observability:** tracing + run logs; eval harness with gold tasks

---

