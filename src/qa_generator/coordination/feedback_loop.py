"""Feedback loop coordinator for M3-M4 integration.

Implements bounded feedback loop between M3 Test Generation and M4 Review:
- Maximum 3 iterations
- Early termination if review passes (ok=true) or no suggestions
- Feeds audit suggestions from M4 back to M3 as AUDIT_FEEDBACK
"""

from typing import Dict, List, Any
from qa_generator.contracts.schemas import IngestedDocument
from qa_generator.generation.test_case_generator import TestCaseGenerator
from qa_generator.review.test_case_reviewer import TestCaseReviewer


class FeedbackLoopCoordinator:
    """Coordinates iterative improvement between M3 generator and M4 reviewer."""
    
    def __init__(self, generator: TestCaseGenerator, reviewer: TestCaseReviewer, max_iterations: int = 3):
        """Initialize the feedback loop coordinator.
        
        Args:
            generator: M3 test case generator
            reviewer: M4 test case reviewer  
            max_iterations: Maximum number of improvement iterations (default 3)
        """
        self.generator = generator
        self.reviewer = reviewer
        self.max_iterations = max_iterations
    
    def generate_and_review(
        self, 
        ingested_doc: IngestedDocument, 
        project: str
    ) -> Dict[str, Any]:
        """Run feedback loop to generate and iteratively improve test cases.
        
        Args:
            ingested_doc: The document containing acceptance criteria
            project: Project name for context
            
        Returns:
            Dictionary with:
            - test_cases: Final generated test cases
            - review_result: Final review result
            - iterations: Number of iterations performed
            - history: List of generation/review pairs for each iteration
        """
        history = []
        audit_feedback = ""
        
        for iteration in range(self.max_iterations):
            # Generate test cases (with audit feedback from previous iteration)
            test_cases = self.generator.generate_test_cases(
                ingested_doc, 
                project, 
                audit_feedback
            )
            
            # Review the generated test cases
            review_result = self.reviewer.review_test_cases(ingested_doc, test_cases)
            
            # Record this iteration
            iteration_record = {
                "iteration": iteration + 1,
                "audit_feedback_used": audit_feedback,
                "test_cases": test_cases,
                "review_result": review_result
            }
            history.append(iteration_record)
            
            # Check termination conditions
            audit_suggestions = review_result.get("audit", {}).get("suggested_tests", [])
            if not audit_suggestions:
                # No suggestions - terminate (whether ok=true or false)
                break
            
            # Prepare feedback for next iteration
            audit_feedback = self._format_audit_feedback(audit_suggestions)
        
        return {
            "test_cases": test_cases,
            "review_result": review_result,
            "iterations": len(history),
            "history": history
        }
    
    def _format_audit_feedback(self, suggested_tests: List[Dict[str, Any]]) -> str:
        """Format audit suggestions into feedback string for M3 generator."""
        if not suggested_tests:
            return ""
        
        feedback_lines = []
        for suggestion in suggested_tests:
            try:
                scenario_id = suggestion.get("scenario_id", "UNKNOWN")
                outcome = suggestion.get("expected_outcome", "unknown")
                steps = suggestion.get("steps", [])
                rationale = suggestion.get("rationale", "Quality improvement")
                
                # Handle None values gracefully
                if scenario_id is None:
                    scenario_id = "UNKNOWN"
                if outcome is None:
                    outcome = "unknown"
                if rationale is None:
                    rationale = "Quality improvement"
                
                feedback_lines.append(f"For {scenario_id} ({outcome}): {rationale}")
                
                # Handle steps safely
                if steps and isinstance(steps, list):
                    try:
                        step_text = ' → '.join(str(step) for step in steps if step is not None)
                        if step_text:
                            feedback_lines.append(f"  Suggested steps: {step_text}")
                    except (TypeError, AttributeError):
                        # Skip malformed steps rather than crash
                        pass
            except (TypeError, AttributeError):
                # Skip malformed suggestions rather than crash the entire feedback loop
                continue
        
        return "\n".join(feedback_lines)