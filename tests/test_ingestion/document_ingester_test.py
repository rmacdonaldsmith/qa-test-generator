"""Tests for document ingestion module."""

import pytest
from pathlib import Path

from qa_generator.contracts.schemas import IngestedDocument
from qa_generator.ingestion.document import DocumentIngester


class TestDocumentIngester:
    """Test suite for DocumentIngester class."""

    def test_can_ingest_simple_document_with_acceptance_criteria(self):
        """Test that ingester can parse a simple document with AC section.
        
        This is our first test - focuses on the simplest possible behavior:
        - Read a file
        - Parse Acceptance Criteria section  
        - Return IngestedDocument with parsed ACs
        """
        # Arrange
        fixture_path = Path(__file__).parent.parent / "fixtures" / "simple_doc.md"
        ingester = DocumentIngester()
        
        # Act
        result = ingester.ingest_file(fixture_path, doc_id="test-001", project="test")
        
        # Assert
        assert isinstance(result, IngestedDocument)
        assert result.doc_id == "test-001"
        assert result.title == "Simple Test Document"
        assert len(result.acceptance_criteria) == 2
        assert result.acceptance_criteria[0].id == "AC-001"
        assert result.acceptance_criteria[0].text == "Users must provide a valid email address"
        assert result.acceptance_criteria[1].id == "AC-002"
        assert result.acceptance_criteria[1].text == "Password must be at least 8 characters long"

    def test_raises_error_when_no_acceptance_criteria_section(self):
        """Test that ingester raises error when AC section is missing."""
        # Arrange
        fixture_path = Path(__file__).parent.parent / "fixtures" / "doc_no_ac_section.md"
        ingester = DocumentIngester()
        
        # Act & Assert
        with pytest.raises(ValueError, match="Acceptance Criteria section not found"):
            ingester.ingest_file(fixture_path, doc_id="test-002", project="test")

    def test_raises_error_when_acceptance_criteria_malformed(self):
        """Test that ingester raises error when AC items are malformed."""
        # Arrange
        fixture_path = Path(__file__).parent.parent / "fixtures" / "doc_malformed_ac.md"
        ingester = DocumentIngester()
        
        # Act & Assert
        with pytest.raises(ValueError, match="Malformed acceptance criteria"):
            ingester.ingest_file(fixture_path, doc_id="test-003", project="test")

    def test_raises_error_when_acceptance_criteria_have_duplicate_ids(self):
        """Test that ingester raises error when AC IDs are duplicated."""
        # Arrange
        fixture_path = Path(__file__).parent.parent / "fixtures" / "doc_duplicate_ac.md"
        ingester = DocumentIngester()
        
        # Act & Assert
        with pytest.raises(ValueError, match="Duplicate AC ID"):
            ingester.ingest_file(fixture_path, doc_id="test-004", project="test")

    def test_raises_error_when_acceptance_criteria_section_empty(self):
        """Test that ingester raises error when AC section exists but is empty."""
        # Arrange
        fixture_path = Path(__file__).parent.parent / "fixtures" / "doc_empty_ac.md"
        ingester = DocumentIngester()
        
        # Act & Assert
        with pytest.raises(ValueError, match="No acceptance criteria found"):
            ingester.ingest_file(fixture_path, doc_id="test-005", project="test")