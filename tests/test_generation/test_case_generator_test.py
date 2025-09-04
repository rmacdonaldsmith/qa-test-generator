"""Tests for test case generation module - M3 in the pipeline."""

import pytest
from qa_generator.contracts.schemas import IngestedDocument
from qa_generator.generation.test_case_generator import TestCaseGenerator
from qa_generator.extraction.llm_backend import LLMBackend, LLMError


class TestTestCaseGenerator:
    """Test suite for TestCaseGenerator class."""

    def test_can_generate_test_cases_from_single_acceptance_criterion(self):
        """Test the simplest case: generate test cases from one AC.
        
        First test - simplest behavior:
        - Take an IngestedDocument with one AC
        - Generate test cases using LLM
        - Return structured test cases following schema §3.3
        """
        # Arrange - Create a simple document with one AC
        ingested_doc = IngestedDocument(
            doc_id="test-001",
            title="Simple Feature Test",
            revision="rev-001", 
            text="Users need to login to access the system.",
            sections=[],
            acceptance_criteria=[
                {"id": "AC-001", "text": "Users must provide valid email and password to login"}
            ],
            stats={"tokens": 25, "sections": 1}
        )
        
        # Create a mock LLM backend for testing
        mock_llm = MockTestGenerationBackend()
        generator = TestCaseGenerator(llm_backend=mock_llm)
        
        # Act
        result = generator.generate_test_cases(ingested_doc, project="test")
        
        # Assert - Should return valid test cases
        assert isinstance(result, dict)
        assert "test_cases" in result
        assert len(result["test_cases"]) >= 1
        
        # First test case should use AC ID as scenario_id
        first_case = result["test_cases"][0]
        assert first_case["scenario_id"] == "AC-001"
        assert first_case["expected_outcome"] in ["success", "error"]
        assert len(first_case["steps"]) >= 1
        assert all(isinstance(step, str) for step in first_case["steps"])

    def test_processes_multiple_acceptance_criteria_independently(self):
        """Test that generator handles multiple ACs, creating cases for each.
        
        Per spec §2.3: each AC should be processed independently and 
        use its AC ID as the scenario_id.
        """
        # Arrange - Document with multiple ACs
        ingested_doc = IngestedDocument(
            doc_id="test-002",
            title="Multi-AC Feature Test", 
            revision="rev-001",
            text="Login and password reset functionality.",
            sections=[],
            acceptance_criteria=[
                {"id": "AC-001", "text": "Users must provide valid email and password to login"},
                {"id": "AC-002", "text": "Users must receive reset link via email when requesting password reset"}
            ],
            stats={"tokens": 40, "sections": 1}
        )
        
        # Create mock that returns different cases for different ACs
        mock_llm = MultiACTestGenerationBackend()
        generator = TestCaseGenerator(llm_backend=mock_llm)
        
        # Act
        result = generator.generate_test_cases(ingested_doc, project="test")
        
        # Assert - Should have test cases from both ACs
        assert "test_cases" in result
        assert len(result["test_cases"]) >= 2  # At least one from each AC
        
        # Should have cases for both scenario_ids
        scenario_ids = [case["scenario_id"] for case in result["test_cases"]]
        assert "AC-001" in scenario_ids
        assert "AC-002" in scenario_ids

    def test_uses_proper_prompt_format_from_spec(self):
        """Test that generator uses the exact prompt format from §5.2 of spec."""
        # Arrange
        ingested_doc = IngestedDocument(
            doc_id="test-003",
            title="Prompt Format Test",
            revision="rev-001", 
            text="Payment processing feature requirements.",
            sections=[],
            acceptance_criteria=[
                {"id": "AC-001", "text": "Users must provide valid payment method to complete purchase"}
            ],
            stats={"tokens": 30, "sections": 1}
        )
        
        # Create a capturing LLM backend to inspect what prompt is sent
        capturing_llm = PromptCapturingTestBackend()
        generator = TestCaseGenerator(llm_backend=capturing_llm)
        
        # Act
        generator.generate_test_cases(ingested_doc, project="payments")
        
        # Assert - Check prompt contains required elements from §5.2 spec
        sent_prompt = capturing_llm.captured_prompt
        sent_schema = capturing_llm.captured_schema
        
        # Prompt should contain proper structure from §5.2
        assert "Expand the single acceptance criterion" in sent_prompt
        assert "concrete, executable test cases" in sent_prompt
        assert "PROJECT: payments" in sent_prompt
        assert "ACCEPTANCE CRITERION (exact text for AC-001):" in sent_prompt
        assert "Users must provide valid payment method" in sent_prompt
        assert "SCENARIO_ID (use exactly):" in sent_prompt
        assert "AC-001" in sent_prompt
        assert "SCHEMA:" in sent_prompt
        assert "CONSTRAINTS (must follow):" in sent_prompt
        assert "≤2 test cases for" in sent_prompt
        assert "Return ONLY JSON" in sent_prompt
        
        # Schema should be complete with all required fields from §3.3
        assert sent_schema["additionalProperties"] is False
        assert "scenario_id" in str(sent_schema)
        assert "expected_outcome" in str(sent_schema)
        assert "steps" in str(sent_schema)
        # Check enum is present (allow for single/double quote variations)
        schema_str = str(sent_schema)
        assert ("'enum': ['success', 'error']" in schema_str or 
                '"enum":["success","error"]' in schema_str)

    def test_handles_llm_backend_failure_gracefully(self):
        """Test that generator handles LLM backend failures gracefully."""
        # Arrange
        ingested_doc = IngestedDocument(
            doc_id="test-004",
            title="Error Test Doc",
            revision="rev-001", 
            text="Test document for error handling.",
            sections=[],
            acceptance_criteria=[
                {"id": "AC-001", "text": "System must handle user authentication"}
            ],
            stats={"tokens": 20, "sections": 1}
        )
        
        # Create a failing LLM backend
        failing_llm = FailingTestGenerationBackend()
        generator = TestCaseGenerator(llm_backend=failing_llm)
        
        # Act & Assert - Should handle LLM backend failure
        with pytest.raises(LLMError, match="Test generation LLM failed"):
            generator.generate_test_cases(ingested_doc, project="test")

    def test_handles_malformed_llm_response(self):
        """Test that generator handles malformed responses from LLM."""
        # Arrange
        ingested_doc = IngestedDocument(
            doc_id="test-005",
            title="Malformed Response Test",
            revision="rev-001", 
            text="Test document for malformed response.",
            sections=[],
            acceptance_criteria=[
                {"id": "AC-001", "text": "System must validate input"}
            ],
            stats={"tokens": 15, "sections": 1}
        )
        
        # Create LLM backend that returns malformed response
        malformed_llm = MalformedResponseBackend()
        generator = TestCaseGenerator(llm_backend=malformed_llm)
        
        # Act & Assert - Should handle malformed response gracefully
        with pytest.raises(LLMError, match="Invalid response format"):
            generator.generate_test_cases(ingested_doc, project="test")

    def test_handles_empty_test_cases_response(self):
        """Test that generator handles responses with missing or empty test_cases."""
        # Arrange
        ingested_doc = IngestedDocument(
            doc_id="test-006",
            title="Empty Response Test",
            revision="rev-001", 
            text="Test document for empty response.",
            sections=[],
            acceptance_criteria=[
                {"id": "AC-001", "text": "System must process requests"}
            ],
            stats={"tokens": 15, "sections": 1}
        )
        
        # Create LLM backend that returns empty test_cases
        empty_llm = EmptyTestCasesBackend()
        generator = TestCaseGenerator(llm_backend=empty_llm)
        
        # Act
        result = generator.generate_test_cases(ingested_doc, project="test")
        
        # Assert - Should return valid structure even with no test cases
        assert isinstance(result, dict)
        assert "test_cases" in result
        assert isinstance(result["test_cases"], list)
        assert len(result["test_cases"]) == 0  # Empty but valid

    def test_handles_actual_malformed_response_structure(self):
        """Test that generator handles responses with wrong data types."""
        # Arrange
        ingested_doc = IngestedDocument(
            doc_id="test-007",
            title="Real Malformed Test",
            revision="rev-001", 
            text="Test document for actual malformed structure.",
            sections=[],
            acceptance_criteria=[
                {"id": "AC-001", "text": "System must validate responses"}
            ],
            stats={"tokens": 15, "sections": 1}
        )
        
        # Create LLM backend that returns valid JSON but wrong structure
        malformed_structure_llm = ActualMalformedStructureBackend()
        generator = TestCaseGenerator(llm_backend=malformed_structure_llm)
        
        # Act & Assert - Should handle wrong data types gracefully
        with pytest.raises(LLMError, match="Invalid test_cases structure"):
            generator.generate_test_cases(ingested_doc, project="test")

    def test_enforces_case_limit_constraint_max_2_per_ac(self):
        """Test that generator enforces ≤2 test cases per AC constraint."""
        # Arrange
        ingested_doc = IngestedDocument(
            doc_id="test-008",
            title="Case Limit Test",
            revision="rev-001", 
            text="Test document for case limit enforcement.",
            sections=[],
            acceptance_criteria=[
                {"id": "AC-001", "text": "System must validate user input"}
            ],
            stats={"tokens": 20, "sections": 1}
        )
        
        # Create LLM backend that tries to return more than 2 test cases
        excessive_cases_llm = ExcessiveTestCasesBackend()
        generator = TestCaseGenerator(llm_backend=excessive_cases_llm)
        
        # Act & Assert - Should enforce case limit
        with pytest.raises(LLMError, match="Too many test cases.*AC-001.*expected ≤2"):
            generator.generate_test_cases(ingested_doc, project="test")

    def test_ensures_minimum_coverage_positive_and_negative(self):
        """Test that generator encourages both success and error cases."""
        # Arrange  
        ingested_doc = IngestedDocument(
            doc_id="test-009",
            title="Coverage Test",
            revision="rev-001", 
            text="Test document for coverage requirements.",
            sections=[],
            acceptance_criteria=[
                {"id": "AC-001", "text": "Users must authenticate with valid credentials"}
            ],
            stats={"tokens": 25, "sections": 1}
        )
        
        # Create LLM backend that returns proper positive + negative coverage
        coverage_llm = ProperCoverageBackend()
        generator = TestCaseGenerator(llm_backend=coverage_llm)
        
        # Act
        result = generator.generate_test_cases(ingested_doc, project="test")
        
        # Assert - Should have both success and error cases
        assert "test_cases" in result
        test_cases = result["test_cases"]
        assert len(test_cases) == 2  # Exactly 2 cases for good coverage
        
        # Should have one success and one error case
        outcomes = [case["expected_outcome"] for case in test_cases]
        assert "success" in outcomes
        assert "error" in outcomes
        
        # All should use the same scenario_id (AC-001)
        scenario_ids = [case["scenario_id"] for case in test_cases]
        assert all(sid == "AC-001" for sid in scenario_ids)


class MockTestGenerationBackend(LLMBackend):
    """Mock LLM backend for test case generation testing."""
    
    def generate_structured_response(self, prompt: str, schema: dict) -> dict:
        """Mock response for test case generation."""
        return {
            "test_cases": [{
                "scenario_id": "AC-001",
                "expected_outcome": "success",
                "steps": [
                    "Open login page",
                    "Enter valid email address",
                    "Enter valid password", 
                    "Click login button; expect successful login"
                ],
                "data": {"email": "test@example.com", "password": "validpass123"},
                "tags": ["auth", "happy_path"]
            }]
        }


class MultiACTestGenerationBackend(LLMBackend):
    """Mock LLM backend that returns different test cases based on AC content."""
    
    def generate_structured_response(self, prompt: str, schema: dict) -> dict:
        """Mock response that adapts to different AC content."""
        if "login" in prompt.lower():
            scenario_id = "AC-001"
            steps = ["Open login page", "Enter credentials", "Click login; expect success"]
        elif "reset" in prompt.lower():
            scenario_id = "AC-002" 
            steps = ["Click forgot password", "Enter email", "Submit; expect reset link"]
        else:
            scenario_id = "AC-001"  # Default
            steps = ["Perform action", "Verify result"]
            
        return {
            "test_cases": [{
                "scenario_id": scenario_id,
                "expected_outcome": "success",
                "steps": steps,
                "data": {},
                "tags": ["generated"]
            }]
        }


class PromptCapturingTestBackend(LLMBackend):
    """Mock LLM backend that captures prompts and schemas for M3 testing."""
    
    def __init__(self):
        self.captured_prompt = None
        self.captured_schema = None
    
    def generate_structured_response(self, prompt: str, schema: dict) -> dict:
        """Capture the prompt and schema, then return valid response."""
        self.captured_prompt = prompt
        self.captured_schema = schema
        
        # Return a valid response so the test can proceed
        return {
            "test_cases": [{
                "scenario_id": "AC-001",
                "expected_outcome": "success",
                "steps": ["Open payment form", "Enter valid card details", "Click pay; expect success"],
                "data": {"card": "4111111111111111"},
                "tags": ["payments", "happy_path"]
            }]
        }


class FailingTestGenerationBackend(LLMBackend):
    """Mock LLM backend that always fails for testing."""
    
    def generate_structured_response(self, prompt: str, schema: dict) -> dict:
        """Always raises an LLMError."""
        raise LLMError("Test generation LLM failed")


class MalformedResponseBackend(LLMBackend):
    """Mock LLM backend that returns malformed responses."""
    
    def generate_structured_response(self, prompt: str, schema: dict) -> dict:
        """Returns response that doesn't match expected structure."""
        # Simulate what happens when LLM returns malformed data
        raise LLMError("Invalid response format")


class EmptyTestCasesBackend(LLMBackend):
    """Mock LLM backend that returns empty test_cases array."""
    
    def generate_structured_response(self, prompt: str, schema: dict) -> dict:
        """Returns valid structure but no test cases."""
        return {"test_cases": []}


class ActualMalformedStructureBackend(LLMBackend):
    """Mock LLM backend that returns valid JSON but wrong data structure."""
    
    def generate_structured_response(self, prompt: str, schema: dict) -> dict:
        """Returns JSON with test_cases as wrong type (string instead of list)."""
        # This will cause extend() to fail since test_cases is not a list
        return {"test_cases": "this should be a list but it's a string"}


class ExcessiveTestCasesBackend(LLMBackend):
    """Mock LLM backend that returns more than 2 test cases per AC."""
    
    def generate_structured_response(self, prompt: str, schema: dict) -> dict:
        """Returns 3 test cases, violating the ≤2 constraint."""
        return {
            "test_cases": [
                {
                    "scenario_id": "AC-001",
                    "expected_outcome": "success",
                    "steps": ["Enter valid input", "Submit", "Expect success"],
                    "data": {"input": "valid"},
                    "tags": ["happy_path"]
                },
                {
                    "scenario_id": "AC-001", 
                    "expected_outcome": "error",
                    "steps": ["Enter invalid input", "Submit", "Expect error"],
                    "data": {"input": "invalid"},
                    "tags": ["error_path"]
                },
                {
                    "scenario_id": "AC-001",
                    "expected_outcome": "success", 
                    "steps": ["Enter edge case input", "Submit", "Expect success"],
                    "data": {"input": "edge_case"},
                    "tags": ["edge_case"]
                }
            ]
        }


class ProperCoverageBackend(LLMBackend):
    """Mock LLM backend that returns proper positive + negative coverage."""
    
    def generate_structured_response(self, prompt: str, schema: dict) -> dict:
        """Returns exactly 2 cases: one success, one error."""
        return {
            "test_cases": [
                {
                    "scenario_id": "AC-001",
                    "expected_outcome": "success",
                    "steps": ["Enter valid credentials", "Click login", "Expect successful authentication"],
                    "data": {"username": "valid_user", "password": "valid_pass"},
                    "tags": ["auth", "success"]
                },
                {
                    "scenario_id": "AC-001",
                    "expected_outcome": "error", 
                    "steps": ["Enter invalid credentials", "Click login", "Expect authentication failure"],
                    "data": {"username": "invalid_user", "password": "wrong_pass"},
                    "tags": ["auth", "error"]
                }
            ]
        }