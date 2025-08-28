# QA Test Scenario Generator

A tool for generating comprehensive test scenarios and cases from product requirements documents.

## Overview

This tool ingests product/design artifacts, extracts actionable requirements, and generates a comprehensive, reviewable test plan with exports for common QA tools.

## Features (MVP)

- Document ingestion from text/markdown files
- Requirements extraction with confidence scoring
- Scenario-driven test case generation
- Coverage validation with gap detection
- JSON export format

## Project Structure

```
src/qa_generator/
├── contracts/     # Data contracts and schemas
├── ingestion/     # Document ingestion module
├── extraction/    # Requirements extraction module  
├── generation/    # Test case generation module
├── review/        # Coverage review and audit module
└── export/        # Export and integration module
```

## Development

This project is built using Test-Driven Development (TDD) principles.

### Setup

```bash
pip install -e .[dev]
```

### Running Tests

```bash
pytest
```

## Usage

```bash
qa plan --doc <file_path> --project <name> --artifact-id <id>
```

## License

MIT