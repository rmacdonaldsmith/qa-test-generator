"""Tests for feedback loop coordination between M3 and M4."""

import pytest
from qa_generator.contracts.schemas import IngestedDocument
from qa_generator.generation.test_case_generator import TestCaseGenerator
from qa_generator.review.test_case_reviewer import TestCaseReviewer
from qa_generator.coordination.feedback_loop import FeedbackLoopCoordinator
from qa_generator.extraction.llm_backend import LLMBackend


class MockGeneratorFirstFail(LLMBackend):
    """Mock that generates incomplete test cases on first iteration, complete on second."""
    
    def __init__(self):
        self.iteration = 1
        self.ac_calls_this_iteration = 0
    
    def generate_structured_response(self, prompt: str, schema: dict) -> dict:
        # Detect which AC we're processing
        if "AC-001" in prompt:
            ac_id = "AC-001"
        elif "AC-002" in prompt:  
            ac_id = "AC-002"
        else:
            ac_id = "UNKNOWN"
        
        self.ac_calls_this_iteration += 1
            
        if self.iteration == 1:
            # First iteration - only generate test case for AC-001, skip AC-002
            if ac_id == "AC-001":
                result = {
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
            else:  # AC-002
                # Return empty test cases for AC-002 on first iteration
                result = {"test_cases": []}
        else:
            # Second iteration - generate for both ACs
            if ac_id == "AC-001":
                result = {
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
            else:  # AC-002
                result = {
                    "test_cases": [
                        {
                            "scenario_id": "AC-002",
                            "expected_outcome": "success", 
                            "steps": ["Handle error case", "Expect proper handling"],
                            "data": {},
                            "tags": ["error-handling"]
                        }
                    ]
                }
        
        # Increment iteration when we've processed all ACs for this iteration (2 ACs)
        if self.ac_calls_this_iteration >= 2:
            self.iteration += 1
            self.ac_calls_this_iteration = 0
            
        return result


class MockReviewerGoodQuality(LLMBackend):
    """Mock reviewer that finds no quality issues once coverage is complete."""
    
    def generate_structured_response(self, prompt: str, schema: dict) -> dict:
        return {
            "ok": True,
            "findings": [],
            "audit": {
                "suggested_tests": []
            }
        }


class MockReviewerImprovesOverTime(LLMBackend):
    """Mock reviewer that fails first time, passes second time."""
    
    def __init__(self):
        self.call_count = 0
    
    def generate_structured_response(self, prompt: str, schema: dict) -> dict:
        self.call_count += 1
        
        if self.call_count == 1:
            # First call - return quality issues that need improvement
            return {
                "ok": True,  # Non-blocking quality issues
                "findings": [
                    {
                        "code": "VAGUE_STEPS", 
                        "severity": "warning",
                        "message": "Test steps are too vague",
                        "context": {"scenario_id": "AC-001"}
                    }
                ],
                "audit": {
                    "suggested_tests": [
                        {
                            "scenario_id": "AC-002",
                            "expected_outcome": "success",
                            "steps": ["Handle error case", "Expect proper handling"],
                            "rationale": "Cover missing AC"
                        }
                    ]
                }
            }
        else:
            # Second call - pass review
            return {
                "ok": True,
                "findings": [],
                "audit": {
                    "suggested_tests": []
                }
            }


class MockGeneratorMaxIterations(LLMBackend):
    """Mock that always generates incomplete test cases to test max iterations."""
    
    def generate_structured_response(self, prompt: str, schema: dict) -> dict:
        return {
            "test_cases": [
                {
                    "scenario_id": "AC-001",
                    "expected_outcome": "success", 
                    "steps": ["Basic test", "Expect success"],
                    "data": {},
                    "tags": ["basic"]
                }
            ]
        }


class MockGeneratorThatFails(LLMBackend):
    """Mock generator that throws LLMError on second call."""
    
    def __init__(self):
        self.call_count = 0
    
    def generate_structured_response(self, prompt: str, schema: dict) -> dict:
        self.call_count += 1
        
        if self.call_count == 1:
            # First call succeeds
            return {
                "test_cases": [
                    {
                        "scenario_id": "AC-001",
                        "expected_outcome": "success",
                        "steps": ["Basic test", "Expect success"],
                        "data": {},
                        "tags": ["basic"]
                    }
                ]
            }
        else:
            # Fail on subsequent calls
            from qa_generator.extraction.llm_backend import LLMError
            raise LLMError("Generator failed during feedback iteration")


class MockReviewerThatFails(LLMBackend):
    """Mock reviewer that throws LLMError on second iteration."""
    
    def __init__(self):
        self.call_count = 0
    
    def generate_structured_response(self, prompt: str, schema: dict) -> dict:
        self.call_count += 1
        
        if self.call_count == 1:
            # First call - return suggestions to trigger second iteration
            return {
                "ok": True,
                "findings": [],
                "audit": {
                    "suggested_tests": [
                        {
                            "scenario_id": "AC-001",
                            "expected_outcome": "error",
                            "steps": ["Add error case", "Expect failure"],
                            "rationale": "Need negative test"
                        }
                    ]
                }
            }
        else:
            # Second call - fail
            from qa_generator.extraction.llm_backend import LLMError
            raise LLMError("Reviewer failed during feedback iteration")


class MockReviewerMalformedResponse(LLMBackend):
    """Mock reviewer that returns malformed audit suggestions."""
    
    def generate_structured_response(self, prompt: str, schema: dict) -> dict:
        return {
            "ok": True,
            "findings": [],
            "audit": {
                "suggested_tests": [
                    {
                        # Missing required fields like scenario_id, expected_outcome, steps
                        "invalid_field": "this should not be here"
                    }
                ]
            }
        }


class TestFeedbackLoopCoordinator:
    """Test suite for FeedbackLoopCoordinator class."""

    def test_single_iteration_when_review_passes_immediately(self):
        """Test that feedback loop terminates after one iteration when review passes."""
        # Arrange
        ingested_doc = IngestedDocument(
            doc_id="test-001",
            title="Single Iteration Test",
            revision="rev-001",
            text="Test document for single iteration.",
            sections=[],
            acceptance_criteria=[
                {"id": "AC-001", "text": "Users must validate input"}
            ],
            stats={"tokens": 20, "sections": 1}
        )
        
        # Mock generator that creates good test cases immediately
        good_generator_backend = MockGeneratorFirstFail()  # Will succeed on first call
        generator = TestCaseGenerator(good_generator_backend)
        
        # Mock reviewer that passes immediately
        good_reviewer_backend = MockReviewerGoodQuality()
        reviewer = TestCaseReviewer(good_reviewer_backend)
        
        coordinator = FeedbackLoopCoordinator(generator, reviewer)
        
        # Act
        result = coordinator.generate_and_review(ingested_doc, "test-project")
        
        # Assert
        assert result["iterations"] == 1
        assert result["review_result"]["ok"] is True
        assert len(result["history"]) == 1
        assert result["history"][0]["iteration"] == 1
        assert result["history"][0]["audit_feedback_used"] == ""  # No feedback on first iteration

    def test_feedback_loop_uses_audit_suggestions(self):
        """Test that feedback loop properly uses audit suggestions from reviewer."""
        # Arrange
        ingested_doc = IngestedDocument(
            doc_id="test-002", 
            title="Feedback Test",
            revision="rev-001",
            text="Test document for feedback loop.",
            sections=[],
            acceptance_criteria=[
                {"id": "AC-001", "text": "Users must validate input"}
            ],
            stats={"tokens": 20, "sections": 1}
        )
        
        # Mock generator that always produces basic test cases
        basic_generator_backend = MockGeneratorMaxIterations()
        generator = TestCaseGenerator(basic_generator_backend)
        
        # Use real reviewer which will detect coverage and provide suggestions
        good_reviewer_backend = MockReviewerGoodQuality()
        reviewer = TestCaseReviewer(good_reviewer_backend)
        
        coordinator = FeedbackLoopCoordinator(generator, reviewer, max_iterations=2)
        
        # Act
        result = coordinator.generate_and_review(ingested_doc, "test-project")
        
        # Assert - Feedback loop mechanics work
        assert result["iterations"] >= 1
        assert result["iterations"] <= 2
        assert len(result["history"]) >= 1
        
        # Each iteration should record the feedback used
        for i, iteration in enumerate(result["history"]):
            assert iteration["iteration"] == i + 1
            if i == 0:
                assert iteration["audit_feedback_used"] == ""  # First iteration has no feedback
            else:
                # Subsequent iterations may have feedback (depends on reviewer suggestions)
                assert "audit_feedback_used" in iteration
        
        # Should have test cases generated
        assert "test_cases" in result
        assert isinstance(result["test_cases"], dict)
        assert "test_cases" in result["test_cases"]

    def test_max_iterations_constraint(self):
        """Test that feedback loop stops at max iterations even if not resolved."""
        # Arrange
        ingested_doc = IngestedDocument(
            doc_id="test-003",
            title="Max Iterations Test", 
            revision="rev-001",
            text="Test document for max iterations.",
            sections=[],
            acceptance_criteria=[
                {"id": "AC-001", "text": "Users must validate input"},
                {"id": "AC-002", "text": "System must handle errors"}
            ],
            stats={"tokens": 30, "sections": 1}
        )
        
        # Mock generator that never improves 
        stubborn_generator_backend = MockGeneratorMaxIterations()
        generator = TestCaseGenerator(stubborn_generator_backend)
        
        # Mock reviewer that always finds coverage issues (uses real reviewer logic)
        good_reviewer_backend = MockReviewerGoodQuality()
        reviewer = TestCaseReviewer(good_reviewer_backend)
        
        coordinator = FeedbackLoopCoordinator(generator, reviewer, max_iterations=3)
        
        # Act
        result = coordinator.generate_and_review(ingested_doc, "test-project")
        
        # Assert
        assert result["iterations"] == 3  # Stopped at max iterations
        assert len(result["history"]) == 3
        
        # All iterations should have been attempted
        for i, iteration in enumerate(result["history"]):
            assert iteration["iteration"] == i + 1

    def test_formats_audit_feedback_correctly(self):
        """Test that audit suggestions are formatted correctly for M3."""
        coordinator = FeedbackLoopCoordinator(None, None)  # No need for actual components
        
        # Test audit suggestions
        suggestions = [
            {
                "scenario_id": "AC-001",
                "expected_outcome": "error",
                "steps": ["Enter invalid data", "Submit", "Expect error"],
                "rationale": "Add negative test case"
            },
            {
                "scenario_id": "AC-002", 
                "expected_outcome": "success",
                "steps": ["Handle valid request", "Process", "Expect success"],
                "rationale": "Cover missing AC"
            }
        ]
        
        # Act
        feedback = coordinator._format_audit_feedback(suggestions)
        
        # Assert
        assert "AC-001 (error): Add negative test case" in feedback
        assert "AC-002 (success): Cover missing AC" in feedback
        assert "Enter invalid data → Submit → Expect error" in feedback
        assert "Handle valid request → Process → Expect success" in feedback

    def test_empty_audit_feedback_formatting(self):
        """Test that empty audit suggestions return empty feedback."""
        coordinator = FeedbackLoopCoordinator(None, None)
        
        # Act
        feedback = coordinator._format_audit_feedback([])
        
        # Assert
        assert feedback == ""

    def test_handles_generator_failure_gracefully(self):
        """Test that feedback loop handles M3 generator failures gracefully."""
        # Arrange
        ingested_doc = IngestedDocument(
            doc_id="test-fail-001",
            title="Generator Failure Test",
            revision="rev-001",
            text="Test document for generator failure.",
            sections=[],
            acceptance_criteria=[
                {"id": "AC-001", "text": "Test criterion"}
            ],
            stats={"tokens": 10, "sections": 1}
        )
        
        failing_generator_backend = MockGeneratorThatFails()
        generator = TestCaseGenerator(failing_generator_backend)
        
        # Use a reviewer that will provide suggestions to trigger second iteration
        class MockReviewerTriggerSecond(LLMBackend):
            def generate_structured_response(self, prompt: str, schema: dict) -> dict:
                # Always provide suggestions to trigger second iteration
                return {
                    "ok": True,
                    "findings": [],
                    "audit": {
                        "suggested_tests": [
                            {
                                "scenario_id": "AC-001",
                                "expected_outcome": "error",
                                "steps": ["Test error case", "Expect failure"],
                                "rationale": "Add error coverage"
                            }
                        ]
                    }
                }
        
        triggering_reviewer_backend = MockReviewerTriggerSecond()
        reviewer = TestCaseReviewer(triggering_reviewer_backend)
        
        coordinator = FeedbackLoopCoordinator(generator, reviewer, max_iterations=3)
        
        # Act & Assert - Should raise the LLMError from generator
        with pytest.raises(Exception) as exc_info:
            coordinator.generate_and_review(ingested_doc, "test-project")
        
        assert "Generator failed during feedback iteration" in str(exc_info.value)

    def test_handles_reviewer_failure_gracefully(self):
        """Test that feedback loop handles M4 reviewer failures gracefully."""
        # Arrange
        ingested_doc = IngestedDocument(
            doc_id="test-fail-002",
            title="Reviewer Failure Test",
            revision="rev-001",
            text="Test document for reviewer failure.",
            sections=[],
            acceptance_criteria=[
                {"id": "AC-001", "text": "Test criterion"}
            ],
            stats={"tokens": 10, "sections": 1}
        )
        
        basic_generator_backend = MockGeneratorMaxIterations()
        generator = TestCaseGenerator(basic_generator_backend)
        
        failing_reviewer_backend = MockReviewerThatFails()
        reviewer = TestCaseReviewer(failing_reviewer_backend)
        
        coordinator = FeedbackLoopCoordinator(generator, reviewer, max_iterations=3)
        
        # Act & Assert - Should raise the LLMError from reviewer
        with pytest.raises(Exception) as exc_info:
            coordinator.generate_and_review(ingested_doc, "test-project")
        
        assert "Reviewer failed during feedback iteration" in str(exc_info.value)

    def test_handles_malformed_review_response(self):
        """Test feedback loop with malformed reviewer responses."""
        # Arrange
        ingested_doc = IngestedDocument(
            doc_id="test-malformed-001",
            title="Malformed Response Test",
            revision="rev-001",
            text="Test document for malformed responses.",
            sections=[],
            acceptance_criteria=[
                {"id": "AC-001", "text": "Test criterion"}
            ],
            stats={"tokens": 10, "sections": 1}
        )
        
        basic_generator_backend = MockGeneratorMaxIterations()
        generator = TestCaseGenerator(basic_generator_backend)
        
        malformed_reviewer_backend = MockReviewerMalformedResponse()
        reviewer = TestCaseReviewer(malformed_reviewer_backend)
        
        coordinator = FeedbackLoopCoordinator(generator, reviewer, max_iterations=2)
        
        # Act - Should handle malformed response gracefully
        result = coordinator.generate_and_review(ingested_doc, "test-project")
        
        # Assert - Should complete but handle malformed suggestions
        assert result["iterations"] >= 1
        assert "test_cases" in result
        assert "review_result" in result
        assert "history" in result
        
        # The malformed suggestion should still be processed (even if invalid)
        # The important thing is that it doesn't crash the feedback loop

    def test_handles_missing_review_fields(self):
        """Test feedback loop when review result is missing expected fields."""
        
        class MockReviewerMissingFields(LLMBackend):
            def generate_structured_response(self, prompt: str, schema: dict) -> dict:
                # Return response missing 'audit' field
                return {
                    "ok": True,
                    "findings": []
                    # Missing 'audit' field
                }
        
        # Arrange
        ingested_doc = IngestedDocument(
            doc_id="test-missing-001",
            title="Missing Fields Test",
            revision="rev-001",
            text="Test document for missing fields.",
            sections=[],
            acceptance_criteria=[
                {"id": "AC-001", "text": "Test criterion"}
            ],
            stats={"tokens": 10, "sections": 1}
        )
        
        basic_generator_backend = MockGeneratorMaxIterations()
        generator = TestCaseGenerator(basic_generator_backend)
        
        missing_fields_reviewer = TestCaseReviewer(MockReviewerMissingFields())
        
        coordinator = FeedbackLoopCoordinator(generator, missing_fields_reviewer, max_iterations=2)
        
        # Act - Should handle missing fields gracefully
        result = coordinator.generate_and_review(ingested_doc, "test-project")
        
        # Assert - Should complete despite missing fields
        assert result["iterations"] >= 1
        assert "test_cases" in result
        assert "review_result" in result
        
        # Should terminate early since no audit suggestions are found
        assert result["iterations"] == 1

    def test_handles_malformed_audit_suggestions_gracefully(self):
        """Test that malformed audit suggestions don't crash feedback formatting."""
        coordinator = FeedbackLoopCoordinator(None, None)
        
        # Test various malformed suggestion structures
        malformed_suggestions = [
            {},  # Empty suggestion
            {"scenario_id": "AC-001"},  # Missing other required fields
            {"steps": ["step1", "step2"]},  # Missing scenario_id
            {"scenario_id": None, "expected_outcome": "success"},  # None values
        ]
        
        # Act - Should not crash even with malformed data
        feedback = coordinator._format_audit_feedback(malformed_suggestions)
        
        # Assert - Should return some feedback string (even if partial)
        assert isinstance(feedback, str)
        # The exact content doesn't matter as much as not crashing