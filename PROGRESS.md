# QA Test Scenario Generator - Progress Tracker

## Key Reference Documents
- **Design Spec**: `qa_test_scenario_generator_2.md` - Complete MVP specification with data contracts, architecture, and prompts
- **TDD Principles**: `TDD_principles.md` - Red-Green-Refactor cycle, test-first development approach

## Development Approach
Following **Test-Driven Development (TDD)**:
- **Red**: Write failing test first
- **Green**: Minimal code to pass
- **Refactor**: Clean up while keeping tests green
- Focus areas: Document parsing edge cases, LLM response validation, data transformation accuracy, export format correctness, error handling paths

## 🚨 Session Reminders
**COMMIT FREQUENTLY**: Check in working code after each TDD cycle - don't lose progress!
**PRIMARY DIRECTIVES**: 
1. **Simple** - Minimal, focused implementation
2. **Decoupled** - Dependency injection, interfaces 
3. **Testable** - Mock externals, test business logic independently

## Project Overview
Building an MVP QA Test Scenario Generator that converts Google Docs PRDs into structured test cases using local MLX models. The system follows a modular architecture with 5 main components:

- **M1**: Document Ingestion (Google Docs → structured data)
- **M2**: Requirements Extraction (LLM-assisted feature identification)  
- **M3**: Test Case Generation (LLM generates test scenarios)
- **M4**: Review/Auditor (validation & coverage checks)
- **M5**: Export (JSON output for QA tools)

## Architecture Status

### ✅ Completed (from git history)
- **Project Structure**: Full module layout created (ingestion, extraction, generation, review, export)
- **Data Contracts**: Core schemas implemented in `src/qa_generator/contracts/schemas.py`
- **Document Ingestion**: Basic implementation exists in `src/qa_generator/ingestion/document.py`
- **Test Infrastructure**: Test fixtures and basic document ingestion tests

### 🔄 Current Implementation Status

#### Module M1 - Document Ingestion 
- **Status**: Partially implemented
- **Files**: `src/qa_generator/ingestion/document.py`
- **Tests**: `tests/test_ingestion/document_ingester_test.py`
- **Key Requirements**: 
  - ✅ Strict AC parsing with format `AC-###: <text>`
  - ✅ Error handling for missing/malformed ACs
  - ✅ Validation against schema (§3.1)

#### Module M2 - Requirements Extraction
- **Status**: Implementation complete with comprehensive tests  
- **Files**: `src/qa_generator/extraction/` (requirements_extractor.py, llm_backend.py)
- **Tests**: `tests/test_extraction/requirements_extractor_test.py` (9 tests including edge cases)
- **Key Requirements**: ✅ LLM-based feature extraction with confidence scoring
- **Edge Cases Tested**: ✅ LLM failures, malformed JSON, wrong schema, invalid confidence, service unavailable, minimal documents

#### Module M3 - Test Generation  
- **Status**: Skeleton only
- **Files**: `src/qa_generator/generation/` (empty)
- **Key Requirements**: Per-AC test case generation (≤2 cases per AC), MLX backend

#### Module M4 - Review/Auditor
- **Status**: Skeleton only  
- **Files**: `src/qa_generator/review/` (empty)
- **Key Requirements**: Coverage validation, polarity checks, audit suggestions

#### Module M5 - Export
- **Status**: Skeleton only
- **Files**: `src/qa_generator/export/` (empty) 
- **Key Requirements**: JSON export only for MVP

### 🎯 Next Immediate Step
**Implement M3 Test Generation**: Begin implementing the core test case generation module with TDD approach:
- Create basic test structure and skeleton classes
- Implement per-AC test case generation with ≤2 cases per AC
- Add LLM backend integration for structured test generation
- Implement schema validation and error handling

### 🎯 Upcoming Priority Tasks
1. **Complete M3 Test Generation**: Core LLM-based test case generation per AC
2. **Add M4 Review Logic**: Coverage checks and audit feedback loop  
3. **Simple M5 Export**: JSON file output
4. **CLI Interface**: Single entry point as specified in §6

### 🏗️ Technical Decisions Made
- Python project with modular structure
- Strict AC format enforcement (no lenient parsing in MVP)
- Local MLX models for cost control
- JSON-only exports for MVP
- LangGraph for agent orchestration (M2-M4)
- Test-driven development approach

## 🧠 Design Decisions Log
> **Purpose**: Track design choices, rationale, and context for future reference

### Decision Format
```
### [Date] - [Decision Title]
**Context**: Why this decision was needed
**Decision**: What we chose to do
**Rationale**: Why we made this choice
**Alternatives**: Other options considered
**Impact**: How this affects the codebase
```

### 2025-08-28 - File-Based Input Instead of Google Docs for MVP
**Context**: Original spec called for Google Docs ingestion, but this adds OAuth complexity, API dependencies, and external service integration challenges for getting MVP working end-to-end.

**Decision**: Use local markdown file input via `DocumentIngester.ingest_file()` method instead of Google Docs API.

**Rationale**: 
- Eliminates external dependencies and OAuth complexity
- Allows focus on core logic (AC parsing, test generation, validation)
- Faster iteration and testing with local fixtures
- Can be extended to Google Docs later without changing core contracts

**Alternatives**: 
- Implement full Google Docs integration upfront
- Use simulated/mocked Google Docs responses

**Impact**: 
- Tests use local markdown fixtures in `tests/fixtures/`
- `DocumentIngester` has `ingest_file(path, doc_id, project)` interface
- Same AC parsing logic and validation as originally designed
- CLI will accept file paths instead of Google Doc IDs for MVP

### Example Decisions to Track
- Architecture choices (module boundaries, interfaces)
- Testing strategies (mocking approaches, test structure)
- Error handling patterns
- Data validation approaches  
- LLM integration patterns
- Performance trade-offs

### 📋 Key Design Constraints
- **AC Format**: Must be exactly `AC-###: <text>` in source doc
- **Case Limits**: ≤2 test cases per AC
- **Model Settings**: Low temperature (0.1), ≤1 repair retry
- **Bounded Loop**: Max 3 audit iterations  
- **Schema Validation**: All outputs must validate against §3 contracts

## Session Context
- Design spec located in: `qa_test_scenario_generator_2.md`
- All data contracts defined in §3 of spec
- Prompts for LLM agents defined in §5 of spec
- CLI interface specified in §6 of spec
- LangGraph orchestration flow in §4 of spec

## Notes for Continuation
- Focus on completing modules in dependency order (M1 → M3 → M4 → M5, with M2 optional)
- Test each module thoroughly before moving to next
- Keep prompts concise and schema-focused per design requirements
- Maintain strict validation at each stage