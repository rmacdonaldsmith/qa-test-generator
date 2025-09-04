"""Test case generation module - M3 in the pipeline.

Generates test cases from acceptance criteria using LLM analysis.
This will integrate with LangGraph for coordination with M2 and M4.
"""

from qa_generator.contracts.schemas import IngestedDocument
from qa_generator.extraction.llm_backend import LLMBackend


class TestCaseGenerator:
    """Generates structured test cases from acceptance criteria."""
    
    def __init__(self, llm_backend: LLMBackend):
        """Initialize the test case generator.
        
        Args:
            llm_backend: LLM backend to use for test case generation (required).
        """
        self.llm_backend = llm_backend
    
    def generate_test_cases(
        self, 
        ingested_doc: IngestedDocument, 
        project: str
    ) -> dict:
        """Generate test cases from acceptance criteria in document.
        
        Args:
            ingested_doc: The document containing acceptance criteria
            project: Project name for context
            
        Returns:
            Dictionary with test_cases array following schema §3.3
        """
        # Process each AC independently per spec §2.3 (per-AC batching)
        all_test_cases = []
        
        for ac in ingested_doc.acceptance_criteria:
            # TODO: Implement proper prompt from §5.2 of spec
            prompt = f"Generate test cases for: {ac.text}"
            schema = {
                "type": "object",
                "required": ["test_cases"],
                "properties": {
                    "test_cases": {"type": "array"}
                }
            }
            
            response = self.llm_backend.generate_structured_response(prompt, schema)
            
            # Add test cases from this AC to the overall list
            if "test_cases" in response:
                all_test_cases.extend(response["test_cases"])
        
        return {"test_cases": all_test_cases}