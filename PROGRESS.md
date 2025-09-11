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

#### Module M1 - Document Ingestion ✅ COMPLETE
- **Status**: Implementation complete with comprehensive validation
- **Files**: `src/qa_generator/ingestion/document.py`
- **Tests**: `tests/test_ingestion/document_ingester_test.py` (5 tests)
- **Key Requirements**: 
  - ✅ Strict AC parsing with format `AC-###: <text>`
  - ✅ Error handling for missing/malformed ACs
  - ✅ Validation against schema (§3.1)
  - ✅ Duplicate AC ID detection

#### Module M2 - Requirements Extraction ✅ COMPLETE
- **Status**: Implementation complete with comprehensive tests  
- **Files**: `src/qa_generator/extraction/` (requirements_extractor.py, llm_backend.py)
- **Tests**: `tests/test_extraction/requirements_extractor_test.py` (10 tests including edge cases)
- **Key Requirements**: ✅ LLM-based feature extraction with confidence scoring per §2.2
- **Edge Cases Tested**: ✅ LLM failures, malformed JSON, wrong schema, invalid confidence, service unavailable, minimal documents

#### Module M3 - Test Generation ✅ COMPLETE
- **Status**: Implementation complete with comprehensive test coverage
- **Files**: `src/qa_generator/generation/test_case_generator.py`
- **Tests**: `tests/test_generation/test_case_generator_test.py` (9 tests)
- **Key Requirements**: 
  - ✅ Per-AC test case generation following spec §2.3 exactly
  - ✅ Case limit constraint (≤2 cases per AC) with enforcement
  - ✅ Minimum coverage ensuring both positive and negative test scenarios
  - ✅ LLM backend integration with proper error handling

#### Module M4 - Review/Auditor ✅ COMPLETE
- **Status**: Implementation complete with quality review and feedback capabilities
- **Files**: `src/qa_generator/review/test_case_reviewer.py`  
- **Tests**: `tests/test_review/test_case_reviewer_test.py` (3 tests)
- **Key Requirements**: 
  - ✅ Coverage validation (detects missing AC coverage)
  - ✅ LLM-powered quality assessment with structured findings
  - ✅ Audit suggestions for improvement
  - ✅ Returns validation results per §3.5 schema

#### Module M5 - Export ✅ COMPLETE  
- **Status**: Implementation complete with simplified JSON export functionality
- **Files**: `src/qa_generator/export/json_exporter.py`
- **Tests**: `tests/test_export/json_exporter_test.py` (6 tests)
- **Key Requirements**: 
  - ✅ Exports canonical JSON files under `out/<artifact_id>/` per §2.5
  - ✅ Writes test_cases.json, coverage.json, validation.json
  - ✅ One-line summary to stdout with test count, coverage %, validation status
  - ✅ Export summary follows §3.6 schema exactly (files array only)
  - ✅ Simplified design: exports pre-generated artifacts (coverage generation belongs in M4)

### 🎯 Next Steps - MVP CORE MODULES COMPLETE!

**All Core Modules (M1-M5) Successfully Implemented!** 🎉

**Current Status**: 30 tests passing across the full pipeline
- M1 Document Ingestion: 5 tests ✅
- M2 Requirements Extraction: 10 tests ✅  
- M3 Test Generation: 9 tests ✅
- M4 Review/Auditor: 3 tests ✅
- M5 Export: 6 tests ✅
- M3-M4 Feedback Loop: 3 tests ✅

### 🎯 Remaining MVP Tasks
1. **CLI Interface**: Single entry point as specified in §6 to orchestrate M1→M2→M3→M4→M5 pipeline
2. **Integration Testing**: End-to-end pipeline tests with real document fixtures  
3. **Coverage Generation**: Move coverage report generation from M5 to M4 (currently in todo list)
4. **Documentation**: Usage examples and deployment guide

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

### 2025-09-10 - M5 Export Simplified to Remove Coverage Generation
**Context**: Initial M5 implementation included coverage report generation, but this violated the spec which states M4 should generate coverage and M5 should only export artifacts.

**Decision**: Simplified M5 JSONExporter to only export pre-generated artifacts (test_cases, coverage_report, validation_result) to JSON files under `out/<artifact_id>/`.

**Rationale**: 
- Maintains proper separation of concerns between modules
- Follows spec §2.5 exactly: M4 outputs coverage, M5 just exports it  
- Keeps M5 focused and simple as requested
- Allows M4 to be enhanced later with coverage generation logic

**Alternatives**: 
- Keep coverage generation in M5 and modify spec
- Implement coverage generation in both M4 and M5

**Impact**: 
- M5 only handles export functionality (test_cases.json, coverage.json, validation.json)
- Export summary follows §3.6 schema exactly (files array only)
- Coverage generation added to todo list for future M4 enhancement
- All 6 M5 tests updated and passing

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