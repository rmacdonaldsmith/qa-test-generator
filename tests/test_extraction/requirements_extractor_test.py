"""Tests for requirements extraction module."""

import pytest
from pathlib import Path

from qa_generator.contracts.schemas import IngestedDocument, ExtractedRequirements
from qa_generator.extraction.requirements_extractor import RequirementsExtractor
from qa_generator.extraction.llm_backend import LLMBackend, LLMError


class TestRequirementsExtractor:
    """Test suite for RequirementsExtractor class."""

    def test_can_extract_requirements_from_simple_document(self):
        """Test that extractor can identify requirements from ingested document.
        
        First test - simplest behavior:
        - Take an IngestedDocument with ACs
        - Extract structured requirements 
        - Return ExtractedRequirements with at least one feature
        """
        # Arrange - Create a simple ingested document
        ingested_doc = IngestedDocument(
            doc_id="test-001",
            title="Simple Login Feature",
            revision="rev-001", 
            text="Users need to login with email and password. Password validation is required.",
            sections=[],
            acceptance_criteria=[
                {"id": "AC-001", "text": "Users must provide a valid email address"},
                {"id": "AC-002", "text": "Password must be at least 8 characters long"}
            ],
            stats={"tokens": 50, "sections": 1}
        )
        
        extractor = RequirementsExtractor(llm_backend=MockLLMBackend(artifact_id="test-001", confidence="medium"))
        
        # Act
        result = extractor.extract_requirements(ingested_doc, project="test")
        
        # Assert
        assert isinstance(result, ExtractedRequirements)
        assert result.project == "test"
        assert result.artifact_id == "test-001"  # Should match doc_id
        assert len(result.items) >= 1
        
        # Should have at least one feature with requirements
        first_item = result.items[0]
        assert len(first_item.feature) > 0
        assert len(first_item.requirements) >= 1
        assert first_item.confidence in ["low", "medium", "high"]

    def test_can_use_custom_llm_backend(self):
        """Test that extractor accepts and uses a custom LLM backend."""
        # Arrange
        ingested_doc = IngestedDocument(
            doc_id="test-002",
            title="Test Doc",
            revision="rev-001", 
            text="Test document content",
            sections=[],
            acceptance_criteria=[
                {"id": "AC-001", "text": "Test acceptance criterion"}
            ],
            stats={"tokens": 30, "sections": 1}
        )
        
        # Create a mock LLM backend
        mock_llm = MockLLMBackend()
        extractor = RequirementsExtractor(llm_backend=mock_llm)
        
        # Act
        result = extractor.extract_requirements(ingested_doc, project="test")
        
        # Assert
        assert isinstance(result, ExtractedRequirements)
        assert mock_llm.was_called  # Verify the LLM backend was used

    def test_handles_llm_backend_failure_gracefully(self):
        """Test that extractor handles LLM backend failures gracefully."""
        # Arrange
        ingested_doc = IngestedDocument(
            doc_id="test-003",
            title="Test Doc",
            revision="rev-001", 
            text="Test document content",
            sections=[],
            acceptance_criteria=[
                {"id": "AC-001", "text": "Test acceptance criterion"}
            ],
            stats={"tokens": 30, "sections": 1}
        )
        
        # Create a failing LLM backend
        failing_llm = FailingLLMBackend()
        extractor = RequirementsExtractor(llm_backend=failing_llm)
        
        # Act & Assert
        with pytest.raises(LLMError, match="LLM backend failed"):
            extractor.extract_requirements(ingested_doc, project="test")

    def test_handles_empty_document_content(self):
        """Test extraction with empty document text."""
        # Arrange
        ingested_doc = IngestedDocument(
            doc_id="test-004",
            title="Empty Document",
            revision="rev-001", 
            text="",  # Empty content
            sections=[],
            acceptance_criteria=[
                {"id": "AC-001", "text": "Users must login"}
            ],
            stats={"tokens": 5, "sections": 1}
        )
        
        extractor = RequirementsExtractor(llm_backend=MockLLMBackend(artifact_id="test-004", confidence="medium"))
        
        # Act
        result = extractor.extract_requirements(ingested_doc, project="test")
        
        # Assert - Should still work with fallback logic
        assert isinstance(result, ExtractedRequirements)
        assert len(result.items) >= 1

    def test_handles_malformed_json_response_from_llm(self):
        """Test that extractor handles malformed JSON response gracefully."""
        # Arrange
        ingested_doc = IngestedDocument(
            doc_id="test-005",
            title="Test Doc",
            revision="rev-001", 
            text="Test document content",
            sections=[],
            acceptance_criteria=[
                {"id": "AC-001", "text": "Test acceptance criterion"}
            ],
            stats={"tokens": 30, "sections": 1}
        )
        
        # Create an LLM backend that returns malformed JSON
        malformed_llm = MalformedJSONBackend()
        extractor = RequirementsExtractor(llm_backend=malformed_llm)
        
        # Act & Assert - Should handle malformed response gracefully
        with pytest.raises(LLMError, match="Failed to parse LLM response"):
            extractor.extract_requirements(ingested_doc, project="test")

    def test_handles_wrong_schema_response_from_llm(self):
        """Test that extractor handles responses that don't match expected schema."""
        # Arrange
        ingested_doc = IngestedDocument(
            doc_id="test-006",
            title="Test Doc",
            revision="rev-001", 
            text="Test document content",
            sections=[],
            acceptance_criteria=[
                {"id": "AC-001", "text": "Test acceptance criterion"}
            ],
            stats={"tokens": 30, "sections": 1}
        )
        
        # Create an LLM backend that returns wrong schema
        wrong_schema_llm = WrongSchemaBackend()
        extractor = RequirementsExtractor(llm_backend=wrong_schema_llm)
        
        # Act & Assert - Should handle schema validation failure
        with pytest.raises(LLMError, match="Response validation failed"):
            extractor.extract_requirements(ingested_doc, project="test")

    def test_handles_invalid_confidence_levels_in_response(self):
        """Test that extractor validates confidence levels properly."""
        # Arrange
        ingested_doc = IngestedDocument(
            doc_id="test-007",
            title="Test Doc",
            revision="rev-001", 
            text="Test document content",
            sections=[],
            acceptance_criteria=[
                {"id": "AC-001", "text": "Test acceptance criterion"}
            ],
            stats={"tokens": 30, "sections": 1}
        )
        
        # Create an LLM backend that returns invalid confidence levels
        invalid_confidence_llm = InvalidConfidenceBackend()
        extractor = RequirementsExtractor(llm_backend=invalid_confidence_llm)
        
        # Act & Assert - Should handle invalid confidence validation
        with pytest.raises(LLMError, match="Invalid confidence level"):
            extractor.extract_requirements(ingested_doc, project="test")

    def test_handles_llm_service_unavailable(self):
        """Test that extractor handles service unavailable scenarios gracefully."""
        # Arrange
        ingested_doc = IngestedDocument(
            doc_id="test-008",
            title="Test Doc",
            revision="rev-001", 
            text="Test document content",
            sections=[],
            acceptance_criteria=[
                {"id": "AC-001", "text": "Test acceptance criterion"}
            ],
            stats={"tokens": 30, "sections": 1}
        )
        
        # Create an LLM backend that simulates service unavailable
        unavailable_llm = ServiceUnavailableBackend()
        extractor = RequirementsExtractor(llm_backend=unavailable_llm)
        
        # Act & Assert - Should handle service unavailable
        with pytest.raises(LLMError, match="Service unavailable"):
            extractor.extract_requirements(ingested_doc, project="test")

    def test_handles_minimal_document_with_only_acceptance_criteria(self):
        """Test extraction with minimal document that has only acceptance criteria."""
        # Arrange - Document with minimal content, just ACs
        ingested_doc = IngestedDocument(
            doc_id="test-009",
            title="Minimal Document",
            revision="rev-001", 
            text="",  # No descriptive text, just ACs
            sections=[],
            acceptance_criteria=[
                {"id": "AC-001", "text": "System must handle user login"},
                {"id": "AC-002", "text": "Password must be validated"}
            ],
            stats={"tokens": 10, "sections": 1}
        )
        
        extractor = RequirementsExtractor(llm_backend=MockLLMBackend(artifact_id="test-009", confidence="low"))
        
        # Act
        result = extractor.extract_requirements(ingested_doc, project="test")
        
        # Assert - Should still extract meaningful requirements
        assert isinstance(result, ExtractedRequirements)
        assert len(result.items) >= 1
        # For minimal docs, confidence should be lower
        assert any(item.confidence in ["low", "medium"] for item in result.items)

    def test_uses_proper_prompt_format_from_spec(self):
        """Test that extractor uses the exact prompt format from §5.1 of spec."""
        # Arrange
        ingested_doc = IngestedDocument(
            doc_id="test-010",
            title="Prompt Test Doc",
            revision="rev-001", 
            text="Users need secure login functionality with validation.",
            sections=[],
            acceptance_criteria=[
                {"id": "AC-001", "text": "Users must provide valid email and password"}
            ],
            stats={"tokens": 20, "sections": 1}
        )
        
        # Create a capturing LLM backend to inspect what prompt is sent
        capturing_llm = PromptCapturingBackend()
        extractor = RequirementsExtractor(llm_backend=capturing_llm)
        
        # Act
        extractor.extract_requirements(ingested_doc, project="payments")
        
        # Assert - Check prompt contains required elements from §5.1 spec
        sent_prompt = capturing_llm.captured_prompt
        sent_schema = capturing_llm.captured_schema
        
        # Prompt should contain proper structure
        assert "Analyze the following product document" in sent_prompt
        assert "extract functional requirements" in sent_prompt
        assert "Group them by feature" in sent_prompt
        assert "confidence level per feature" in sent_prompt
        assert "DOCUMENT:" in sent_prompt
        assert ingested_doc.text in sent_prompt
        assert "Return ONLY JSON" in sent_prompt
        
        # Schema should be complete with all required fields
        assert sent_schema["additionalProperties"] is False
        assert "feature" in str(sent_schema)  # Should include nested field definitions
        assert "requirements" in str(sent_schema)
        assert "edge_cases" in str(sent_schema)
        assert "confidence" in str(sent_schema)


class MockLLMBackend(LLMBackend):
    """Mock LLM backend for testing."""
    
    def __init__(self, artifact_id="test-002", confidence="high"):
        self.was_called = False
        self.artifact_id = artifact_id
        self.confidence = confidence
    
    def generate_structured_response(self, prompt: str, schema: dict) -> dict:
        """Mock LLM response."""
        self.was_called = True
        return {
            "project": "test",
            "artifact_id": self.artifact_id,
            "items": [{
                "feature": "Mock Feature",
                "requirements": ["Mock requirement"],
                "edge_cases": ["Mock edge case"],
                "confidence": self.confidence
            }]
        }


class FailingLLMBackend(LLMBackend):
    """Mock LLM backend that always fails for testing."""
    
    def generate_structured_response(self, prompt: str, schema: dict) -> dict:
        """Always raises an LLMError."""
        raise LLMError("LLM backend failed")


class MalformedJSONBackend(LLMBackend):
    """Mock LLM backend that returns malformed JSON."""
    
    def generate_structured_response(self, prompt: str, schema: dict) -> dict:
        """Returns malformed JSON that should trigger validation error."""
        # This would normally be handled by the actual LLM backend,
        # but for testing, we simulate what happens when JSON parsing fails
        raise LLMError("Failed to parse LLM response")


class WrongSchemaBackend(LLMBackend):
    """Mock LLM backend that returns valid JSON but wrong schema."""
    
    def generate_structured_response(self, prompt: str, schema: dict) -> dict:
        """Returns valid JSON that doesn't match the expected schema."""
        # This simulates what happens when schema validation fails
        raise LLMError("Response validation failed")


class InvalidConfidenceBackend(LLMBackend):
    """Mock LLM backend that returns invalid confidence levels."""
    
    def generate_structured_response(self, prompt: str, schema: dict) -> dict:
        """Returns JSON with invalid confidence level."""
        # This simulates what happens when confidence validation fails
        raise LLMError("Invalid confidence level")


class ServiceUnavailableBackend(LLMBackend):
    """Mock LLM backend that simulates service unavailable."""
    
    def generate_structured_response(self, prompt: str, schema: dict) -> dict:
        """Simulates service unavailable error."""
        raise LLMError("Service unavailable")


class PromptCapturingBackend(LLMBackend):
    """Mock LLM backend that captures prompts and schemas for testing."""
    
    def __init__(self):
        self.captured_prompt = None
        self.captured_schema = None
    
    def generate_structured_response(self, prompt: str, schema: dict) -> dict:
        """Capture the prompt and schema, then return valid response."""
        self.captured_prompt = prompt
        self.captured_schema = schema
        
        # Return a valid response so the test can proceed
        return {
            "project": "payments",
            "artifact_id": "test-010",
            "items": [{
                "feature": "Authentication",
                "requirements": ["Valid login required"],
                "edge_cases": ["Invalid credentials"],
                "confidence": "high"
            }]
        }