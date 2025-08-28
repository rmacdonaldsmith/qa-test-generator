"""Data contracts and schemas for QA Test Generator.

Based on Section 3 of the technical design document.
All contracts are defined as Pydantic models for validation and type safety.
"""

from typing import List, Optional, Dict, Any, Literal, Union
from pydantic import BaseModel, Field


# Section 3.1 - Ingested Document
class Section(BaseModel):
    """A document section with heading and body content."""
    id: str = Field(..., description="Section identifier (e.g., 'S-AC')")
    heading: str = Field(..., description="Section heading text")
    body: str = Field(..., description="Section body content")


class AcceptanceCriterion(BaseModel):
    """An acceptance criterion with ID and text."""
    id: str = Field(..., pattern=r"^AC-\d{3}$", description="AC ID in format AC-XXX")
    text: str = Field(..., min_length=1, description="AC text content")


class DocumentStats(BaseModel):
    """Statistics about the ingested document."""
    tokens: int = Field(..., ge=0, description="Total token count")
    sections: int = Field(..., ge=0, description="Number of sections")


class IngestedDocument(BaseModel):
    """Ingested document artifact - output of M1 ingestion module."""
    doc_id: str = Field(..., description="Document identifier")
    title: str = Field(..., description="Document title")
    revision: str = Field(..., description="Document revision (hash or etag)")
    text: str = Field(..., description="Normalized plain text content")
    sections: List[Section] = Field(..., description="Document sections")
    acceptance_criteria: List[AcceptanceCriterion] = Field(
        ..., min_items=1, description="Parsed acceptance criteria"
    )
    stats: DocumentStats = Field(..., description="Document statistics")


# Section 3.2 - Extracted Requirements
class RequirementItem(BaseModel):
    """A functional requirement grouped by feature."""
    feature: str = Field(..., min_length=1, description="Feature name")
    requirements: List[str] = Field(..., description="List of requirements")
    edge_cases: List[str] = Field(..., description="Identified edge cases")
    confidence: Literal["low", "medium", "high"] = Field(..., description="Confidence level")
    ac_refs: Optional[List[str]] = Field(None, description="Referenced AC IDs")


class ExtractedRequirements(BaseModel):
    """Requirements extraction artifact - output of M2 extraction module."""
    project: str = Field(..., description="Project name")
    artifact_id: str = Field(..., description="Artifact identifier")
    items: List[RequirementItem] = Field(..., description="Extracted requirements")


# Section 3.3 - Test Cases
class TestCase(BaseModel):
    """A single test case with scenario, outcome, and steps."""
    scenario_id: str = Field(..., pattern=r"^AC-\d{3}$", description="Scenario ID (AC ID)")
    expected_outcome: Literal["success", "error"] = Field(..., description="Expected test outcome")
    steps: List[str] = Field(..., min_items=1, description="Test steps")
    data: Optional[Dict[str, Any]] = Field(None, description="Optional test data")
    tags: Optional[List[str]] = Field(None, description="Test tags")

    class Config:
        """Pydantic configuration."""
        extra = "forbid"


class TestCases(BaseModel):
    """Test case collection - output of M3 generation module."""
    test_cases: List[TestCase] = Field(..., description="Generated test cases")

    class Config:
        """Pydantic configuration."""
        extra = "forbid"


# Section 3.4 - Coverage Report
class CoverageSummary(BaseModel):
    """Summary statistics for coverage report."""
    total_acs: int = Field(..., ge=0, description="Total number of ACs")
    covered: int = Field(..., ge=0, description="Number of covered ACs")
    coverage_pct: float = Field(..., ge=0.0, le=100.0, description="Coverage percentage")
    needs_polarity_count: int = Field(..., ge=0, description="ACs needing polarity")
    total_cases_visible: int = Field(..., ge=0, description="Total visible test cases")
    invalid_case_count: int = Field(..., ge=0, description="Invalid test cases")


class PerAcCoverage(BaseModel):
    """Coverage information per acceptance criterion."""
    scenario_id: str = Field(..., pattern=r"^AC-\d{3}$", description="AC ID")
    case_count: int = Field(..., ge=0, description="Number of test cases")
    has_success: bool = Field(..., description="Has success test case")
    has_error: bool = Field(..., description="Has error test case")
    status: Literal["ok", "needs_polarity", "uncovered"] = Field(..., description="Coverage status")


class Coverage(BaseModel):
    """Coverage report artifact - output of M4 review module."""
    summary: CoverageSummary = Field(..., description="Coverage summary")
    per_ac: List[PerAcCoverage] = Field(..., description="Per-AC coverage details")
    needs_polarity: List[str] = Field(..., description="ACs needing polarity")
    uncovered: List[str] = Field(..., description="Uncovered ACs")


# Section 3.5 - Validation Result
class Finding(BaseModel):
    """A validation finding with code, message, and optional context."""
    code: str = Field(..., description="Finding code")
    message: str = Field(..., description="Human-readable message")
    context: Optional[Dict[str, Any]] = Field(None, description="Additional context")


class SuggestedTest(BaseModel):
    """A suggested test case for audit feedback."""
    scenario_id: str = Field(..., pattern=r"^AC-\d{3}$", description="AC ID")
    expected_outcome: Literal["success", "error"] = Field(..., description="Expected outcome")
    steps: List[str] = Field(..., min_items=2, max_items=6, description="Test steps")
    rationale: str = Field(..., description="Rationale for suggestion")


class Audit(BaseModel):
    """Audit section with suggested tests."""
    suggested_tests: List[SuggestedTest] = Field(..., description="Suggested test cases")


class ValidationResult(BaseModel):
    """Validation result artifact - output of M4 review module."""
    ok: bool = Field(..., description="Overall validation status")
    findings: List[Finding] = Field(..., description="Validation findings")
    audit: Optional[Audit] = Field(None, description="Audit suggestions")


# Section 3.6 - Export Manifest
class ExportFile(BaseModel):
    """An exported file with path and type."""
    path: str = Field(..., description="File path")
    type: str = Field(..., description="MIME type")


class ExportManifest(BaseModel):
    """Export manifest - output of M5 export module."""
    files: List[ExportFile] = Field(..., description="Exported files")


# Finding codes enumeration for reference
class FindingCode:
    """Standard finding codes used in validation."""
    AC_SECTION_MISSING = "AC_SECTION_MISSING"
    AC_FORMAT_INVALID = "AC_FORMAT_INVALID" 
    AC_DUPLICATE_ID = "AC_DUPLICATE_ID"
    CASE_SCHEMA_INVALID = "CASE_SCHEMA_INVALID"
    CASE_INVALID_SCENARIO_REF = "CASE_INVALID_SCENARIO_REF"
    COVERAGE_MISSING = "COVERAGE_MISSING"
    COVERAGE_NEEDS_POLARITY = "COVERAGE_NEEDS_POLARITY"