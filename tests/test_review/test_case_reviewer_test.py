"""Tests for test case review module - M4 in the pipeline."""

import pytest
from qa_generator.contracts.schemas import IngestedDocument
from qa_generator.review.test_case_reviewer import TestCaseReviewer
from qa_generator.extraction.llm_backend import LLMBackend


class MockLLMBackendGoodQuality(LLMBackend):
    """Mock LLM backend that finds no quality issues."""
    
    def generate_structured_response(self, prompt: str, schema: dict) -> dict:
        return {
            "ok": True,
            "findings": [],
            "audit": {
                "suggested_tests": []
            }
        }


class MockLLMBackendQualityIssues(LLMBackend):
    """Mock LLM backend that finds quality issues."""
    
    def generate_structured_response(self, prompt: str, schema: dict) -> dict:
        return {
            "ok": True,
            "findings": [
                {
                    "code": "VAGUE_STEPS",
                    "severity": "warning",
                    "message": "Test step 'Click login' is too vague - specify button selector",
                    "context": {"scenario_id": "AC-001", "step_index": 1}
                }
            ],
            "audit": {
                "suggested_tests": [
                    {
                        "scenario_id": "AC-001",
                        "expected_outcome": "error",
                        "steps": ["Enter empty credentials", "Click login button", "Expect validation error"],
                        "data": {},
                        "tags": ["auth", "edge-case"]
                    }
                ]
            }
        }


class TestTestCaseReviewer:
    """Test suite for TestCaseReviewer class."""

    def test_can_review_complete_test_cases(self):
        """Test the simplest case: review complete test cases with good coverage.
        
        Should return validation.ok=true when all ACs are covered properly.
        """
        # Arrange - Document with AC
        ingested_doc = IngestedDocument(
            doc_id="test-001",
            title="Review Test Doc",
            revision="rev-001", 
            text="Test document for review functionality.",
            sections=[],
            acceptance_criteria=[
                {"id": "AC-001", "text": "Users must provide valid credentials to login"}
            ],
            stats={"tokens": 25, "sections": 1}
        )
        
        # Test cases with good coverage (both success and error)
        test_cases = {
            "test_cases": [
                {
                    "scenario_id": "AC-001",
                    "expected_outcome": "success",
                    "steps": ["Enter valid credentials", "Click login", "Expect successful login"],
                    "data": {"username": "valid", "password": "valid123"},
                    "tags": ["auth", "success"]
                },
                {
                    "scenario_id": "AC-001", 
                    "expected_outcome": "error",
                    "steps": ["Enter invalid credentials", "Click login", "Expect login failure"],
                    "data": {"username": "invalid", "password": "wrong"},
                    "tags": ["auth", "error"]
                }
            ]
        }
        
        reviewer = TestCaseReviewer(MockLLMBackendGoodQuality())
        
        # Act
        result = reviewer.review_test_cases(ingested_doc, test_cases)
        
        # Assert - Should pass review
        assert isinstance(result, dict)
        assert "ok" in result
        assert result["ok"] is True
        assert "findings" in result
        assert len(result["findings"]) == 0  # No issues found
        assert "audit" in result
        assert len(result["audit"]["suggested_tests"]) == 0  # No suggestions needed

    def test_detects_missing_coverage_for_ac(self):
        """Test that reviewer detects ACs with no test cases."""
        # Arrange - Document with AC but no test cases for it
        ingested_doc = IngestedDocument(
            doc_id="test-002",
            title="Missing Coverage Test",
            revision="rev-001", 
            text="Test document with missing coverage.",
            sections=[],
            acceptance_criteria=[
                {"id": "AC-001", "text": "Users must validate input"},
                {"id": "AC-002", "text": "System must handle errors"}
            ],
            stats={"tokens": 30, "sections": 1}
        )
        
        # Test cases missing AC-002 coverage
        test_cases = {
            "test_cases": [
                {
                    "scenario_id": "AC-001",
                    "expected_outcome": "success",
                    "steps": ["Enter valid input", "Submit", "Expect success"],
                    "data": {},
                    "tags": ["validation"]
                }
            ]
        }
        
        # LLM backend is not called when coverage issues are found
        reviewer = TestCaseReviewer(MockLLMBackendGoodQuality())
        
        # Act
        result = reviewer.review_test_cases(ingested_doc, test_cases)
        
        # Assert - Should fail review with coverage issue
        assert result["ok"] is False  # Blocking issue
        assert len(result["findings"]) >= 1
        
        # Should have COVERAGE_MISSING finding
        coverage_findings = [f for f in result["findings"] if f["code"] == "COVERAGE_MISSING"]
        assert len(coverage_findings) == 1
        assert coverage_findings[0]["context"]["scenario_id"] == "AC-002"
        
        # Should suggest a test case for the missing AC
        assert len(result["audit"]["suggested_tests"]) == 1
        suggested = result["audit"]["suggested_tests"][0]
        assert suggested["scenario_id"] == "AC-002"
        assert suggested["expected_outcome"] in ["success", "error"]
        assert len(suggested["steps"]) >= 2

    def test_llm_finds_quality_issues(self):
        """Test that LLM backend detects quality issues in test cases."""
        # Arrange - Document with complete coverage
        ingested_doc = IngestedDocument(
            doc_id="test-003",
            title="Quality Issues Test",
            revision="rev-001", 
            text="Test document for quality assessment.",
            sections=[],
            acceptance_criteria=[
                {"id": "AC-001", "text": "Users must provide valid credentials to login"}
            ],
            stats={"tokens": 25, "sections": 1}
        )
        
        # Test cases with quality issues (vague steps)
        test_cases = {
            "test_cases": [
                {
                    "scenario_id": "AC-001",
                    "expected_outcome": "success",
                    "steps": ["Enter credentials", "Click login", "Expect success"],
                    "data": {},
                    "tags": ["auth"]
                }
            ]
        }
        
        reviewer = TestCaseReviewer(MockLLMBackendQualityIssues())
        
        # Act
        result = reviewer.review_test_cases(ingested_doc, test_cases)
        
        # Assert - Should pass overall but have quality findings
        assert result["ok"] is True  # Non-blocking quality issues
        assert len(result["findings"]) == 1
        
        # Should have quality finding
        finding = result["findings"][0]
        assert finding["code"] == "VAGUE_STEPS"
        assert finding["severity"] == "warning"
        assert "vague" in finding["message"].lower()
        
        # Should suggest improvement
        assert len(result["audit"]["suggested_tests"]) == 1
        suggested = result["audit"]["suggested_tests"][0]
        assert suggested["scenario_id"] == "AC-001"
        assert "empty credentials" in suggested["steps"][0].lower()