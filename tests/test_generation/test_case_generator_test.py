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