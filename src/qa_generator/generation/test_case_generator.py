"""Test case generation module - M3 in the pipeline.

Generates test cases from acceptance criteria using LLM analysis.
This will integrate with LangGraph for coordination with M2 and M4.
"""

from qa_generator.contracts.schemas import IngestedDocument
from qa_generator.extraction.llm_backend import LLMBackend, LLMError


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
        project: str,
        audit_feedback: str = ""
    ) -> dict:
        """Generate test cases from acceptance criteria in document.
        
        Args:
            ingested_doc: The document containing acceptance criteria
            project: Project name for context
            audit_feedback: Optional feedback from M4 reviewer for iterative improvement
            
        Returns:
            Dictionary with test_cases array following schema §3.3
        """
        # Process each AC independently per spec §2.3 (per-AC batching)
        all_test_cases = []
        
        for ac in ingested_doc.acceptance_criteria:
            # Use proper prompt from §5.2 of spec
            prompt = f"""Expand the single acceptance criterion into concrete, executable test cases. Prefer one "success" and one "error" when applicable. Do NOT invent new scenario IDs.

PROJECT: {project}
ACCEPTANCE CRITERION (exact text for {ac.id}):
{ac.text}
SCENARIO_ID (use exactly):
{ac.id}
AUDIT_FEEDBACK (optional; incorporate if present):
{audit_feedback}

SCHEMA:
{{"type":"object","required":["test_cases"],"additionalProperties":false,"properties":{{"test_cases":{{"type":"array","items":{{"type":"object","required":["scenario_id","expected_outcome","steps"],"additionalProperties":false,"properties":{{"scenario_id":{{"type":"string","pattern":"^AC-\\\\d{{3}}$"}},"expected_outcome":{{"type":"string","enum":["success","error"]}},"steps":{{"type":"array","minItems":1,"items":{{"type":"string","minLength":1}}}},"data":{{"type":["object","null"]}},"tags":{{"type":"array","items":{{"type":"string","minLength":1}},"uniqueItems":true}}}}}}}}}}

**CONSTRAINTS (must follow):**
1) **Case cap:** ≤2 test cases for `{ac.id}`. **Do NOT exceed**; if adding from AUDIT_FEEDBACK would exceed, **replace** a lower-signal/duplicate.
2) **Steps:** 2–6 items; **imperative verbs**; **final step includes an explicit `expect ...` clause**.
3) **Output:** **Return ONE JSON object only** matching the schema—**no prose, no markdown/code fences**.

Return ONLY JSON. Example:
{{"test_cases":[{{"scenario_id":"AC-001","expected_outcome":"success","steps":["Open Add Card","Enter ZIP 94105","Click Save; expect 201 and card appears"],"data":{{"zip":"94105"}},"tags":["payments","e2e"]}}]}}"""

            schema = {
                "type": "object",
                "required": ["test_cases"],
                "additionalProperties": False,
                "properties": {
                    "test_cases": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "required": ["scenario_id", "expected_outcome", "steps"],
                            "additionalProperties": False,
                            "properties": {
                                "scenario_id": {"type": "string", "pattern": "^AC-\\d{3}$"},
                                "expected_outcome": {"type": "string", "enum": ["success", "error"]},
                                "steps": {"type": "array", "minItems": 1, "items": {"type": "string", "minLength": 1}},
                                "data": {"type": ["object", "null"]},
                                "tags": {"type": "array", "items": {"type": "string", "minLength": 1}, "uniqueItems": True}
                            }
                        }
                    }
                }
            }
            
            response = self.llm_backend.generate_structured_response(prompt, schema)
            
            # Validate and add test cases from this AC to the overall list
            if "test_cases" in response:
                test_cases = response["test_cases"]
                
                # Validate that test_cases is actually a list
                if not isinstance(test_cases, list):
                    raise LLMError(f"Invalid test_cases structure: expected list, got {type(test_cases).__name__}")
                
                # Enforce case limit constraint: ≤2 test cases per AC (per spec §5.2)
                if len(test_cases) > 2:
                    raise LLMError(f"Too many test cases for AC {ac.id}: got {len(test_cases)}, expected ≤2 (per spec constraint)")
                
                all_test_cases.extend(test_cases)
        
        return {"test_cases": all_test_cases}